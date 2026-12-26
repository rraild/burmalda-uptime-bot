from dataclasses import dataclass
from typing import Any

from vpn_monitor.panel.models.common import as_int
from vpn_monitor.panel.models.traffic import TrafficStats


@dataclass(frozen=True, slots=True)
class ClientListItem:
    email: str
    sub_id: str
    enabled: bool
    expiry_time: int
    total_bytes: int
    limit_hwid: int
    limit_ip: int
    comment: str
    group: str
    inbound_ids: tuple[int, ...]
    traffic: TrafficStats

    @classmethod
    def from_payload(cls, payload: Any) -> "ClientListItem | None":
        if not isinstance(payload, dict):
            return None
        email = str(payload.get("email") or "").strip()
        if not email:
            return None
        inbound_ids = payload.get("inboundIds")
        if not isinstance(inbound_ids, list):
            inbound_ids = []
        return cls(
            email=email,
            sub_id=str(payload.get("subId") or ""),
            enabled=bool(payload.get("enable", False)),
            expiry_time=as_int(payload.get("expiryTime")),
            total_bytes=as_int(payload.get("totalGB")),
            limit_hwid=as_int(payload.get("limitHwid")),
            limit_ip=as_int(payload.get("limitIp")),
            comment=str(payload.get("comment") or ""),
            group=str(payload.get("group") or ""),
            inbound_ids=tuple(as_int(value) for value in inbound_ids),
            traffic=TrafficStats.from_payload(payload.get("traffic")),
        )


@dataclass(frozen=True, slots=True)
class ClientPage:
    items: tuple[ClientListItem, ...]
    page: int
    page_size: int
    total: int
    filtered: int
    online_count: int
    active_count: int
    disabled_count: int
    depleted_count: int

    @classmethod
    def from_payload(cls, payload: Any) -> "ClientPage":
        if not isinstance(payload, dict):
            raise ValueError("clients page is not an object")
        raw_items = payload.get("items")
        if not isinstance(raw_items, list):
            raw_items = []
        items = tuple(
            item
            for raw in raw_items
            if (item := ClientListItem.from_payload(raw)) is not None
        )
        summary = payload.get("summary")
        if not isinstance(summary, dict):
            summary = {}
        return cls(
            items=items,
            page=max(1, as_int(payload.get("page"), 1)),
            page_size=max(1, as_int(payload.get("pageSize"), 25)),
            total=max(0, as_int(payload.get("total"))),
            filtered=max(0, as_int(payload.get("filtered"))),
            online_count=max(0, as_int(summary.get("onlineCount"))),
            active_count=max(0, as_int(summary.get("active"))),
            disabled_count=max(0, as_int(summary.get("deactiveCount"))),
            depleted_count=max(0, as_int(summary.get("depletedCount"))),
        )
