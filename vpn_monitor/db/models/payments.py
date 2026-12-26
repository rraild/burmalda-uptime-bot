from sqlalchemy import CheckConstraint, Index, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column

from vpn_monitor.db.base import Base


class PaymentRecord(Base):
    __tablename__ = "payments"

    admin_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    message_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(Text, nullable=False)
    amount: Mapped[int] = mapped_column(Integer, nullable=False)
    paid_at: Mapped[int] = mapped_column(Integer, nullable=False)
    month: Mapped[str] = mapped_column(Text, nullable=False)

    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_payments_amount_positive"),
        Index("payments_month", "month"),
        Index("payments_email", "email"),
    )
