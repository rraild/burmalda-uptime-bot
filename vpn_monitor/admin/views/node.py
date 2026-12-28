from datetime import timedelta
from html import escape

from vpn_monitor.admin.views.common import (
    country_flag,
    format_bytes,
    format_timestamp,
    node_icon,
)
from vpn_monitor.core.formatting import human_duration
from vpn_monitor.panel.models import HistorySample, InboundTraffic, NodeInfo

INBOUNDS_PER_PAGE = 10


def node_text(
    node: NodeInfo, inbounds: tuple[InboundTraffic, ...] | None = None, page: int = 1
) -> str:
    status = "В сети" if node.status == "online" else node.status
    xray = "Работает" if node.xray_state == "running" else node.xray_state
    lines = [
        f"{country_flag(node.name)} <b>{escape(node.name)}</b>",
        f"Статус узла: {node_icon(node)} <b>{escape(status)}</b>",
        f"Xray: <b>{escape(xray or 'неизвестно')}</b>",
        "",
        f"CPU: <b>{node.cpu_pct:.1f}%</b>",
        f"RAM: <b>{node.mem_pct:.1f}%</b>",
        f"Задержка панели: <b>{node.latency_ms} мс</b>",
        f"Uptime: <b>{human_duration_from_seconds(node.uptime_seconds)}</b>",
        "",
        f"Пользователей: <b>{node.client_count}</b>",
        f"Сейчас онлайн: <b>{node.online_count}</b>",
        f"Активных: <b>{node.active_count}</b>",
        f"Отключённых: <b>{node.disabled_count}</b>",
        f"Исчерпали лимит: <b>{node.depleted_count}</b>",
        "",
        f"Сеть ↑ {format_bytes(node.net_up)} · ↓ {format_bytes(node.net_down)}",
        f"Панель: {escape(node.panel_version)} · Xray: {escape(node.xray_version)}",
        f"Последний heartbeat: {format_timestamp(node.last_heartbeat)}",
    ]
    error = node.xray_error or node.last_error
    if error:
        lines.extend(["", f"⚠️ <code>{escape(error[:500])}</code>"])
    lines.extend(["", "<b>Трафик инбаундов</b>"])
    if inbounds is None:
        lines.append("Счётчики временно недоступны.")
    elif not inbounds:
        lines.append("К локации не привязаны инбаунды.")
    else:
        up = sum(inbound.up for inbound in inbounds)
        down = sum(inbound.down for inbound in inbounds)
        lines.extend(
            [
                f"Всего: <b>{format_bytes(up + down)}</b> · "
                f"{_traffic_directions(up, down)}",
                "",
            ]
        )
        start = (page - 1) * INBOUNDS_PER_PAGE
        for inbound in inbounds[start : start + INBOUNDS_PER_PAGE]:
            icon = "🟢" if inbound.enabled else "⚪"
            name = escape(inbound.name[:75])
            protocol = escape(inbound.protocol[:20].upper())
            total = format_bytes(inbound.up + inbound.down)
            lines.append(
                f"{icon} <b>{name}</b> · #{inbound.id} · {protocol}:{inbound.port}"
            )
            lines.append(f"{total} · {_traffic_directions(inbound.up, inbound.down)}")
    return "\n".join(lines)


def history_caption(
    node: NodeInfo,
    cpu: tuple[HistorySample, ...],
    memory: tuple[HistorySample, ...],
    bucket: int,
) -> str:
    points = max(len(cpu), len(memory))
    return (
        f"📈 <b>{escape(node.name)}</b> — CPU и RAM за период, "
        f"точек: {points}, шаг: {bucket} сек."
    )


def _traffic_directions(up: int, down: int) -> str:
    return f"↑ {format_bytes(up)} · ↓ {format_bytes(down)}"


def human_duration_from_seconds(seconds: int) -> str:
    return human_duration(timedelta(seconds=max(0, seconds)))
