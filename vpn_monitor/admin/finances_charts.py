from datetime import date

from matplotlib.ticker import StrMethodFormatter

from vpn_monitor.admin.charts import chart_png, make_chart


def render_revenue_chart(totals: list[tuple[date, int]]) -> bytes:
    figure, axis = make_chart()
    labels = [f"{month:%m.%y}" for month, _ in totals]
    values = [amount / 100 for _, amount in totals]
    axis.bar(labels, values, color="#38bdf8", zorder=3)
    axis.set_title("Оплаты VPN по месяцам", color="white", pad=14)
    axis.set_ylabel("Выручка, ₽", color="#cbd5e1")
    axis.set_ylim(bottom=0)
    axis.yaxis.set_major_formatter(StrMethodFormatter("{x:,.2f}"))
    axis.grid(axis="y", color="#334155", alpha=0.55, linewidth=0.7)
    if not any(values):
        axis.text(
            0.5,
            0.5,
            "За этот период нет оплат",
            color="white",
            ha="center",
            va="center",
            transform=axis.transAxes,
        )
    return chart_png(figure)
