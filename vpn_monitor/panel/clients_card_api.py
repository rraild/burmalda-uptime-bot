from typing import Any
from urllib.parse import quote

from vpn_monitor.panel.clients_common import split_allowed_ips
from vpn_monitor.panel.errors import PanelApiError
from vpn_monitor.panel.models import ClientDetails


class ClientsCardApiMixin:
    async def get_client_payload(self, email: str) -> dict[str, Any]:
        payload = await self._request("GET", f"clients/get/{quote(email, safe='')}")
        if not isinstance(payload, dict):
            raise PanelApiError("3x-ui API returned invalid client details")
        return payload

    async def get_client(self, email: str) -> ClientDetails:
        payload = await self.get_client_payload(email)
        try:
            return ClientDetails.from_payload(payload)
        except ValueError as exc:
            raise PanelApiError(str(exc)) from exc

    async def update_client_fields(self, email: str, **changes: Any) -> None:
        payload = await self.get_client_payload(email)
        client = payload.get("client")
        if not isinstance(client, dict):
            raise PanelApiError("3x-ui API returned invalid client record")

        # GET returns a persisted ClientRecord where `id` is the numeric DB id
        # and `uuid` is the protocol credential. POST /clients/update embeds
        # model.Client, where that same protocol credential must be sent as
        # string field `id` (the official frontend performs this mapping too).
        updated = dict(client)
        if isinstance(updated.get("allowedIPs"), str):
            updated["allowedIPs"] = split_allowed_ips(updated["allowedIPs"])
        credential = client.get("uuid")
        if isinstance(credential, str) and credential:
            updated["id"] = credential
        elif not isinstance(updated.get("id"), str):
            updated.pop("id", None)
        tunnel_allowed_ips = payload.get("tunnelAllowedIPs")
        if isinstance(tunnel_allowed_ips, dict):
            updated["allowedIPsByInbound"] = {
                str(inbound_id): split_allowed_ips(allowed_ips)
                for inbound_id, allowed_ips in tunnel_allowed_ips.items()
            }
        updated.update(changes)
        await self._request(
            "POST",
            f"clients/update/{quote(email, safe='')}",
            json_body=updated,
        )

    async def adjust_client_expiry(self, email: str, days: int) -> None:
        await self._request(
            "POST",
            "clients/bulkAdjust",
            json_body={
                "emails": [email],
                "addDays": days,
                "addBytes": 0,
                "flow": "",
                "adTag": "",
            },
        )
