from html import escape

from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from vpn_monitor.admin.deps import AdminDeps
from vpn_monitor.admin.keyboards import (
    confirm_keyboard,
    device_keyboard,
    devices_keyboard,
)
from vpn_monitor.admin.ui import (
    edit_message,
    parse_context,
    positive_int,
    resolve_email,
)
from vpn_monitor.admin.views import device_text, devices_text


async def handle_devices(
    message: Message,
    state: FSMContext,
    data: str,
    deps: AdminDeps,
) -> bool:
    api = deps.api
    sessions = deps.sessions
    if data.startswith("adm:h:"):
        token, mode, page = parse_context(data, "adm:h:")
        email = resolve_email(sessions, token)
        devices = await api.get_hwids(email)
        await edit_message(
            message,
            devices_text(email, devices),
            devices_keyboard(
                devices,
                token=token,
                mode=mode,
                page=page,
            ),
        )
        return True
    if data.startswith(("adm:d:", "adm:hwdel:", "adm:hwyes:")):
        _, action, token, raw_device_id, mode, raw_page = data.split(":")
        if mode not in {"u", "s"}:
            raise ValueError("invalid device callback")
        device_id = positive_int(raw_device_id)
        page = positive_int(raw_page)
        email = resolve_email(sessions, token)
        devices = await api.get_hwids(email)
        device = next((item for item in devices if item.id == device_id), None)
        if action == "hwyes":
            if device is not None:
                await api.delete_hwid(email, device_id)
                devices = await api.get_hwids(email)
            await edit_message(
                message,
                "✅ Устройство удалено.\n\n" + devices_text(email, devices),
                devices_keyboard(devices, token=token, mode=mode, page=page),
            )
            return True
        if device is None:
            raise ValueError("HWID device no longer exists")
        if action == "hwdel":
            context = f"{token}:{device_id}:{mode}:{page}"
            await edit_message(
                message,
                f"Удалить <b>{escape(device.device_model)}</b> у {escape(email)}?",
                confirm_keyboard(
                    "Удалить устройство",
                    confirm=f"adm:hwyes:{context}",
                    cancel=f"adm:d:{context}",
                ),
            )
            return True
        await edit_message(
            message,
            device_text(device),
            device_keyboard(token=token, mode=mode, page=page, device_id=device_id),
        )
        return True
    return False
