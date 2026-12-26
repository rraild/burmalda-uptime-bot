from typing import Any

from vpn_monitor.panel.errors import PanelApiError
from vpn_monitor.panel.models import ClientPage


def client_page(payload: Any) -> ClientPage:
    try:
        return ClientPage.from_payload(payload)
    except ValueError as exc:
        raise PanelApiError(str(exc)) from exc


def split_allowed_ips(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    return [item.strip() for item in str(value or "").split(",") if item.strip()]
