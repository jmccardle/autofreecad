"""Capture the FreeCAD 3D viewport as a base64-encoded PNG."""

import base64
import os
import tempfile


def capture_screenshot(width: int = 800, height: int = 600) -> str | None:
    """Grab the active 3D view and return a base64 PNG string.

    Returns None if no active view is available.
    """
    import FreeCADGui

    view = FreeCADGui.ActiveDocument
    if view is None:
        return None

    active_view = FreeCADGui.ActiveDocument.ActiveView
    if active_view is None:
        return None

    fd, path = tempfile.mkstemp(suffix=".png")
    os.close(fd)
    try:
        active_view.saveImage(path, width, height, "Current")
        with open(path, "rb") as f:
            return base64.b64encode(f.read()).decode("ascii")
    finally:
        try:
            os.unlink(path)
        except OSError:
            pass


def fit_all() -> bool:
    """Call fitAll() on the active 3D view so the camera frames all objects."""
    import FreeCADGui

    view = FreeCADGui.ActiveDocument
    if view is None:
        return False

    active_view = view.ActiveView
    if active_view is None:
        return False

    active_view.fitAll()
    return True


def set_view_direction(direction: str) -> bool:
    """Set the camera to a standard view direction.

    *direction* is one of: front, back, top, bottom, left, right, isometric.
    Returns True on success.
    """
    import FreeCADGui

    view = FreeCADGui.ActiveDocument
    if view is None:
        return False

    active_view = view.ActiveView
    if active_view is None:
        return False

    direction_map = {
        "front": "viewFront",
        "back": "viewRear",
        "top": "viewTop",
        "bottom": "viewBottom",
        "left": "viewLeft",
        "right": "viewRight",
        "isometric": "viewIsometric",
    }

    method_name = direction_map.get(direction.lower())
    if method_name is None:
        return False

    getattr(active_view, method_name)()
    active_view.fitAll()
    return True
