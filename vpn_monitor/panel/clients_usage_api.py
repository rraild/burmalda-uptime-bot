from urllib.parse import quote

from vpn_monitor.panel.errors import PanelApiError
from vpn_monitor.panel.models import ClientNodeUsage, HwidDevice, TrafficStats


class ClientsUsageApiMixin:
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

    async def set_client_traffic(self, email: str, traffic: TrafficStats) -> None:
        await self._request(
            "POST",
            f"clients/updateTraffic/{quote(email, safe='')}",
            json_body={"upload": traffic.up, "download": traffic.down},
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
