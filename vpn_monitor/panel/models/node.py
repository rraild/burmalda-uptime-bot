from dataclasses import dataclass
from typing import Any

from vpn_monitor.panel.models.common import as_float, as_int


@dataclass(frozen=True, slots=True)
class NodeInfo:
    id: int
    name: str
    remark: str
    status: str
    enabled: bool
    cpu_pct: float
    mem_pct: float
    net_up: int
    net_down: int
    client_count: int
    online_count: int
    active_count: int
    disabled_count: int
    depleted_count: int
    latency_ms: int
    uptime_seconds: int
    panel_version: str
    xray_state: str
    xray_version: str
    last_heartbeat: int
    last_error: str
    xray_error: str
    guid: str = ""

    @classmethod
    def from_payload(cls, payload: Any) -> "NodeInfo | None":
        if not isinstance(payload, dict):
            return None
        node_id = as_int(payload.get("id"))
        if node_id <= 0:
            return None
        return cls(
            id=node_id,
            name=str(payload.get("name") or f"Node {node_id}"),
            remark=str(payload.get("remark") or ""),
            status=str(payload.get("status") or "unknown").lower(),
            enabled=bool(payload.get("enable", False)),
            cpu_pct=as_float(payload.get("cpuPct")),
            mem_pct=as_float(payload.get("memPct")),
            net_up=as_int(payload.get("netUp")),
            net_down=as_int(payload.get("netDown")),
            client_count=as_int(payload.get("clientCount")),
            online_count=as_int(payload.get("onlineCount")),
            active_count=as_int(payload.get("activeCount")),
            disabled_count=as_int(payload.get("disabledCount")),
            depleted_count=as_int(payload.get("depletedCount")),
            latency_ms=as_int(payload.get("latencyMs")),
            uptime_seconds=as_int(payload.get("uptimeSecs")),
            panel_version=str(payload.get("panelVersion") or "—"),
            xray_state=str(payload.get("xrayState") or "unknown").lower(),
            xray_version=str(payload.get("xrayVersion") or "—"),
            last_heartbeat=as_int(payload.get("lastHeartbeat")),
            last_error=str(payload.get("lastError") or ""),
            xray_error=str(payload.get("xrayError") or ""),
            guid=str(payload.get("guid") or ""),
        )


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
