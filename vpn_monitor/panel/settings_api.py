from typing import Any
from urllib.parse import quote, urlsplit, urlunsplit

from vpn_monitor.panel.errors import PanelApiError


class SettingsApiMixin:
    async def get_subscription_url(self, sub_id: str) -> str:
        if not sub_id:
            raise PanelApiError("client has no subscription ID")
        base_url = getattr(self, "_subscription_base_url", None)
        if base_url is None:
            settings = await self._request("POST", "setting/defaultSettings")
            if not isinstance(settings, dict):
                raise PanelApiError("3x-ui API returned invalid panel settings")
            if settings.get("subEnable") is False:
                raise PanelApiError("3x-ui subscription service is disabled")
            base_url = str(settings.get("subURI") or "").strip()
            if not base_url:
                settings = await self._request("POST", "setting/all")
                if not isinstance(settings, dict):
                    raise PanelApiError("3x-ui API returned invalid panel settings")
                base_url = str(settings.get("subURI") or "").strip()
                if not base_url:
                    base_url = self._build_subscription_base_url(settings)
            self._subscription_base_url = base_url
        if not base_url:
            raise PanelApiError("subscription URL is not configured in 3x-ui")
        return f"{base_url.rstrip('/')}/{quote(sub_id, safe='')}"

    def _build_subscription_base_url(self, settings: dict[str, Any]) -> str:
        panel_url = urlsplit(self._base_url)
        host = str(
            settings.get("subDomain")
            or settings.get("webDomain")
            or panel_url.hostname
            or ""
        ).strip()
        path = str(settings.get("subPath") or "/sub/").strip()
        if not host:
            return ""

        has_tls = bool(settings.get("subCertFile") and settings.get("subKeyFile"))
        scheme = "https" if has_tls else "http"
        if "://" in host:
            parsed_host = urlsplit(host)
            scheme = parsed_host.scheme or scheme
            host = parsed_host.hostname or ""
            configured_port = parsed_host.port
        else:
            configured_port = None
        try:
            port = configured_port or int(settings.get("subPort") or 2096)
        except (TypeError, ValueError):
            port = 2096
        if ":" in host and not host.startswith("["):
            host = f"[{host}]"
        is_standard_port = (scheme == "http" and port == 80) or (
            scheme == "https" and port == 443
        )
        netloc = host if is_standard_port else f"{host}:{port}"
        normalized_path = f"/{path.strip('/')}" if path.strip("/") else ""
        return urlunsplit((scheme, netloc, normalized_path, "", ""))
