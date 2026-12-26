import asyncio

from vpn_monitor.panel.errors import PanelApiError
from vpn_monitor.panel.models import HistorySample, InboundTraffic, NodeInfo


class NodesApiMixin:
    async def get_nodes(self) -> tuple[NodeInfo, ...]:
        payload = await self._request("GET", "nodes/list")
        if not isinstance(payload, list):
            raise PanelApiError("3x-ui API returned an invalid node list")
        return tuple(
            node for raw in payload if (node := NodeInfo.from_payload(raw)) is not None
        )

    async def get_node(self, node_id: int) -> NodeInfo:
        payload = await self._request("GET", f"nodes/get/{node_id}")
        node = NodeInfo.from_payload(payload)
        if node is None:
            raise PanelApiError("3x-ui API returned an invalid node")
        return node

    async def get_node_inbound_traffic(
        self, node: NodeInfo
    ) -> tuple[InboundTraffic, ...]:
        payload = await self._request("GET", "inbounds/list/slim")
        if not isinstance(payload, list):
            raise PanelApiError("3x-ui API returned an invalid inbound list")
        inbounds = (
            inbound
            for raw in payload
            if (inbound := InboundTraffic.for_node(raw, node)) is not None
        )
        return tuple(sorted(inbounds, key=lambda row: (-(row.up + row.down), row.id)))

    async def get_node_history(
        self,
        node_id: int,
        metric: str,
        *,
        bucket: int = 300,
    ) -> tuple[HistorySample, ...]:
        if metric not in {"cpu", "mem"}:
            raise ValueError("node history metric must be cpu or mem")
        payload = await self._request(
            "GET", f"nodes/history/{node_id}/{metric}/{bucket}"
        )
        if not isinstance(payload, list):
            return ()
        return tuple(
            sample
            for raw in payload
            if (sample := HistorySample.from_payload(raw)) is not None
        )

    async def get_node_load_history(
        self,
        node_id: int,
    ) -> tuple[tuple[HistorySample, ...], tuple[HistorySample, ...], int]:
        buckets = list(self.HISTORY_BUCKETS)
        if self._history_bucket in buckets:
            buckets.remove(self._history_bucket)
            buckets.insert(0, self._history_bucket)

        last_error: PanelApiError | None = None
        for bucket in buckets:
            results = await asyncio.gather(
                self.get_node_history(node_id, "cpu", bucket=bucket),
                self.get_node_history(node_id, "mem", bucket=bucket),
                return_exceptions=True,
            )
            errors = [item for item in results if isinstance(item, BaseException)]
            if not errors:
                self._history_bucket = bucket
                cpu, memory = results
                return cpu, memory, bucket

            panel_errors = [
                error for error in errors if isinstance(error, PanelApiError)
            ]
            if len(panel_errors) != len(errors):
                raise errors[0]
            if not all(_is_invalid_bucket(error) for error in panel_errors):
                raise panel_errors[0]
            last_error = panel_errors[0]

        raise last_error or PanelApiError("3x-ui rejected every history bucket")


def _is_invalid_bucket(error: PanelApiError) -> bool:
    message = str(error).lower()
    return "invalid bucket" in message or "unsupported bucket" in message
