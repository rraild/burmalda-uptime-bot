import logging

from vpn_monitor.panel_api import PanelApiClient, PanelApiError
from vpn_monitor.panel_models import TrafficStats

logger = logging.getLogger(__name__)


async def copy_traffic(api: PanelApiClient, old_email: str, new_email: str) -> bool:
    try:
        initial = await api.get_client_traffic(old_email)
        if not initial.up and not initial.down:
            return True
        current = await api.get_client_traffic(new_email)
        if current.up < initial.up or current.down < initial.down:
            await api.set_client_traffic(
                new_email,
                TrafficStats(
                    up=max(current.up, initial.up),
                    down=max(current.down, initial.down),
                ),
            )
            current = await api.get_client_traffic(new_email)
        return current.up >= initial.up and current.down >= initial.down
    except PanelApiError as exc:
        logger.warning("Could not transfer subscription traffic: %s", exc)
        return False
