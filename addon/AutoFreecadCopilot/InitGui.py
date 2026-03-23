"""FreeCAD GUI initialization — auto-starts the copilot socket server.

This runs when FreeCAD starts in GUI mode.  It registers a global service
that starts the TCP server automatically, so no workbench switching is
needed.  A toolbar button lets users start/stop the server manually.
"""

import FreeCAD
import FreeCADGui


class AutoFreecadCopilotWorkbench(FreeCADGui.Workbench):
    """Minimal workbench entry — the real work happens in the global service."""

    MenuText = "AutoFreecad Copilot"
    ToolTip = "MCP co-pilot for FreeCAD"

    def Initialize(self):
        pass

    def Activated(self):
        pass

    def Deactivated(self):
        pass


FreeCADGui.addWorkbench(AutoFreecadCopilotWorkbench)


# -- Global auto-start service --

def _auto_start():
    """Start the copilot server after FreeCAD is fully initialized."""
    try:
        from socket_server import get_server

        server = get_server()
        server.start()
        FreeCAD.Console.PrintMessage(
            "[AutoFreecadCopilot] Copilot service started automatically\n"
        )
    except Exception as e:
        FreeCAD.Console.PrintError(
            f"[AutoFreecadCopilot] Failed to auto-start: {e}\n"
        )


# Use a short QTimer to defer startup until the event loop is running
from PySide2.QtCore import QTimer  # type: ignore[import]
QTimer.singleShot(500, _auto_start)
