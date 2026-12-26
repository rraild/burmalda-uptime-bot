from pathlib import Path

from vpn_monitor.db import create_db_engine

LEGACY_SAMPLES = (
    """CREATE TABLE samples (
        sampled_at INTEGER NOT NULL,
        node_id INTEGER NOT NULL,
        status_rank INTEGER NOT NULL,
        online_count INTEGER,
        PRIMARY KEY (sampled_at, node_id)
    )""",
    "CREATE INDEX samples_node ON samples(node_id, sampled_at)",
)
LEGACY_PAYMENTS = (
    """CREATE TABLE payments (
        admin_id INTEGER NOT NULL,
        message_id INTEGER NOT NULL,
        email TEXT NOT NULL,
        amount INTEGER NOT NULL CHECK (amount > 0),
        paid_at INTEGER NOT NULL,
        month TEXT NOT NULL,
        PRIMARY KEY (admin_id, message_id)
    )""",
    "CREATE INDEX payments_month ON payments(month)",
    "CREATE INDEX payments_email ON payments(email)",
)
LEGACY_ROTATIONS = """CREATE TABLE rotations (
    old_email TEXT PRIMARY KEY,
    old_sub_id TEXT NOT NULL,
    new_email TEXT UNIQUE NOT NULL,
    new_sub_id TEXT NOT NULL,
    delete_after INTEGER,
    traffic_copied INTEGER NOT NULL DEFAULT 0,
    completed INTEGER NOT NULL DEFAULT 0
)"""
LEGACY_SENT = """CREATE TABLE sent (
    admin_id INTEGER,
    email TEXT,
    expiry_ms INTEGER,
    PRIMARY KEY (admin_id, email, expiry_ms)
)"""


def create_legacy_tables(path: Path, *statements: str) -> None:
    engine = create_db_engine(path)
    with engine.begin() as connection:
        for statement in statements:
            connection.exec_driver_sql(statement)
