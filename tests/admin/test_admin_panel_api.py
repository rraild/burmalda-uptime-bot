import unittest
from datetime import datetime, timezone
from unittest.mock import AsyncMock

from aiogram.types import BufferedInputFile

from tests.helpers.support import client_page_payload
from vpn_monitor.admin.handlers import _show_chart
from vpn_monitor.admin.keyboards import chart_period_keyboard
from vpn_monitor.panel import PanelApiClient
from vpn_monitor.panel_models import ClientPage


class OverviewTests(unittest.IsolatedAsyncioTestCase):
    async def test_overview_aggregates_user_traffic(self) -> None:
        class FakePanelApi(PanelApiClient):
            async def get_clients_page(
                self, *, page: int, page_size: int, search: str = ""
            ) -> ClientPage:
                return ClientPage.from_payload(client_page_payload())

        api = object.__new__(FakePanelApi)
        overview = await api.get_overview()
        self.assertEqual(overview.total_clients, 1)
        self.assertEqual(overview.upload_bytes, 1024)
        self.assertEqual(overview.download_bytes, 4096)


class ChartMessageTests(unittest.IsolatedAsyncioTestCase):
    async def test_refresh_edits_existing_photo_with_timestamp_and_navigation(self):
        message = AsyncMock(photo=[object()])
        photo = BufferedInputFile(b"png", filename="online.png")
        keyboard = chart_period_keyboard("online", "7", "24h")
        now = datetime(2026, 12, 3, 10, 5, 6, tzinfo=timezone.utc)
        await _show_chart(message, photo, "Онлайн", keyboard, now)

        message.answer_photo.assert_not_awaited()
        media = message.edit_media.call_args.args[0]
        self.assertIn("03.12.2026 13:05:06", media.caption)
        self.assertIs(media.media, photo)
        self.assertEqual(len(keyboard.inline_keyboard[-1]), 1)
        self.assertEqual(
            keyboard.inline_keyboard[-1][0].callback_data, "adm:online:24h:7"
        )
        self.assertEqual(keyboard.inline_keyboard[-2][0].callback_data, "adm:menu")
