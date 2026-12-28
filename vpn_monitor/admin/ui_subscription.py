from datetime import datetime
from html import escape

from aiogram.types import InlineKeyboardMarkup

from vpn_monitor.admin.keyboards import subscription_keyboard
from vpn_monitor.admin.sessions import AdminSessions
from vpn_monitor.billing.subscriptions.models import Subscription
from vpn_monitor.core.formatting import MSK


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
