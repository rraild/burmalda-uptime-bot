from vpn_monitor.billing.subscriptions.models import Rotation
from vpn_monitor.billing.subscriptions.store import RotationStore
from vpn_monitor.panel import ClientNotFound, PanelApiClient, PanelApiError


async def retire_rotation(
    api: PanelApiClient, store: RotationStore, rotation: Rotation
) -> None:
    try:
        old = await api.get_client(rotation.old_email)
    except ClientNotFound:
        old = None
    if old and old.sub_id == rotation.old_sub_id:
        replacement = await api.get_client(rotation.new_email)
        if replacement.sub_id != rotation.new_sub_id or not replacement.inbound_ids:
            raise PanelApiError("Replacement subscription is no longer intact")
        await api.delete_client(old.email)
    store.mark_completed(rotation.old_email)
