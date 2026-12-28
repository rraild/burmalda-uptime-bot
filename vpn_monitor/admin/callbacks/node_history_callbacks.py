import asyncio
from datetime import datetime

from aiogram.types import BufferedInputFile, Message

from vpn_monitor.admin.keyboards import chart_period_keyboard
from vpn_monitor.admin.node_charts import render_online_chart, render_uptime_chart
from vpn_monitor.admin.ui import chart_selection, positive_int, show_chart
from vpn_monitor.core.formatting import MSK
from vpn_monitor.monitor.history import ONLINE_PERIODS, UPTIME_PERIODS, NodeHistory
from vpn_monitor.panel import PanelApiClient


async def show_online_chart(
    message: Message,
    data: str,
    api: PanelApiClient,
    node_history: NodeHistory,
) -> None:
    period_key, target = chart_selection(data)
    period = ONLINE_PERIODS[period_key]
    node_id = positive_int(target)
    node = await api.get_node(node_id)
    now = datetime.now(MSK)
    points, peak = await asyncio.to_thread(node_history.connected, node_id, now, period)
    chart = await asyncio.to_thread(render_online_chart, node.name, points, now, period)
    caption = f"Онлайн за {period.label}. Шаг усреднения — {period.bucket_label}."
    if peak is not None:
        caption += f"\nПик по замерам: {peak}"
    await show_chart(
        message,
        BufferedInputFile(chart, filename=f"node-{node_id}-online.png"),
        caption,
        chart_period_keyboard("online", target, period_key),
        now,
    )


async def show_uptime_chart(
    message: Message,
    data: str,
    api: PanelApiClient,
    node_history: NodeHistory,
) -> None:
    period_key, target = chart_selection(data)
    period = UPTIME_PERIODS[period_key]
    now = datetime.now(MSK)
    history = await asyncio.to_thread(node_history.uptime, now, period)
    if target == "all":
        nodes = tuple(node for node in await api.get_nodes() if node.enabled)
    else:
        nodes = (await api.get_node(positive_int(target)),)
    if not nodes:
        await message.answer("Нет включённых локаций для графика.")
        return
    locations = [
        (node.name, history.get(node.id, [None] * period.buckets)) for node in nodes
    ]
    chart = await asyncio.to_thread(render_uptime_chart, locations, now, period)
    photo = BufferedInputFile(chart, filename="uptime.png")
    caption = (
        "🟢 Доступно   🟡 Недоступно из РФ   🔴 Офлайн\n"
        "Тёмно-зелёный — онлайн по панели, доступ из РФ не подтверждён.\n"
        "Серый — нет данных о состоянии.\n"
        f"Одна полоска — {period.bucket_label}. "
        "Сбои имеют приоритет над статусом «онлайн»."
    )
    await show_chart(
        message,
        photo,
        caption,
        chart_period_keyboard("uptime", target, period_key),
        now,
    )
