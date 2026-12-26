from aiogram.types import CopyTextButton, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from vpn_monitor.admin.keyboards.common import short_label
from vpn_monitor.admin.sessions import AdminSessions
from vpn_monitor.admin.views import format_bytes
from vpn_monitor.panel_models import ClientPage


def users_keyboard(
    page: ClientPage,
    sessions: AdminSessions,
    *,
    mode: str,
) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for client in page.items:
        token = sessions.client_token(client.email)
        icon = "🟢" if client.enabled else "🔴"
        used = format_bytes(client.traffic.up + client.traffic.down)
        builder.row(
            InlineKeyboardButton(
                text=f"{icon} {short_label(client.email)} · {used}",
                callback_data=f"adm:c:{token}:{mode}:{page.page}",
            )
        )

    page_count = max(1, (page.filtered + page.page_size - 1) // page.page_size)
    pagination: list[InlineKeyboardButton] = []
    prefix = "s" if mode == "s" else "u"
    if page.page > 1:
        pagination.append(
            InlineKeyboardButton(
                text="⬅️",
                callback_data=f"adm:{prefix}:{page.page - 1}",
            )
        )
    pagination.append(
        InlineKeyboardButton(text=f"{page.page}/{page_count}", callback_data="adm:noop")
    )
    if page.page < page_count:
        pagination.append(
            InlineKeyboardButton(
                text="➡️",
                callback_data=f"adm:{prefix}:{page.page + 1}",
            )
        )
    builder.row(*pagination)
    builder.row(
        InlineKeyboardButton(text="🔎 Поиск", callback_data="adm:find"),
        InlineKeyboardButton(text="↩️ В админ-панель", callback_data="adm:menu"),
    )
    return builder.as_markup()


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
