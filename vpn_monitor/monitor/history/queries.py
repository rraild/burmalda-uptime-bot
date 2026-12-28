from datetime import datetime

from sqlalchemy import Integer, case, cast, func, select

from vpn_monitor.core.models import ServerStatus
from vpn_monitor.db import NodeHistorySample
from vpn_monitor.monitor.history.periods import STATE_BY_PRIORITY, UptimePeriod


def connected_data(sessions, node_id: int, now: datetime, period: UptimePeriod):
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
    with sessions() as session:
        rows = session.execute(statement).all()
    points = [(start + key * step + step // 2, mean) for key, mean, _ in rows]
    return points, max((peak for _, _, peak in rows), default=None)


def uptime_data(
    sessions, now: datetime, period: UptimePeriod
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
    with sessions() as session:
        rows = session.execute(statement).all()
    result: dict[int, list[ServerStatus | None]] = {}
    for node_id, key, value in rows:
        if node_id not in result:
            result[node_id] = [None] * period.buckets
        result[node_id][key] = STATE_BY_PRIORITY.get(value)
    return result
