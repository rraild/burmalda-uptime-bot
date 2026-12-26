from aiogram import Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from vpn_monitor.admin.deps import AdminDeps
from vpn_monitor.admin.fsm import AdminSearch
from vpn_monitor.admin.keyboards import users_keyboard
from vpn_monitor.admin.ui import message_api_error
from vpn_monitor.admin.views import normalize_search_query, users_text
from vpn_monitor.panel import PanelApiError


def register_search_handler(router: Router, deps: AdminDeps) -> None:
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
