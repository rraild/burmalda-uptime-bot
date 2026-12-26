from aiogram import Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from vpn_monitor.admin.deps import AdminDeps
from vpn_monitor.admin.fsm import AdminSearch
from vpn_monitor.admin.inputs import parse_traffic_limit
from vpn_monitor.admin.message_handlers.client_common import (
    finish_update,
    require_private_admin,
)
from vpn_monitor.admin.ui import message_api_error, state_client_context
from vpn_monitor.admin.views import format_bytes
from vpn_monitor.panel import PanelApiError


def register_traffic_handler(router: Router, deps: AdminDeps) -> None:
    @router.message(AdminSearch.waiting_for_traffic_limit)
    async def traffic_limit_input(message: Message, state: FSMContext) -> None:
        if not await require_private_admin(message, state, deps):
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
        limit = format_bytes(total_bytes) if total_bytes else "Безлимит"
        await finish_update(
            message,
            state,
            deps,
            email,
            f"✅ Лимит трафика изменён: <b>{limit}</b>\n\n",
            token,
            mode,
            page,
        )
