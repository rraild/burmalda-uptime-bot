from datetime import datetime, timedelta

from vpn_monitor.admin.charts import chart_png, make_chart
from vpn_monitor.core.formatting import MSK
from vpn_monitor.core.models import ServerStatus
from vpn_monitor.monitor.history import UptimePeriod

UPTIME_COLORS = {
    ServerStatus.ONLINE: "#4ade80",
    ServerStatus.ONLINE_UNCHECKED: "#17694a",
    ServerStatus.BLOCKED_RU: "#facc15",
    ServerStatus.OFFLINE: "#fb7185",
    None: "#475569",
}


def render_uptime_chart(
    locations: list[tuple[str, list[ServerStatus | None]]],
    now: datetime,
    period: UptimePeriod,
) -> bytes:
    figure, axis = make_chart()
    figure.set_size_inches(10, max(2.6, 1.6 + len(locations) * 0.48))
    buckets = range(period.buckets)
    for row, (_, statuses) in enumerate(locations):
        axis.bar(
            buckets,
            [0.62] * period.buckets,
            bottom=row - 0.31,
            width=0.68,
            color=[UPTIME_COLORS[status] for status in statuses],
        )
    start = now.astimezone(MSK) - timedelta(seconds=period.duration)
    ticks = [index * period.buckets / 4 - 0.5 for index in range(5)]
    labels = [
        (start + timedelta(seconds=index * period.duration / 4)).strftime(
            period.tick_format
        )
        for index in range(5)
    ]
    axis.set_xticks(ticks, labels)
    axis.set_yticks(range(len(locations)), [name for name, _ in locations])
    axis.tick_params(length=0, pad=9)
    axis.set_xlim(-0.6, period.buckets - 0.4)
    axis.set_ylim(len(locations) - 0.5, -0.5)
    axis.set_title(f"Аптайм · {period.label}", color="white", pad=14)
    for spine in axis.spines.values():
        spine.set_visible(False)
    return chart_png(figure)
