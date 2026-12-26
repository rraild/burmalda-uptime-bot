from html import escape

from vpn_monitor.admin.views.common import country_flag, format_bytes, format_timestamp
from vpn_monitor.panel_models import ClientNodeUsage, HwidDevice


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
