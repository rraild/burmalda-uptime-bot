from aiogram.types import Message

from vpn_monitor.admin.deps import AdminDeps
from vpn_monitor.admin.keyboards import client_keyboard
from vpn_monitor.admin.ui import (
    client_card_data,
    edit_message,
    resolve_email,
)
from vpn_monitor.admin.views import client_text


async def show_card(
    message: Message,
    deps: AdminDeps,
    token: str,
    mode: str,
    page: int,
    *,
    prefix: str = "",
) -> None:
    email = resolve_email(deps.sessions, token)
    client, traffic, devices, subscription_url = await client_card_data(deps.api, email)
    await edit_message(
        message,
        prefix + client_text(client, traffic, devices),
        client_keyboard(
            token=token,
            mode=mode,
            page=page,
            has_devices=bool(devices),
            subscription_url=subscription_url,
        ),
    )
