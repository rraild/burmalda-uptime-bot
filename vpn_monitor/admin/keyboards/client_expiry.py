from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def expiry_keyboard(*, token: str, mode: str, page: int) -> InlineKeyboardMarkup:
    context = f"{token}:{mode}:{page}"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="📅 Установить дату",
                    callback_data=f"adm:ed:{context}",
                )
            ],
            [
                InlineKeyboardButton(
                    text="➕/➖ Добавить или убрать дни",
                    callback_data=f"adm:ea:{context}",
                )
            ],
            [
                InlineKeyboardButton(
                    text="♾ Сделать бессрочной",
                    callback_data=f"adm:ei:{context}",
                )
            ],
            [
                InlineKeyboardButton(
                    text="💳 Записать оплату", callback_data=f"adm:pay:{context}"
                )
            ],
            [
                InlineKeyboardButton(
                    text="↩️ К пользователю",
                    callback_data=f"adm:c:{context}",
                )
            ],
        ]
    )


def confirm_unlimited_keyboard(
    *, token: str, mode: str, page: int
) -> InlineKeyboardMarkup:
    context = f"{token}:{mode}:{page}"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Да, сделать бессрочной",
                    callback_data=f"adm:eiy:{context}",
                )
            ],
            [
                InlineKeyboardButton(
                    text="Отмена",
                    callback_data=f"adm:e:{context}",
                )
            ],
        ]
    )


def cancel_input_keyboard(
    *, token: str, mode: str, page: int, text: str = "Отмена"
) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=text,
                    callback_data=f"adm:c:{token}:{mode}:{page}",
                )
            ]
        ]
    )
