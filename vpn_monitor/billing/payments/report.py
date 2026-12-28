from datetime import date

from sqlalchemy import distinct, func, select

from vpn_monitor.billing.payments.models import (
    PAYMENTS_PER_PAGE,
    Payment,
    PaymentReport,
)
from vpn_monitor.db import PaymentRecord


def load_report(
    sessions,
    *,
    month: date | None = None,
    email: str | None = None,
    page: int = 1,
) -> PaymentReport:
    filters = []
    if month is not None:
        filters.append(PaymentRecord.month == month.isoformat())
    elif email is not None:
        filters.append(PaymentRecord.email == email)
    summary = select(
        func.coalesce(func.sum(PaymentRecord.amount), 0),
        func.count(),
        func.count(distinct(PaymentRecord.email)),
    ).where(*filters)
    with sessions() as session, session.begin():
        total, count, clients = session.execute(summary).one()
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
