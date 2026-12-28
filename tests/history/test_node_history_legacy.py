import unittest
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from vpn_monitor.core.formatting import MSK
from vpn_monitor.core.models import ServerStatus
from vpn_monitor.db import NodeHistorySample, create_db_engine
from vpn_monitor.monitor.history import UPTIME_PERIODS, NodeHistory


class LegacyOnlineHistoryTests(unittest.TestCase):
    def test_legacy_online_without_ru_verdict_is_visible(self) -> None:
        now = datetime(2026, 11, 24, 12, tzinfo=MSK)
        end = int(now.timestamp())
        with TemporaryDirectory() as directory:
            path = Path(directory) / "history.sqlite3"
            history = NodeHistory(path)
            engine = create_db_engine(path)
            with engine.begin() as connection:
                connection.execute(
                    NodeHistorySample.__table__.insert(),
                    [
                        {
                            "sampled_at": end - 180,
                            "node_id": 1,
                            "status_rank": 0,
                            "online_count": 0,
                        },  # Online by panel, no RU verdict.
                        {
                            "sampled_at": end - 160,
                            "node_id": 1,
                            "status_rank": 0,
                            "online_count": None,
                        },  # No observation that cycle.
                        {
                            "sampled_at": end - 60,
                            "node_id": 1,
                            "status_rank": 0,
                            "online_count": 4,
                        },
                        {
                            "sampled_at": end - 30,
                            "node_id": 1,
                            "status_rank": 1,
                            "online_count": 6,
                        },  # Confirmed online takes priority.
                    ],
                )
            engine.dispose()
            self.assertEqual(
                history.uptime(now, UPTIME_PERIODS["1h"])[1][-3:],
                [None, ServerStatus.ONLINE_UNCHECKED, ServerStatus.ONLINE],
            )
