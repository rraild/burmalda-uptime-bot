from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from vpn_monitor.admin.keyboards.common import short_label
from vpn_monitor.panel.models import HwidDevice


def devices_keyboard(
    devices: tuple[HwidDevice, ...],
    *,
    token: str,
    mode: str,
    page: int,
) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for device in devices:
        builder.row(
            InlineKeyboardButton(
                text=f"📱 {short_label(device.device_model)}",
                callback_data=f"adm:d:{token}:{device.id}:{mode}:{page}",
            )
        )
    builder.row(
        InlineKeyboardButton(
            text="↩️ К пользователю",
            callback_data=f"adm:c:{token}:{mode}:{page}",
        )
    )
    return builder.as_markup()


def device_keyboard(
    *,
    token: str,
    mode: str,
    page: int,
    device_id: int,
) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🗑 Удалить устройство",
                    callback_data=f"adm:hwdel:{token}:{device_id}:{mode}:{page}",
                )
            ],
            [
                InlineKeyboardButton(
                    text="↩️ Ко всем устройствам",
                    callback_data=f"adm:h:{token}:{mode}:{page}",
                )
            ],
        ]
    )
