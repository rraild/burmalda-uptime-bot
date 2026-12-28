import logging
from datetime import datetime

from aiogram.exceptions import TelegramBadRequest
from aiogram.types import (
    BufferedInputFile,
    InlineKeyboardMarkup,
    InputMediaPhoto,
    Message,
)

from vpn_monitor.core.formatting import MSK
from vpn_monitor.panel import PanelApiError

logger = logging.getLogger(__name__)


async def edit_message(
    message: Message,
    text: str,
    reply_markup: InlineKeyboardMarkup,
) -> None:
    try:
        await message.edit_text(
            text,
            parse_mode="HTML",
            reply_markup=reply_markup,
        )
    except TelegramBadRequest as exc:
        if "message is not modified" not in str(exc).lower():
            raise


async def message_api_error(message: Message, error: PanelApiError) -> None:
    logger.warning("Admin panel request failed: %s", error)
    await message.answer(
        "⚠️ Не удалось получить данные 3x-ui. Проверьте API-токен и журнал бота."
    )


async def message_refresh_error(message: Message, error: PanelApiError) -> None:
    logger.warning("Client was updated, but its card refresh failed: %s", error)
    await message.answer(
        "✅ Изменение отправлено в 3x-ui, но обновить карточку не удалось. "
        "Откройте пользователя заново."
    )


async def show_chart(
    message: Message,
    photo: BufferedInputFile,
    caption: str,
    keyboard: InlineKeyboardMarkup,
    now: datetime,
    *,
    parse_mode: str | None = None,
) -> None:
    caption += f"\n\nОбновлено {now.astimezone(MSK):%d.%m.%Y %H:%M:%S}"
    if not message.photo:
        await message.answer_photo(
            photo, caption=caption, reply_markup=keyboard, parse_mode=parse_mode
        )
        return
    try:
        await message.edit_media(
            InputMediaPhoto(media=photo, caption=caption, parse_mode=parse_mode),
            reply_markup=keyboard,
        )
    except TelegramBadRequest as exc:
        if "message is not modified" not in str(exc).lower():
            raise
