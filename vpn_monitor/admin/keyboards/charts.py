from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def chart_keyboard(refresh: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="↩️ Главное меню", callback_data="adm:menu")],
            [InlineKeyboardButton(text="🔄 Обновить", callback_data=refresh)],
        ]
    )


def chart_period_keyboard(chart: str, target: str, period: str) -> InlineKeyboardMarkup:
    periods = (("1h", "1 час"), ("24h", "24 часа"), ("7d", "7 дней"), ("30d", "Месяц"))
    keyboard = chart_keyboard(f"adm:{chart}:{period}:{target}")
    keyboard.inline_keyboard.insert(
        0,
        [
            InlineKeyboardButton(
                text=f"✓ {label}" if key == period else label,
                callback_data=f"adm:{chart}:{key}:{target}",
            )
            for key, label in periods
        ],
    )
    return keyboard
