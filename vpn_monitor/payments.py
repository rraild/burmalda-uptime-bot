import re
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

from sqlalchemy import delete, distinct, func, select
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from vpn_monitor.db import (
    PaymentRecord,
    create_db_engine,
    create_session_factory,
    init_db,
)
from vpn_monitor.formatting import MSK

PAYMENTS_PER_PAGE = 5


@dataclass(frozen=True, slots=True)
class Payment:
    email: str
    amount: int
    paid_at: int
    admin_id: int
    message_id: int


@dataclass(frozen=True, slots=True)
class PaymentReport:
    total: int
    count: int
    clients: int
    recent: tuple[Payment, ...]
    page: int
    page_count: int


def month_start(moment: datetime) -> date:
    local = moment.astimezone(MSK)
    return date(local.year, local.month, 1)


def shift_month(month: date, offset: int) -> date:
    year, index = divmod(month.year * 12 + month.month - 1 + offset, 12)
    return date(year, index + 1, 1)


def parse_payment(value: str) -> int:
    value = value.strip().replace(",", ".")
    if not re.fullmatch(r"[0-9]{1,9}(?:\.[0-9]{1,2})?", value):
        raise ValueError("Введите сумму в рублях, например 500 или 499,90.")
    rubles, _, fraction = value.partition(".")
    amount = int(rubles) * 100 + int(fraction.ljust(2, "0"))
    if amount == 0:
        raise ValueError("Сумма оплаты должна быть больше нуля.")
    return amount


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
        filters = []
        if month is not None:
            filters.append(PaymentRecord.month == month.isoformat())
        elif email is not None:
            filters.append(PaymentRecord.email == email)

        summary_statement = select(
            func.coalesce(func.sum(PaymentRecord.amount), 0),
            func.count(),
            func.count(distinct(PaymentRecord.email)),
        ).where(*filters)
        with self._sessions() as session, session.begin():
            total, count, clients = session.execute(summary_statement).one()
            page_count = max(1, (count + PAYMENTS_PER_PAGE - 1) // PAYMENTS_PER_PAGE)
            page = min(max(1, page), page_count)
            recent_statement = (
                select(
                    PaymentRecord.email,
                    PaymentRecord.amount,
                    PaymentRecord.paid_at,
                    PaymentRecord.admin_id,
                    PaymentRecord.message_id,
                )
                .where(*filters)
                .order_by(
                    PaymentRecord.paid_at.desc(),
                    PaymentRecord.message_id.desc(),
                    PaymentRecord.admin_id.desc(),
                )
                .limit(PAYMENTS_PER_PAGE)
                .offset((page - 1) * PAYMENTS_PER_PAGE)
            )
            recent = session.execute(recent_statement).all()
        return PaymentReport(
            total,
            count,
            clients,
            tuple(Payment(*row) for row in recent),
            page,
            page_count,
        )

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
