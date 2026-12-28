import os
from urllib.parse import urlsplit, urlunsplit


def _required(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Environment variable {name} is required")
    return value


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError as exc:
        raise RuntimeError(f"Environment variable {name} must be an integer") from exc


def _float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, str(default)))
    except ValueError as exc:
        raise RuntimeError(f"Environment variable {name} must be a number") from exc


def _bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _admin_ids() -> frozenset[int]:
    raw = os.getenv("ADMIN_IDS", "").strip()
    if not raw:
        return frozenset()
    try:
        return frozenset(
            int(value.strip()) for value in raw.split(",") if value.strip()
        )
    except ValueError as exc:
        raise RuntimeError("ADMIN_IDS must contain comma-separated integers") from exc


def _panel_api_url(nodes_api_url: str) -> str:
    configured = os.getenv("PANEL_API_URL", "").strip()
    if configured:
        return configured.rstrip("/")

    parsed = urlsplit(nodes_api_url)
    suffix = "/nodes/list"
    path = parsed.path.rstrip("/")
    if not path.endswith(suffix):
        raise RuntimeError(
            "PANEL_API_URL is required when NODES_API_URL does not end with /nodes/list"
        )
    api_path = path[: -len(suffix)]
    return urlunsplit((parsed.scheme, parsed.netloc, api_path, "", "")).rstrip("/")
