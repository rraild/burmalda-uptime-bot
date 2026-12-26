from pathlib import Path

from sqlalchemy import Engine, Table, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import NullPool


class Base(DeclarativeBase):
    pass


def create_db_engine(path: Path) -> Engine:
    path.parent.mkdir(parents=True, exist_ok=True)
    return create_engine(
        f"sqlite:///{path.as_posix()}",
        connect_args={"check_same_thread": False},
        poolclass=NullPool,
    )


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, expire_on_commit=False)


def init_db(engine: Engine, *tables: Table) -> None:
    # Importing the models registers every table on Base.metadata.
    import vpn_monitor.db.models  # noqa: F401

    Base.metadata.create_all(engine, tables=list(tables) or None)
