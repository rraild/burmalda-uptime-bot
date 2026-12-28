from collections.abc import Callable

from aiogram.enums import ChatType
from aiogram.types import Message

from vpn_monitor.admin.sessions import AdminSessions
from vpn_monitor.monitor.history import ONLINE_PERIODS, UPTIME_PERIODS


def chart_selection(data: str) -> tuple[str, str]:
    parts = data.split(":")
    uptime = parts[1] == "uptime"
    periods = UPTIME_PERIODS if uptime else ONLINE_PERIODS
    if len(parts) == 2 and uptime:
        return "30d", "all"
    if len(parts) == 3:
        return "30d" if uptime else "24h", str(positive_int(parts[2]))
    if len(parts) == 4 and parts[2] in periods:
        target = "all" if uptime and parts[3] == "all" else str(positive_int(parts[3]))
        return parts[2], target
    raise ValueError("invalid chart callback")


def positive_int(value: str) -> int:
    parsed = int(value)
    if parsed <= 0:
        raise ValueError("expected a positive integer")
    return parsed


def parse_context(data: str, prefix: str) -> tuple[str, str, int]:
    parts = data.removeprefix(prefix).split(":")
    if len(parts) != 3 or parts[1] not in {"u", "s"}:
        raise ValueError("invalid callback context")
    return parts[0], parts[1], positive_int(parts[2])


def resolve_email(sessions: AdminSessions, token: str) -> str:
    email = sessions.resolve_client(token)
    if email is None:
        raise ValueError("client button expired; reopen the list")
    return email


def is_private_admin_message(
    message: Message,
    is_admin: Callable[[int | None], bool],
) -> bool:
    user_id = message.from_user.id if message.from_user else None
    return message.chat.type == ChatType.PRIVATE and is_admin(user_id)
