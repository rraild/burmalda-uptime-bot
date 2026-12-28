import unittest
from unittest.mock import AsyncMock, patch

import aiohttp

from vpn_monitor.panel.nodes_client import NodesApiError, NodesClient


class NodesRetryTests(unittest.IsolatedAsyncioTestCase):
    async def test_nodes_fetch_retries_transient_disconnect(self) -> None:
        client = object.__new__(NodesClient)
        client._url = "https://panel.example/panel/api/nodes/list"
        client._api_key = "secret"
        client._verify_ssl = True
        client._fetch_once = AsyncMock(
            side_effect=[
                aiohttp.ServerDisconnectedError(),
                {
                    "success": True,
                    "obj": [
                        {
                            "id": 7,
                            "name": "DE-01",
                            "address": "node.example",
                            "status": "online",
                        }
                    ],
                },
            ]
        )
        SLEEP = "vpn_monitor.panel.nodes_client.asyncio.sleep"
        with patch(SLEEP, new=AsyncMock()) as sleep:
            servers = await client.fetch()
        self.assertEqual([server.key for server in servers], ["node:7"])
        self.assertEqual(client._fetch_once.await_count, 2)
        sleep.assert_awaited_once_with(0.5)

    async def test_nodes_failure_reports_exception_type(self) -> None:
        client = object.__new__(NodesClient)
        client._url = "https://panel.example/panel/api/nodes/list"
        client._api_key = "secret"
        client._verify_ssl = True
        client._fetch_once = AsyncMock(side_effect=aiohttp.ServerDisconnectedError())
        SLEEP = "vpn_monitor.panel.nodes_client.asyncio.sleep"
        with patch(SLEEP, new=AsyncMock()) as sleep:
            with self.assertRaises(NodesApiError) as raised:
                await client.fetch()
        self.assertEqual(client._fetch_once.await_count, 2)
        sleep.assert_awaited_once_with(0.5)
        self.assertIn("ServerDisconnectedError", str(raised.exception))

    async def test_nodes_http_error_is_not_retried(self) -> None:
        client = object.__new__(NodesClient)
        client._url = "https://panel.example/panel/api/nodes/list"
        client._api_key = "secret"
        client._verify_ssl = True
        client._fetch_once = AsyncMock(
            side_effect=NodesApiError("nodes API returned HTTP 502")
        )
        SLEEP = "vpn_monitor.panel.nodes_client.asyncio.sleep"
        with patch(SLEEP, new=AsyncMock()) as sleep:
            with self.assertRaises(NodesApiError):
                await client.fetch()
        client._fetch_once.assert_awaited_once()
        sleep.assert_not_awaited()
