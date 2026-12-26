from html import escape

from vpn_monitor.admin.views.common import country_flag, format_bytes, node_icon
from vpn_monitor.panel_models import NodeInfo, PanelOverview


def overview_text(overview: PanelOverview) -> str:
    total_traffic = overview.upload_bytes + overview.download_bytes
    return "\n".join(
        [
            "<b>Админ-панель 3x-ui</b>",
            "",
            f"👥 Всего пользователей: <b>{overview.total_clients}</b>",
            f"🟢 Активных: <b>{overview.active_clients}</b>",
            f"⚡ Сейчас онлайн: <b>{overview.online_clients}</b>",
            f"⛔ Отключённых: <b>{overview.disabled_clients}</b>",
            f"🪫 Исчерпали лимит: <b>{overview.depleted_clients}</b>",
            "",
            f"⬆️ Вкачано: <b>{format_bytes(overview.upload_bytes)}</b>",
            f"⬇️ Выкачано: <b>{format_bytes(overview.download_bytes)}</b>",
            f"📦 Всего трафика: <b>{format_bytes(total_traffic)}</b>",
        ]
    )


def locations_text(nodes: tuple[NodeInfo, ...]) -> str:
    lines = ["<b>Статистика локаций</b>", ""]
    if not nodes:
        lines.append("В панели нет подключённых узлов.")
        return "\n".join(lines)
    for node in nodes:
        lines.extend(
            [
                f"{country_flag(node.name)} <b>{escape(node.name)}</b> "
                f"{node_icon(node)}",
                f"CPU {node.cpu_pct:.1f}% · RAM {node.mem_pct:.1f}% · "
                f"онлайн {node.online_count}/{node.client_count}",
                "",
            ]
        )
    return "\n".join(lines).rstrip()
