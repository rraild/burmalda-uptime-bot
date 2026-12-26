from aiogram import Router

from vpn_monitor.admin.deps import AdminDeps
from vpn_monitor.admin.message_handlers.client_expiry import register_expiry_handlers
from vpn_monitor.admin.message_handlers.client_search import register_search_handler
from vpn_monitor.admin.message_handlers.client_traffic import register_traffic_handler


def register_client_handlers(router: Router, deps: AdminDeps) -> None:
    register_search_handler(router, deps)
    register_traffic_handler(router, deps)
    register_expiry_handlers(router, deps)
