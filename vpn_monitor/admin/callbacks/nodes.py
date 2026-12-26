import asyncio
import logging
from datetime import datetime

from aiogram.types import BufferedInputFile, Message

from vpn_monitor.admin.charts import render_node_chart
from vpn_monitor.admin.keyboards import (
    chart_keyboard,
    chart_period_keyboard,
    node_keyboard,
    nodes_keyboard,
)
from vpn_monitor.admin.node_charts import render_online_chart, render_uptime_chart
from vpn_monitor.admin.ui import chart_selection, edit_message, positive_int, show_chart
from vpn_monitor.admin.views import (
    INBOUNDS_PER_PAGE,
    history_caption,
    locations_text,
    node_text,
)
from vpn_monitor.formatting import MSK
from vpn_monitor.node_history import ONLINE_PERIODS, UPTIME_PERIODS, NodeHistory
from vpn_monitor.panel import PanelApiClient, PanelApiError

logger = logging.getLogger(__name__)


async def handle_nodes(
    message: Message,
    data: str,
    api: PanelApiClient,
    node_history: NodeHistory,
) -> bool:
    if data == "adm:nodes":
        nodes = await api.get_nodes()
        await edit_message(message, locations_text(nodes), nodes_keyboard(nodes))
        return True
    if data.startswith("adm:online:"):
        period_key, target = chart_selection(data)
        period = ONLINE_PERIODS[period_key]
        node_id = positive_int(target)
        node = await api.get_node(node_id)
        now = datetime.now(MSK)
        points, peak = await asyncio.to_thread(
            node_history.connected, node_id, now, period
        )
        chart = await asyncio.to_thread(
            render_online_chart, node.name, points, now, period
        )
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
        return True
    if data == "adm:uptime" or data.startswith("adm:uptime:"):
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
            return True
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
        return True
    if data.startswith("adm:n:"):
        raw_id, _, raw_page = data.removeprefix("adm:n:").partition(":")
        node_id = positive_int(raw_id)
        page = positive_int(raw_page or "1")
        node = await api.get_node(node_id)
        try:
            inbounds = await api.get_node_inbound_traffic(node)
        except PanelApiError as exc:
            logger.warning("Cannot load inbound traffic for node %s: %s", node_id, exc)
            inbounds = None
        page_count = max(
            1,
            (len(inbounds or ()) + INBOUNDS_PER_PAGE - 1) // INBOUNDS_PER_PAGE,
        )
        page = min(page, page_count)
        await edit_message(
            message,
            node_text(node, inbounds, page),
            node_keyboard(node_id, page, page_count),
        )
        return True
    if data.startswith("adm:g:"):
        node_id = positive_int(data.removeprefix("adm:g:"))
        node, history = await asyncio.gather(
            api.get_node(node_id),
            api.get_node_load_history(node_id),
        )
        cpu, memory, bucket = history
        now = datetime.now(MSK)
        chart = await asyncio.to_thread(render_node_chart, node, cpu, memory)
        await show_chart(
            message,
            BufferedInputFile(chart, filename=f"node-{node_id}-load.png"),
            history_caption(node, cpu, memory, bucket),
            chart_keyboard(data),
            now,
            parse_mode="HTML",
        )
        return True
    return False
