import asyncio
import logging
from pathlib import Path
from time import time
from typing import Any

from sqlalchemy import and_, or_, select, update

from vpn_monitor.db import (
    SubscriptionRotationRecord,
    create_db_engine,
    create_session_factory,
    init_db,
)
from vpn_monitor.panel_api import ClientNotFound, PanelApiClient, PanelApiError
from vpn_monitor.panel_models import ClientDetails, TrafficStats
from vpn_monitor.subscription_models import (
    EXTERNAL_LINK_FIELDS,
    GRACE_SECONDS,
    ROTATION_FIELDS,
    Rotation,
    Subscription,
    new_identity,
)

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
        self._sessions = create_session_factory(engine)

    @staticmethod
    def _to_rotation(record: SubscriptionRotationRecord) -> Rotation:
        return Rotation(
            record.old_email,
            record.old_sub_id,
            record.new_email,
            record.new_sub_id,
            record.delete_after,
            bool(record.traffic_copied),
        )

    def _find_rotation(self, email: str) -> Rotation | None:
        statement = (
            select(SubscriptionRotationRecord)
            .where(
                or_(
                    SubscriptionRotationRecord.old_email == email,
                    and_(
                        SubscriptionRotationRecord.new_email == email,
                        SubscriptionRotationRecord.completed == 0,
                    ),
                )
            )
            .limit(1)
        )
        with self._sessions() as session:
            record = session.scalar(statement)
            return self._to_rotation(record) if record is not None else None

    def _insert_rotation(self, rotation: Rotation) -> None:
        with self._sessions() as session, session.begin():
            session.add(
                SubscriptionRotationRecord(
                    old_email=rotation.old_email,
                    old_sub_id=rotation.old_sub_id,
                    new_email=rotation.new_email,
                    new_sub_id=rotation.new_sub_id,
                )
            )

    def _schedule_retirement(
        self, old_email: str, delete_after: int, traffic_copied: bool
    ) -> None:
        with self._sessions() as session, session.begin():
            session.execute(
                update(SubscriptionRotationRecord)
                .where(SubscriptionRotationRecord.old_email == old_email)
                .values(
                    delete_after=delete_after,
                    traffic_copied=int(traffic_copied),
                )
            )

    def _due_rotations(self, now: int) -> list[Rotation]:
        statement = select(SubscriptionRotationRecord).where(
            SubscriptionRotationRecord.completed == 0,
            SubscriptionRotationRecord.delete_after <= now,
        )
        with self._sessions() as session:
            records = session.scalars(statement).all()
        return [self._to_rotation(record) for record in records]

    def _mark_completed(self, old_email: str) -> None:
        with self._sessions() as session, session.begin():
            session.execute(
                update(SubscriptionRotationRecord)
                .where(SubscriptionRotationRecord.old_email == old_email)
                .values(completed=1)
            )

    async def create(
        self, email: str, sub_id: str, expiry_time: int, comment: str
    ) -> Subscription:
        api = self._api
        url = await api.get_subscription_url(sub_id)
        inbound_ids = await api.get_inbound_ids()
        async with self._lock:
            client, pending = await self._create_checked(
                {
                    "email": email,
                    "subId": sub_id,
                    "enable": True,
                    "totalGB": 0,
                    "limitHwid": 10,
                    "expiryTime": expiry_time,
                    "flow": "xtls-rprx-vision",
                    "comment": comment,
                },
                inbound_ids,
            )
        return Subscription(client=client, url=url, node_pending=pending)

    async def _create_checked(
        self, fields: dict[str, Any], inbound_ids: tuple[int, ...]
    ) -> tuple[ClientDetails, bool]:
        api = self._api
        # The same email and Sub ID can resume a partial multi-inbound add.
        result = await api.create_client(fields, inbound_ids)
        client = await api.get_client(fields["email"])
        if (
            client.sub_id != fields["subId"]
            or client.expiry_time != fields["expiryTime"]
            or client.enabled != fields.get("enable", True)
            or client.limit_hwid != fields.get("limitHwid", 0)
            or client.total_bytes != fields.get("totalGB", 0)
            or not set(inbound_ids).issubset(client.inbound_ids)
        ):
            raise PanelApiError("3x-ui did not confirm the full subscription settings")
        pending = isinstance(result, dict) and result.get("nodePending") is True
        return client, pending

    async def rotate(self, email: str) -> Subscription:
        api = self._api
        async with self._lock:
            rotation = self._find_rotation(email)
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
                self._insert_rotation(rotation)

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
            client, pending = await self._create_checked(fields, old.inbound_ids)
            links = [
                {key: link[key] for key in EXTERNAL_LINK_FIELDS if key in link}
                for link in payload.get("externalLinks") or []
            ]
            if links:
                await api.set_external_links(client.email, links)

            traffic_copied = await self._copy_traffic(old.email, client.email)
            if old.total_bytes > 0 and not traffic_copied:
                raise PanelApiError("Traffic must be transferred for a metered client")
            delete_after = int(time()) + GRACE_SECONDS
            self._schedule_retirement(rotation.old_email, delete_after, traffic_copied)
            return Subscription(client, url, delete_after, traffic_copied, pending)

    async def _copy_traffic(self, old_email: str, new_email: str) -> bool:
        try:
            initial = await self._api.get_client_traffic(old_email)
            if not initial.up and not initial.down:
                return True
            current = await self._api.get_client_traffic(new_email)
            if current.up < initial.up or current.down < initial.down:
                await self._api.set_client_traffic(
                    new_email,
                    TrafficStats(
                        up=max(current.up, initial.up),
                        down=max(current.down, initial.down),
                    ),
                )
                current = await self._api.get_client_traffic(new_email)
            return current.up >= initial.up and current.down >= initial.down
        except PanelApiError as exc:
            logger.warning("Could not transfer subscription traffic: %s", exc)
            return False

    async def retire_due(self) -> None:
        async with self._lock:
            for rotation in self._due_rotations(int(time())):
                try:
                    await self._retire(rotation)
                except PanelApiError as exc:
                    logger.warning("Could not retire old subscription: %s", exc)

    async def _retire(self, rotation: Rotation) -> None:
        api = self._api
        try:
            old = await api.get_client(rotation.old_email)
        except ClientNotFound:
            old = None
        if old and old.sub_id == rotation.old_sub_id:
            replacement = await api.get_client(rotation.new_email)
            if replacement.sub_id != rotation.new_sub_id or not replacement.inbound_ids:
                raise PanelApiError("Replacement subscription is no longer intact")
            await api.delete_client(old.email)
        self._mark_completed(rotation.old_email)

    async def run_cleanup(self) -> None:
        while True:
            await self.retire_due()
            await asyncio.sleep(30)
