from sqlalchemy import Index, Integer
from sqlalchemy.orm import Mapped, mapped_column

from vpn_monitor.db.base import Base


class NodeHistorySample(Base):
    __tablename__ = "samples"

    sampled_at: Mapped[int] = mapped_column(Integer, primary_key=True)
    node_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    status_rank: Mapped[int] = mapped_column(Integer, nullable=False)
    online_count: Mapped[int | None] = mapped_column(Integer, nullable=True)

    __table_args__ = (Index("samples_node", "node_id", "sampled_at"),)
