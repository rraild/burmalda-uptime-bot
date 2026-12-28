from pathlib import Path

import aiohttp
from aiogram import Bot, Dispatcher

from vpn_monitor.admin.handlers import build_admin_router
from vpn_monitor.app.handlers import build_router
from vpn_monitor.billing.payments import PaymentLedger
from vpn_monitor.billing.reminders import ExpiryReminders
from vpn_monitor.billing.subscriptions import SubscriptionService
from vpn_monitor.core.config import Settings
from vpn_monitor.core.state import MonitorState
from vpn_monitor.monitor import MonitorService
from vpn_monitor.monitor.history import NodeHistory
from vpn_monitor.monitor.probes import ServerChecker
from vpn_monitor.panel import PanelApiClient
from vpn_monitor.panel.check_host import CheckHostClient
from vpn_monitor.panel.nodes_client import NodesClient


def configure_runtime(
    bot: Bot,
    dispatcher: Dispatcher,
    http: aiohttp.ClientSession,
    settings: Settings,
) -> tuple[SubscriptionService, MonitorService, ExpiryReminders | None]:
    state_dir = Path(settings.state_dir)
    state = MonitorState()
    panel_api = PanelApiClient(
        http,
        base_url=settings.panel_api_url,
        api_key=settings.api_key,
        verify_ssl=settings.nodes_api_verify_ssl,
    )
    subscriptions = SubscriptionService(panel_api, state_dir / "subscriptions.sqlite3")
    node_history = NodeHistory(state_dir / "node-history.sqlite3")
    dispatcher.include_router(
        build_admin_router(
            panel_api,
            subscriptions,
            PaymentLedger(state_dir / "payments.sqlite3"),
            node_history,
            admin_ids=settings.admin_ids,
            page_size=settings.admin_page_size,
        )
    )
    dispatcher.include_router(build_router(state))
    nodes = NodesClient(
        http,
        url=settings.nodes_api_url,
        api_key=settings.api_key,
        verify_ssl=settings.nodes_api_verify_ssl,
    )
    check_host = CheckHostClient(
        http,
        result_delay_seconds=settings.check_host_result_delay_seconds,
    )
    checker = ServerChecker(
        check_host,
        confirmation_delay_seconds=settings.confirmation_delay_seconds,
        max_concurrent_checks=settings.max_concurrent_checks,
    )
    monitor = MonitorService(bot, settings, nodes, checker, state, node_history)
    reminders = None
    if settings.admin_ids:
        reminders = ExpiryReminders(
            bot,
            panel_api,
            settings.admin_ids,
            state_dir / "expiry-reminders.sqlite3",
        )
    return subscriptions, monitor, reminders
