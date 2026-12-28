import unittest
from datetime import datetime
from math import isnan
from pathlib import Path
from tempfile import TemporaryDirectory

from vpn_monitor.admin.handlers import chart_selection
from vpn_monitor.admin.keyboards import chart_period_keyboard
from vpn_monitor.admin.node_charts import online_line_points
from vpn_monitor.core.formatting import MSK
from vpn_monitor.monitor.history import ONLINE_PERIODS, UPTIME_PERIODS, NodeHistory
from vpn_monitor.panel.nodes_client import NodesClient


class HistoryChartTests(unittest.TestCase):
    def test_period_buttons_preserve_selected_node(self) -> None:
        self.assertEqual(chart_selection("adm:uptime"), ("30d", "all"))
        self.assertEqual(chart_selection("adm:uptime:7"), ("30d", "7"))
        self.assertEqual(chart_selection("adm:online:7"), ("24h", "7"))
        for chart, target in (("uptime", "all"), ("uptime", "7"), ("online", "7")):
            buttons = chart_period_keyboard(chart, target, "24h").inline_keyboard[0]
            self.assertEqual(
                [chart_selection(button.callback_data) for button in buttons],
                [(key, target) for key in UPTIME_PERIODS],
            )
            self.assertTrue(buttons[1].text.startswith("✓"))

    def test_online_line_breaks_only_at_long_gap(self) -> None:
        _, counts = online_line_points([(1000, 2), (1300, 5), (1900, 0)], 300)
        self.assertEqual(counts[:2], [2, 5])
        self.assertTrue(isnan(counts[2]))
        self.assertEqual(counts[3:], [0])

    def test_online_buckets_average_observations_and_keep_raw_peak(self) -> None:
        now = datetime(2026, 11, 24, 12, tzinfo=MSK)
        end = int(now.timestamp())
        with TemporaryDirectory() as directory:
            history = NodeHistory(Path(directory) / "history.sqlite3")
            for age, count in ((4000, 100), (600, 0), (150, 2), (0, 5)):
                server = NodesClient._parse_server(
                    dict(
                        id=1, address="example.com", status="online", onlineCount=count
                    )
                )
                history.record(end - age, [server], {})
            points, peak = history.connected(1, now, ONLINE_PERIODS["1h"])
            self.assertEqual(points, [(end - 450, 0.0), (end - 150, 3.5)])
            self.assertEqual(peak, 5)
            for period in ONLINE_PERIODS.values():
                points, _ = history.connected(1, now, period)
                self.assertLessEqual(len(points), period.buckets)
