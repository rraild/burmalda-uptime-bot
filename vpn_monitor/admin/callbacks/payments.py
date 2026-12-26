import asyncio
from datetime import date, datetime
from html import escape

from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, Message

from vpn_monitor.admin.finances import (
    finance_keyboard,
    payment_history_keyboard,
    payment_label,
    render_revenue_chart,
    report_text,
    rubles,
)
from vpn_monitor.admin.fsm import AdminSearch
from vpn_monitor.admin.keyboards import (
    cancel_input_keyboard,
    chart_keyboard,
    confirm_keyboard,
)
from vpn_monitor.admin.sessions import AdminSessions
from vpn_monitor.admin.ui import (
    edit_message,
    parse_context,
    positive_int,
    resolve_email,
    set_client_state,
    show_chart,
)
from vpn_monitor.formatting import MSK
from vpn_monitor.payments import PaymentLedger, month_start


async def show_payment_prompt(
    message: Message, state: FSMContext, sessions: AdminSessions, data: str
) -> None:
    token, mode, page = parse_context(data, "adm:pay:")
    email = resolve_email(sessions, token)
    keyboard = cancel_input_keyboard(token=token, mode=mode, page=page)
    await state.clear()
    await edit_message(
        message,
        f"<b>Оплата за {escape(email)}</b>\n\n"
        "Введите полученную сумму в рублях. Например, <code>499,90</code>.",
        keyboard,
    )
    await set_client_state(
        state, AdminSearch.waiting_for_payment, token=token, mode=mode, page=page
    )


async def show_client_payments(
    message: Message, ledger: PaymentLedger, sessions: AdminSessions, data: str
) -> None:
    _, action, token, mode, page, *payment_ref = data.split(":")
    context = f"{token}:{mode}:{page}"
    parse_context(context, "")
    email = resolve_email(sessions, token)
    history_page = positive_int(payment_ref[0]) if payment_ref else 1
    notice = ""
    if action in {"pd", "px"}:
        _, raw_admin_id, raw_message_id = payment_ref
        admin_id, message_id = int(raw_admin_id, 16), int(raw_message_id, 16)
        if action == "pd":
            payment = ledger.get(email, admin_id, message_id)
            if payment is not None:
                await edit_message(
                    message,
                    f"<b>Удалить оплату клиента {escape(email)}?</b>\n\n"
                    f"{payment_label(payment)}\n\n"
                    "Сумма будет исключена из финансовых отчётов.",
                    confirm_keyboard(
                        "🗑 Удалить оплату",
                        confirm=f"adm:px:{context}:{':'.join(payment_ref)}",
                        cancel=f"adm:ph:{context}:{history_page}",
                    ),
                )
                return
        elif ledger.delete(email, admin_id, message_id):
            notice = "✅ Оплата удалена.\n\n"
        if not notice:
            notice = "Эта оплата уже удалена.\n\n"
    report = ledger.report(email=email, page=history_page)
    await edit_message(
        message,
        notice + report_text(f"Оплаты · {escape(email)}", report, monthly=False),
        payment_history_keyboard(report, context),
    )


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
