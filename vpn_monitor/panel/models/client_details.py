from dataclasses import dataclass
from typing import Any

from vpn_monitor.panel.models.common import as_int


@dataclass(frozen=True, slots=True)
class ClientDetails:
    email: str
    uuid: str
    sub_id: str
    enabled: bool
    expiry_time: int
    total_bytes: int
    limit_hwid: int
    limit_ip: int
    comment: str
    group: str
    inbound_ids: tuple[int, ...]
    created_at: int

    @classmethod
    def from_payload(cls, payload: Any) -> "ClientDetails":
        if not isinstance(payload, dict):
            raise ValueError("client details are not an object")
        client = payload.get("client", payload)
        if not isinstance(client, dict):
            raise ValueError("client record is not an object")
        email = str(client.get("email") or "").strip()
        if not email:
            raise ValueError("client record has no email")
        inbound_ids = payload.get("inboundIds")
        if not isinstance(inbound_ids, list):
            inbound_ids = []
        return cls(
            email=email,
            uuid=str(client.get("uuid") or client.get("id") or ""),
            sub_id=str(client.get("subId") or ""),
            enabled=bool(client.get("enable", False)),
            expiry_time=as_int(client.get("expiryTime")),
            total_bytes=as_int(client.get("totalGB")),
            limit_hwid=as_int(client.get("limitHwid")),
            limit_ip=as_int(client.get("limitIp")),
            comment=str(client.get("comment") or ""),
            group=str(client.get("group") or ""),
            inbound_ids=tuple(as_int(value) for value in inbound_ids),
            created_at=as_int(client.get("createdAt")),
        )


@dataclass(frozen=True, slots=True)
class HwidDevice:
    id: int
    first_seen: int
    last_seen: int
    user_agent: str
    device_os: str
    os_version: str
    device_model: str
    fingerprint: str

    @classmethod
    def from_payload(cls, payload: Any) -> "HwidDevice | None":
        if not isinstance(payload, dict):
            return None
        device_id = as_int(payload.get("id"))
        if device_id <= 0:
            return None
        return cls(
            id=device_id,
            first_seen=as_int(payload.get("firstSeen")),
            last_seen=as_int(payload.get("lastSeen")),
            user_agent=str(payload.get("userAgent") or ""),
            device_os=str(payload.get("deviceOs") or ""),
            os_version=str(payload.get("osVersion") or ""),
            device_model=str(payload.get("deviceModel") or "Unknown device"),
            fingerprint=str(payload.get("fingerprint") or ""),
        )
