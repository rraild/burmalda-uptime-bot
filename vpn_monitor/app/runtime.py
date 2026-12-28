import asyncio
from contextlib import suppress
from pathlib import Path

import aiohttp
from aiogram import Bot, Dispatcher

from vpn_monitor.app.setup import configure_runtime
from vpn_monitor.core.config import Settings


async def run_services(
    bot: Bot,
    dispatcher: Dispatcher,
    http: aiohttp.ClientSession,
    settings: Settings,
    ready: Path,
) -> None:
    subscriptions, monitor, reminders = configure_runtime(
        bot, dispatcher, http, settings
    )
    monitor_task = asyncio.create_task(monitor.run(), name="vpn-monitor")
    cleanup_task = asyncio.create_task(
        subscriptions.run_cleanup(), name="subscription-cleanup"
    )
    reminder_task = None
    try:
        await bot.delete_webhook(drop_pending_updates=False)
        if reminders is not None:
            reminder_task = asyncio.create_task(
                reminders.run(), name="expiry-reminders"
            )
        if ready.parent.is_dir():
            ready.touch()
        await dispatcher.start_polling(
            bot,
            allowed_updates=dispatcher.resolve_used_update_types(),
            close_bot_session=False,
        )
    finally:
        if ready.parent.is_dir():
            ready.unlink(missing_ok=True)
        monitor.stop()
        cleanup_task.cancel()
        with suppress(asyncio.CancelledError):
            await cleanup_task
        if reminder_task is not None:
            reminder_task.cancel()
            with suppress(asyncio.CancelledError):
                await reminder_task
        await monitor_task
        await bot.session.close()
