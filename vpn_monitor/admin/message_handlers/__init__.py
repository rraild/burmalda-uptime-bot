from aiogram import Router

from vpn_monitor.admin.deps import AdminDeps
from vpn_monitor.admin.message_handlers.clients import register_client_handlers
from vpn_monitor.admin.message_handlers.payments import register_payment_handlers
from vpn_monitor.admin.message_handlers.subscriptions import (
    register_subscription_handlers,
)


def register_message_handlers(router: Router, deps: AdminDeps) -> None:
    register_payment_handlers(router, deps)
    register_subscription_handlers(router, deps)
    register_client_handlers(router, deps)
