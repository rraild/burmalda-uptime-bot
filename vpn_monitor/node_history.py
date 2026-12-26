from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from sqlalchemy import Integer, case, cast, delete, func, select
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from vpn_monitor.db import (
    NodeHistorySample,
    create_db_engine,
    create_session_factory,
    init_db,
)
from vpn_monitor.models import Server, ServerStatus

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


class NodeHistory:
    def __init__(self, path: Path) -> None:
        engine = create_db_engine(path)
        init_db(engine, NodeHistorySample.__table__)
        self._sessions = create_session_factory(engine)

    def record(
        self, sampled_at: int, servers: list[Server], statuses: dict[str, ServerStatus]
    ) -> None:
        rows = [
            {
                "sampled_at": sampled_at,
                "node_id": server.node_id,
                "status_rank": STATE_RANK.get(statuses.get(server.key), 0),
                "online_count": server.online_count,
            }
            for server in servers
            if server.node_id > 0
        ]
        with self._sessions() as session, session.begin():
            if rows:
                statement = sqlite_insert(NodeHistorySample).values(rows)
                statement = statement.on_conflict_do_update(
                    index_elements=[
                        NodeHistorySample.sampled_at,
                        NodeHistorySample.node_id,
                    ],
                    set_={
                        "status_rank": statement.excluded.status_rank,
                        "online_count": statement.excluded.online_count,
                    },
                )
                session.execute(statement)
            session.execute(
                delete(NodeHistorySample).where(
                    NodeHistorySample.sampled_at
                    < sampled_at - UPTIME_DAYS * SECONDS_PER_DAY
                )
            )

    def connected(
        self, node_id: int, now: datetime, period: UptimePeriod
    ) -> tuple[list[tuple[int, float]], int | None]:
        end = int(now.timestamp())
        start = end - period.duration
        step = period.bucket_seconds
        bucket = func.min(
            cast((NodeHistorySample.sampled_at - start) / step, Integer),
            period.buckets - 1,
        ).label("bucket")
        statement = (
            select(
                bucket,
                func.avg(NodeHistorySample.online_count),
                func.max(NodeHistorySample.online_count),
            )
            .where(
                NodeHistorySample.node_id == node_id,
                NodeHistorySample.sampled_at.between(start, end),
                NodeHistorySample.online_count.is_not(None),
            )
            .group_by(bucket)
            .order_by(bucket)
        )
        with self._sessions() as session:
            rows = session.execute(statement).all()
        points = [(start + key * step + step // 2, mean) for key, mean, _ in rows]
        return points, max((peak for _, _, peak in rows), default=None)

    def uptime(
        self, now: datetime, period: UptimePeriod
    ) -> dict[int, list[ServerStatus | None]]:
        end = int(now.timestamp())
        start = end - period.duration
        step = period.bucket_seconds
        bucket = func.min(
            cast((NodeHistorySample.sampled_at - start) / step, Integer),
            period.buckets - 1,
        ).label("bucket")
        # Older rows stored unchecked probes as 0, but only online nodes
        # recorded an online count. Keep the stored ranks compatible.
        priority = case(
            (NodeHistorySample.status_rank == -1, 1),
            (
                (NodeHistorySample.status_rank == 0)
                & NodeHistorySample.online_count.is_not(None),
                1,
            ),
            else_=NodeHistorySample.status_rank * 2,
        ).label("priority")
        statement = (
            select(NodeHistorySample.node_id, bucket, func.max(priority))
            .where(NodeHistorySample.sampled_at.between(start, end))
            .group_by(NodeHistorySample.node_id, bucket)
        )
        with self._sessions() as session:
            rows = session.execute(statement).all()
        result: dict[int, list[ServerStatus | None]] = {}
        for node_id, key, value in rows:
            if node_id not in result:
                result[node_id] = [None] * period.buckets
            result[node_id][key] = STATE_BY_PRIORITY.get(value)
        return result
