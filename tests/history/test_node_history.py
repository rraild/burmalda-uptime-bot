import unittest
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from vpn_monitor.admin.node_charts import (
    render_online_chart,
    render_uptime_chart,
)
from vpn_monitor.core.formatting import MSK
from vpn_monitor.core.models import ServerStatus
from vpn_monitor.monitor.history import ONLINE_PERIODS, UPTIME_PERIODS, NodeHistory
from vpn_monitor.panel.nodes_client import NodesClient


class HistoryTests(unittest.TestCase):
    def test_node_history_survives_restart_and_keeps_unknown_separate(self) -> None:
        now = datetime(2026, 11, 24, 0, 15, tzinfo=MSK)
        payload = {
            "id": 1,
            "address": "example.com",
            "name": "Node",
            "status": "online",
            "onlineCount": 0,
        }
        online = NodesClient._parse_server(payload)
        offline = NodesClient._parse_server(dict(payload, status="offline"))
        with TemporaryDirectory() as directory:
            path = Path(directory) / "history.sqlite3"
            history = NodeHistory(path)
            for minutes, node, status in (
                (20, online, ServerStatus.ONLINE),
                (12, online, ServerStatus.BLOCKED_RU),
                (8, offline, ServerStatus.OFFLINE),
                (3, online, ServerStatus.ONLINE_UNCHECKED),
            ):
                timestamp = int((now - timedelta(minutes=minutes)).timestamp())
                history.record(timestamp, [node], {node.key: status})
            history = NodeHistory(path)
            for key, period in UPTIME_PERIODS.items():
                with self.subTest(period=key):
                    self.assertEqual(
                        len(history.uptime(now, period)[1]), period.buckets
                    )
            hour = UPTIME_PERIODS["1h"]
            statuses = history.uptime(now, hour)[1]
            self.assertEqual(statuses[20], ServerStatus.ONLINE)
            self.assertEqual(statuses[24], ServerStatus.BLOCKED_RU)
            self.assertEqual(statuses[26], ServerStatus.OFFLINE)
            self.assertEqual(statuses[-2], ServerStatus.ONLINE_UNCHECKED)
            self.assertIsNone(statuses[-1])
            self.assertEqual(
                history.uptime(now, UPTIME_PERIODS["30d"])[1][-1], ServerStatus.OFFLINE
            )
            period = ONLINE_PERIODS["1h"]
            samples, peak = history.connected(1, now, period)
            self.assertEqual([count for _, count in samples], [0, 0, 0])
            self.assertEqual(peak, 0)
        self.assertTrue(
            render_online_chart("Node", samples, now, period).startswith(b"\x89PNG")
        )
        self.assertTrue(
            render_uptime_chart([("Node", statuses)], now, hour).startswith(b"\x89PNG")
        )
