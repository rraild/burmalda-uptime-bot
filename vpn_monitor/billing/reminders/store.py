from sqlalchemy import delete, select
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from vpn_monitor.db import SentReminder


class ReminderStore:
    def __init__(self, sessions) -> None:
        self._sessions = sessions

    def recent_sent(self, now_ms: int, retention_ms: int) -> set[tuple[int, str, int]]:
        with self._sessions() as session, session.begin():
            session.execute(
                delete(SentReminder).where(
                    SentReminder.expiry_ms < now_ms - retention_ms
                )
            )
            rows = session.execute(
                select(
                    SentReminder.admin_id,
                    SentReminder.email,
                    SentReminder.expiry_ms,
                ).where(SentReminder.expiry_ms >= now_ms)
            ).all()
        return set(rows)

    def mark_sent(self, admin_id: int, email: str, expiry_ms: int) -> None:
        statement = (
            sqlite_insert(SentReminder)
            .values(admin_id=admin_id, email=email, expiry_ms=expiry_ms)
            .on_conflict_do_nothing(index_elements=["admin_id", "email", "expiry_ms"])
        )
        with self._sessions() as session, session.begin():
            session.execute(statement)
