from dataclasses import dataclass
from secrets import token_hex

from vpn_monitor.panel.models import ClientDetails

GRACE_SECONDS = 24 * 60 * 60

# 3x-ui generates fresh protocol credentials when these are omitted.
ROTATION_FIELDS = (
    "enable",
    "expiryTime",
    "totalGB",
    "limitIp",
    "limitHwid",
    "flow",
    "security",
    "reverse",
    "tgId",
    "comment",
    "group",
    "reset",
    "resetDay",
    "resetMax",
    "trafficReset",
    "trafficResetDay",
    "keepAlive",
    "adTag",
)
EXTERNAL_LINK_FIELDS = (
    "kind",
    "value",
    "remark",
    "enable",
    "expiryTime",
    "namePrefix",
)


@dataclass(frozen=True, slots=True)
class Rotation:
    old_email: str
    old_sub_id: str
    new_email: str
    new_sub_id: str
    delete_after: int | None = None
    traffic_copied: bool = False


@dataclass(frozen=True, slots=True)
class Subscription:
    client: ClientDetails
    url: str
    delete_after: int | None = None
    traffic_copied: bool = True
    node_pending: bool = False


def new_identity() -> tuple[str, str]:
    return f"sub-{token_hex(8)}", token_hex(8)
