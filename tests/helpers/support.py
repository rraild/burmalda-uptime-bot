from vpn_monitor.panel.models import NodeInfo


def client_page_payload() -> dict:
    return {
        "filtered": 1,
        "items": [
            {
                "email": "alice@example.com",
                "enable": True,
                "expiryTime": 0,
                "inboundIds": [3, 5],
                "limitHwid": 2,
                "limitIp": 1,
                "subId": "abcd1234",
                "totalGB": 10_737_418_240,
                "traffic": {"up": 1024, "down": 4096},
            }
        ],
        "page": 1,
        "pageSize": 8,
        "summary": {
            "active": 1,
            "deactiveCount": 0,
            "depletedCount": 0,
            "onlineCount": 1,
        },
        "total": 1,
    }


def node() -> NodeInfo:
    return NodeInfo(
        id=7,
        name="DE-02",
        remark="Germany",
        status="online",
        enabled=True,
        cpu_pct=12.5,
        mem_pct=45.2,
        net_up=1024,
        net_down=2048,
        client_count=25,
        online_count=5,
        active_count=20,
        disabled_count=2,
        depleted_count=1,
        latency_ms=42,
        uptime_seconds=86400,
        panel_version="v3.8.5",
        xray_state="running",
        xray_version="v26.9.9",
        last_heartbeat=1_700_000_000,
        last_error="",
        xray_error="",
    )
