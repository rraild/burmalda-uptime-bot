import asyncio
import math
from typing import Any
from urllib.parse import quote

from vpn_monitor.panel.errors import PanelApiError
from vpn_monitor.panel.models import (
    ClientDetails,
    ClientListItem,
    ClientNodeUsage,
    ClientPage,
    HwidDevice,
    PanelOverview,
    TrafficStats,
)


class ClientsApiMixin:
    async def get_clients_page(
        self,
        *,
        page: int,
        page_size: int,
        search: str = "",
    ) -> ClientPage:
        params: dict[str, str | int] = {
            "page": max(1, page),
            "pageSize": page_size,
            "sort": "email",
            "order": "ascend",
        }
        if search:
            params["search"] = search
        payload = await self._request("GET", "clients/list/paged", params=params)
        try:
            return ClientPage.from_payload(payload)
        except ValueError as exc:
            raise PanelApiError(str(exc)) from exc

    async def get_overview(self) -> PanelOverview:
        api_page_size = 200
        first = await self.get_clients_page(page=1, page_size=api_page_size)
        items = list(first.items)
        page_count = max(1, math.ceil(first.total / api_page_size))

        # Fetch in small batches so large installations do not overload the panel.
        for first_page in range(2, page_count + 1, 5):
            pages = await asyncio.gather(
                *(
                    self.get_clients_page(page=page, page_size=api_page_size)
                    for page in range(
                        first_page,
                        min(first_page + 5, page_count + 1),
                    )
                )
            )
            for page in pages:
                items.extend(page.items)

        return PanelOverview(
            total_clients=first.total,
            active_clients=first.active_count,
            online_clients=first.online_count,
            disabled_clients=first.disabled_count,
            depleted_clients=first.depleted_count,
            upload_bytes=sum(item.traffic.up for item in items),
            download_bytes=sum(item.traffic.down for item in items),
        )

    async def get_expiring_clients(
        self, start_ms: int, end_ms: int
    ) -> list[ClientListItem]:
        # The panel splits group filters on commas. Match the group in Python.
        page_number = 1
        clients: list[ClientListItem] = []
        while True:
            payload = await self._request(
                "GET",
                "clients/list/paged",
                params={
                    "page": page_number,
                    "pageSize": 200,
                    "expiryFrom": start_ms,
                    "expiryTo": end_ms,
                    "sort": "email",
                },
            )
            try:
                page = ClientPage.from_payload(payload)
            except ValueError as exc:
                raise PanelApiError(str(exc)) from exc
            clients.extend(page.items)
            if not page.items or page_number * page.page_size >= page.filtered:
                return clients
            page_number += 1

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
            updated["allowedIPs"] = _split_allowed_ips(updated["allowedIPs"])
        credential = client.get("uuid")
        if isinstance(credential, str) and credential:
            updated["id"] = credential
        elif not isinstance(updated.get("id"), str):
            updated.pop("id", None)

        tunnel_allowed_ips = payload.get("tunnelAllowedIPs")
        if isinstance(tunnel_allowed_ips, dict):
            updated["allowedIPsByInbound"] = {
                str(inbound_id): _split_allowed_ips(allowed_ips)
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

    async def get_client_traffic(self, email: str) -> TrafficStats:
        payload = await self._request("GET", f"clients/traffic/{quote(email, safe='')}")
        return TrafficStats.from_payload(payload)

    async def get_client_node_usage(self, email: str) -> tuple[ClientNodeUsage, ...]:
        payload = await self._request(
            "GET", f"clients/usageHistory/{quote(email, safe='')}"
        )
        if not isinstance(payload, dict) or "nodes" not in payload:
            raise PanelApiError("3x-ui returned invalid client usage history")
        rows = payload["nodes"]
        if rows is None:
            return ()
        if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
            raise PanelApiError("3x-ui returned invalid per-node client usage")
        usage = (ClientNodeUsage.from_payload(row) for row in rows)
        return tuple(
            sorted(usage, key=lambda node: (-(node.up + node.down), node.name))
        )

    async def get_inbound_ids(self) -> tuple[int, ...]:
        payload = await self._request("GET", "inbounds/options")
        if not isinstance(payload, list):
            raise PanelApiError("3x-ui returned invalid inbound options")
        ids = {
            item["id"]
            for item in payload
            if isinstance(item, dict)
            and isinstance(item.get("id"), int)
            and item["id"] > 0
        }
        if not ids:
            raise PanelApiError("There are no inbounds in 3x-ui")
        return tuple(sorted(ids))

    async def create_client(
        self, client: dict[str, Any], inbound_ids: tuple[int, ...]
    ) -> Any:
        return await self._request(
            "POST",
            "clients/add",
            json_body={"client": client, "inboundIds": list(inbound_ids)},
        )

    async def set_client_traffic(self, email: str, traffic: TrafficStats) -> None:
        await self._request(
            "POST",
            f"clients/updateTraffic/{quote(email, safe='')}",
            json_body={"upload": traffic.up, "download": traffic.down},
        )

    async def set_external_links(self, email: str, links: list[dict[str, Any]]) -> None:
        await self._request(
            "POST",
            f"clients/{quote(email, safe='')}/externalLinks",
            json_body={"externalLinks": links},
        )

    async def delete_client(self, email: str) -> None:
        await self._request(
            "POST",
            f"clients/del/{quote(email, safe='')}",
            params={"keepTraffic": 1},
            json_body={},
        )

    async def delete_hwid(self, email: str, device_id: int) -> None:
        await self._request(
            "DELETE", f"clients/hwids/{quote(email, safe='')}/{device_id}"
        )

    async def get_hwids(self, email: str) -> tuple[HwidDevice, ...]:
        payload = await self._request("POST", f"clients/hwids/{quote(email, safe='')}")
        if not isinstance(payload, list):
            return ()
        return tuple(
            device
            for raw in payload
            if (device := HwidDevice.from_payload(raw)) is not None
        )


def _split_allowed_ips(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    return [item.strip() for item in str(value or "").split(",") if item.strip()]
