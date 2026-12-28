from datetime import datetime
from html import escape

from vpn_monitor.billing.payments import Payment, PaymentReport
from vpn_monitor.core.formatting import MSK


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
        empty = (
            "За этот период нет записанных оплат."
            if monthly
            else "По этому email пока нет оплат."
        )
        lines.extend(("", empty))
    return "\n".join(lines)
