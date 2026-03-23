"""TCP client that connects to the FreeCAD addon socket server."""

import socket

from . import protocol

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 19876


class FreeCADClient:
    """Synchronous TCP client for the FreeCAD copilot addon."""

    def __init__(self, host: str = DEFAULT_HOST, port: int = DEFAULT_PORT):
        self.host = host
        self.port = port
        self._sock: socket.socket | None = None

    def connect(self) -> None:
        """Open a TCP connection to the FreeCAD addon."""
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.settimeout(35.0)  # slightly above server's 30s handler timeout
        self._sock.connect((self.host, self.port))

    def close(self) -> None:
        if self._sock:
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None

    def send(self, request: dict) -> dict:
        """Send a request and wait for the response.

        Auto-connects if not already connected.
        """
        if self._sock is None:
            self.connect()
        protocol.send_message(self._sock, request)
        return protocol.recv_message(self._sock)

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, *exc):
        self.close()
