"""MCP server for FreeCAD co-piloting.

Exposes 13 tools over stdio that proxy commands to the FreeCAD addon
running on localhost:19876.
"""

import base64
import logging
import sys

from mcp.server.fastmcp import FastMCP, Image

from .freecad_client import FreeCADClient
from .manual import lookup as manual_lookup

logger = logging.getLogger(__name__)

mcp = FastMCP(
    "FreeCAD Copilot",
    instructions=(
        "You are a FreeCAD co-pilot.  Use these tools to create and modify "
        "3D models inside a running FreeCAD instance.\n\n"
        "Prefer the structured tools (create_object, modify_object, "
        "boolean_operation, set_placement, etc.) over execute_code when "
        "possible — they validate inputs and return screenshots.\n\n"
        "Use execute_code for advanced operations: PartDesign workflows, "
        "sketches, fillets/chamfers, import/export, and anything the "
        "structured tools don't cover.\n\n"
        "Call manual() to look up FreeCAD property names, code patterns, "
        "and API details.  Error messages will suggest relevant manual topics."
    ),
)

# Persistent client — reconnects as needed
_client = FreeCADClient()


def _send(request: dict) -> dict:
    """Send a request to FreeCAD, raising on connection failure."""
    try:
        return _client.send(request)
    except (ConnectionError, OSError) as e:
        # Try once to reconnect
        _client.close()
        try:
            return _client.send(request)
        except (ConnectionError, OSError):
            raise ConnectionError(
                f"Cannot connect to FreeCAD addon on port 19876.  "
                f"Is FreeCAD running with the AutoFreecadCopilot addon loaded?  "
                f"Original error: {e}"
            ) from None


def _extract_screenshot(result: dict) -> list:
    """If the result contains a screenshot, return it as MCP ImageContent."""
    img_data = result.pop("screenshot", None) or result.pop("image", None)
    if img_data:
        # img_data arrives as a base64-encoded string from the addon;
        # Image(data=) expects raw bytes, so decode first.
        raw = base64.b64decode(img_data) if isinstance(img_data, str) else img_data
        return [Image(data=raw, format="png")]
    return []


# -- Tools --


@mcp.tool()
def execute_code(code: str) -> list:
    """Execute arbitrary Python code inside FreeCAD's interpreter.

    The code runs in a namespace with FreeCAD, FreeCADGui, Part, App, and
    Gui already imported.  A screenshot is automatically captured after
    execution.

    Use this for operations the structured tools don't cover:
    - PartDesign workflows (Body/Sketch/Pad) — see manual('partdesign')
    - Sketch geometry and constraints — see manual('sketches')
    - Fillets and chamfers — see manual('fillets_chamfers')
    - Loft, sweep, revolution — see manual('advanced')
    - Shell/hollow, mirror, helix — see manual('advanced')
    - Arrays (linear, polar, path) — see manual('arrays')
    - Color and transparency — see manual('color')
    - STL/STEP import and export — see manual('export')
    - Complex boolean operations (multi-fuse, etc.)
    - Any other FreeCAD Python API call

    Args:
        code: Python code to execute in FreeCAD.

    Returns:
        Text output from the code (stdout), plus a viewport screenshot.
    """
    result = _send({"action": "execute_code", "code": code})
    parts = []

    output = result.get("output", "")
    error = result.get("error")
    text = ""
    if output:
        text += output
    if error:
        text += f"\n--- ERROR ---\n{error}"
    if not text:
        text = "(no output)"
    parts.append(text)

    parts.extend(_extract_screenshot(result))
    return parts


@mcp.tool()
def get_scene(
    doc_name: str | None = None,
    detail: str = "brief",
    include_hidden: bool = False,
) -> dict:
    """Get a snapshot of the current FreeCAD document.

    Returns the object tree with placements, bounding boxes, and camera.
    Hidden objects (boolean intermediates, etc.) are collapsed to just
    name/type/visibility by default to save context.

    Args:
        doc_name: Specific document name, or None for the active document.
        detail: "brief" (default) — name, label, type, visibility, placement,
                bounding_box, volume per object.
                "full" — adds all user-facing properties (verbose).
        include_hidden: False (default) — hidden objects show name/type only.
                        True — hidden objects get full detail like visible ones.
    """
    req = {"action": "get_scene", "detail": detail, "include_hidden": include_hidden}
    if doc_name:
        req["doc_name"] = doc_name
    return _send(req)


