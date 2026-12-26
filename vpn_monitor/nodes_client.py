import asyncio
from typing import Any
from urllib.parse import quote, urlsplit

import aiohttp

from vpn_monitor.errors import describe_exception
from vpn_monitor.models import Server


class NodesApiError(RuntimeError):
    pass


class NodesClient:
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

    @staticmethod
    def _parse_server(item: Any) -> Server | None:
        if not isinstance(item, dict):
            return None
        if item.get("enable") is False:
            return None
        name = str(item.get("name") or item.get("remark") or "Unknown")
        raw_url = item.get("url") or item.get("address") or item.get("host") or ""
        if not isinstance(raw_url, str) or not raw_url.strip():
            return None
        raw_url = raw_url.strip()
        if "://" not in raw_url:
            scheme = item.get("scheme") or "https"
            raw_url = f"{scheme}://{raw_url}"
        try:
            parsed = urlsplit(raw_url)
            host = parsed.hostname
            default_port = 80 if parsed.scheme == "http" else 443
            port = parsed.port or int(item.get("port") or default_port)
            node_id = int(item.get("id") or 0)
        except (TypeError, ValueError):
            return None
        if parsed.scheme not in {"http", "https"} or not host or not 1 <= port <= 65535:
            return None
        status = str(item.get("status") or "unknown").strip().lower()
        online = item.get("onlineCount")
        base_path = item.get("basePath")
        if isinstance(base_path, str) and base_path.strip():
            path = base_path.strip().strip("/")
            panel_path = f"/{path}/" if path else "/"
        else:
            panel_path = parsed.path or "/"
        return Server(
            name=name,
            host=host,
            port=port,
            node_id=node_id,
            panel_status=status,
            scheme=parsed.scheme,
            panel_path=quote(panel_path, safe="/%:@!$&'()*+,;=-._~"),
            online_count=(
                online
                if status == "online" and type(online) is int and online >= 0
                else None
            ),
        )
