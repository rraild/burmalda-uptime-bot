class PanelApiError(RuntimeError):
    pass


class ClientNotFound(PanelApiError):
    pass
