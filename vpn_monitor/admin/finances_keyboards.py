from datetime import date

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from vpn_monitor.admin.finances_text import payment_label
from vpn_monitor.billing.payments import PaymentReport, shift_month


def payment_history_keyboard(
    report: PaymentReport, context: str
) -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton(
                text=f"🗑 {payment_label(payment)}",
                callback_data=(
                    f"adm:pd:{context}:{report.page}:"
                    f"{payment.admin_id:x}:{payment.message_id:x}"
                ),
            )
        ]
        for payment in report.recent
    ]
    if report.page_count > 1:
        rows.append(
            [
                InlineKeyboardButton(
                    text="◀",
                    callback_data=f"adm:ph:{context}:{max(1, report.page - 1)}",
                ),
                InlineKeyboardButton(
                    text=f"{report.page}/{report.page_count}", callback_data="adm:noop"
                ),
                InlineKeyboardButton(
                    text="▶",
                    callback_data=(
                        f"adm:ph:{context}:{min(report.page_count, report.page + 1)}"
                    ),
                ),
            ]
        )
    rows.append(
        [InlineKeyboardButton(text="↩️ К клиенту", callback_data=f"adm:c:{context}")]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def finance_keyboard(month: date, current: date) -> InlineKeyboardMarkup:
    navigation = []
    if month > date(2000, 1, 1):
        previous = shift_month(month, -1)
        navigation.append(
            InlineKeyboardButton(text="◀", callback_data=f"adm:fin:{previous:%Y%m}")
        )
    if month < current:
        following = shift_month(month, 1)
        navigation.append(
            InlineKeyboardButton(text="▶", callback_data=f"adm:fin:{following:%Y%m}")
        )
    return InlineKeyboardMarkup(
        inline_keyboard=[
            *([navigation] if navigation else []),
            [
                InlineKeyboardButton(
                    text="📊 График за 12 месяцев",
                    callback_data=f"adm:fchart:{month:%Y%m}",
                )
            ],
            [InlineKeyboardButton(text="↩️ В админ-панель", callback_data="adm:menu")],
        ]
    )
