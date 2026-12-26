from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from vpn_monitor.admin.views import country_flag
from vpn_monitor.panel_models import NodeInfo


def nodes_keyboard(nodes: tuple[NodeInfo, ...]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for node in nodes:
        if not node.enabled:
            icon = "⚪"
        elif node.status == "online":
            icon = "🟢"
        else:
            icon = "🔴"
        builder.button(
            text=f"{country_flag(node.name)} {node.name} {icon}",
            callback_data=f"adm:n:{node.id}",
        )
    builder.adjust(2)
    builder.row(
        InlineKeyboardButton(text="📊 Аптайм локаций", callback_data="adm:uptime")
    )
    menu = InlineKeyboardButton(
        text="↩️ В админ-панель",
        callback_data="adm:menu",
    )
    builder.row(menu)
    return builder.as_markup()


def node_keyboard(
    node_id: int, page: int = 1, page_count: int = 1
) -> InlineKeyboardMarkup:
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="📈 График CPU / RAM",
                    callback_data=f"adm:g:{node_id}",
                )
            ],
            [
                InlineKeyboardButton(
                    text="👥 График онлайна", callback_data=f"adm:online:{node_id}"
                ),
                InlineKeyboardButton(
                    text="📊 Аптайм", callback_data=f"adm:uptime:{node_id}"
                ),
            ],
            [
                InlineKeyboardButton(
                    text="🔄 Обновить", callback_data=f"adm:n:{node_id}"
                ),
                InlineKeyboardButton(text="↩️ Локации", callback_data="adm:nodes"),
            ],
        ]
    )
    if page_count > 1:
        previous = max(1, page - 1)
        following = min(page_count, page + 1)
        keyboard.inline_keyboard.insert(
            0,
            [
                InlineKeyboardButton(
                    text="◀", callback_data=f"adm:n:{node_id}:{previous}"
                ),
                InlineKeyboardButton(
                    text=f"Инбаунды {page}/{page_count}", callback_data="adm:noop"
                ),
                InlineKeyboardButton(
                    text="▶", callback_data=f"adm:n:{node_id}:{following}"
                ),
            ],
        )
    return keyboard
