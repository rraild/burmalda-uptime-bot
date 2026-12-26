from typing import Any

from vpn_monitor.panel.errors import ClientNotFound, PanelApiError


def unwrap_payload(payload: Any, path: str) -> Any:
    if not isinstance(payload, dict):
        raise PanelApiError(f"3x-ui API returned invalid JSON for {path}")
    if payload.get("success") is False:
        message = str(payload.get("msg") or "unknown API error")
        if path.startswith("clients/get/") and "record not found" in message.lower():
            raise ClientNotFound("Client does not exist in 3x-ui")
        raise PanelApiError(f"3x-ui API error for {path}: {message}")
    return payload.get("obj")
