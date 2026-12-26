import unittest
from datetime import date, datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import AsyncMock, patch

from vpn_monitor.db import create_db_engine
from vpn_monitor.models import Server, ServerStatus
from vpn_monitor.node_history import UPTIME_PERIODS, NodeHistory
from vpn_monitor.panel import ClientNotFound, PanelApiClient
from vpn_monitor.panel_models import ClientListItem
from vpn_monitor.payments import PaymentLedger
from vpn_monitor.reminders import DAY_MS, GROUP, ExpiryReminders
from vpn_monitor.subscriptions import SubscriptionService

LEGACY_SAMPLES = (
    """CREATE TABLE samples (
        sampled_at INTEGER NOT NULL,
        node_id INTEGER NOT NULL,
        status_rank INTEGER NOT NULL,
        online_count INTEGER,
        PRIMARY KEY (sampled_at, node_id)
    )""",
    "CREATE INDEX samples_node ON samples(node_id, sampled_at)",
)
LEGACY_PAYMENTS = (
    """CREATE TABLE payments (
        admin_id INTEGER NOT NULL,
        message_id INTEGER NOT NULL,
        email TEXT NOT NULL,
        amount INTEGER NOT NULL CHECK (amount > 0),
        paid_at INTEGER NOT NULL,
        month TEXT NOT NULL,
        PRIMARY KEY (admin_id, message_id)
    )""",
    "CREATE INDEX payments_month ON payments(month)",
    "CREATE INDEX payments_email ON payments(email)",
)
LEGACY_ROTATIONS = """CREATE TABLE rotations (
    old_email TEXT PRIMARY KEY,
    old_sub_id TEXT NOT NULL,
    new_email TEXT UNIQUE NOT NULL,
    new_sub_id TEXT NOT NULL,
    delete_after INTEGER,
    traffic_copied INTEGER NOT NULL DEFAULT 0,
    completed INTEGER NOT NULL DEFAULT 0
)"""
LEGACY_SENT = """CREATE TABLE sent (
    admin_id INTEGER,
    email TEXT,
    expiry_ms INTEGER,
    PRIMARY KEY (admin_id, email, expiry_ms)
)"""


def create_legacy_tables(path: Path, *statements: str) -> None:
    engine = create_db_engine(path)
    with engine.begin() as connection:
        for statement in statements:
            connection.exec_driver_sql(statement)


class LegacyHistorySchemaTests(unittest.TestCase):
    def test_history_reuses_and_updates_existing_samples_table(self) -> None:
        now = datetime(2026, 11, 24, 12, tzinfo=timezone.utc)
        end = int(now.timestamp())
        with TemporaryDirectory() as directory:
            path = Path(directory) / "history.sqlite3"
            create_legacy_tables(path, *LEGACY_SAMPLES)
            engine = create_db_engine(path)
            with engine.begin() as connection:
                connection.exec_driver_sql(
                    "INSERT INTO samples VALUES (?, ?, ?, ?)",
                    (end - 180, 1, 0, 0),
                )
            history = NodeHistory(path)
            server = Server("Node", "example.com", 443, node_id=1, online_count=3)
            history.record(end - 60, [server], {server.key: ServerStatus.ONLINE})
            statuses = history.uptime(now, UPTIME_PERIODS["1h"])[1]
            self.assertEqual(
                statuses[-2:],
                [ServerStatus.ONLINE_UNCHECKED, ServerStatus.ONLINE],
            )


class LegacyPaymentsSchemaTests(unittest.TestCase):
    def test_ledger_reuses_existing_payments_table(self) -> None:
        paid_at = datetime(2026, 12, 3, 10, tzinfo=timezone.utc)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "payments.sqlite3"
            create_legacy_tables(path, *LEGACY_PAYMENTS)
            engine = create_db_engine(path)
            with engine.begin() as connection:
                connection.exec_driver_sql(
                    "INSERT INTO payments VALUES (?, ?, ?, ?, ?, ?)",
                    (1, 1, "legacy", 500, int(paid_at.timestamp()), "2026-12-01"),
                )
            ledger = PaymentLedger(path)
            ledger.record("alice", 100, paid_at, admin_id=2, message_id=2)
            report = ledger.report(month=date(2026, 12, 1))
            self.assertEqual((report.total, report.count, report.clients), (600, 2, 2))
            self.assertTrue(ledger.delete("legacy", 1, 1))
            self.assertEqual(ledger.report(month=date(2026, 12, 1)).total, 100)


class LegacySubscriptionsSchemaTests(unittest.IsolatedAsyncioTestCase):
    async def test_existing_rotations_table_is_retired_and_marked_completed(
        self,
    ) -> None:
        with TemporaryDirectory() as directory:
            path = Path(directory) / "subscriptions.sqlite3"
            create_legacy_tables(path, LEGACY_ROTATIONS)
            engine = create_db_engine(path)
            with engine.begin() as connection:
                connection.exec_driver_sql(
                    "INSERT INTO rotations"
                    " (old_email, old_sub_id, new_email, new_sub_id, delete_after)"
                    " VALUES (?, ?, ?, ?, ?)",
                    ("old", "old-id", "new", "new-id", 100),
                )
            api = AsyncMock(spec=PanelApiClient)
            api.get_client.side_effect = ClientNotFound("gone")
            service = SubscriptionService(api, path)
            with patch("vpn_monitor.subscriptions.time", return_value=200):
                await service.retire_due()
            api.get_client.assert_awaited_once_with("old")

            restarted = SubscriptionService(api, path)
            with patch("vpn_monitor.subscriptions.time", return_value=300):
                await restarted.retire_due()
            api.get_client.assert_awaited_once_with("old")


class LegacyRemindersSchemaTests(unittest.IsolatedAsyncioTestCase):
    async def test_existing_sent_table_prevents_duplicate_after_restart(self) -> None:
        now = 1_800_000_000
        with TemporaryDirectory() as directory:
            path = Path(directory) / "reminders.sqlite3"
            create_legacy_tables(path, LEGACY_SENT)
            api, bot = AsyncMock(), AsyncMock()
            api.get_expiring_clients.return_value = [
                ClientListItem.from_payload(
                    {
                        "email": "target",
                        "group": GROUP,
                        "expiryTime": now * 1000 + DAY_MS,
                    }
                )
            ]
            with patch("vpn_monitor.reminders.time", return_value=now):
                for _ in range(2):
                    service = ExpiryReminders(bot, api, frozenset({1}), path)
                    await service.check_once()
            bot.send_message.assert_awaited_once()
