from html import escape

from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from vpn_monitor.admin.deps import AdminDeps
from vpn_monitor.admin.fsm import AdminSearch
from vpn_monitor.admin.keyboards import (
    cancel_input_keyboard,
    confirm_unlimited_keyboard,
    expiry_keyboard,
)
from vpn_monitor.admin.ui import (
    edit_message,
    parse_context,
    resolve_email,
    set_client_state,
)


async def show_expiry_menu(
    message: Message,
    state: FSMContext,
    data: str,
    deps: AdminDeps,
) -> None:
    token, mode, page = parse_context(data, "adm:e:")
    email = resolve_email(deps.sessions, token)
    await state.clear()
    await edit_message(
        message,
        f"<b>Срок подписки {escape(email)}</b>\n\nВыберите действие:",
        expiry_keyboard(token=token, mode=mode, page=page),
    )


async def prompt_expiry_date(
    message: Message,
    state: FSMContext,
    data: str,
    deps: AdminDeps,
) -> None:
    token, mode, page = parse_context(data, "adm:ed:")
    email = resolve_email(deps.sessions, token)
    await set_client_state(
        state,
        AdminSearch.waiting_for_expiry_date,
        token=token,
        mode=mode,
        page=page,
    )
    await edit_message(
        message,
        f"<b>Новая дата окончания для {escape(email)}</b>\n\n"
        "Пришлите дату в формате <code>ДД.ММ.ГГ</code>, например "
        "<code>16.09.26</code>. Подписка будет действовать до конца "
        "указанного дня.",
        cancel_input_keyboard(token=token, mode=mode, page=page),
    )


async def prompt_expiry_days(
    message: Message,
    state: FSMContext,
    data: str,
    deps: AdminDeps,
) -> None:
    token, mode, page = parse_context(data, "adm:ea:")
    email = resolve_email(deps.sessions, token)
    await set_client_state(
        state,
        AdminSearch.waiting_for_expiry_days,
        token=token,
        mode=mode,
        page=page,
    )
    await edit_message(
        message,
        f"<b>Изменить срок для {escape(email)}</b>\n\n"
        "Пришлите целое число: <code>30</code>, чтобы добавить 30 дней, "
        "или <code>-7</code>, чтобы убрать 7 дней.",
        cancel_input_keyboard(token=token, mode=mode, page=page),
    )


async def confirm_unlimited(
    message: Message,
    state: FSMContext,
    data: str,
    deps: AdminDeps,
) -> None:
    token, mode, page = parse_context(data, "adm:ei:")
    email = resolve_email(deps.sessions, token)
    await state.clear()
    await edit_message(
        message,
        f"<b>Сделать подписку {escape(email)} бессрочной?</b>\n\n"
        "Текущая дата окончания будет удалена.",
        confirm_unlimited_keyboard(token=token, mode=mode, page=page),
    )
