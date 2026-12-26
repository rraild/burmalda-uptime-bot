from aiogram.types import CopyTextButton, InlineKeyboardButton, InlineKeyboardMarkup


def client_keyboard(
    *,
    token: str,
    mode: str,
    page: int,
    has_devices: bool,
    subscription_url: str | None = None,
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    if subscription_url:
        rows.append(
            [
                InlineKeyboardButton(
                    text="📋 Скопировать подписку",
                    copy_text=CopyTextButton(text=subscription_url),
                )
            ]
        )
    if has_devices:
        rows.append(
            [
                InlineKeyboardButton(
                    text="📱 HWID-устройства",
                    callback_data=f"adm:h:{token}:{mode}:{page}",
                )
            ]
        )
    rows.extend(
        [
            [
                InlineKeyboardButton(
                    text="📊 Трафик по локациям",
                    callback_data=f"adm:ct:{token}:{mode}:{page}",
                )
            ],
            [
                InlineKeyboardButton(
                    text="📦 Изменить лимит трафика",
                    callback_data=f"adm:t:{token}:{mode}:{page}",
                )
            ],
            [
                InlineKeyboardButton(
                    text="📅 Изменить срок подписки",
                    callback_data=f"adm:e:{token}:{mode}:{page}",
                )
            ],
            [
                InlineKeyboardButton(
                    text="🔁 Перегенерировать ссылку",
                    callback_data=f"adm:rotate:{token}:{mode}:{page}",
                )
            ],
        ]
    )
    prefix = "s" if mode == "s" else "u"
    rows.append(
        [
            InlineKeyboardButton(
                text="💳 Записать оплату",
                callback_data=f"adm:pay:{token}:{mode}:{page}",
            ),
            InlineKeyboardButton(
                text="🧾 Оплаты клиента", callback_data=f"adm:ph:{token}:{mode}:{page}"
            ),
        ]
    )
    rows.append(
        [
            InlineKeyboardButton(
                text="🔄 Обновить",
                callback_data=f"adm:c:{token}:{mode}:{page}",
            ),
            InlineKeyboardButton(
                text="↩️ К списку", callback_data=f"adm:{prefix}:{page}"
            ),
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)
