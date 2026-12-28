from datetime import datetime, timedelta

from vpn_monitor.admin.charts import chart_png, make_chart
from vpn_monitor.core.formatting import MSK
from vpn_monitor.monitor.history import UptimePeriod


def render_online_chart(
    name: str, samples: list[tuple[int, float]], now: datetime, period: UptimePeriod
) -> bytes:
    figure, axis = make_chart()
    axis.set_title(f"{name} · онлайн за {period.label}", color="white", pad=14)
    axis.set_ylabel("Среднее число пользователей", color="#cbd5e1")
    axis.set_xlabel("Время", color="#cbd5e1")
    end = now.astimezone(MSK)
    start = end - timedelta(seconds=period.duration)
    axis.set_xlim(start, end)
    axis.set_ylim(0, max((count for _, count in samples), default=0) + 1)
    ticks = [start + (end - start) * index / 4 for index in range(5)]
    axis.set_xticks(ticks, [tick.strftime(period.tick_format) for tick in ticks])
    axis.grid(axis="y", color="#334155", alpha=0.55)
    if samples:
        timestamps, counts = online_line_points(samples, period.bucket_seconds)
        axis.plot(
            timestamps,
            counts,
            linewidth=1.6,
            marker=".",
            markersize=3,
            color="#38bdf8",
        )
    else:
        axis.text(
            0.5,
            0.5,
            "История ещё не накопилась",
            transform=axis.transAxes,
            ha="center",
            va="center",
            color="white",
        )
    figure.autofmt_xdate()
    return chart_png(figure)


def online_line_points(
    samples: list[tuple[int, float]], step: int
) -> tuple[list[datetime], list[float]]:
    timestamps: list[datetime] = []
    counts: list[float] = []
    previous = None
    for timestamp, count in samples:
        moment = datetime.fromtimestamp(timestamp, MSK)
        if previous is not None and timestamp - previous > step:
            timestamps.append(moment)
            counts.append(float("nan"))
        timestamps.append(moment)
        counts.append(count)
        previous = timestamp
    return timestamps, counts
