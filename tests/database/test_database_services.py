import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import AsyncMock, patch

from tests.helpers.legacy_schema import (
    LEGACY_ROTATIONS,
    LEGACY_SENT,
    create_legacy_tables,
)
from vpn_monitor.db import create_db_engine
from vpn_monitor.panel import ClientNotFound, PanelApiClient
from vpn_monitor.panel_models import ClientListItem
from vpn_monitor.reminders import DAY_MS, GROUP, ExpiryReminders
from vpn_monitor.subscriptions import SubscriptionService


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
