"""Length-prefixed JSON framing over TCP.

Wire format: [4-byte uint32 big-endian length][JSON UTF-8 payload]

Used by both the MCP server (venv Python) and the FreeCAD addon
(AppImage Python) — keep this file dependency-free so it can be
copied verbatim into the addon directory.
"""

import json
import socket
import struct

HEADER_SIZE = 4


def send_message(sock: socket.socket, data: dict) -> None:
    """Serialize *data* as JSON and send with a 4-byte length prefix."""
    payload = json.dumps(data).encode("utf-8")
    header = struct.pack(">I", len(payload))
    sock.sendall(header + payload)


def recv_message(sock: socket.socket) -> dict:
    """Read one length-prefixed JSON message, handling TCP fragmentation."""
    header = _recv_exact(sock, HEADER_SIZE)
    if header is None:
        raise ConnectionError("Connection closed while reading header")
    (length,) = struct.unpack(">I", header)
    payload = _recv_exact(sock, length)
    if payload is None:
        raise ConnectionError("Connection closed while reading payload")
    return json.loads(payload.decode("utf-8"))


def _recv_exact(sock: socket.socket, n: int) -> bytes | None:
    """Read exactly *n* bytes from *sock*, looping as needed."""
    parts: list[bytes] = []
    remaining = n
    while remaining > 0:
        chunk = sock.recv(remaining)
        if not chunk:
            return None
        parts.append(chunk)
        remaining -= len(chunk)
    return b"".join(parts)
