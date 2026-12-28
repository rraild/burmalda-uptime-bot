import logging

from aiogram import F, Router
from aiogram.enums import ChatType
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.exc import SQLAlchemyError

from vpn_monitor.admin.callbacks.router import dispatch_callback
from vpn_monitor.admin.deps import AdminDeps
from vpn_monitor.admin.keyboards import main_keyboard
from vpn_monitor.admin.message_handlers import register_message_handlers
from vpn_monitor.admin.sessions import AdminSessions
from vpn_monitor.admin.ui import message_api_error
from vpn_monitor.admin.views import overview_text
from vpn_monitor.billing.payments import PaymentLedger
from vpn_monitor.billing.subscriptions import SubscriptionService
from vpn_monitor.monitor.history import NodeHistory
from vpn_monitor.panel import PanelApiClient, PanelApiError

logger = logging.getLogger(__name__)


def build_admin_router(
    api: PanelApiClient,
    subscriptions: SubscriptionService,
    ledger: PaymentLedger,
    node_history: NodeHistory,
    *,
    admin_ids: frozenset[int],
    page_size: int,
) -> Router:
    deps = AdminDeps(
        api=api,
        subscriptions=subscriptions,
        ledger=ledger,
        node_history=node_history,
        sessions=AdminSessions(),
        admin_ids=admin_ids,
        page_size=page_size,
    )
    router = Router(name="admin-panel")

    @router.message(Command("admin"))
    async def admin_command(message: Message, state: FSMContext) -> None:
        if not deps.is_admin(message.from_user.id if message.from_user else None):
            await message.answer("⛔ Доступ к админ-панели запрещён.")
            return
        if message.chat.type != ChatType.PRIVATE:
            await message.answer("Админ-панель доступна только в личном чате.")
            return
        await state.clear()
        try:
            overview = await api.get_overview()
        except PanelApiError as exc:
            await message_api_error(message, exc)
            return
        await message.answer(
            overview_text(overview),
            parse_mode="HTML",
            reply_markup=main_keyboard(),
        )

    register_message_handlers(router, deps)

    @router.callback_query(F.data.startswith("adm:"))
    async def admin_callback(callback: CallbackQuery, state: FSMContext) -> None:
        if not deps.is_admin(callback.from_user.id):
            await callback.answer("Доступ запрещён", show_alert=True)
            return
        if callback.message is None or callback.message.chat.type != ChatType.PRIVATE:
            await callback.answer(
                "Откройте админ-панель в личном чате", show_alert=True
            )
            return
        await callback.answer()
        data = callback.data or ""
        try:
            await dispatch_callback(callback, state, deps, data)
        except SQLAlchemyError:
            logger.exception("Admin database request failed")
            await callback.message.answer("⚠️ Не удалось прочитать данные бота.")
        except (PanelApiError, ValueError) as exc:
            logger.warning("Admin panel request failed: %s", exc)
            await callback.message.answer(
                "⚠️ Не удалось получить данные 3x-ui. Подробности записаны в лог."
            )

    return router
