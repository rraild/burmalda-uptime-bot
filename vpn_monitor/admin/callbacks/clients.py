import logging
import math
from html import escape

from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from vpn_monitor.admin.deps import AdminDeps
from vpn_monitor.admin.fsm import AdminSearch
from vpn_monitor.admin.keyboards import (
    cancel_input_keyboard,
    cancel_search_keyboard,
    client_keyboard,
    client_node_usage_keyboard,
    confirm_keyboard,
    confirm_unlimited_keyboard,
    expiry_keyboard,
    users_keyboard,
)
from vpn_monitor.admin.ui import (
    client_card_data,
    edit_message,
    parse_context,
    positive_int,
    resolve_email,
    set_client_state,
    subscription_result,
)
from vpn_monitor.admin.views import client_node_usage_text, client_text, users_text
from vpn_monitor.panel import PanelApiError

logger = logging.getLogger(__name__)


async def handle_clients(
    callback: CallbackQuery,
    state: FSMContext,
    data: str,
    deps: AdminDeps,
) -> bool:
    message = callback.message
    if message is None:
        return False
    api = deps.api
    sessions = deps.sessions

    if data.startswith("adm:ct:"):
        await _show_node_usage(message, state, data, deps)
        return True
    if data == "adm:new":
        await state.clear()
        await state.set_state(AdminSearch.waiting_for_new_expiry)
        await edit_message(
            message,
            "<b>Новая подписка</b>\n\nВведите дату окончания в формате "
            "<code>ДД.ММ.ГГ</code> или <code>-1</code> для бессрочной подписки.",
            cancel_search_keyboard(),
        )
        return True
    if data == "adm:find":
        await state.set_state(AdminSearch.waiting_for_query)
        await edit_message(
            message,
            "<b>Поиск пользователя</b>\n\n"
            "Пришлите email, Sub ID, UUID или полную ссылку подписки.",
            cancel_search_keyboard(),
        )
        return True
    if data.startswith("adm:u:"):
        page_number = positive_int(data.removeprefix("adm:u:"))
        page = await api.get_clients_page(page=page_number, page_size=deps.page_size)
        await edit_message(
            message,
            users_text(page),
            users_keyboard(page, sessions, mode="u"),
        )
        return True
    if data.startswith("adm:s:"):
        page_number = positive_int(data.removeprefix("adm:s:"))
        query = sessions.for_user(callback.from_user.id).search_query
        if not query:
            raise ValueError("search session expired")
        page = await api.get_clients_page(
            page=page_number,
            page_size=deps.page_size,
            search=query,
        )
        await edit_message(
            message,
            users_text(page, search=query),
            users_keyboard(page, sessions, mode="s"),
        )
        return True
    if data.startswith("adm:t:"):
        token, mode, page = parse_context(data, "adm:t:")
        email = resolve_email(sessions, token)
        await set_client_state(
            state,
            AdminSearch.waiting_for_traffic_limit,
            token=token,
            mode=mode,
            page=page,
        )
        await edit_message(
            message,
            f"<b>Лимит трафика для {escape(email)}</b>\n\n"
            "Пришлите новый лимит в ГиБ. Можно использовать дробное число "
            "(например <code>25.5</code>).\n"
            "Для безлимита пришлите <code>-1</code>.",
            cancel_input_keyboard(token=token, mode=mode, page=page),
        )
        return True
    if data.startswith("adm:eiy:"):
        token, mode, page = parse_context(data, "adm:eiy:")
        email = resolve_email(sessions, token)
        await api.update_client_fields(email, expiryTime=0)
        await state.clear()
        client, traffic, devices, subscription_url = await client_card_data(api, email)
        await edit_message(
            message,
            "✅ Подписка сделана бессрочной.\n\n"
            f"{client_text(client, traffic, devices)}",
            client_keyboard(
                token=token,
                mode=mode,
                page=page,
                has_devices=bool(devices),
                subscription_url=subscription_url,
            ),
        )
        return True
    if data.startswith("adm:ei:"):
        token, mode, page = parse_context(data, "adm:ei:")
        email = resolve_email(sessions, token)
        await state.clear()
        await edit_message(
            message,
            f"<b>Сделать подписку {escape(email)} бессрочной?</b>\n\n"
            "Текущая дата окончания будет удалена.",
            confirm_unlimited_keyboard(token=token, mode=mode, page=page),
        )
        return True
    if data.startswith("adm:ed:"):
        token, mode, page = parse_context(data, "adm:ed:")
        email = resolve_email(sessions, token)
        await set_client_state(
            state,
            AdminSearch.waiting_for_expiry_date,
            token=token,
            mode=mode,
            page=page,
        )
        await edit_message(
            message,
            f"<b>Новая дата окончания для {escape(email)}</b>\n\n"
            "Пришлите дату в формате <code>ДД.ММ.ГГ</code>, например "
            "<code>16.09.26</code>. Подписка будет действовать до конца "
            "указанного дня.",
            cancel_input_keyboard(token=token, mode=mode, page=page),
        )
        return True
    if data.startswith("adm:ea:"):
        token, mode, page = parse_context(data, "adm:ea:")
        email = resolve_email(sessions, token)
        await set_client_state(
            state,
            AdminSearch.waiting_for_expiry_days,
            token=token,
            mode=mode,
            page=page,
        )
        await edit_message(
            message,
            f"<b>Изменить срок для {escape(email)}</b>\n\n"
            "Пришлите целое число: <code>30</code>, чтобы добавить 30 дней, "
            "или <code>-7</code>, чтобы убрать 7 дней.",
            cancel_input_keyboard(token=token, mode=mode, page=page),
        )
        return True
    if data.startswith("adm:e:"):
        token, mode, page = parse_context(data, "adm:e:")
        email = resolve_email(sessions, token)
        await state.clear()
        await edit_message(
            message,
            f"<b>Срок подписки {escape(email)}</b>\n\nВыберите действие:",
            expiry_keyboard(token=token, mode=mode, page=page),
        )
        return True
    if data.startswith("adm:c:"):
        token, mode, page = parse_context(data, "adm:c:")
        email = resolve_email(sessions, token)
        await state.clear()
        client, traffic, devices, subscription_url = await client_card_data(api, email)
        await edit_message(
            message,
            client_text(client, traffic, devices),
            client_keyboard(
                token=token,
                mode=mode,
                page=page,
                has_devices=bool(devices),
                subscription_url=subscription_url,
            ),
        )
        return True
    if data.startswith(("adm:rotate:", "adm:rotateyes:")):
        action = data.split(":", 2)[1]
        token, mode, page = parse_context(data, f"adm:{action}:")
        email = resolve_email(sessions, token)
        await state.clear()
        if action == "rotate":
            await edit_message(
                message,
                f"<b>Обновить подписку {escape(email)}?</b>\n\n"
                "У новой ссылки будут новые ключи подключения. "
                "Старая будет удалена через 24 часа. "
                "Дата окончания сохранится.",
                confirm_keyboard(
                    "Создать новую ссылку",
                    confirm=f"adm:rotateyes:{token}:{mode}:{page}",
                    cancel=f"adm:c:{token}:{mode}:{page}",
                ),
            )
            return True
        result = await deps.subscriptions.rotate(email)
        text, keyboard = subscription_result(result, sessions, mode, page)
        await edit_message(message, text, keyboard)
        return True
    return False


async def _show_node_usage(
    message: Message,
    state: FSMContext,
    data: str,
    deps: AdminDeps,
) -> None:
    await state.clear()
    token, mode, page, *usage_page = data.removeprefix("adm:ct:").split(":")
    context = f"{token}:{mode}:{page}"
    parse_context(context, "")
    email = resolve_email(deps.sessions, token)
    selected = positive_int(usage_page[0]) if usage_page else 1
    try:
        nodes = await deps.api.get_client_node_usage(email)
    except PanelApiError as exc:
        logger.warning("Cannot load per-node client usage: %s", exc)
        await edit_message(
            message,
            "⚠️ Не удалось получить трафик по локациям.",
            client_node_usage_keyboard(context, selected, 1),
        )
        return
    nodes_per_page = 20
    page_count = max(1, math.ceil(len(nodes) / nodes_per_page))
    selected = min(selected, page_count)
    start = (selected - 1) * nodes_per_page
    await edit_message(
        message,
        client_node_usage_text(email, nodes[start : start + nodes_per_page]),
        client_node_usage_keyboard(context, selected, page_count),
    )
