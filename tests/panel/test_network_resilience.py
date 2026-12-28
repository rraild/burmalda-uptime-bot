import unittest
from unittest.mock import AsyncMock, patch

import aiohttp

from vpn_monitor.core.errors import describe_exception
from vpn_monitor.panel import PanelApiClient, PanelApiError


class ErrorDescriptionTests(unittest.TestCase):
    def test_empty_exception_still_includes_its_type(self) -> None:
        error = RuntimeError()
        self.assertEqual(str(error), "")
        self.assertEqual(describe_exception(error), "RuntimeError")

    def test_non_empty_exception_includes_message(self) -> None:
        self.assertEqual(
            describe_exception(TimeoutError("panel timed out")),
            "TimeoutError: panel timed out",
        )


class PanelRetryTests(unittest.IsolatedAsyncioTestCase):
    async def test_get_retries_transient_disconnect(self) -> None:
        api = object.__new__(PanelApiClient)
        api._send = AsyncMock(
            side_effect=[
                aiohttp.ServerDisconnectedError(),
                {"success": True, "obj": {"ok": True}},
            ]
        )
        with patch("vpn_monitor.panel.client.asyncio.sleep", new=AsyncMock()) as sleep:
            result = await api._request("GET", "clients/list/paged")
        self.assertEqual(result, {"ok": True})
        self.assertEqual(api._send.await_count, 2)
        sleep.assert_awaited_once_with(0.5)

    async def test_get_failure_reports_exception_type(self) -> None:
        api = object.__new__(PanelApiClient)
        api._send = AsyncMock(side_effect=aiohttp.ServerDisconnectedError())
        with patch("vpn_monitor.panel.client.asyncio.sleep", new=AsyncMock()) as sleep:
            with self.assertRaises(PanelApiError) as raised:
                await api._request("GET", "clients/list/paged")
        self.assertEqual(api._send.await_count, 2)
        sleep.assert_awaited_once_with(0.5)
        self.assertIn("clients/list/paged", str(raised.exception))
        self.assertIn("ServerDisconnectedError", str(raised.exception))

    async def test_post_is_not_retried(self) -> None:
        api = object.__new__(PanelApiClient)
        api._send = AsyncMock(side_effect=aiohttp.ServerDisconnectedError())
        with patch("vpn_monitor.panel.client.asyncio.sleep", new=AsyncMock()) as sleep:
            with self.assertRaises(PanelApiError):
                await api._request("POST", "clients/add", json_body={})
        api._send.assert_awaited_once()
        sleep.assert_not_awaited()
