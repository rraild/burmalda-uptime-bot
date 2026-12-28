import unittest

from vpn_monitor.panel.check_host import CheckHostClient
from vpn_monitor.panel.nodes_client import NodesClient


class CheckHostParsingTests(unittest.TestCase):
    def test_http_error_still_proves_reachability(self) -> None:
        self.assertTrue(
            CheckHostClient._probe_outcome([[0, 0.17, "Not Found", "404", "192.0.2.1"]])
        )

    def test_nested_error(self) -> None:
        self.assertFalse(
            CheckHostClient._probe_outcome([[0, 0.1, "Timed out", None, None]])
        )

    def test_missing_result(self) -> None:
        self.assertIsNone(CheckHostClient._probe_outcome(None))

    def test_node_uses_scheme_and_panel_status(self) -> None:
        node = NodesClient._parse_server(
            {
                "id": 7,
                "address": "node.example",
                "scheme": "http",
                "port": 8080,
                "status": "online",
                "enable": True,
            }
        )
        self.assertEqual(node.key, "node:7")
        self.assertEqual(node.panel_status, "online")
        self.assertEqual(node.probe_url, "http://node.example:8080/")

    def test_node_can_use_url_path_without_base_path(self) -> None:
        node = NodesClient._parse_server(
            {"url": "https://[2001:db8::1]:9443/prefix/?unused=1"}
        )
        self.assertEqual(node.probe_url, "https://[2001:db8::1]:9443/prefix/")
