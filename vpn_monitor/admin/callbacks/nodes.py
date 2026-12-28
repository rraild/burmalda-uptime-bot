import asyncio
import logging
from datetime import datetime

from aiogram.types import BufferedInputFile, Message

from vpn_monitor.admin.callbacks.node_history_callbacks import (
    show_online_chart,
    show_uptime_chart,
)
from vpn_monitor.admin.charts import render_node_chart
from vpn_monitor.admin.keyboards import (
    chart_keyboard,
    node_keyboard,
    nodes_keyboard,
)
from vpn_monitor.admin.ui import edit_message, positive_int, show_chart
from vpn_monitor.admin.views import (
    INBOUNDS_PER_PAGE,
    history_caption,
    locations_text,
    node_text,
)
from vpn_monitor.core.formatting import MSK
from vpn_monitor.monitor.history import NodeHistory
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
        await show_online_chart(message, data, api, node_history)
        return True
    if data == "adm:uptime" or data.startswith("adm:uptime:"):
        await show_uptime_chart(message, data, api, node_history)
        return True
    if data.startswith("adm:n:"):
        await _show_node(message, data, api)
        return True
    if data.startswith("adm:g:"):
        await _show_load_chart(message, data, api)
        return True
    return False


async def _show_node(message: Message, data: str, api: PanelApiClient) -> None:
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


async def _show_load_chart(message: Message, data: str, api: PanelApiClient) -> None:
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
