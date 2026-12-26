from vpn_monitor.panel.clients_card_api import ClientsCardApiMixin
from vpn_monitor.panel.clients_list_api import ClientsListApiMixin
from vpn_monitor.panel.clients_manage_api import ClientsManageApiMixin
from vpn_monitor.panel.clients_usage_api import ClientsUsageApiMixin


class ClientsApiMixin(
    ClientsListApiMixin,
    ClientsCardApiMixin,
    ClientsUsageApiMixin,
    ClientsManageApiMixin,
):
    pass


__all__ = ["ClientsApiMixin"]
