from html import escape

from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from vpn_monitor.admin.deps import AdminDeps
from vpn_monitor.admin.fsm import AdminSearch
from vpn_monitor.admin.keyboards import (
    cancel_input_keyboard,
    cancel_search_keyboard,
)
from vpn_monitor.admin.ui import (
    edit_message,
    parse_context,
    resolve_email,
    set_client_state,
)


async def show_new_subscription(message: Message, state: FSMContext) -> None:
    await state.clear()
    await state.set_state(AdminSearch.waiting_for_new_expiry)
    await edit_message(
        message,
        "<b>Новая подписка</b>\n\nВведите дату окончания в формате "
        "<code>ДД.ММ.ГГ</code> или <code>-1</code> для бессрочной подписки.",
        cancel_search_keyboard(),
    )


async def show_search_prompt(message: Message, state: FSMContext) -> None:
    await state.set_state(AdminSearch.waiting_for_query)
    await edit_message(
        message,
        "<b>Поиск пользователя</b>\n\n"
        "Пришлите email, Sub ID, UUID или полную ссылку подписки.",
        cancel_search_keyboard(),
    )


async def show_traffic_limit_prompt(
    message: Message,
    state: FSMContext,
    data: str,
    deps: AdminDeps,
) -> None:
    token, mode, page = parse_context(data, "adm:t:")
    email = resolve_email(deps.sessions, token)
    await set_client_state(
        state,
        AdminSearch.waiting_for_traffic_limit,
        token=token,
        mode=mode,
        page=page,
    )
    await edit_message(
        message,
        f"<b>Лимит трафика для {escape(email)}</b>\n\n"
        "Пришлите новый лимит в ГиБ. Можно использовать дробное число "
        "(например <code>25.5</code>).\n"
        "Для безлимита пришлите <code>-1</code>.",
        cancel_input_keyboard(token=token, mode=mode, page=page),
    )
