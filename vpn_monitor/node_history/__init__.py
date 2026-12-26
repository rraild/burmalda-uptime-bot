from datetime import datetime
from pathlib import Path

from sqlalchemy import delete
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from vpn_monitor.db import (
    NodeHistorySample,
    create_db_engine,
    create_session_factory,
    init_db,
)
from vpn_monitor.models import Server, ServerStatus
from vpn_monitor.node_history.periods import (
    ONLINE_PERIODS,
    SECONDS_PER_DAY,
    STATE_RANK,
    UPTIME_DAYS,
    UPTIME_PERIODS,
    UptimePeriod,
)
from vpn_monitor.node_history.queries import connected_data, uptime_data

__all__ = [
    "ONLINE_PERIODS",
    "UPTIME_PERIODS",
    "NodeHistory",
    "UptimePeriod",
]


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
        return connected_data(self._sessions, node_id, now, period)

    def uptime(
        self, now: datetime, period: UptimePeriod
    ) -> dict[int, list[ServerStatus | None]]:
        return uptime_data(self._sessions, now, period)
