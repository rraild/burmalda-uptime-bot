import asyncio
import logging
from collections.abc import Callable
from datetime import datetime
from html import escape

from aiogram.enums import ChatType
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State
from aiogram.types import (
    BufferedInputFile,
    InlineKeyboardMarkup,
    InputMediaPhoto,
    Message,
)

from vpn_monitor.admin.keyboards import subscription_keyboard
from vpn_monitor.admin.sessions import AdminSessions
from vpn_monitor.formatting import MSK
from vpn_monitor.node_history import ONLINE_PERIODS, UPTIME_PERIODS
from vpn_monitor.panel import PanelApiClient, PanelApiError
from vpn_monitor.panel.models import ClientDetails, HwidDevice, TrafficStats
from vpn_monitor.subscription_models import Subscription

logger = logging.getLogger(__name__)


async def edit_message(
    message: Message,
    text: str,
    reply_markup: InlineKeyboardMarkup,
) -> None:
    try:
        await message.edit_text(
            text,
            parse_mode="HTML",
            reply_markup=reply_markup,
        )
    except TelegramBadRequest as exc:
        if "message is not modified" not in str(exc).lower():
            raise


async def message_api_error(message: Message, error: PanelApiError) -> None:
    logger.warning("Admin panel request failed: %s", error)
    await message.answer(
        "⚠️ Не удалось получить данные 3x-ui. Проверьте API-токен и журнал бота."
    )


async def message_refresh_error(message: Message, error: PanelApiError) -> None:
    logger.warning("Client was updated, but its card refresh failed: %s", error)
    await message.answer(
        "✅ Изменение отправлено в 3x-ui, но обновить карточку не удалось. "
        "Откройте пользователя заново."
    )


async def show_chart(
    message: Message,
    photo: BufferedInputFile,
    caption: str,
    keyboard: InlineKeyboardMarkup,
    now: datetime,
    *,
    parse_mode: str | None = None,
) -> None:
    caption += f"\n\nОбновлено {now.astimezone(MSK):%d.%m.%Y %H:%M:%S}"
    if not message.photo:
        await message.answer_photo(
            photo, caption=caption, reply_markup=keyboard, parse_mode=parse_mode
        )
        return
    try:
        await message.edit_media(
            InputMediaPhoto(media=photo, caption=caption, parse_mode=parse_mode),
            reply_markup=keyboard,
        )
    except TelegramBadRequest as exc:
        if "message is not modified" not in str(exc).lower():
            raise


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


async def set_client_state(
    state: FSMContext,
    next_state: State,
    *,
    token: str,
    mode: str,
    page: int,
) -> None:
    await state.set_state(next_state)
    await state.set_data({"token": token, "mode": mode, "page": page})


async def state_client_context(
    state: FSMContext,
    sessions: AdminSessions,
) -> tuple[str, str, int, str]:
    data = await state.get_data()
    token = str(data.get("token") or "")
    mode = str(data.get("mode") or "")
    try:
        page = int(data.get("page"))
    except (TypeError, ValueError) as exc:
        raise ValueError("admin input context expired") from exc
    if not token or mode not in {"u", "s"} or page <= 0:
        raise ValueError("admin input context expired")
    return token, mode, page, resolve_email(sessions, token)


async def client_card_data(
    api: PanelApiClient,
    email: str,
) -> tuple[ClientDetails, TrafficStats, tuple[HwidDevice, ...], str | None]:
    client, traffic, devices = await asyncio.gather(
        api.get_client(email),
        api.get_client_traffic(email),
        api.get_hwids(email),
    )
    subscription_url = None
    if client.sub_id:
        try:
            subscription_url = await api.get_subscription_url(client.sub_id)
        except PanelApiError as exc:
            logger.debug("Subscription URL is unavailable for %s: %s", email, exc)
    return client, traffic, devices, subscription_url


def subscription_result(
    result: Subscription, sessions: AdminSessions, mode: str, page: int
) -> tuple[str, InlineKeyboardMarkup]:
    client = result.client
    expiry = "Бессрочно"
    if client.expiry_time > 0:
        expiry = datetime.fromtimestamp(client.expiry_time / 1000, MSK).strftime(
            "%d.%m.%Y %H:%M"
        )
    elif client.expiry_time < 0:
        expiry = f"{-client.expiry_time // 86400000} д. с первого подключения"
    lines = [
        (
            "✅ <b>Подписка создана</b>"
            if not result.delete_after
            else "✅ <b>Новая ссылка создана</b>"
        ),
        f"Email: <code>{escape(client.email)}</code>",
        f"Срок: <b>{expiry}</b>",
        f"Входящих: {len(client.inbound_ids)}",
    ]
    if result.delete_after:
        deadline = datetime.fromtimestamp(result.delete_after, MSK)
        lines.append(f"Удаление старой ссылки: {deadline:%d.%m.%Y %H:%M}")
        if not result.traffic_copied:
            lines.append("Перенос счётчиков трафика не подтверждён.")
    if result.node_pending:
        lines.append("Часть узлов получит настройки при следующей синхронизации.")
    return "\n".join(lines), subscription_keyboard(
        result.url, token=sessions.client_token(client.email), mode=mode, page=page
    )
