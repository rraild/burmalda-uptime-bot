import unittest
from datetime import date, datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import AsyncMock

from vpn_monitor.admin.finances import render_revenue_chart
from vpn_monitor.admin.handlers import _show_client_payments
from vpn_monitor.admin.sessions import AdminSessions
from vpn_monitor.payments import PaymentLedger, parse_payment


class PaymentTests(unittest.TestCase):
    def test_amount_is_parsed_as_exact_kopeks(self) -> None:
        self.assertEqual(parse_payment("499,90"), 49_990)
        self.assertEqual(parse_payment("500"), 50_000)
        for invalid in ("0", "-5", "1.234", "1e3", ""):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                parse_payment(invalid)

    def test_ledger_survives_restart_and_uses_moscow_month(self) -> None:
        paid_at = datetime(2026, 11, 30, 21, 0, tzinfo=timezone.utc)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "payments.sqlite3"
            ledger = PaymentLedger(path)
            ledger.record("alice", 100, paid_at, admin_id=1, message_id=3)
            ledger = PaymentLedger(path)
            ledger.record("alice", 100, paid_at, admin_id=1, message_id=3)
            ledger.record("alice", 90, paid_at, admin_id=2, message_id=3)
            ledger.record("bob", 20, paid_at, admin_id=2, message_id=4)
            december = date(2026, 12, 1)
            report = ledger.report(month=december)
            self.assertEqual((report.total, report.count, report.clients), (210, 3, 2))
            self.assertEqual(ledger.report(email="alice").total, 190)
            totals = ledger.monthly_totals(december)
            self.assertEqual(len(totals), 12)
            self.assertEqual(totals[-2:], [(date(2026, 11, 1), 0), (december, 210)])
            self.assertTrue(render_revenue_chart(totals).startswith(b"\x89PNG"))


class PaymentDeletionTests(unittest.IsolatedAsyncioTestCase):
    async def test_confirmation_removes_only_selected_receipt_from_all_totals(self):
        paid_at = datetime(2026, 12, 3, 10, tzinfo=timezone.utc)
        with TemporaryDirectory() as directory:
            ledger = PaymentLedger(Path(directory) / "payments.sqlite3")
            for message_id in range(1, 7):
                ledger.record("alice", 100, paid_at, admin_id=1, message_id=message_id)
            ledger.record("bob", 500, paid_at, admin_id=2, message_id=1)
            sessions = AdminSessions()
            context = f"{sessions.client_token('alice')}:u:1"
            message = AsyncMock()

            await _show_client_payments(
                message, ledger, sessions, f"adm:ph:{context}:2"
            )
            keyboard = message.edit_text.call_args.kwargs["reply_markup"]
            delete = keyboard.inline_keyboard[0][0].callback_data
            await _show_client_payments(message, ledger, sessions, delete)
            self.assertEqual(ledger.report(email="alice").count, 6)
            keyboard = message.edit_text.call_args.kwargs["reply_markup"]
            confirm = keyboard.inline_keyboard[0][0].callback_data
            await _show_client_payments(message, ledger, sessions, confirm)
            await _show_client_payments(message, ledger, sessions, confirm)

            self.assertIsNone(ledger.get("alice", 1, 1))
            self.assertIsNotNone(ledger.get("bob", 2, 1))
            self.assertEqual(ledger.report(email="alice", page=2).page, 1)
            month = date(2026, 12, 1)
            report = ledger.report(month=month)
            self.assertEqual((report.total, report.count, report.clients), (1000, 6, 2))
            self.assertEqual(ledger.monthly_totals(month)[-1], (month, 1000))
