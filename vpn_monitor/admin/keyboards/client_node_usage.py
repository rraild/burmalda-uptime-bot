from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def client_node_usage_keyboard(
    context: str, page: int, page_count: int
) -> InlineKeyboardMarkup:
    rows = []
    if page_count > 1:
        rows.append(
            [
                InlineKeyboardButton(
                    text="◀", callback_data=f"adm:ct:{context}:{max(1, page - 1)}"
                ),
                InlineKeyboardButton(
                    text=f"{page}/{page_count}", callback_data="adm:noop"
                ),
                InlineKeyboardButton(
                    text="▶",
                    callback_data=f"adm:ct:{context}:{min(page_count, page + 1)}",
                ),
            ]
        )
    rows.append(
        [
            InlineKeyboardButton(
                text="🔄 Обновить", callback_data=f"adm:ct:{context}:{page}"
            ),
            InlineKeyboardButton(text="↩️ К клиенту", callback_data=f"adm:c:{context}"),
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)
