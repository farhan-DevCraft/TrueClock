from __future__ import annotations

from PySide6.QtCore import QObject
from PySide6.QtNetwork import QLocalServer, QLocalSocket

SERVER_NAME = "trueclock-single-instance"


def _activate_running_instance(parent: QObject) -> bool:
    client = QLocalSocket(parent)
    client.connectToServer(SERVER_NAME)
    if client.waitForConnected(250):
        client.write(b"show\n")
        client.waitForBytesWritten(1_000)
        client.disconnectFromServer()
        client.deleteLater()
        return True
    client.deleteLater()
    return False


def create_instance_server(parent: QObject) -> QLocalServer | None:
    if _activate_running_instance(parent):
        return None

    server = QLocalServer(parent)
    if not server.listen(SERVER_NAME):
        if _activate_running_instance(parent):
            return None
        QLocalServer.removeServer(SERVER_NAME)
        if not server.listen(SERVER_NAME):
            raise OSError(f"Could not start the single-instance server: {server.errorString()}")
    return server
