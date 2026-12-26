from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from vpn_monitor.admin.keyboards.common import short_label
from vpn_monitor.admin.sessions import AdminSessions
from vpn_monitor.admin.views import format_bytes
from vpn_monitor.panel_models import ClientPage


def users_keyboard(
    page: ClientPage,
    sessions: AdminSessions,
    *,
    mode: str,
) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for client in page.items:
        token = sessions.client_token(client.email)
        icon = "🟢" if client.enabled else "🔴"
        used = format_bytes(client.traffic.up + client.traffic.down)
        builder.row(
            InlineKeyboardButton(
                text=f"{icon} {short_label(client.email)} · {used}",
                callback_data=f"adm:c:{token}:{mode}:{page.page}",
            )
        )
    page_count = max(1, (page.filtered + page.page_size - 1) // page.page_size)
    pagination: list[InlineKeyboardButton] = []
    prefix = "s" if mode == "s" else "u"
    if page.page > 1:
        pagination.append(
            InlineKeyboardButton(
                text="⬅️",
                callback_data=f"adm:{prefix}:{page.page - 1}",
            )
        )
    pagination.append(
        InlineKeyboardButton(text=f"{page.page}/{page_count}", callback_data="adm:noop")
    )
    if page.page < page_count:
        pagination.append(
            InlineKeyboardButton(
                text="➡️",
                callback_data=f"adm:{prefix}:{page.page + 1}",
            )
        )
    builder.row(*pagination)
    builder.row(
        InlineKeyboardButton(text="🔎 Поиск", callback_data="adm:find"),
        InlineKeyboardButton(text="↩️ В админ-панель", callback_data="adm:menu"),
    )
    return builder.as_markup()
