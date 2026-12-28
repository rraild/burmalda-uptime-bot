from sqlalchemy import and_, or_, select, update

from vpn_monitor.billing.subscriptions.models import Rotation
from vpn_monitor.db import SubscriptionRotationRecord


class RotationStore:
    def __init__(self, sessions) -> None:
        self._sessions = sessions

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

    def find_rotation(self, email: str) -> Rotation | None:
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

    def insert_rotation(self, rotation: Rotation) -> None:
        with self._sessions() as session, session.begin():
            session.add(
                SubscriptionRotationRecord(
                    old_email=rotation.old_email,
                    old_sub_id=rotation.old_sub_id,
                    new_email=rotation.new_email,
                    new_sub_id=rotation.new_sub_id,
                )
            )

    def schedule_retirement(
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

    def due_rotations(self, now: int) -> list[Rotation]:
        statement = select(SubscriptionRotationRecord).where(
            SubscriptionRotationRecord.completed == 0,
            SubscriptionRotationRecord.delete_after <= now,
        )
        with self._sessions() as session:
            records = session.scalars(statement).all()
        return [self._to_rotation(record) for record in records]

    def mark_completed(self, old_email: str) -> None:
        with self._sessions() as session, session.begin():
            session.execute(
                update(SubscriptionRotationRecord)
                .where(SubscriptionRotationRecord.old_email == old_email)
                .values(completed=1)
            )
