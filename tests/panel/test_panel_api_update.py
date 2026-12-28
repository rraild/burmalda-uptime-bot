import unittest

from vpn_monitor.panel import PanelApiClient, PanelApiError
from vpn_monitor.panel.models import HistorySample


class PanelClientApiTests(unittest.IsolatedAsyncioTestCase):
    async def test_history_falls_back_and_caches_supported_bucket(self) -> None:
        class FakePanelApi(PanelApiClient):
            async def get_node_history(
                self,
                node_id: int,
                metric: str,
                *,
                bucket: int = 300,
            ) -> tuple[HistorySample, ...]:
                self.calls.append((metric, bucket))
                if bucket == 360:
                    raise PanelApiError("invalid bucket (unsupported bucket)")
                return (HistorySample(timestamp=1_700_000_000, value=12.5),)

        api = object.__new__(FakePanelApi)
        api._history_bucket = None
        api.calls = []
        cpu, memory, bucket = await api.get_node_load_history(1)
        self.assertEqual(api.calls[:2], [("cpu", 360), ("mem", 360)])
        self.assertEqual(bucket, 180)
        self.assertEqual(len(cpu), 1)
        self.assertEqual(len(memory), 1)
        self.assertEqual(api._history_bucket, 180)

    async def test_client_update_preserves_unmodified_fields(self) -> None:
        class FakePanelApi(PanelApiClient):
            async def _request(
                self,
                method: str,
                path: str,
                *,
                params: dict[str, str | int] | None = None,
                json_body: object = None,
            ) -> object:
                if method == "GET":
                    return {
                        "client": {
                            "id": 42,
                            "email": "alice@example.com",
                            "uuid": "keep-me",
                            "flow": "xtls-rprx-vision",
                            "totalGB": 10,
                        },
                        "tunnelAllowedIPs": {"7": "10.0.0.2/32, fd00::2/128"},
                    }
                self.updated = json_body
                return None

        api = object.__new__(FakePanelApi)
        api.updated = None
        await api.update_client_fields("alice@example.com", totalGB=20)
        self.assertEqual(api.updated["totalGB"], 20)
        self.assertEqual(api.updated["uuid"], "keep-me")
        self.assertEqual(api.updated["id"], "keep-me")
        self.assertEqual(api.updated["flow"], "xtls-rprx-vision")
        self.assertEqual(
            api.updated["allowedIPsByInbound"]["7"],
            ["10.0.0.2/32", "fd00::2/128"],
        )

    async def test_subscription_url_uses_panel_sub_uri(self) -> None:
        class FakePanelApi(PanelApiClient):
            async def _request(
                self,
                method: str,
                path: str,
                *,
                params: dict[str, str | int] | None = None,
                json_body: object = None,
            ) -> object:
                return {"subURI": "https://sub.example.com/custom/"}

        api = object.__new__(FakePanelApi)
        url = await api.get_subscription_url("abcd1234")
        self.assertEqual(url, "https://sub.example.com/custom/abcd1234")
