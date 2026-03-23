#!/usr/bin/env python3
"""Verify the AutoFreecad Copilot setup.

Checks:
1. Addon symlink exists and points to the right place
2. FreeCAD AppImage is present
3. TCP connection to addon server works
4. Ping/pong handshake succeeds
"""

import socket
import sys
from pathlib import Path

# Add project src to path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

ADDON_LINK = Path.home() / ".local" / "share" / "FreeCAD" / "Mod" / "AutoFreecadCopilot"
FREECAD_APPIMAGE = Path.home() / ".appimage" / "freecad"
HOST = "127.0.0.1"
PORT = 19876


def check_addon_symlink() -> bool:
    if not ADDON_LINK.is_symlink():
        print(f"FAIL: Addon symlink not found at {ADDON_LINK}")
        print(f"  Run: python scripts/install_addon.py")
        return False
    target = ADDON_LINK.resolve()
    expected = PROJECT_ROOT / "addon" / "AutoFreecadCopilot"
    if target != expected.resolve():
        print(f"WARN: Symlink points to {target}, expected {expected}")
    print(f"OK: Addon symlink -> {target}")
    return True


def check_freecad() -> bool:
    if FREECAD_APPIMAGE.exists():
        print(f"OK: FreeCAD AppImage found at {FREECAD_APPIMAGE}")
        return True
    # Check if freecad is on PATH
    import shutil
    fc = shutil.which("freecad") or shutil.which("FreeCAD")
    if fc:
        print(f"OK: FreeCAD found at {fc}")
        return True
    print(f"WARN: FreeCAD not found at {FREECAD_APPIMAGE} or on PATH")
    return False


def check_server_connection() -> bool:
    try:
        from autofreecad import protocol

        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(3.0)
        sock.connect((HOST, PORT))
        protocol.send_message(sock, {"action": "ping"})
        response = protocol.recv_message(sock)
        sock.close()

        if response.get("status") == "pong":
            print(f"OK: Server responding on {HOST}:{PORT}")
            return True
        else:
            print(f"FAIL: Unexpected response: {response}")
            return False
    except ConnectionRefusedError:
        print(f"FAIL: No server on {HOST}:{PORT} — is FreeCAD running?")
        return False
    except Exception as e:
        print(f"FAIL: Connection error: {e}")
        return False


def main():
    print("=== AutoFreecad Copilot Setup Verification ===\n")

    results = [
        ("Addon symlink", check_addon_symlink()),
        ("FreeCAD binary", check_freecad()),
        ("Server connection", check_server_connection()),
    ]

    print()
    all_ok = all(ok for _, ok in results)
    if all_ok:
        print("All checks passed!")
    else:
        failed = [name for name, ok in results if not ok]
        print(f"Issues found: {', '.join(failed)}")

    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
