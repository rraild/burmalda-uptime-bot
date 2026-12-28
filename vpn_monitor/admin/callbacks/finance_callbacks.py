import asyncio
from datetime import date, datetime

from aiogram.types import BufferedInputFile, Message

from vpn_monitor.admin.finances import (
    finance_keyboard,
    render_revenue_chart,
    report_text,
    rubles,
)
from vpn_monitor.admin.keyboards import chart_keyboard
from vpn_monitor.admin.ui import edit_message, show_chart
from vpn_monitor.billing.payments import PaymentLedger, month_start
from vpn_monitor.core.formatting import MSK


async def show_finances(message: Message, ledger: PaymentLedger, data: str) -> None:
    now = datetime.now(MSK)
    current = month_start(now)
    month = current
    if data != "adm:fin":
        selected = data.split(":")[2]
        if len(selected) != 6 or not selected.isascii() or not selected.isdecimal():
            raise ValueError("invalid finance month")
        month = date(int(selected[:4]), int(selected[4:]), 1)
        if not date(2000, 1, 1) <= month <= current:
            raise ValueError("invalid finance month")
    if data.startswith("adm:fchart:"):
        totals = ledger.monthly_totals(month)
        image = await asyncio.to_thread(render_revenue_chart, totals)
        await show_chart(
            message,
            BufferedInputFile(image, filename="revenue.png"),
            (
                f"Выручка за {totals[0][0]:%m.%Y} — {month:%m.%Y}: "
                f"{rubles(sum(amount for _, amount in totals))}"
            ),
            chart_keyboard(data),
            now,
        )
        return
    await edit_message(
        message,
        report_text(
            f"Финансы · {month:%m.%Y}", ledger.report(month=month), monthly=True
        ),
        finance_keyboard(month, current),
    )
