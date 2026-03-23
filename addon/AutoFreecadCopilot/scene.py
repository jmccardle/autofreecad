"""Build a JSON-serializable snapshot of the current FreeCAD scene.

Captures the full document tree: objects, their properties, shapes,
placements, and camera state.
"""


def get_scene(
    doc_name: str | None = None,
    detail: str = "brief",
    include_hidden: bool = False,
) -> dict:
    """Return a scene snapshot for *doc_name* (or the active document).

    *detail*: ``"brief"`` (default) returns only key fields per object;
    ``"full"`` returns all user-facing properties as well.

    *include_hidden*: if ``False`` (default), hidden objects are collapsed
    to just name, type, and visibility.
    """
    import FreeCAD
    import FreeCADGui

    if doc_name:
        doc = FreeCAD.getDocument(doc_name)
    else:
        doc = FreeCAD.ActiveDocument

    if doc is None:
        return {"error": "No document open"}

    objects = []
    for obj in doc.Objects:
        visible = getattr(obj, "Visibility", True)
        if not visible and not include_hidden:
            # Collapsed summary for hidden objects
            objects.append({
                "name": obj.Name,
                "label": obj.Label,
                "type": obj.TypeId,
                "visibility": False,
            })
        else:
            obj_data = _serialize_object(obj, detail=detail)
            objects.append(obj_data)

    result = {
        "document": doc.Name,
        "label": doc.Label,
        "object_count": len(doc.Objects),
        "objects": objects,
    }

    # Camera info
    try:
        view = FreeCADGui.ActiveDocument.ActiveView
        if view is not None:
            cam = view.getCameraNode()
            result["camera"] = {
                "position": list(cam.position.getValue().getValue()),
                "orientation": list(cam.orientation.getValue().getValue()),
            }
    except Exception:
        pass

    return result


def _serialize_object(obj, detail: str = "brief") -> dict:
    """Extract properties from a FreeCAD document object.

    *detail*: ``"brief"`` returns name, label, type, visibility, placement,
    bounding_box, and volume.  ``"full"`` adds shape_type, area, and
    the complete properties dict.
    """
    data = {
        "name": obj.Name,
        "label": obj.Label,
        "type": obj.TypeId,
        "visibility": getattr(obj, "Visibility", None),
    }

    # Placement
    if hasattr(obj, "Placement"):
        p = obj.Placement
        data["placement"] = {
            "position": [p.Base.x, p.Base.y, p.Base.z],
            "rotation": list(p.Rotation.Q),  # quaternion (x, y, z, w)
        }

    # Shape bounding box
    if hasattr(obj, "Shape"):
        try:
            shape = obj.Shape
            if not shape.isNull():
                bb = shape.BoundBox
                data["bounding_box"] = {
                    "min": [bb.XMin, bb.YMin, bb.ZMin],
                    "max": [bb.XMax, bb.YMax, bb.ZMax],
                    "size": [bb.XLength, bb.YLength, bb.ZLength],
                }
                data["volume"] = shape.Volume
                if detail == "full":
                    data["shape_type"] = shape.ShapeType
                    data["area"] = shape.Area
        except Exception:
            pass

    # Full mode: gather all user-facing properties
    if detail == "full":
        props = {}
        for prop_name in obj.PropertiesList:
            if prop_name.startswith("_"):
                continue
            try:
                val = getattr(obj, prop_name)
                props[prop_name] = _safe_value(val)
            except Exception:
                continue
        data["properties"] = props

    return data


def _safe_value(val):
    """Convert a FreeCAD property value to something JSON-serializable."""
    if val is None:
        return None
    if isinstance(val, (bool, int, float, str)):
        return val
    if isinstance(val, (list, tuple)):
        return [_safe_value(v) for v in val]

    # FreeCAD Vector
    if hasattr(val, "x") and hasattr(val, "y") and hasattr(val, "z"):
        return [val.x, val.y, val.z]

    # FreeCAD Placement
    if hasattr(val, "Base") and hasattr(val, "Rotation"):
        return {
            "position": [val.Base.x, val.Base.y, val.Base.z],
            "rotation": list(val.Rotation.Q),
        }

    # Fall back to string representation
    try:
        s = str(val)
        return s if len(s) < 200 else s[:200] + "..."
    except Exception:
        return "<unserializable>"
