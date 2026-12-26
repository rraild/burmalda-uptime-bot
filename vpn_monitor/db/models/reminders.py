from sqlalchemy import Integer, Text
from sqlalchemy.orm import Mapped, mapped_column

from vpn_monitor.db.base import Base


class SentReminder(Base):
    __tablename__ = "sent"

    admin_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(Text, primary_key=True)
    expiry_ms: Mapped[int] = mapped_column(Integer, primary_key=True)
