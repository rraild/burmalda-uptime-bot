from dataclasses import dataclass

from vpn_monitor.admin.sessions import AdminSessions
from vpn_monitor.billing.payments import PaymentLedger
from vpn_monitor.billing.subscriptions import SubscriptionService
from vpn_monitor.monitor.history import NodeHistory
from vpn_monitor.panel import PanelApiClient


@dataclass(frozen=True, slots=True)
class AdminDeps:
    api: PanelApiClient
    subscriptions: SubscriptionService
    ledger: PaymentLedger
    node_history: NodeHistory
    sessions: AdminSessions
    admin_ids: frozenset[int]
    page_size: int

    def is_admin(self, user_id: int | None) -> bool:
        return user_id is not None and user_id in self.admin_ids
