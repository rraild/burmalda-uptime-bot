from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery

from vpn_monitor.admin.callbacks.client_actions import (
    apply_unlimited,
    rotate_client,
    show_rotate_confirmation,
)
from vpn_monitor.admin.callbacks.client_expiry_prompts import (
    confirm_unlimited,
    prompt_expiry_date,
    prompt_expiry_days,
    show_expiry_menu,
)
from vpn_monitor.admin.callbacks.client_prompts import (
    show_new_subscription,
    show_search_prompt,
    show_traffic_limit_prompt,
)
from vpn_monitor.admin.callbacks.client_shared import show_card
from vpn_monitor.admin.callbacks.client_views import (
    show_node_usage,
    show_search_results,
    show_users,
)
from vpn_monitor.admin.deps import AdminDeps
from vpn_monitor.admin.ui import parse_context


async def handle_clients(
    callback: CallbackQuery,
    state: FSMContext,
    data: str,
    deps: AdminDeps,
) -> bool:
    message = callback.message
    if message is None:
        return False
    if data.startswith("adm:ct:"):
        await show_node_usage(message, state, data, deps)
        return True
    if data == "adm:new":
        await show_new_subscription(message, state)
        return True
    if data == "adm:find":
        await show_search_prompt(message, state)
        return True
    if data.startswith("adm:u:"):
        await show_users(message, data, deps)
        return True
    if data.startswith("adm:s:"):
        await show_search_results(message, callback, data, deps)
        return True
    if data.startswith("adm:t:"):
        await show_traffic_limit_prompt(message, state, data, deps)
        return True
    if data.startswith("adm:eiy:"):
        await apply_unlimited(message, state, data, deps)
        return True
    if data.startswith("adm:ei:"):
        await confirm_unlimited(message, state, data, deps)
        return True
    if data.startswith("adm:ed:"):
        await prompt_expiry_date(message, state, data, deps)
        return True
    if data.startswith("adm:ea:"):
        await prompt_expiry_days(message, state, data, deps)
        return True
    if data.startswith("adm:e:"):
        await show_expiry_menu(message, state, data, deps)
        return True
    if data.startswith("adm:c:"):
        token, mode, page = parse_context(data, "adm:c:")
        await state.clear()
        await show_card(message, deps, token, mode, page)
        return True
    if data.startswith("adm:rotate:"):
        await show_rotate_confirmation(message, state, data, deps)
        return True
    if data.startswith("adm:rotateyes:"):
        await rotate_client(message, state, data, deps)
        return True
    return False
