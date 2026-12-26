from sqlalchemy import Integer, Text
from sqlalchemy.orm import Mapped, mapped_column

from vpn_monitor.db.base import Base


class SubscriptionRotationRecord(Base):
    __tablename__ = "rotations"

    old_email: Mapped[str] = mapped_column(Text, primary_key=True)
    old_sub_id: Mapped[str] = mapped_column(Text, nullable=False)
    new_email: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    new_sub_id: Mapped[str] = mapped_column(Text, nullable=False)
    delete_after: Mapped[int | None] = mapped_column(Integer, nullable=True)
    traffic_copied: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    completed: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
