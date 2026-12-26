from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def main_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🌍 Локации", callback_data="adm:nodes"),
                InlineKeyboardButton(text="👥 Пользователи", callback_data="adm:u:1"),
            ],
            [
                InlineKeyboardButton(
                    text="🔎 Найти пользователя", callback_data="adm:find"
                )
            ],
            [InlineKeyboardButton(text="➕ Создать подписку", callback_data="adm:new")],
            [InlineKeyboardButton(text="💰 Финансы", callback_data="adm:fin")],
            [
                InlineKeyboardButton(
                    text="📊 Аптайм локаций", callback_data="adm:uptime"
                )
            ],
            [
                InlineKeyboardButton(
                    text="🔄 Обновить статистику", callback_data="adm:menu"
                )
            ],
        ]
    )
