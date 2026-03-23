"""Execute arbitrary Python code inside FreeCAD's interpreter.

Captures stdout/stderr and returns the output as a string.
Code runs in a namespace that already has FreeCAD, FreeCADGui, and Part
available — the same environment a user gets in FreeCAD's Python console.
"""

import io
import sys
import traceback


def execute_code(code: str) -> dict:
    """Run *code* in FreeCAD's namespace.  Returns {"output": ..., "error": ...}."""
    import FreeCAD
    import FreeCADGui

    namespace = {
        "FreeCAD": FreeCAD,
        "FreeCADGui": FreeCADGui,
        "App": FreeCAD,
        "Gui": FreeCADGui,
    }

    # Try importing Part — available in most workbenches
    try:
        import Part
        namespace["Part"] = Part
    except ImportError:
        pass

    stdout_capture = io.StringIO()
    stderr_capture = io.StringIO()

    old_stdout, old_stderr = sys.stdout, sys.stderr
    sys.stdout, sys.stderr = stdout_capture, stderr_capture

    error = None
    try:
        exec(code, namespace)
    except Exception:
        error = traceback.format_exc()
    finally:
        sys.stdout, sys.stderr = old_stdout, old_stderr

    return {
        "output": stdout_capture.getvalue(),
        "error": error or stderr_capture.getvalue() or None,
    }
