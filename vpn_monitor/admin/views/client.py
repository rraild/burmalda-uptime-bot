from datetime import datetime, timezone
from html import escape

from vpn_monitor.admin.views.common import country_flag, format_bytes, format_timestamp
from vpn_monitor.panel_models import (
    ClientDetails,
    ClientNodeUsage,
    ClientPage,
    HwidDevice,
    TrafficStats,
)


def users_text(page: ClientPage, *, search: str = "") -> str:
    title = "Результаты поиска" if search else "Пользователи"
    lines = [f"<b>{title}</b>"]
    if search:
        lines.append(f"Запрос: <code>{escape(search)}</code>")
    lines.append(f"Найдено: <b>{page.filtered}</b>")
    lines.append("")
    if not page.items:
        lines.append("Ничего не найдено.")
    else:
        for item in page.items:
            icon = "🟢" if item.enabled else "🔴"
            used = item.traffic.up + item.traffic.down
            lines.append(f"{icon} <b>{escape(item.email)}</b> — {format_bytes(used)}")
    page_count = max(1, (page.filtered + page.page_size - 1) // page.page_size)
    lines.extend(["", f"Страница {page.page} из {page_count}"])
    return "\n".join(lines)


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


def client_node_usage_text(email: str, nodes: tuple[ClientNodeUsage, ...]) -> str:
    lines = [
        f"<b>Трафик по локациям · {escape(email)}</b>",
        "С момента последнего сброса счётчиков.",
        "",
    ]
    if not nodes:
        lines.append("Панель пока не зарегистрировала трафик по локациям.")
    for node in nodes:
        lines.append(
            f"{country_flag(node.name)} <b>{escape(node.name[:100])}</b> · "
            f"⬇️ {format_bytes(node.down)} · ⬆️ {format_bytes(node.up)} · "
            f"всего {format_bytes(node.up + node.down)}"
        )
    return "\n".join(lines)


def devices_text(email: str, devices: tuple[HwidDevice, ...]) -> str:
    lines = [
        f"<b>Устройства {escape(email)}</b>",
        f"Зарегистрировано: <b>{len(devices)}</b>",
        "",
    ]
    if not devices:
        lines.append("HWID-устройств нет.")
    else:
        lines.append("Выберите устройство:")
    return "\n".join(lines)


def device_text(device: HwidDevice) -> str:
    os_line = " ".join(part for part in (device.device_os, device.os_version) if part)
    last_seen = format_timestamp(device.last_seen, include_seconds=True)
    return "\n".join(
        [
            f"<b>{escape(device.device_model)}</b>",
            escape(os_line or "Неизвестная ОС"),
            "Первое появление: "
            f"{format_timestamp(device.first_seen, include_seconds=True)}",
            f"Последнее появление: {last_seen}",
            escape(device.user_agent or "User-Agent не передан"),
            f"<code>Отпечаток HWID: {escape(device.fingerprint or '—')}</code>",
        ]
    )