@mcp.tool()
def get_screenshot(
    view: str | None = None,
    width: int = 800,
    height: int = 600,
) -> list:
    """Capture the FreeCAD 3D viewport as a PNG image.

    Args:
        view: Optional camera direction — one of: front, back, top,
              bottom, left, right, isometric.  If omitted, uses the
              current camera position.
        width: Image width in pixels (default 800).
        height: Image height in pixels (default 600).

    Returns:
        The viewport screenshot as a PNG image.
    """
    req = {"action": "get_screenshot", "width": width, "height": height}
    if view:
        req["view"] = view
    result = _send(req)

    if "error" in result:
        return [result["error"]]

    images = _extract_screenshot(result)
    if not images:
        return ["No screenshot available — is a document open?"]
    return images


@mcp.tool()
def get_changes() -> dict:
    """Get all document changes since the last call.

    Returns a list of events: object creation, deletion, property changes,
    undo/redo operations.  Use this to detect what the user has manually
    edited in FreeCAD.
    """
    return _send({"action": "get_changes"})


@mcp.tool()
def create_object(
    type: str,
    name: str = "",
    properties: dict | None = None,
    doc_name: str | None = None,
) -> list:
    """Create a new object in the FreeCAD document.

    Common types and their key properties:
      Part::Box       — Length, Width, Height (floats, mm)
      Part::Cylinder  — Radius, Height, Angle
      Part::Sphere    — Radius, Angle1, Angle2, Angle3
      Part::Cone      — Radius1, Radius2, Height, Angle
      Part::Torus     — Radius1, Radius2

    Call manual('primitives') for full property reference.

    Args:
        type: FreeCAD object type, e.g. "Part::Box", "Part::Cylinder".
        name: Object name (FreeCAD may adjust for uniqueness).
        properties: Dict of property names to values, e.g.
                    {"Length": 30, "Width": 20, "Height": 10}.
        doc_name: Target document name, or None for active document.

    Returns:
        Confirmation with the created object's name and a screenshot.
    """
    req = {
        "action": "create_object",
        "type": type,
        "name": name,
    }
    if properties:
        req["properties"] = properties
    if doc_name:
        req["doc_name"] = doc_name

    result = _send(req)
    if "error" in result:
        return [f"Error: {result['error']}"]

    text = f"Created {result.get('type', type)} '{result.get('name', name)}'"
    warning = result.get("warning")
    if warning:
        text += f"\nWarning: {warning}"
    parts = [text]
    parts.extend(_extract_screenshot(result))
    return parts


@mcp.tool()
def modify_object(
    name: str,
    properties: dict,
    doc_name: str | None = None,
) -> list:
    """Modify properties of an existing object.

    Returns actual property values after modification and warns about
    any property names that weren't found on the object.

    Args:
        name: The object's internal name (e.g. "Box", "Cylinder001").
        properties: Dict of property names to new values.
        doc_name: Document name, or None for active document.

    Returns:
        Confirmation with actual values, warnings, and a screenshot.
    """
    req = {
        "action": "modify_object",
        "name": name,
        "properties": properties,
    }
    if doc_name:
        req["doc_name"] = doc_name

    result = _send(req)
    if "error" in result:
        return [f"Error: {result['error']}"]

    text = f"Modified '{result.get('name', name)}'"
    actual = result.get("properties", {})
    if actual:
        text += f"\nActual values: {actual}"
    warning = result.get("warning")
    if warning:
        text += f"\nWarning: {warning}"
    parts = [text]
    parts.extend(_extract_screenshot(result))
    return parts


@mcp.tool()
def boolean_operation(
    op: str,
    base: str,
    tool: str,
    name: str = "",
    doc_name: str | None = None,
) -> list:
    """Perform a boolean operation on two objects.

    Creates a parametric Part::Cut, Part::Fuse, or Part::Common.
    The base and tool objects are automatically hidden afterward.

    See manual('booleans') for workflow examples.

    Args:
        op: Operation type — "cut", "fuse", or "common".
        base: Name of the base object.
        tool: Name of the tool object.
        name: Optional name for the result object.
        doc_name: Document name, or None for active document.

    Returns:
        Confirmation with the result object name and a screenshot.
    """
    req = {
        "action": "boolean_operation",
        "op": op,
        "base": base,
        "tool": tool,
    }
    if name:
        req["name"] = name
    if doc_name:
        req["doc_name"] = doc_name

    result = _send(req)
    if "error" in result:
        return [f"Error: {result['error']}"]

    text = (
        f"Created {result.get('type', '')} '{result.get('name', '')}' "
        f"({result.get('operation', op)} of {base} and {tool})"
    )
    parts = [text]
    parts.extend(_extract_screenshot(result))
    return parts


