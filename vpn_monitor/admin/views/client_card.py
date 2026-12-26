from datetime import datetime, timezone
from html import escape

from vpn_monitor.admin.views.common import format_bytes, format_timestamp
from vpn_monitor.panel_models import ClientDetails, HwidDevice, TrafficStats


def client_text(
    client: ClientDetails,
    traffic: TrafficStats,
    devices: tuple[HwidDevice, ...],
) -> str:
    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    expired = 0 < client.expiry_time <= now_ms
    used = traffic.up + traffic.down
    depleted = client.total_bytes > 0 and used >= client.total_bytes
    if not client.enabled:
        status = "🔴 Отключён"
    elif expired:
        status = "🔴 Срок истёк"
    elif depleted:
        status = "🟠 Лимит исчерпан"
    else:
        status = "🟢 Активен"

    quota = format_bytes(client.total_bytes) if client.total_bytes else "Безлимит"
    remaining = (
        format_bytes(max(0, client.total_bytes - used))
        if client.total_bytes
        else "Безлимит"
    )
    lines = [
        f"<b>Пользователь {escape(client.email)}</b>",
        status,
        "",
        f"⬆️ Вкачано: <b>{format_bytes(traffic.up)}</b>",
        f"⬇️ Выкачано: <b>{format_bytes(traffic.down)}</b>",
        f"📦 Использовано: <b>{format_bytes(used)}</b>",
        f"Лимит: <b>{quota}</b> · осталось: <b>{remaining}</b>",
        f"Срок действия: <b>{format_timestamp(client.expiry_time)}</b>",
        f"Последний онлайн: <b>{format_timestamp(traffic.last_online)}</b>",
        "",
        f"Sub ID: <code>{escape(client.sub_id or '—')}</code>",
        f"UUID: <code>{escape(client.uuid or '—')}</code>",
        f"Локаций/inbound: <b>{len(client.inbound_ids)}</b>",
        f"Лимит IP: <b>{client.limit_ip or '∞'}</b>",
        f"Лимит HWID: <b>{client.limit_hwid or '∞'}</b>",
        f"Зарегистрировано устройств: <b>{len(devices)}</b>",
    ]
    if client.group:
        lines.append(f"Группа: <b>{escape(client.group)}</b>")
    if client.comment:
        lines.append(f"Комментарий: {escape(client.comment)}")
    return "\n".join(lines)
