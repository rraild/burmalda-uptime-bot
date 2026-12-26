from aiogram import Router
from aiogram.fsm.context import FSMContext
from aiogram.types import InlineKeyboardMarkup, Message

from vpn_monitor.admin.deps import AdminDeps
from vpn_monitor.admin.fsm import AdminSearch
from vpn_monitor.admin.inputs import (
    parse_day_delta,
    parse_expiry_date,
    parse_traffic_limit,
)
from vpn_monitor.admin.keyboards import client_keyboard, users_keyboard
from vpn_monitor.admin.ui import (
    client_card_data,
    is_private_admin_message,
    message_api_error,
    message_refresh_error,
    state_client_context,
)
from vpn_monitor.admin.views import (
    client_text,
    format_bytes,
    normalize_search_query,
    users_text,
)
from vpn_monitor.panel import PanelApiError
from vpn_monitor.panel_models import ClientDetails, HwidDevice, TrafficStats


def register_client_handlers(router: Router, deps: AdminDeps) -> None:
    @router.message(AdminSearch.waiting_for_query)
    async def search_query(message: Message, state: FSMContext) -> None:
        user_id = message.from_user.id if message.from_user else None
        if not deps.is_admin(user_id):
            await state.clear()
            await message.answer("⛔ Доступ запрещён.")
            return
        query = normalize_search_query(message.text or "")
        if not query:
            await message.answer("Запрос пуст. Пришлите email, ID или URL.")
            return
        deps.sessions.for_user(user_id).search_query = query
        await state.clear()
        try:
            page = await deps.api.get_clients_page(
                page=1,
                page_size=deps.page_size,
                search=query,
            )
        except PanelApiError as exc:
            await message_api_error(message, exc)
            return
        await message.answer(
            users_text(page, search=query),
            parse_mode="HTML",
            reply_markup=users_keyboard(page, deps.sessions, mode="s"),
        )

    @router.message(AdminSearch.waiting_for_traffic_limit)
    async def traffic_limit_input(message: Message, state: FSMContext) -> None:
        if not await _require_private_admin(message, state, deps):
            return
        try:
            total_bytes = parse_traffic_limit(message.text or "")
        except ValueError as exc:
            await message.answer(str(exc))
            return

        token, mode, page, email = await state_client_context(state, deps.sessions)
        try:
            await deps.api.update_client_fields(email, totalGB=total_bytes)
        except PanelApiError as exc:
            await message_api_error(message, exc)
            return
        await state.clear()
        card = await _refresh_card(message, deps, email)
        if card is None:
            return
        client, traffic, devices, subscription_url = card
        limit = format_bytes(total_bytes) if total_bytes else "Безлимит"
        await message.answer(
            f"✅ Лимит трафика изменён: <b>{limit}</b>\n\n"
            f"{client_text(client, traffic, devices)}",
            parse_mode="HTML",
            reply_markup=_client_keyboard(token, mode, page, devices, subscription_url),
        )

    @router.message(AdminSearch.waiting_for_expiry_date)
    async def expiry_date_input(message: Message, state: FSMContext) -> None:
        if not await _require_private_admin(message, state, deps):
            return
        try:
            expiry_time = parse_expiry_date(message.text or "")
        except ValueError as exc:
            await message.answer(str(exc))
            return

        token, mode, page, email = await state_client_context(state, deps.sessions)
        try:
            await deps.api.update_client_fields(email, expiryTime=expiry_time)
        except PanelApiError as exc:
            await message_api_error(message, exc)
            return
        await state.clear()
        card = await _refresh_card(message, deps, email)
        if card is None:
            return
        client, traffic, devices, subscription_url = card
        await message.answer(
            "✅ Дата окончания подписки изменена.\n\n"
            f"{client_text(client, traffic, devices)}",
            parse_mode="HTML",
            reply_markup=_client_keyboard(token, mode, page, devices, subscription_url),
        )

    @router.message(AdminSearch.waiting_for_expiry_days)
    async def expiry_days_input(message: Message, state: FSMContext) -> None:
        if not await _require_private_admin(message, state, deps):
            return
        try:
            days = parse_day_delta(message.text or "")
        except ValueError as exc:
            await message.answer(str(exc))
            return

        token, mode, page, email = await state_client_context(state, deps.sessions)
        try:
            current = await deps.api.get_client(email)
            if current.expiry_time == 0:
                await message.answer(
                    "У пользователя сейчас бессрочная подписка. Сначала задайте "
                    "конкретную дату — API 3x-ui не прибавляет дни к безлимиту."
                )
                return
            await deps.api.adjust_client_expiry(email, days)
        except PanelApiError as exc:
            await message_api_error(message, exc)
            return
        await state.clear()
        card = await _refresh_card(message, deps, email)
        if card is None:
            return
        client, traffic, devices, subscription_url = card
        action = "добавлено" if days > 0 else "убрано"
        await message.answer(
            f"✅ Дней {action}: <b>{abs(days)}</b>.\n\n"
            f"{client_text(client, traffic, devices)}",
            parse_mode="HTML",
            reply_markup=_client_keyboard(token, mode, page, devices, subscription_url),
        )


async def _require_private_admin(
    message: Message, state: FSMContext, deps: AdminDeps
) -> bool:
    if is_private_admin_message(message, deps.is_admin):
        return True
    await state.clear()
    await message.answer("⛔ Доступ запрещён.")
    return False


async def _refresh_card(
    message: Message, deps: AdminDeps, email: str
) -> tuple[ClientDetails, TrafficStats, tuple[HwidDevice, ...], str | None] | None:
    try:
        return await client_card_data(deps.api, email)
    except PanelApiError as exc:
        await message_refresh_error(message, exc)
        return None


def _client_keyboard(
    token: str,
    mode: str,
    page: int,
    devices: tuple[HwidDevice, ...],
    subscription_url: str | None,
) -> InlineKeyboardMarkup:
    return client_keyboard(
        token=token,
        mode=mode,
        page=page,
        has_devices=bool(devices),
        subscription_url=subscription_url,
    )
