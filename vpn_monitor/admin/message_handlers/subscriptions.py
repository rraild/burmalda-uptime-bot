import logging
from datetime import datetime

from aiogram import Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from vpn_monitor.admin.deps import AdminDeps
from vpn_monitor.admin.fsm import AdminSearch
from vpn_monitor.admin.inputs import parse_expiry_date
from vpn_monitor.admin.keyboards import cancel_search_keyboard
from vpn_monitor.admin.ui import is_private_admin_message, subscription_result
from vpn_monitor.billing.subscriptions.models import new_identity
from vpn_monitor.core.formatting import MSK
from vpn_monitor.panel import PanelApiError

logger = logging.getLogger(__name__)


def register_subscription_handlers(router: Router, deps: AdminDeps) -> None:
    @router.message(AdminSearch.waiting_for_new_expiry)
    async def new_expiry(message: Message, state: FSMContext) -> None:
        if not is_private_admin_message(message, deps.is_admin):
            return
        raw = (message.text or "").strip()
        try:
            expiry = 0 if raw == "-1" else parse_expiry_date(raw)
            if expiry and expiry <= int(datetime.now(MSK).timestamp() * 1000):
                raise ValueError("Выберите дату, срок которой ещё не истёк.")
        except ValueError as exc:
            await message.answer(str(exc))
            return
        email, sub_id = new_identity()
        await state.set_data({"expiry": expiry, "email": email, "sub_id": sub_id})
        await state.set_state(AdminSearch.waiting_for_new_comment)
        await message.answer(
            "Введите комментарий к подписке. "
            "Отправьте «-», чтобы оставить поле пустым.",
            reply_markup=cancel_search_keyboard(),
        )

    @router.message(AdminSearch.waiting_for_new_comment)
    async def new_comment(message: Message, state: FSMContext) -> None:
        if not is_private_admin_message(message, deps.is_admin):
            return
        comment = (message.text or "").strip()
        if not comment or len(comment) > 500:
            await message.answer("Введите комментарий длиной до 500 символов или «-».")
            return
        data = await state.get_data()
        try:
            result = await deps.subscriptions.create(
                data["email"],
                data["sub_id"],
                data["expiry"],
                "" if comment == "-" else comment,
            )
        except PanelApiError as exc:
            logger.warning("Subscription creation was not confirmed: %s", exc)
            await message.answer(
                f"3x-ui не подтвердил создание клиента {data['email']}. "
                "При повторном вводе комментария бот использует тот же email."
            )
            return
        await state.clear()
        text, keyboard = subscription_result(result, deps.sessions, "u", 1)
        await message.answer(text, parse_mode="HTML", reply_markup=keyboard)
