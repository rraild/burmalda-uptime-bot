import asyncio
from typing import Any

import aiohttp

from vpn_monitor.errors import describe_exception
from vpn_monitor.panel.clients_api import ClientsApiMixin
from vpn_monitor.panel.errors import ClientNotFound, PanelApiError
from vpn_monitor.panel.nodes_api import NodesApiMixin
from vpn_monitor.panel.settings_api import SettingsApiMixin


class PanelApiClient(ClientsApiMixin, SettingsApiMixin, NodesApiMixin):
    # 3x-ui 3.8.5's runtime whitelist differs from its OpenAPI document.
    # Prefer the six-hour window (60 points x 360 seconds), then fall back to
    # every value accepted by either the implementation or the published spec.
    HISTORY_BUCKETS = (360, 180, 60, 30, 2, 720, 1440, 2880, 10080, 300, 120)

    def __init__(
        self,
        session: aiohttp.ClientSession,
        *,
        base_url: str,
        api_key: str,
        verify_ssl: bool,
    ) -> None:
        self._session = session
        self._base_url = base_url.rstrip("/")
        self._headers = {
            "Accept": "application/json",
            "Authorization": f"Bearer {api_key}",
        }
        self._verify_ssl = verify_ssl
        self._history_bucket: int | None = None
        self._subscription_base_url: str | None = None

    async def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, str | int] | None = None,
        json_body: Any = None,
    ) -> Any:
        attempts = 2 if method.upper() == "GET" else 1
        payload: Any = None
        for attempt in range(attempts):
            try:
                payload = await self._send(
                    method, path, params=params, json_body=json_body
                )
                break
            except PanelApiError:
                raise
            except (aiohttp.ClientError, TimeoutError, ValueError) as exc:
                retryable = isinstance(exc, (aiohttp.ClientError, TimeoutError))
                if retryable and attempt + 1 < attempts:
                    await asyncio.sleep(0.5)
                    continue
                raise PanelApiError(
                    f"3x-ui API request failed for {path}: {describe_exception(exc)}"
                ) from exc

        if not isinstance(payload, dict):
            raise PanelApiError(f"3x-ui API returned invalid JSON for {path}")
        if payload.get("success") is False:
            message = str(payload.get("msg") or "unknown API error")
            if (
                path.startswith("clients/get/")
                and "record not found" in message.lower()
            ):
                raise ClientNotFound("Client does not exist in 3x-ui")
            raise PanelApiError(f"3x-ui API error for {path}: {message}")
        return payload.get("obj")

    async def _send(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, str | int] | None,
        json_body: Any,
    ) -> Any:
        url = f"{self._base_url}/{path.lstrip('/')}"
        timeout = (
            aiohttp.ClientTimeout(total=120)
            if json_body is not None
            else self._session.timeout
        )
        async with self._session.request(
            method,
            url,
            params=params,
            json=json_body,
            headers=self._headers,
            ssl=self._verify_ssl,
            timeout=timeout,
        ) as response:
            if response.status != 200:
                raise PanelApiError(
                    f"3x-ui API returned HTTP {response.status} for {path}"
                )
            return await response.json()
