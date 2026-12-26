from html import escape

from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from vpn_monitor.admin.callbacks.client_shared import show_card
from vpn_monitor.admin.deps import AdminDeps
from vpn_monitor.admin.keyboards import confirm_keyboard
from vpn_monitor.admin.ui import (
    edit_message,
    parse_context,
    resolve_email,
    subscription_result,
)


async def apply_unlimited(
    message: Message,
    state: FSMContext,
    data: str,
    deps: AdminDeps,
) -> None:
    token, mode, page = parse_context(data, "adm:eiy:")
    email = resolve_email(deps.sessions, token)
    await deps.api.update_client_fields(email, expiryTime=0)
    await state.clear()
    await show_card(
        message,
        deps,
        token,
        mode,
        page,
        prefix="✅ Подписка сделана бессрочной.\n\n",
    )


async def show_rotate_confirmation(
    message: Message,
    state: FSMContext,
    data: str,
    deps: AdminDeps,
) -> None:
    token, mode, page = parse_context(data, "adm:rotate:")
    email = resolve_email(deps.sessions, token)
    await state.clear()
    await edit_message(
        message,
        f"<b>Обновить подписку {escape(email)}?</b>\n\n"
        "У новой ссылки будут новые ключи подключения. "
        "Старая будет удалена через 24 часа. "
        "Дата окончания сохранится.",
        confirm_keyboard(
            "Создать новую ссылку",
            confirm=f"adm:rotateyes:{token}:{mode}:{page}",
            cancel=f"adm:c:{token}:{mode}:{page}",
        ),
    )


async def rotate_client(
    message: Message,
    state: FSMContext,
    data: str,
    deps: AdminDeps,
) -> None:
    token, mode, page = parse_context(data, "adm:rotateyes:")
    email = resolve_email(deps.sessions, token)
    await state.clear()
    result = await deps.subscriptions.rotate(email)
    text, keyboard = subscription_result(result, deps.sessions, mode, page)
    await edit_message(message, text, keyboard)
