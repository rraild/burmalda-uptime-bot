import unittest
from unittest.mock import AsyncMock

from vpn_monitor.core.models import Server, ServerStatus
from vpn_monitor.monitor.probes import ServerChecker
from vpn_monitor.panel.check_host import CheckHostClient
from vpn_monitor.panel.nodes_client import NodesClient


class FakeCheckHost:
    async def is_available_from_ru(self, url: str) -> bool:
        return True


class SequenceChecker(ServerChecker):
    def __init__(self, results: list[ServerStatus]) -> None:
        super().__init__(
            FakeCheckHost(),
            confirmation_delay_seconds=0,
            max_concurrent_checks=1,
        )
        self.results = iter(results)

    async def _check_once(self, server: Server) -> ServerStatus:
        return next(self.results)


class ConfirmationTests(unittest.IsolatedAsyncioTestCase):
    async def test_check_host_receives_full_panel_url(self) -> None:
        check_host = AsyncMock(spec=CheckHostClient)
        check_host.is_available_from_ru.return_value = True
        checker = ServerChecker(
            check_host, confirmation_delay_seconds=0, max_concurrent_checks=1
        )
        node = NodesClient._parse_server(
            {
                "address": "node.example",
                "scheme": "https",
                "port": 35842,
                "basePath": "private/panel",
                "status": "online",
            }
        )
        self.assertEqual(await checker.check_confirmed(node), ServerStatus.ONLINE)
        check_host.is_available_from_ru.assert_awaited_once_with(
            "https://node.example:35842/private/panel/"
        )

    async def test_transient_failure_is_suppressed(self) -> None:
        checker = SequenceChecker([ServerStatus.BLOCKED_RU, ServerStatus.ONLINE])
        result = await checker.check_confirmed(Server("A", "a.example", 443))
        self.assertEqual(result, ServerStatus.ONLINE)

    async def test_repeated_failure_is_confirmed(self) -> None:
        checker = SequenceChecker([ServerStatus.BLOCKED_RU, ServerStatus.BLOCKED_RU])
        result = await checker.check_confirmed(Server("A", "a.example", 443))
        self.assertEqual(result, ServerStatus.BLOCKED_RU)

    async def test_panel_offline_status_is_used_without_external_check(self) -> None:
        checker = ServerChecker(
            None, confirmation_delay_seconds=0, max_concurrent_checks=1
        )
        server = Server("A", "a.example", 443, panel_status="offline")
        self.assertEqual(await checker.check_confirmed(server), ServerStatus.OFFLINE)
