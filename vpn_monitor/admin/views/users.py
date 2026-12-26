from html import escape

from vpn_monitor.admin.views.common import format_bytes
from vpn_monitor.panel_models import ClientPage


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
