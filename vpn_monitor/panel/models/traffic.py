from dataclasses import dataclass
from typing import Any

from vpn_monitor.panel.models.common import as_int


@dataclass(frozen=True, slots=True)
class TrafficStats:
    up: int = 0
    down: int = 0
    total: int = 0
    last_online: int = 0
    last_sub_fetch: int = 0

    @classmethod
    def from_payload(cls, payload: Any) -> "TrafficStats":
        if not isinstance(payload, dict):
            return cls()
        return cls(
            up=as_int(payload.get("up")),
            down=as_int(payload.get("down")),
            total=as_int(payload.get("total")),
            last_online=as_int(payload.get("lastOnline")),
            last_sub_fetch=as_int(payload.get("lastSubFetch")),
        )


@dataclass(frozen=True, slots=True)
class ClientNodeUsage:
    name: str
    up: int
    down: int

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> "ClientNodeUsage":
        name = str(payload.get("nodeName") or "").strip()
        node_id = as_int(payload.get("nodeId"))
        return cls(
            name=name or (f"Узел #{node_id}" if node_id else "Локальный узел"),
            up=max(0, as_int(payload.get("up"))),
            down=max(0, as_int(payload.get("down"))),
        )
