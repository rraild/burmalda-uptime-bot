import logging
from html import escape

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from sqlalchemy.exc import SQLAlchemyError

from vpn_monitor.admin.deps import AdminDeps
from vpn_monitor.admin.finances import rubles
from vpn_monitor.admin.fsm import AdminSearch
from vpn_monitor.admin.keyboards import confirm_keyboard
from vpn_monitor.admin.ui import is_private_admin_message, state_client_context
from vpn_monitor.billing.payments import parse_payment

logger = logging.getLogger(__name__)


def register_payment_handlers(router: Router, deps: AdminDeps) -> None:
    @router.message(AdminSearch.waiting_for_payment, ~F.text.startswith("/"))
    async def payment_input(message: Message, state: FSMContext) -> None:
        if not is_private_admin_message(message, deps.is_admin):
            return
        try:
            amount = parse_payment(message.text or "")
            token, mode, page, email = await state_client_context(state, deps.sessions)
        except ValueError as exc:
            await message.answer(str(exc))
            return
        try:
            deps.ledger.record(
                email,
                amount,
                message.date,
                admin_id=message.chat.id,
                message_id=message.message_id,
            )
        except SQLAlchemyError:
            logger.exception("Payment record failed")
            await message.answer("Не удалось сохранить оплату. Повторите ввод суммы.")
            return
        await state.clear()
        await message.answer(
            f"✅ Оплата записана.\n{escape(email)} · <b>{rubles(amount)}</b>",
            parse_mode="HTML",
            reply_markup=confirm_keyboard(
                "🧾 Оплаты клиента",
                confirm=f"adm:ph:{token}:{mode}:{page}",
                cancel=f"adm:c:{token}:{mode}:{page}",
                cancel_text="↩️ К клиенту",
            ),
        )
