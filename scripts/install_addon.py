#!/usr/bin/env python3
"""Symlink the AutoFreecadCopilot addon into FreeCAD's Mod directory."""

import os
import sys
from pathlib import Path

ADDON_SRC = Path(__file__).resolve().parent.parent / "addon" / "AutoFreecadCopilot"
MOD_DIR = Path.home() / ".local" / "share" / "FreeCAD" / "Mod"
LINK_TARGET = MOD_DIR / "AutoFreecadCopilot"


def main():
    if not ADDON_SRC.is_dir():
        print(f"ERROR: Addon source not found at {ADDON_SRC}", file=sys.stderr)
        sys.exit(1)

    MOD_DIR.mkdir(parents=True, exist_ok=True)

    if LINK_TARGET.is_symlink():
        existing = LINK_TARGET.resolve()
        if existing == ADDON_SRC.resolve():
            print(f"Already linked: {LINK_TARGET} -> {ADDON_SRC}")
            return
        print(f"Removing stale symlink: {LINK_TARGET} -> {existing}")
        LINK_TARGET.unlink()
    elif LINK_TARGET.exists():
        print(
            f"ERROR: {LINK_TARGET} exists and is not a symlink.  "
            f"Remove it manually if you want to proceed.",
            file=sys.stderr,
        )
        sys.exit(1)

    LINK_TARGET.symlink_to(ADDON_SRC)
    print(f"Linked: {LINK_TARGET} -> {ADDON_SRC}")
    print("Restart FreeCAD for the addon to load.")


if __name__ == "__main__":
    main()
