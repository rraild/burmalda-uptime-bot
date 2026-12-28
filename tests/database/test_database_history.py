import unittest
from datetime import date, datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from tests.helpers.legacy_schema import (
    LEGACY_PAYMENTS,
    LEGACY_SAMPLES,
    create_legacy_tables,
)
from vpn_monitor.billing.payments import PaymentLedger
from vpn_monitor.core.models import Server, ServerStatus
from vpn_monitor.db import create_db_engine
from vpn_monitor.monitor.history import UPTIME_PERIODS, NodeHistory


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
