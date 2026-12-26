import asyncio
import logging

from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State

from vpn_monitor.admin.sessions import AdminSessions
from vpn_monitor.admin.ui_navigation import resolve_email
from vpn_monitor.panel import PanelApiClient, PanelApiError
from vpn_monitor.panel.models import ClientDetails, HwidDevice, TrafficStats

logger = logging.getLogger(__name__)


async def set_client_state(
    state: FSMContext,
    next_state: State,
    *,
    token: str,
    mode: str,
    page: int,
) -> None:
    await state.set_state(next_state)
    await state.set_data({"token": token, "mode": mode, "page": page})


async def state_client_context(
    state: FSMContext,
    sessions: AdminSessions,
) -> tuple[str, str, int, str]:
    data = await state.get_data()
    token = str(data.get("token") or "")
    mode = str(data.get("mode") or "")
    try:
        page = int(data.get("page"))
    except (TypeError, ValueError) as exc:
        raise ValueError("admin input context expired") from exc
    if not token or mode not in {"u", "s"} or page <= 0:
        raise ValueError("admin input context expired")
    return token, mode, page, resolve_email(sessions, token)


async def client_card_data(
    api: PanelApiClient,
    email: str,
) -> tuple[ClientDetails, TrafficStats, tuple[HwidDevice, ...], str | None]:
    client, traffic, devices = await asyncio.gather(
        api.get_client(email),
        api.get_client_traffic(email),
        api.get_hwids(email),
    )
    subscription_url = None
    if client.sub_id:
        try:
            subscription_url = await api.get_subscription_url(client.sub_id)
        except PanelApiError as exc:
            logger.debug("Subscription URL is unavailable for %s: %s", email, exc)
    return client, traffic, devices, subscription_url
