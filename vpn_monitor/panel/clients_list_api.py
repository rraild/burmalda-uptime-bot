import asyncio
import math

from vpn_monitor.panel.clients_common import client_page
from vpn_monitor.panel.models import ClientListItem, ClientPage, PanelOverview


class ClientsListApiMixin:
    async def get_clients_page(
        self,
        *,
        page: int,
        page_size: int,
        search: str = "",
    ) -> ClientPage:
        params: dict[str, str | int] = {
            "page": max(1, page),
            "pageSize": page_size,
            "sort": "email",
            "order": "ascend",
        }
        if search:
            params["search"] = search
        payload = await self._request("GET", "clients/list/paged", params=params)
        return client_page(payload)

    async def get_overview(self) -> PanelOverview:
        api_page_size = 200
        first = await self.get_clients_page(page=1, page_size=api_page_size)
        items = list(first.items)
        page_count = max(1, math.ceil(first.total / api_page_size))
        # Fetch in small batches so large installations do not overload the panel.
        for first_page in range(2, page_count + 1, 5):
            pages = await asyncio.gather(
                *(
                    self.get_clients_page(page=page, page_size=api_page_size)
                    for page in range(
                        first_page,
                        min(first_page + 5, page_count + 1),
                    )
                )
            )
            for page in pages:
                items.extend(page.items)
        return PanelOverview(
            total_clients=first.total,
            active_clients=first.active_count,
            online_clients=first.online_count,
            disabled_clients=first.disabled_count,
            depleted_clients=first.depleted_count,
            upload_bytes=sum(item.traffic.up for item in items),
            download_bytes=sum(item.traffic.down for item in items),
        )

    async def get_expiring_clients(
        self, start_ms: int, end_ms: int
    ) -> list[ClientListItem]:
        # The panel splits group filters on commas. Match the group in Python.
        page_number = 1
        clients: list[ClientListItem] = []
        while True:
            payload = await self._request(
                "GET",
                "clients/list/paged",
                params={
                    "page": page_number,
                    "pageSize": 200,
                    "expiryFrom": start_ms,
                    "expiryTo": end_ms,
                    "sort": "email",
                },
            )
            page = client_page(payload)
            clients.extend(page.items)
            if not page.items or page_number * page.page_size >= page.filtered:
                return clients
            page_number += 1
