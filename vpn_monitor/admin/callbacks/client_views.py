import logging
import math

from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from vpn_monitor.admin.deps import AdminDeps
from vpn_monitor.admin.keyboards import client_node_usage_keyboard, users_keyboard
from vpn_monitor.admin.ui import (
    edit_message,
    parse_context,
    positive_int,
    resolve_email,
)
from vpn_monitor.admin.views import client_node_usage_text, users_text
from vpn_monitor.panel import PanelApiError

logger = logging.getLogger(__name__)


async def show_users(message: Message, data: str, deps: AdminDeps) -> None:
    page_number = positive_int(data.removeprefix("adm:u:"))
    page = await deps.api.get_clients_page(page=page_number, page_size=deps.page_size)
    await edit_message(
        message,
        users_text(page),
        users_keyboard(page, deps.sessions, mode="u"),
    )


async def show_search_results(
    message: Message,
    callback: CallbackQuery,
    data: str,
    deps: AdminDeps,
) -> None:
    page_number = positive_int(data.removeprefix("adm:s:"))
    query = deps.sessions.for_user(callback.from_user.id).search_query
    if not query:
        raise ValueError("search session expired")
    page = await deps.api.get_clients_page(
        page=page_number,
        page_size=deps.page_size,
        search=query,
    )
    await edit_message(
        message,
        users_text(page, search=query),
        users_keyboard(page, deps.sessions, mode="s"),
    )


async def show_node_usage(
    message: Message,
    state: FSMContext,
    data: str,
    deps: AdminDeps,
) -> None:
    await state.clear()
    token, mode, page, *usage_page = data.removeprefix("adm:ct:").split(":")
    context = f"{token}:{mode}:{page}"
    parse_context(context, "")
    email = resolve_email(deps.sessions, token)
    selected = positive_int(usage_page[0]) if usage_page else 1
    try:
        nodes = await deps.api.get_client_node_usage(email)
    except PanelApiError as exc:
        logger.warning("Cannot load per-node client usage: %s", exc)
        await edit_message(
            message,
            "⚠️ Не удалось получить трафик по локациям.",
            client_node_usage_keyboard(context, selected, 1),
        )
        return
    nodes_per_page = 20
    page_count = max(1, math.ceil(len(nodes) / nodes_per_page))
    selected = min(selected, page_count)
    start = (selected - 1) * nodes_per_page
    await edit_message(
        message,
        client_node_usage_text(email, nodes[start : start + nodes_per_page]),
        client_node_usage_keyboard(context, selected, page_count),
    )
