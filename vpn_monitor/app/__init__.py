import asyncio
import logging
from pathlib import Path

import aiohttp
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import SimpleEventIsolation

from vpn_monitor.app.runtime import run_services
from vpn_monitor.core.config import Settings


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )


async def main() -> None:
    ready = Path("/tmp/vpn-monitor-ready")
    if ready.parent.is_dir():
        ready.unlink(missing_ok=True)
    configure_logging()
    settings = Settings.from_env()
    if not settings.admin_ids:
        logging.getLogger(__name__).warning(
            "ADMIN_IDS is empty; the admin panel is disabled"
        )
    bot = Bot(token=settings.bot_token)
    dispatcher = Dispatcher(events_isolation=SimpleEventIsolation())
    timeout = aiohttp.ClientTimeout(total=settings.http_timeout_seconds)
    async with aiohttp.ClientSession(timeout=timeout) as http:
        await run_services(bot, dispatcher, http, settings, ready)


if __name__ == "__main__":
    asyncio.run(main())
