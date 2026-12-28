from dataclasses import dataclass

from vpn_monitor.core.models import ServerStatus

UPTIME_DAYS = 30
SECONDS_PER_DAY = 86400
STATE_RANK = {
    ServerStatus.ONLINE_UNCHECKED: -1,
    ServerStatus.ONLINE: 1,
    ServerStatus.BLOCKED_RU: 2,
    ServerStatus.OFFLINE: 3,
}
STATE_BY_PRIORITY = {
    1: ServerStatus.ONLINE_UNCHECKED,
    **{rank * 2: state for state, rank in STATE_RANK.items() if rank > 0},
}


@dataclass(frozen=True, slots=True)
class UptimePeriod:
    label: str
    bucket_seconds: int
    buckets: int
    bucket_label: str
    tick_format: str

    @property
    def duration(self) -> int:
        return self.bucket_seconds * self.buckets


UPTIME_PERIODS = {
    "1h": UptimePeriod("1 час", 120, 30, "2 минуты", "%H:%M"),
    "24h": UptimePeriod("24 часа", 3600, 24, "1 час", "%H:%M"),
    "7d": UptimePeriod("7 дней", SECONDS_PER_DAY, 7, "24 часа", "%d.%m"),
    "30d": UptimePeriod("30 дней", SECONDS_PER_DAY, UPTIME_DAYS, "24 часа", "%d.%m"),
}

ONLINE_PERIODS = {
    "1h": UptimePeriod("1 час", 300, 12, "5 минут", "%H:%M"),
    "24h": UptimePeriod("24 часа", 1800, 48, "30 минут", "%H:%M"),
    "7d": UptimePeriod("7 дней", 10800, 56, "3 часа", "%d.%m"),
    "30d": UptimePeriod("30 дней", 43200, 60, "12 часов", "%d.%m"),
}
