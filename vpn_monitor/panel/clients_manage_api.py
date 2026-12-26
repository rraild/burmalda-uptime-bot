from typing import Any
from urllib.parse import quote

from vpn_monitor.panel.errors import PanelApiError


class ClientsManageApiMixin:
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
