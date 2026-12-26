from typing import Any

from vpn_monitor.panel_api import PanelApiClient, PanelApiError
from vpn_monitor.panel_models import ClientDetails


def create_fields(
    email: str, sub_id: str, expiry_time: int, comment: str
) -> dict[str, Any]:
    return {
        "email": email,
        "subId": sub_id,
        "enable": True,
        "totalGB": 0,
        "limitHwid": 10,
        "expiryTime": expiry_time,
        "flow": "xtls-rprx-vision",
        "comment": comment,
    }


async def create_checked(
    api: PanelApiClient, fields: dict[str, Any], inbound_ids: tuple[int, ...]
) -> tuple[ClientDetails, bool]:
    # The same email and Sub ID can resume a partial multi-inbound add.
    result = await api.create_client(fields, inbound_ids)
    client = await api.get_client(fields["email"])
    if (
        client.sub_id != fields["subId"]
        or client.expiry_time != fields["expiryTime"]
        or client.enabled != fields.get("enable", True)
        or client.limit_hwid != fields.get("limitHwid", 0)
        or client.total_bytes != fields.get("totalGB", 0)
        or not set(inbound_ids).issubset(client.inbound_ids)
    ):
        raise PanelApiError("3x-ui did not confirm the full subscription settings")
    pending = isinstance(result, dict) and result.get("nodePending") is True
    return client, pending
