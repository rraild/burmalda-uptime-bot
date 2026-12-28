import unittest

from vpn_monitor.core.models import Server, ServerStatus
from vpn_monitor.core.state import MonitorState


class StateTests(unittest.IsolatedAsyncioTestCase):
    async def test_missing_ru_verdict_does_not_clear_a_block(self) -> None:
        state = MonitorState()
        server = Server("One", "one.example", 443)
        await state.apply([server], {server.key: ServerStatus.BLOCKED_RU})
        transitions = await state.apply(
            [server], {server.key: ServerStatus.ONLINE_UNCHECKED}
        )
        self.assertEqual(transitions, [])
        self.assertEqual(
            (await state.snapshot()).locations[0].status, ServerStatus.BLOCKED_RU
        )

    async def test_matches_locations_by_host_and_port_not_order(self) -> None:
        state = MonitorState()
        one = Server("One", "one.example", 443)
        two = Server("Two", "two.example", 443)
        await state.apply(
            [one, two],
            {one.key: ServerStatus.ONLINE, two.key: ServerStatus.OFFLINE},
        )
        transitions = await state.apply(
            [two, one],
            {one.key: ServerStatus.ONLINE, two.key: ServerStatus.OFFLINE},
        )
        self.assertEqual(transitions, [])
