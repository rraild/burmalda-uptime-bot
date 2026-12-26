import asyncio
import logging
from time import monotonic
from typing import Any
from urllib.parse import quote

import aiohttp

logger = logging.getLogger(__name__)


class CheckHostClient:
    BASE_URL = "https://check-host.net"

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
            data = await self._get("nodes/hosts")
            nodes = data.get("nodes", {}) if isinstance(data, dict) else {}
            by_country: dict[str, list[str]] = {}
            if isinstance(nodes, dict):
                for name, info in nodes.items():
                    location = info.get("location") if isinstance(info, dict) else None
                    if isinstance(location, list) and location:
                        by_country.setdefault(str(location[0]).lower(), []).append(name)
            ru = by_country.pop("ru", [])
            controls = [names[0] for names in by_country.values()]
            self._nodes = ru[:3] + controls[:2] if ru and controls else []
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
            results = await self._get(f"check-result/{quote(str(request_id), safe='')}")
        except (aiohttp.ClientError, TimeoutError, ValueError) as exc:
            # aiohttp exception messages can include the full panel URL.
            logger.warning("check-host request failed (%s)", type(exc).__name__)
            return None

        if not isinstance(results, dict):
            return None
        ru = [
            self._probe_outcome(results.get(n))
            for n, c in countries.items()
            if c == "ru"
        ]
        if True in ru:
            return True
        if (
            len(ru) >= 2
            and all(outcome is False for outcome in ru)
            and any(
                self._probe_outcome(results.get(n)) is True
                for n, c in countries.items()
                if c != "ru"
            )
        ):
            return False
        return None

    @staticmethod
    def _probe_outcome(value: Any) -> bool | None:
        if not isinstance(value, list):
            return None
        failed = False
        for result in value:
            if not isinstance(result, list) or len(result) < 4:
                continue
            if str(result[3]).isdigit() and 100 <= int(result[3]) <= 599:
                return True
            if result[0] == 1:
                return True
            failed |= result[0] == 0 and bool(result[2]) and result[3] is None
        return False if failed else None
