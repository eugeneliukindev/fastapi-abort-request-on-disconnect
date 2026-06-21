class DisconnectedException(Exception):
    def __init__(self, msg: str = "Disconnected"):
        super().__init__(msg)
