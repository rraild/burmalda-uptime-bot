import re
from datetime import datetime, timezone
from urllib.parse import parse_qs, unquote, urlsplit

from vpn_monitor.core.formatting import MSK
from vpn_monitor.panel.models import NodeInfo

COUNTRY_ALIASES = {
    "FL": "FI",  # Common panel shorthand for Finland.
    "UK": "GB",
}


def format_bytes(value: int) -> str:
    amount = float(max(0, value))
    units = ("Б", "КиБ", "МиБ", "ГиБ", "ТиБ", "ПиБ")
    for unit in units:
        if amount < 1024 or unit == units[-1]:
            precision = 0 if unit == "Б" else 2
            return f"{amount:.{precision}f} {unit}"
        amount /= 1024
    return f"{amount:.2f} ПиБ"


def country_flag(name: str) -> str:
    match = re.match(r"^([A-Za-z]{2})(?:[-_\s]|$)", name.strip())
    if not match:
        return "🌐"
    code = COUNTRY_ALIASES.get(match.group(1).upper(), match.group(1).upper())
    return "".join(chr(127397 + ord(letter)) for letter in code)


def normalize_search_query(value: str) -> str:
    query = value.strip()
    if "://" not in query:
        return query
    parsed = urlsplit(query)
    params = parse_qs(parsed.query)
    for key in ("subId", "sub", "id", "token"):
        if params.get(key):
            return params[key][0].strip()
    segments = [unquote(segment) for segment in parsed.path.split("/") if segment]
    return segments[-1].strip() if segments else query


def format_timestamp(value: int, *, include_seconds: bool = False) -> str:
    if value <= 0:
        return "—"
    seconds = value / 1000 if value > 10_000_000_000 else value
    template = "%d.%m.%Y, %H:%M:%S" if include_seconds else "%d.%m.%Y %H:%M"
    return (
        datetime.fromtimestamp(seconds, tz=timezone.utc)
        .astimezone(MSK)
        .strftime(template)
    )


def node_icon(node: NodeInfo) -> str:
    if not node.enabled:
        return "⚪"
    if node.status != "online" or node.xray_state not in {"running", "unknown", ""}:
        return "🔴"
    return "🟢"
