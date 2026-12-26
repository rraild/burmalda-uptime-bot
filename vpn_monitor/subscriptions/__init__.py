import asyncio
import logging
from pathlib import Path
from time import time

from vpn_monitor.db import (
    SubscriptionRotationRecord,
    create_db_engine,
    create_session_factory,
    init_db,
)
from vpn_monitor.panel_api import PanelApiClient, PanelApiError
from vpn_monitor.subscriptions.create import create_checked, create_fields
from vpn_monitor.subscriptions.models import (
    EXTERNAL_LINK_FIELDS,
    GRACE_SECONDS,
    ROTATION_FIELDS,
    Rotation,
    Subscription,
    new_identity,
)
from vpn_monitor.subscriptions.retirement import retire_rotation
from vpn_monitor.subscriptions.rotation import rotate_subscription
from vpn_monitor.subscriptions.store import RotationStore

logger = logging.getLogger(__name__)

__all__ = [
    "EXTERNAL_LINK_FIELDS",
    "GRACE_SECONDS",
    "ROTATION_FIELDS",
    "Rotation",
    "Subscription",
    "SubscriptionService",
    "new_identity",
]


class SubscriptionService:
    def __init__(self, api: PanelApiClient, database: Path) -> None:
        self._api = api
        self._lock = asyncio.Lock()
        engine = create_db_engine(database)
        init_db(engine, SubscriptionRotationRecord.__table__)
        self._store = RotationStore(create_session_factory(engine))

    async def create(
        self, email: str, sub_id: str, expiry_time: int, comment: str
    ) -> Subscription:
        url = await self._api.get_subscription_url(sub_id)
        inbound_ids = await self._api.get_inbound_ids()
        fields = create_fields(email, sub_id, expiry_time, comment)
        async with self._lock:
            client, pending = await create_checked(self._api, fields, inbound_ids)
        return Subscription(client=client, url=url, node_pending=pending)

    async def rotate(self, email: str) -> Subscription:
        async with self._lock:
            return await rotate_subscription(self._api, self._store, email, int(time()))

    async def retire_due(self) -> None:
        async with self._lock:
            for rotation in self._store.due_rotations(int(time())):
                try:
                    await retire_rotation(self._api, self._store, rotation)
                except PanelApiError as exc:
                    logger.warning("Could not retire old subscription: %s", exc)

    async def run_cleanup(self) -> None:
        while True:
            await self.retire_due()
            await asyncio.sleep(30)
