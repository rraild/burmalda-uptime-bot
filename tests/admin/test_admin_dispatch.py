import unittest
from unittest.mock import AsyncMock

from tests.helpers.panel import fake_panel_api
from tests.helpers.support import client_page_payload
from vpn_monitor.admin.callbacks.router import dispatch_callback
from vpn_monitor.admin.deps import AdminDeps
from vpn_monitor.admin.sessions import AdminSessions
from vpn_monitor.billing.payments import PaymentLedger, PaymentReport
from vpn_monitor.panel.models import ClientPage, PanelOverview


def make_deps(api=None, ledger=None) -> AdminDeps:
    return AdminDeps(
        api=api if api is not None else fake_panel_api(),
        subscriptions=AsyncMock(),
        ledger=ledger if ledger is not None else AsyncMock(spec=PaymentLedger),
        node_history=AsyncMock(),
        sessions=AdminSessions(),
        admin_ids=frozenset({1}),
        page_size=8,
    )


class DispatchTests(unittest.IsolatedAsyncioTestCase):
    async def dispatch(self, data: str, api=None, ledger=None):
        message = AsyncMock()
        message.photo = None
        callback = AsyncMock(data=data, message=message)
        await dispatch_callback(callback, AsyncMock(), make_deps(api, ledger), data)
        return message

    async def test_noop_is_ignored(self) -> None:
        message = await self.dispatch("adm:noop")
        message.edit_text.assert_not_awaited()
        message.answer.assert_not_awaited()

    async def test_menu_edits_message_with_overview(self) -> None:
        api = fake_panel_api()
        api.get_overview = AsyncMock(
            return_value=PanelOverview(1, 1, 1, 0, 0, 1024, 4096)
        )
        message = await self.dispatch("adm:menu", api)
        message.edit_text.assert_awaited_once()
        self.assertIn("Админ-панель", message.edit_text.call_args.args[0])

    async def test_users_page_uses_page_size_from_deps(self) -> None:
        api = fake_panel_api()
        api.get_clients_page = AsyncMock(
            return_value=ClientPage.from_payload(client_page_payload())
        )
        await self.dispatch("adm:u:2", api)
        api.get_clients_page.assert_awaited_once_with(page=2, page_size=8)

    async def test_finances_renders_monthly_report(self) -> None:
        ledger = AsyncMock(spec=PaymentLedger)
        ledger.report.return_value = PaymentReport(1500, 3, 2, (), 1, 1)
        message = await self.dispatch("adm:fin", ledger=ledger)
        ledger.report.assert_called_once()
        self.assertIn("Финансы", message.edit_text.call_args.args[0])

    async def test_unknown_prefix_falls_through_silently(self) -> None:
        message = await self.dispatch("adm:unknown:1")
        message.edit_text.assert_not_awaited()
        message.answer.assert_not_awaited()
