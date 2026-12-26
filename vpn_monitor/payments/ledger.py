from datetime import date, datetime
from pathlib import Path

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from vpn_monitor.db import (
    PaymentRecord,
    create_db_engine,
    create_session_factory,
    init_db,
)
from vpn_monitor.payments.models import (
    Payment,
    PaymentReport,
    month_start,
    shift_month,
)
from vpn_monitor.payments.report import load_report


class PaymentLedger:
    def __init__(self, path: Path) -> None:
        engine = create_db_engine(path)
        init_db(engine, PaymentRecord.__table__)
        self._sessions = create_session_factory(engine)

    def record(
        self,
        email: str,
        amount: int,
        paid_at: datetime,
        *,
        admin_id: int,
        message_id: int,
    ) -> None:
        statement = (
            sqlite_insert(PaymentRecord)
            .values(
                admin_id=admin_id,
                message_id=message_id,
                email=email,
                amount=amount,
                paid_at=int(paid_at.timestamp()),
                month=month_start(paid_at).isoformat(),
            )
            .on_conflict_do_nothing(index_elements=["admin_id", "message_id"])
        )
        with self._sessions() as session, session.begin():
            session.execute(statement)

    def report(
        self, *, month: date | None = None, email: str | None = None, page: int = 1
    ) -> PaymentReport:
        return load_report(self._sessions, month=month, email=email, page=page)

    def get(self, email: str, admin_id: int, message_id: int) -> Payment | None:
        statement = select(PaymentRecord).where(
            PaymentRecord.email == email,
            PaymentRecord.admin_id == admin_id,
            PaymentRecord.message_id == message_id,
        )
        with self._sessions() as session:
            record = session.scalar(statement)
        if record is None:
            return None
        return Payment(
            record.email,
            record.amount,
            record.paid_at,
            record.admin_id,
            record.message_id,
        )

    def delete(self, email: str, admin_id: int, message_id: int) -> bool:
        statement = delete(PaymentRecord).where(
            PaymentRecord.email == email,
            PaymentRecord.admin_id == admin_id,
            PaymentRecord.message_id == message_id,
        )
        with self._sessions() as session, session.begin():
            result = session.execute(statement)
        return result.rowcount == 1

    def monthly_totals(self, end: date) -> list[tuple[date, int]]:
        months = [shift_month(end, offset) for offset in range(-11, 1)]
        statement = (
            select(PaymentRecord.month, func.sum(PaymentRecord.amount))
            .where(PaymentRecord.month.between(months[0].isoformat(), end.isoformat()))
            .group_by(PaymentRecord.month)
        )
        with self._sessions() as session:
            totals = dict(session.execute(statement).all())
        return [(month, totals.get(month.isoformat(), 0)) for month in months]
