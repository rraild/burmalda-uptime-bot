from html import escape

from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from vpn_monitor.admin.callbacks.finance_callbacks import show_finances
from vpn_monitor.admin.finances import (
    payment_history_keyboard,
    payment_label,
    report_text,
)
from vpn_monitor.admin.fsm import AdminSearch
from vpn_monitor.admin.keyboards import cancel_input_keyboard, confirm_keyboard
from vpn_monitor.admin.sessions import AdminSessions
from vpn_monitor.admin.ui import (
    edit_message,
    parse_context,
    positive_int,
    resolve_email,
    set_client_state,
)
from vpn_monitor.billing.payments import PaymentLedger

__all__ = ["show_client_payments", "show_finances", "show_payment_prompt"]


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
