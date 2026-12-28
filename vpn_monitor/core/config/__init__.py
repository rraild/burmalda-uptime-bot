import os
from dataclasses import dataclass

from dotenv import load_dotenv

from vpn_monitor.core.config.env import (
    _admin_ids,
    _bool,
    _float,
    _int,
    _panel_api_url,
    _required,
)


@dataclass(frozen=True, slots=True)
class Settings:
    bot_token: str
    chat_id: int
    message_id: int
    nodes_api_url: str
    panel_api_url: str
    api_key: str
    admin_ids: frozenset[int]
    admin_page_size: int
    state_dir: str
    check_interval_seconds: float
    confirmation_delay_seconds: float
    http_timeout_seconds: float
    check_host_result_delay_seconds: float
    max_concurrent_checks: int
    nodes_api_verify_ssl: bool

    @classmethod
    def from_env(cls) -> "Settings":
        load_dotenv()
        nodes_api_url = _required("NODES_API_URL")
        if nodes_api_url.startswith("NODES_API_URL="):
            nodes_api_url = nodes_api_url.removeprefix("NODES_API_URL=").strip()
        settings = cls(
            bot_token=_required("BOT_TOKEN"),
            chat_id=_int("CHAT_ID", 0),
            message_id=_int("MESSAGE_ID", 0),
            nodes_api_url=nodes_api_url,
            panel_api_url=_panel_api_url(nodes_api_url),
            api_key=_required("API_KEY"),
            admin_ids=_admin_ids(),
            admin_page_size=_int("ADMIN_PAGE_SIZE", 8),
            state_dir=os.getenv("STATE_DIR", "data"),
            check_interval_seconds=_float("CHECK_INTERVAL_SECONDS", 60),
            confirmation_delay_seconds=_float("CONFIRMATION_DELAY_SECONDS", 7),
            http_timeout_seconds=_float("HTTP_TIMEOUT_SECONDS", 10),
            check_host_result_delay_seconds=_float(
                "CHECK_HOST_RESULT_DELAY_SECONDS", 8
            ),
            max_concurrent_checks=_int("MAX_CONCURRENT_CHECKS", 4),
            nodes_api_verify_ssl=_bool("NODES_API_VERIFY_SSL", False),
        )
        return _validated(settings)


def _validated(settings: Settings) -> Settings:
    if settings.chat_id == 0 or settings.message_id <= 0:
        raise RuntimeError("CHAT_ID and MESSAGE_ID must identify the status message")
    if settings.max_concurrent_checks < 1:
        raise RuntimeError("MAX_CONCURRENT_CHECKS must be at least 1")
    if not 1 <= settings.admin_page_size <= 20:
        raise RuntimeError("ADMIN_PAGE_SIZE must be between 1 and 20")
    positive_delays = {
        "CHECK_INTERVAL_SECONDS": settings.check_interval_seconds,
        "HTTP_TIMEOUT_SECONDS": settings.http_timeout_seconds,
        "CHECK_HOST_RESULT_DELAY_SECONDS": settings.check_host_result_delay_seconds,
    }
    for name, value in positive_delays.items():
        if value <= 0:
            raise RuntimeError(f"{name} must be greater than zero")
    if settings.confirmation_delay_seconds < 0:
        raise RuntimeError("CONFIRMATION_DELAY_SECONDS cannot be negative")
    return settings
