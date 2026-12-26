import unittest
from dataclasses import replace
from unittest.mock import AsyncMock

from tests.helpers.support import node
from vpn_monitor.admin.views import client_node_usage_text, node_text
from vpn_monitor.panel import PanelApiClient


class PanelUsageApiTests(unittest.IsolatedAsyncioTestCase):
    async def test_client_usage_uses_node_counters_from_usage_history(self) -> None:
        api = object.__new__(PanelApiClient)
        api._request = AsyncMock(
            return_value={
                "lifetimeDown": 999_999,
                "nodes": [
                    {"nodeId": 2, "nodeName": "EE-01", "up": 1024, "down": 12},
                    {"nodeId": 7, "nodeName": "DE-02", "up": 50, "down": 4096},
                ],
            }
        )
        usage = await api.get_client_node_usage("alice+vpn@example.com")
        api._request.assert_awaited_once_with(
            "GET", "clients/usageHistory/alice%2Bvpn%40example.com"
        )
        self.assertEqual([node.name for node in usage], ["DE-02", "EE-01"])
        self.assertIn("⬇️ 4.00 КиБ · ⬆️ 50 Б", client_node_usage_text("alice", usage))
        api._request.return_value = {"nodes": None}
        self.assertEqual(await api.get_client_node_usage("alice"), ())

    async def test_node_traffic_uses_physical_origin_and_ignores_quota(self) -> None:
        target = replace(node(), guid="target")
        api = object.__new__(PanelApiClient)
        api._request = AsyncMock(
            return_value=[
                {"id": 1, "nodeId": 7, "up": 1024, "down": 2048, "total": 999_999},
                {
                    "id": 2,
                    "nodeId": 8,
                    "originNodeGuid": "target",
                    "down": 4096,
                    "remark": "<Relayed>",
                },
                {"id": 3, "nodeId": 7, "originNodeGuid": "another", "down": 8192},
                {"id": 4, "nodeId": None, "down": 8192},
            ]
        )
        inbounds = await api.get_node_inbound_traffic(target)
        self.assertEqual([inbound.id for inbound in inbounds], [2, 1])
        report = node_text(target, inbounds)
        self.assertIn("Всего: <b>7.00 КиБ</b>", report)
        self.assertIn("&lt;Relayed&gt;", report)
        self.assertIn("Счётчики временно недоступны", node_text(target))
