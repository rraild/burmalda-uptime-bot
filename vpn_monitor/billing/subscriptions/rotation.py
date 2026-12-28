from vpn_monitor.billing.subscriptions.create import create_checked
from vpn_monitor.billing.subscriptions.models import (
    EXTERNAL_LINK_FIELDS,
    GRACE_SECONDS,
    ROTATION_FIELDS,
    Rotation,
    Subscription,
    new_identity,
)
from vpn_monitor.billing.subscriptions.store import RotationStore
from vpn_monitor.billing.subscriptions.traffic import copy_traffic
from vpn_monitor.panel import PanelApiClient, PanelApiError
from vpn_monitor.panel.models import ClientDetails


async def rotate_subscription(
    api: PanelApiClient, store: RotationStore, email: str, now: int
) -> Subscription:
    rotation = store.find_rotation(email)
    if rotation is not None:
        if rotation.delete_after is not None:
            client = await api.get_client(rotation.new_email)
            if client.sub_id != rotation.new_sub_id:
                raise PanelApiError("The replacement subscription changed")
            url = await api.get_subscription_url(client.sub_id)
            return Subscription(
                client,
                url,
                rotation.delete_after,
                bool(rotation.traffic_copied),
            )
    else:
        old = await api.get_client(email)
        if not old.sub_id or not old.inbound_ids:
            raise PanelApiError("The source client needs a Sub ID and inbounds")
        rotation = Rotation(email, old.sub_id, *new_identity())
        store.insert_rotation(rotation)

    payload = await api.get_client_payload(rotation.old_email)
    old = ClientDetails.from_payload(payload)
    if old.sub_id != rotation.old_sub_id or not old.inbound_ids:
        raise PanelApiError("The source subscription changed during rotation")
    url = await api.get_subscription_url(rotation.new_sub_id)
    source = payload["client"]
    fields = {key: source[key] for key in ROTATION_FIELDS if key in source}
    fields.update(
        email=rotation.new_email,
        subId=rotation.new_sub_id,
        expiryTime=old.expiry_time,
    )
    client, pending = await create_checked(api, fields, old.inbound_ids)
    links = [
        {key: link[key] for key in EXTERNAL_LINK_FIELDS if key in link}
        for link in payload.get("externalLinks") or []
    ]
    if links:
        await api.set_external_links(client.email, links)

    traffic_copied = await copy_traffic(api, old.email, client.email)
    if old.total_bytes > 0 and not traffic_copied:
        raise PanelApiError("Traffic must be transferred for a metered client")
    delete_after = now + GRACE_SECONDS
    store.schedule_retirement(rotation.old_email, delete_after, traffic_copied)
    return Subscription(client, url, delete_after, traffic_copied, pending)
