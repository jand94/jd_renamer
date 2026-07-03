"""Single-Instance: mehrere Explorer-Aufrufe an ein Fenster weiterleiten."""

from __future__ import annotations

import json
from collections.abc import Callable

from PySide6.QtCore import QThread
from PySide6.QtNetwork import QLocalServer, QLocalSocket

SERVER_NAME = "JDRenamerSingleInstance"


def try_forward_paths(paths: list[str], *, retries: int = 40, delay_ms: int = 100) -> bool:
    """Sendet Pfade an eine laufende Instanz. True = weitergeleitet, App beenden."""
    if not paths:
        return False

    payload = json.dumps(paths).encode("utf-8")
    for _ in range(retries):
        socket = QLocalSocket()
        socket.connectToServer(SERVER_NAME)
        if socket.waitForConnected(250):
            socket.write(payload)
            socket.waitForBytesWritten(2000)
            socket.disconnectFromServer()
            if socket.state() != QLocalSocket.LocalSocketState.UnconnectedState:
                socket.waitForDisconnected(1000)
            return True
        QThread.msleep(delay_ms)
    return False


class SingleInstanceServer:
    """Empfängt Pfade von weiteren Prozess-Starts."""

    def __init__(self, on_paths: Callable[[list[str]], None]) -> None:
        self._on_paths = on_paths
        self._server = QLocalServer()
        QLocalServer.removeServer(SERVER_NAME)
        if not self._server.listen(SERVER_NAME):
            raise RuntimeError(f"Single-Instance-Server konnte nicht starten: {SERVER_NAME}")
        self._server.newConnection.connect(self._handle_connection)

    def _handle_connection(self) -> None:
        socket = self._server.nextPendingConnection()
        if socket is None:
            return
        if not socket.waitForReadyRead(5000):
            socket.disconnectFromServer()
            return
        raw = bytes(socket.readAll()).decode("utf-8")
        socket.disconnectFromServer()
        try:
            paths = json.loads(raw)
        except json.JSONDecodeError:
            return
        if isinstance(paths, list):
            cleaned = [str(p) for p in paths if p]
            if cleaned:
                self._on_paths(cleaned)