@mcp.tool()
def set_placement(
    name: str,
    position: list[float],
    rotation: list | None = None,
    doc_name: str | None = None,
) -> list:
    """Set the position and rotation of an object.

    See manual('placement') for coordinate system and rotation reference.

    Args:
        name: Object name.
        position: [x, y, z] in millimeters.
        rotation: Single rotation or sequential rotations (optional).
                  Single: [axis_x, axis_y, axis_z, angle_degrees]
                    e.g. [0,0,1,45] = 45 deg around Z
                  Sequential: [[ax,ay,az,angle], [ax,ay,az,angle], ...]
                    Applied in order. e.g. [[0,1,0,90], [0,0,1,-90]]
                    rotates 90 deg around Y then -90 deg around Z.
        doc_name: Document name, or None for active document.

    Returns:
        Actual placement after setting, plus a screenshot.
    """
    req = {
        "action": "set_placement",
        "name": name,
        "position": position,
    }
    if rotation:
        req["rotation"] = rotation
    if doc_name:
        req["doc_name"] = doc_name

    result = _send(req)
    if "error" in result:
        return [f"Error: {result['error']}"]

    placement = result.get("placement", {})
    text = f"Placed '{result.get('name', name)}' at {placement.get('position', position)}"
    parts = [text]
    parts.extend(_extract_screenshot(result))
    return parts


@mcp.tool()
def set_visibility(
    name: str,
    visible: bool,
    doc_name: str | None = None,
) -> list:
    """Show or hide an object in the 3D viewport.

    Args:
        name: Object name.
        visible: True to show, False to hide.
        doc_name: Document name, or None for active document.
    """
    req = {
        "action": "set_visibility",
        "name": name,
        "visible": visible,
    }
    if doc_name:
        req["doc_name"] = doc_name

    result = _send(req)
    if "error" in result:
        return [f"Error: {result['error']}"]

    state = "visible" if result.get("visible", visible) else "hidden"
    return [f"'{result.get('name', name)}' is now {state}"]


@mcp.tool()
def delete_object(
    name: str,
    doc_name: str | None = None,
) -> list:
    """Delete an object from the document.

    Args:
        name: Object name to delete.
        doc_name: Document name, or None for active document.
    """
    req = {
        "action": "delete_object",
        "name": name,
    }
    if doc_name:
        req["doc_name"] = doc_name

    result = _send(req)
    if "error" in result:
        return [f"Error: {result['error']}"]

    return [f"Deleted '{result.get('label', name)}' ({result.get('name', name)})"]


@mcp.tool()
def undo(doc_name: str | None = None) -> list:
    """Undo the last operation in the document.

    Equivalent to Ctrl+Z in FreeCAD.  Use this to recover from mistakes
    (wrong boolean, bad placement, etc.) without rebuilding.

    Args:
        doc_name: Document name, or None for active document.

    Returns:
        What was undone and how many undo steps remain, plus a screenshot.
    """
    req = {"action": "undo"}
    if doc_name:
        req["doc_name"] = doc_name

    result = _send(req)
    if "error" in result:
        return [f"Error: {result['error']}"]

    text = (
        f"Undone: {result.get('undone_action', '?')} "
        f"({result.get('undo_remaining', '?')} undo steps remaining)"
    )
    parts = [text]
    parts.extend(_extract_screenshot(result))
    return parts


@mcp.tool()
def manual(topic: str | None = None) -> dict:
    """Look up FreeCAD API reference, property names, and code patterns.

    Call with no arguments to see available topics.

    Args:
        topic: Topic to look up, e.g. "Part::Box", "booleans", "placement",
               "primitives", "partdesign", "sketches", "export",
               "advanced", "shell", "loft", "sweep", "revolution",
               "mirror", "helix", "arrays", "wires_faces", "compound",
               "color".  None for the topic listing.

    Returns:
        Reference content for the requested topic.
    """
    return manual_lookup(topic)


@mcp.tool()
def manage_document(
    operation: str,
    name: str | None = None,
) -> dict:
    """Manage FreeCAD documents.

    Args:
        operation: One of "create", "list", "save", "close".
        name: Document name (required for create, optional for others
              which default to the active document).

    Returns:
        Document info or list of documents.
    """
    req = {"action": "manage_document", "operation": operation}
    if name:
        req["name"] = name
    return _send(req)


