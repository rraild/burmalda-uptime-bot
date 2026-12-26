from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class PanelOverview:
    total_clients: int
    active_clients: int
    online_clients: int
    disabled_clients: int
    depleted_clients: int
    upload_bytes: int
    download_bytes: int
