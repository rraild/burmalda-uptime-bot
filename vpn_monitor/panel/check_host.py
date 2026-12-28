import asyncio
import logging
from time import monotonic
from typing import Any
from urllib.parse import quote

import aiohttp

from vpn_monitor.panel.check_host_parse import probe_outcome, ru_verdict, select_nodes

logger = logging.getLogger(__name__)


class CheckHostClient:
    BASE_URL = "https://check-host.net"
    _probe_outcome = staticmethod(probe_outcome)

    def __init__(
        self, session: aiohttp.ClientSession, *, result_delay_seconds: float
    ) -> None:
        self._session = session
        self._result_delay_seconds = result_delay_seconds
        self._nodes: list[str] = []
        self._nodes_until = 0.0
        self._nodes_lock = asyncio.Lock()

    async def _get(self, path: str, params: Any = None) -> Any:
        async with self._session.get(
            f"{self.BASE_URL}/{path}",
            params=params,
            headers={"Accept": "application/json"},
        ) as response:
            response.raise_for_status()
            return await response.json()

    async def _probe_nodes(self) -> list[str]:
        async with self._nodes_lock:
            if monotonic() < self._nodes_until:
                return self._nodes
            self._nodes = select_nodes(await self._get("nodes/hosts"))
            self._nodes_until = monotonic() + (600 if self._nodes else 60)
            return self._nodes

    async def is_available_from_ru(self, url: str) -> bool | None:
        """Return no verdict if probes are incomplete or the control also fails."""
        try:
            names = await self._probe_nodes()
            if not names:
                return None
            params = [("host", url), *(("node", name) for name in names)]
            data = await self._get("check-http", params)
            if not isinstance(data, dict):
                return None
            request_id = data.get("request_id")
            nodes = data.get("nodes", {})
            if not request_id or not isinstance(nodes, dict):
                return None
            countries = {
                node: info[0]
                for node, info in nodes.items()
                if isinstance(info, list) and info and isinstance(info[0], str)
            }
            await asyncio.sleep(self._result_delay_seconds)
            endpoint = f"check-result/{quote(str(request_id), safe='')}"
            results = await self._get(endpoint)
        except (aiohttp.ClientError, TimeoutError, ValueError) as exc:
            logger.warning("check-host request failed (%s)", type(exc).__name__)
            return None
        return ru_verdict(results, countries)
