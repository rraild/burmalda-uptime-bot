from aiogram.types import CopyTextButton, InlineKeyboardButton, InlineKeyboardMarkup


def confirm_keyboard(
    text: str, *, confirm: str, cancel: str, cancel_text: str = "Отмена"
) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=text, callback_data=confirm)],
            [InlineKeyboardButton(text=cancel_text, callback_data=cancel)],
        ]
    )


def subscription_keyboard(
    url: str, *, token: str, mode: str, page: int
) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="📋 Скопировать ссылку", copy_text=CopyTextButton(text=url)
                )
            ],
            [
                InlineKeyboardButton(
                    text="Карточка клиента",
                    callback_data=f"adm:c:{token}:{mode}:{page}",
                )
            ],
        ]
    )


def cancel_search_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Отмена", callback_data="adm:menu")]
        ]
    )


def short_label(value: str, limit: int = 42) -> str:
    return value if len(value) <= limit else value[: limit - 1] + "…"
