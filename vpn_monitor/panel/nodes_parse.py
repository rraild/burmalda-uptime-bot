from typing import Any
from urllib.parse import quote, urlsplit

from vpn_monitor.core.models import Server


def parse_server(item: Any) -> Server | None:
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
