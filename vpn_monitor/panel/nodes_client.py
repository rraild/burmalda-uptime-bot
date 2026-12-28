import asyncio
from typing import Any

import aiohttp

from vpn_monitor.core.errors import describe_exception
from vpn_monitor.core.models import Server
from vpn_monitor.panel.nodes_parse import parse_server


class NodesApiError(RuntimeError):
    pass


class NodesClient:
    _parse_server = staticmethod(parse_server)

    def __init__(
        self,
        session: aiohttp.ClientSession,
        *,
        url: str,
        api_key: str,
        verify_ssl: bool,
    ) -> None:
        self._session = session
        self._url = url
        self._api_key = api_key
        self._verify_ssl = verify_ssl

    async def fetch(self) -> list[Server]:
        headers = {
            "Accept": "application/json",
            "Authorization": f"Bearer {self._api_key}",
        }
        data: Any = None
        for attempt in range(2):
            try:
                data = await self._fetch_once(headers)
                break
            except NodesApiError:
                raise
            except (aiohttp.ClientError, TimeoutError, ValueError) as exc:
                retryable = isinstance(exc, (aiohttp.ClientError, TimeoutError))
                if retryable and attempt == 0:
                    await asyncio.sleep(0.5)
                    continue
                raise NodesApiError(
                    f"nodes API request failed: {describe_exception(exc)}"
                ) from exc

        if isinstance(data, dict) and data.get("success") is False:
            raise NodesApiError("3x-ui rejected the nodes list request")
        raw_servers = data.get("obj", data) if isinstance(data, dict) else data
        if not isinstance(raw_servers, list):
            raise NodesApiError("nodes API response does not contain a list")
        servers: list[Server] = []
        seen: set[str] = set()
        for item in raw_servers:
            server = self._parse_server(item)
            if server is not None and server.key not in seen:
                servers.append(server)
                seen.add(server.key)
        return servers

    async def _fetch_once(self, headers: dict[str, str]) -> Any:
        async with self._session.get(
            self._url, headers=headers, ssl=self._verify_ssl
        ) as response:
            if response.status != 200:
                raise NodesApiError(f"nodes API returned HTTP {response.status}")
            return await response.json()
