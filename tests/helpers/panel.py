from unittest.mock import AsyncMock

from vpn_monitor.panel import PanelApiClient


def fake_panel_api(payload=None) -> PanelApiClient:
    """A bare client whose every request is a mock.

    Use ``payload`` for a constant ``_request`` result, or replace the
    ``_request`` mock per test with ``side_effect``/``return_value``.
    """
    api = object.__new__(PanelApiClient)
    api._request = AsyncMock()
    if payload is not None:
        api._request.return_value = payload
    return api
