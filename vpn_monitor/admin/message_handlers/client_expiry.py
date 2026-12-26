from aiogram import Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from vpn_monitor.admin.deps import AdminDeps
from vpn_monitor.admin.fsm import AdminSearch
from vpn_monitor.admin.inputs import parse_day_delta, parse_expiry_date
from vpn_monitor.admin.message_handlers.client_common import (
    finish_update,
    require_private_admin,
)
from vpn_monitor.admin.ui import message_api_error, state_client_context
from vpn_monitor.panel import PanelApiError


def register_expiry_handlers(router: Router, deps: AdminDeps) -> None:
    @router.message(AdminSearch.waiting_for_expiry_date)
    async def expiry_date_input(message: Message, state: FSMContext) -> None:
        if not await require_private_admin(message, state, deps):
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
        await finish_update(
            message,
            state,
            deps,
            email,
            "✅ Дата окончания подписки изменена.\n\n",
            token,
            mode,
            page,
        )

    @router.message(AdminSearch.waiting_for_expiry_days)
    async def expiry_days_input(message: Message, state: FSMContext) -> None:
        if not await require_private_admin(message, state, deps):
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
        action = "добавлено" if days > 0 else "убрано"
        await finish_update(
            message,
            state,
            deps,
            email,
            f"✅ Дней {action}: <b>{abs(days)}</b>.\n\n",
            token,
            mode,
            page,
        )
