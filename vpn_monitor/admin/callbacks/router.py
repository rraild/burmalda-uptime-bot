from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery

from vpn_monitor.admin.callbacks.clients import handle_clients
from vpn_monitor.admin.callbacks.devices import handle_devices
from vpn_monitor.admin.callbacks.menu import handle_menu
from vpn_monitor.admin.callbacks.nodes import handle_nodes
from vpn_monitor.admin.callbacks.payments import (
    show_client_payments,
    show_finances,
    show_payment_prompt,
)
from vpn_monitor.admin.deps import AdminDeps


async def dispatch_callback(
    callback: CallbackQuery,
    state: FSMContext,
    deps: AdminDeps,
    data: str,
) -> None:
    message = callback.message
    if message is None or data == "adm:noop":
        return
    if data == "adm:fin" or data.startswith(("adm:fin:", "adm:fchart:")):
        await state.clear()
        await show_finances(message, deps.ledger, data)
        return
    if data.startswith(("adm:ph:", "adm:pd:", "adm:px:")):
        await state.clear()
        await show_client_payments(message, deps.ledger, deps.sessions, data)
        return
    if data.startswith("adm:pay:"):
        await show_payment_prompt(message, state, deps.sessions, data)
        return
    if data == "adm:menu":
        await handle_menu(message, state, deps.api)
        return
    if await handle_nodes(message, data, deps.api, deps.node_history):
        return
    if await handle_clients(callback, state, data, deps):
        return
    await handle_devices(message, state, data, deps)
