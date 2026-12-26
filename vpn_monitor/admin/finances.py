from datetime import date, datetime
from html import escape

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from matplotlib.ticker import StrMethodFormatter

from vpn_monitor.admin.charts import chart_png, make_chart
from vpn_monitor.formatting import MSK
from vpn_monitor.payments import Payment, PaymentReport, shift_month


def rubles(amount: int) -> str:
    whole, fraction = divmod(amount, 100)
    return f"{whole:,}".replace(",", " ") + f",{fraction:02d} ₽"


def payment_label(payment: Payment) -> str:
    timestamp = datetime.fromtimestamp(payment.paid_at, MSK)
    return f"{timestamp:%d.%m.%Y %H:%M:%S} · {rubles(payment.amount)}"


def report_text(title: str, report: PaymentReport, *, monthly: bool) -> str:
    lines = [
        f"<b>{title}</b>",
        f"Выручка: <b>{rubles(report.total)}</b>",
        f"Платежей: {report.count}",
    ]
    if monthly:
        lines.append(f"Оплативших клиентов: {report.clients}")
    if report.count:
        average = (report.total + report.count // 2) // report.count
        lines.append(f"Средний платёж: {rubles(average)}")
        heading = "Последние оплаты" if monthly else "История оплат"
        lines.extend(("", f"<b>{heading}</b>"))
        for payment in report.recent:
            label = f" · {escape(payment.email)}" if monthly else ""
            lines.append(f"{payment_label(payment)}{label}")
    else:
        lines.extend(
            (
                "",
                (
                    "За этот период нет записанных оплат."
                    if monthly
                    else "По этому email пока нет оплат."
                ),
            )
        )
    return "\n".join(lines)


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


def render_revenue_chart(totals: list[tuple[date, int]]) -> bytes:
    figure, axis = make_chart()
    labels = [f"{month:%m.%y}" for month, _ in totals]
    values = [amount / 100 for _, amount in totals]
    axis.bar(labels, values, color="#38bdf8", zorder=3)
    axis.set_title("Оплаты VPN по месяцам", color="white", pad=14)
    axis.set_ylabel("Выручка, ₽", color="#cbd5e1")
    axis.set_ylim(bottom=0)
    axis.yaxis.set_major_formatter(StrMethodFormatter("{x:,.2f}"))
    axis.grid(axis="y", color="#334155", alpha=0.55, linewidth=0.7)
    if not any(values):
        axis.text(
            0.5,
            0.5,
            "За этот период нет оплат",
            color="white",
            ha="center",
            va="center",
            transform=axis.transAxes,
        )
    return chart_png(figure)
