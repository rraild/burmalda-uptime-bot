import unittest
from datetime import datetime

from tests.helpers.support import client_page_payload, node
from vpn_monitor.admin.charts import render_node_chart
from vpn_monitor.admin.inputs import (
    parse_day_delta,
    parse_expiry_date,
    parse_traffic_limit,
)
from vpn_monitor.core.formatting import MSK
from vpn_monitor.panel.models import ClientPage, HistorySample, NodeInfo


class ModelTests(unittest.TestCase):
    def test_client_page_matches_3x_ui_385_shape(self) -> None:
        page = ClientPage.from_payload(client_page_payload())
        self.assertEqual(page.total, 1)
        self.assertEqual(page.online_count, 1)
        self.assertEqual(page.items[0].traffic.down, 4096)
        self.assertEqual(page.items[0].limit_hwid, 2)

    def test_node_matches_3x_ui_385_shape(self) -> None:
        payload = {
            "id": 7,
            "name": "DE-02",
            "status": "online",
            "enable": True,
            "cpuPct": 12.5,
            "memPct": 45.2,
            "netUp": 1024,
            "netDown": 2048,
            "clientCount": 25,
            "onlineCount": 5,
            "activeCount": 20,
            "disabledCount": 2,
            "depletedCount": 1,
            "latencyMs": 42,
            "uptimeSecs": 86400,
        }
        self.assertEqual(NodeInfo.from_payload(payload).name, "DE-02")


class InputTests(unittest.TestCase):
    def test_traffic_limit_supports_decimal_and_unlimited(self) -> None:
        self.assertEqual(parse_traffic_limit("1,5"), int(1.5 * 1024**3))
        self.assertEqual(parse_traffic_limit("-1"), 0)

    def test_expiry_date_is_end_of_moscow_day(self) -> None:
        timestamp = parse_expiry_date("16.09.26")
        value = datetime.fromtimestamp(timestamp / 1000, tz=MSK)
        self.assertEqual(value.strftime("%d.%m.%Y %H:%M:%S"), "16.09.2026 23:59:59")

    def test_day_delta_supports_add_and_subtract(self) -> None:
        self.assertEqual(parse_day_delta("+30"), 30)
        self.assertEqual(parse_day_delta("-7"), -7)


class ChartTests(unittest.TestCase):
    def test_chart_is_a_png(self) -> None:
        cpu = (HistorySample(timestamp=1_700_000_000, value=12.5),)
        memory = (HistorySample(timestamp=1_700_000_000, value=45.2),)
        image = render_node_chart(node(), cpu, memory)
        self.assertTrue(image.startswith(b"\x89PNG\r\n\x1a\n"))
