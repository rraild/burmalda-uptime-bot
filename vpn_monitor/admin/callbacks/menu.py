import logging

from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from vpn_monitor.admin.keyboards import main_keyboard
from vpn_monitor.admin.ui import edit_message
from vpn_monitor.admin.views import overview_text
from vpn_monitor.panel import PanelApiClient

logger = logging.getLogger(__name__)


async def handle_menu(message: Message, state: FSMContext, api: PanelApiClient) -> None:
    await state.clear()
    overview = await api.get_overview()
    text = overview_text(overview)
    if message.photo:
        await message.answer(text, parse_mode="HTML", reply_markup=main_keyboard())
        try:
            await message.delete()
        except TelegramBadRequest as exc:
            logger.info("Could not remove the previous chart: %s", exc)
    else:
        await edit_message(message, text, main_keyboard())