def _exec_and_report(code: str, header: str) -> list:
    """Run generated code in FreeCAD and format output + screenshot like execute_code."""
    result = _send({"action": "execute_code", "code": code})
    text = header
    out = result.get("output", "")
    err = result.get("error")
    if out:
        text += "\n" + out.strip()
    if err:
        text += f"\n--- ERROR ---\n{err}"
    parts = [text]
    parts.extend(_extract_screenshot(result))
    return parts


@mcp.tool()
def heatset_insert(
    body: str,
    point: list[float],
    axis: list[float],
    size: str = "M3",
    name: str | None = None,
    through: bool = True,
    hole_d: float | None = None,
) -> list:
    """Cut a parametric heat-set-insert bore into a PartDesign body — one revolved
    sketch that captures the whole stepped bore: a lead-in chamfer mouth (also a
    print-friendly sloped top), a straight melt-fit hole, and the machine-screw
    clearance below it.

    Concentric alignment with a mating through-hole is free: give the mating
    feature the same point/axis.

    Args:
        body: PartDesign body name to cut into (e.g. "Body002").
        point: [x, y, z] global coords of the axis on the FLUSH (entry) face.
        axis:  [x, y, z] global direction pointing INTO the material from that face.
        size:  Key into the spec table (e.g. "M3").
        name:  Optional feature name (default "HeatSet_<size>").
        through: Extend the screw clearance past the far side of the part.
        hole_d: Datasheet recommended melt-fit hole Ø (mm).  Required if the spec
                table's hole_d for this size is unset; overrides it otherwise.

    Tip: heatset.face_axis(body, face_index) returns (center, into_material_dir)
    for a planar face if you want to derive point/axis from geometry.
    """
    over = f", hole_d={hole_d}" if hole_d is not None else ""
    nm = f", name={name!r}" if name else ""
    code = (
        "import importlib, heatset; importlib.reload(heatset)\n"
        f"heatset.heatset_insert({body!r}, {tuple(point)}, {tuple(axis)}, "
        f"{size!r}, through={through}{nm}{over})\n"
        "import FreeCADGui as _g; _g.SendMsgToActiveView('ViewFit')"
    )
    return _exec_and_report(code, f"heatset_insert {size} into {body}")


@mcp.tool()
def screw_hole(
    body: str,
    point: list[float],
    axis: list[float],
    size: str = "M3_panhead",
    name: str | None = None,
    through: bool = True,
    access_d: float | None = None,
    access_len: float = 0.0,
    overrides: dict[str, float] | None = None,
) -> list:
    """Cut the head side of a screw joint into a PartDesign body: a head seat plus
    shank clearance.  The seat shape follows the screw's head type in the spec
    table: a flat-bottomed counterbore for pan heads, a cone matched to the
    measured head for flat (countersunk) heads.  Pair with heatset_insert on the
    mating part using the same point/axis for a coaxial joint.

    Args:
        body: PartDesign body name to cut into.
        point: [x, y, z] global coords on the axis where the TOP of the seated head
               lies (the entry face, for a surface seat).
        axis:  [x, y, z] global direction pointing INTO the material (the driving
               direction).
        size:  Key into heatset.SCREW_SPECS (e.g. "M3_panhead", "#12_flat_wood").
               heatset.list_specs() lists them; an unknown size errors with the list.
        name:  Optional feature name (default "Screw_<size>").
        through: Extend the shank clearance past the far side of the part.
        access_d / access_len: Optional bore of Ø access_d running back from point
               (against axis) for access_len mm, so the seat can sit deep inside
               the part, e.g. an angled screw driven from an underside.
        overrides: Spec fields to change for this hole, e.g. {"clear_d": 3.4}.
               Pan heads: head_d, head_depth, clear_d.  Flat heads: head_d,
               cone_len, shank_d, clear_d, fit.
    """
    bad = [k for k in (overrides or {}) if not k.isidentifier()]
    if bad:
        return [f"screw_hole: invalid override field name(s) {bad}"]
    extra = "".join(f", {k}={v!r}" for k, v in (overrides or {}).items())
    if access_len:
        extra += f", access_d={access_d!r}, access_len={access_len!r}"
    nm = f", name={name!r}" if name else ""
    code = (
        "import importlib, heatset; importlib.reload(heatset)\n"
        f"heatset.screw_hole({body!r}, {tuple(point)}, {tuple(axis)}, "
        f"{size!r}, through={through}{nm}{extra})\n"
        "import FreeCADGui as _g; _g.SendMsgToActiveView('ViewFit')"
    )
    return _exec_and_report(code, f"screw_hole {size} into {body}")


def main():
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
