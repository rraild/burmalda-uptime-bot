from dataclasses import dataclass
from typing import Any

from vpn_monitor.panel.models.common import as_float, as_int
from vpn_monitor.panel.models.node_info import NodeInfo


@dataclass(frozen=True, slots=True)
class InboundTraffic:
    id: int
    name: str
    protocol: str
    port: int
    enabled: bool
    up: int
    down: int

    @classmethod
    def for_node(cls, raw: Any, node: NodeInfo) -> "InboundTraffic | None":
        if not isinstance(raw, dict):
            return None
        inbound_id = as_int(raw.get("id"))
        origin = raw.get("originNodeGuid")
        # A relayed inbound belongs to its physical node when identified.
        matches = (
            origin == node.guid
            if origin and node.guid
            else (as_int(raw.get("nodeId")) == node.id)
        )
        if inbound_id <= 0 or not matches:
            return None
        return cls(
            id=inbound_id,
            name=str(raw.get("remark") or raw.get("tag") or f"#{inbound_id}"),
            protocol=str(raw.get("protocol") or ""),
            port=as_int(raw.get("port")),
            enabled=bool(raw.get("enable")),
            up=max(0, as_int(raw.get("up"))),
            down=max(0, as_int(raw.get("down"))),
        )


@dataclass(frozen=True, slots=True)
class HistorySample:
    timestamp: float
    value: float

    @classmethod
    def from_payload(cls, payload: Any) -> "HistorySample | None":
        if not isinstance(payload, dict):
            return None
        timestamp = as_float(payload.get("t"))
        if timestamp <= 0:
            return None
        if timestamp > 10_000_000_000:
            timestamp /= 1000
        return cls(timestamp=timestamp, value=as_float(payload.get("v")))
