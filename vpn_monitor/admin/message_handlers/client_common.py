from aiogram.fsm.context import FSMContext
from aiogram.types import InlineKeyboardMarkup, Message

from vpn_monitor.admin.deps import AdminDeps
from vpn_monitor.admin.keyboards import client_keyboard
from vpn_monitor.admin.ui import (
    client_card_data,
    is_private_admin_message,
    message_refresh_error,
)
from vpn_monitor.admin.views import client_text
from vpn_monitor.panel import PanelApiError
from vpn_monitor.panel_models import ClientDetails, HwidDevice, TrafficStats


async def require_private_admin(
    message: Message, state: FSMContext, deps: AdminDeps
) -> bool:
    if is_private_admin_message(message, deps.is_admin):
        return True
    await state.clear()
    await message.answer("⛔ Доступ запрещён.")
    return False


async def refresh_card(
    message: Message, deps: AdminDeps, email: str
) -> tuple[ClientDetails, TrafficStats, tuple[HwidDevice, ...], str | None] | None:
    try:
        return await client_card_data(deps.api, email)
    except PanelApiError as exc:
        await message_refresh_error(message, exc)
        return None


def client_keyboard_for(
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


async def finish_update(
    message: Message,
    state: FSMContext,
    deps: AdminDeps,
    email: str,
    prefix: str,
    token: str,
    mode: str,
    page: int,
) -> None:
    await state.clear()
    card = await refresh_card(message, deps, email)
    if card is None:
        return
    client, traffic, devices, subscription_url = card
    await message.answer(
        prefix + client_text(client, traffic, devices),
        parse_mode="HTML",
        reply_markup=client_keyboard_for(token, mode, page, devices, subscription_url),
    )
