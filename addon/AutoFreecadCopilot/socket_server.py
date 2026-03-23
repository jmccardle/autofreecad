"""TCP socket server running inside FreeCAD.

A daemon thread accepts connections and reads requests.  Incoming
requests are placed on a queue.  A QTimer on the main thread drains the
queue, executes the handler (which touches FreeCAD's GUI-thread-only
API), and puts the result on a per-request response queue so the daemon
thread can send it back to the client.
"""

import json
import queue
import socket
import threading
import traceback

import protocol
from event_observer import EventObserver
from executor import execute_code
from scene import get_scene, _safe_value
from screenshot import capture_screenshot, fit_all, set_view_direction

HOST = "127.0.0.1"
PORT = 19876

# Types that have manual entries with property docs.
# Boolean results (Part::Cut, Part::Fuse, Part::Common) and other compound
# types have no user-settable geometry properties — only Base/Tool links.
_TYPES_WITH_MANUAL = {
    "Part::Box", "Part::Cylinder", "Part::Sphere", "Part::Cone", "Part::Torus",
}


def _property_hint(type_id: str, not_found: list[str]) -> str:
    """Build a helpful warning message for not-found properties."""
    if type_id in _TYPES_WITH_MANUAL:
        return (
            f"Properties not found on {type_id}: {not_found}. "
            f"See manual('{type_id}') for valid property names."
        )
    return (
        f"Properties not found on {type_id}: {not_found}. "
        f"This type has no user-settable geometry properties "
        f"(use get_scene(detail='full') to inspect available properties, "
        f"or manual('properties') for general guidance)."
    )

# Sentinel to stop the accept loop
_STOP = object()


class FreeCADSocketServer:
    """TCP server that bridges MCP requests to FreeCAD's main thread."""

    def __init__(self):
        self._server_sock: socket.socket | None = None
        self._accept_thread: threading.Thread | None = None
        self._running = False
        self._work_queue: queue.Queue = queue.Queue()
        self._observer = EventObserver()
        self._timer = None

    # -- Lifecycle --

    def start(self) -> None:
        if self._running:
            return

        self._observer.install()

        self._server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._server_sock.settimeout(1.0)
        self._server_sock.bind((HOST, PORT))
        self._server_sock.listen(1)
        self._running = True

        self._accept_thread = threading.Thread(
            target=self._accept_loop, daemon=True
        )
        self._accept_thread.start()

        # QTimer to drain work queue on main thread
        self._start_timer()

        import FreeCAD
        FreeCAD.Console.PrintMessage(
            f"[AutoFreecadCopilot] Server listening on {HOST}:{PORT}\n"
        )

    def stop(self) -> None:
        if not self._running:
            return
        self._running = False

        self._observer.uninstall()

        if self._timer is not None:
            self._timer.stop()
            self._timer = None

        if self._server_sock:
            try:
                self._server_sock.close()
            except OSError:
                pass
            self._server_sock = None

        import FreeCAD
        FreeCAD.Console.PrintMessage("[AutoFreecadCopilot] Server stopped\n")

    @property
    def is_running(self) -> bool:
        return self._running

    # -- Timer (main thread) --

    def _start_timer(self) -> None:
        from PySide2.QtCore import QTimer  # type: ignore[import]

        self._timer = QTimer()
        self._timer.timeout.connect(self._drain_queue)
        self._timer.start(50)  # 50 ms polling

    def _drain_queue(self) -> None:
        """Process all pending work items on the main thread."""
        while not self._work_queue.empty():
            try:
                handler, request, response_q = self._work_queue.get_nowait()
                try:
                    result = handler(request)
                except Exception:
                    result = {"error": traceback.format_exc()}
                response_q.put(result)
            except queue.Empty:
                break

    # -- Accept loop (daemon thread) --

    def _accept_loop(self) -> None:
        while self._running:
            try:
                client, addr = self._server_sock.accept()
            except socket.timeout:
                continue
            except OSError:
                break

            # Handle one client at a time in a thread
            t = threading.Thread(
                target=self._handle_client, args=(client,), daemon=True
            )
            t.start()

    def _handle_client(self, client: socket.socket) -> None:
        import FreeCAD
        FreeCAD.Console.PrintMessage(
            "[AutoFreecadCopilot] Client connected\n"
        )
        try:
            while self._running:
                try:
                    request = protocol.recv_message(client)
                except ConnectionError:
                    break

                # Dispatch on main thread and wait for result
                response_q: queue.Queue = queue.Queue()
                self._work_queue.put(
                    (self._handle_request, request, response_q)
                )

                try:
                    result = response_q.get(timeout=30.0)
                except queue.Empty:
                    result = {"error": "Request timed out (30s)"}

                try:
                    protocol.send_message(client, result)
                except ConnectionError:
                    break
        finally:
            try:
                client.close()
            except OSError:
                pass
            import FreeCAD
            FreeCAD.Console.PrintMessage(
                "[AutoFreecadCopilot] Client disconnected\n"
            )

    # -- Request router --

    def _handle_request(self, request: dict) -> dict:
        """Route a request to the appropriate handler.  Runs on main thread."""
        action = request.get("action")

        handlers = {
            "execute_code": self._do_execute_code,
            "get_scene": self._do_get_scene,
            "get_screenshot": self._do_get_screenshot,
            "get_changes": self._do_get_changes,
            "create_object": self._do_create_object,
            "modify_object": self._do_modify_object,
            "boolean_operation": self._do_boolean_operation,
            "set_placement": self._do_set_placement,
            "set_visibility": self._do_set_visibility,
            "delete_object": self._do_delete_object,
            "undo": self._do_undo,
            "manage_document": self._do_manage_document,
            "ping": lambda r: {"status": "pong"},
        }

        handler = handlers.get(action)
        if handler is None:
            return {"error": f"Unknown action: {action}"}

        return handler(request)

    # -- Action handlers --

    def _do_execute_code(self, req: dict) -> dict:
        code = req.get("code", "")
        result = execute_code(code)

        # Auto-capture screenshot after execution
        screenshot = capture_screenshot()
        if screenshot:
            result["screenshot"] = screenshot

        return result

    def _do_get_scene(self, req: dict) -> dict:
        doc_name = req.get("doc_name")
        detail = req.get("detail", "brief")
        include_hidden = req.get("include_hidden", False)
        return get_scene(doc_name, detail=detail, include_hidden=include_hidden)

    def _do_get_screenshot(self, req: dict) -> dict:
        direction = req.get("view")
        width = req.get("width", 800)
        height = req.get("height", 600)

        if direction:
            set_view_direction(direction)

        img = capture_screenshot(width, height)
        if img is None:
            return {"error": "No active 3D view"}
        return {"image": img}

    def _do_get_changes(self, req: dict) -> dict:
        changes = self._observer.get_changes()
        return {"changes": changes}

    def _do_create_object(self, req: dict) -> dict:
        import FreeCAD

        doc_name = req.get("doc_name")
        obj_type = req.get("type", "Part::Box")
        obj_name = req.get("name", "")
        properties = req.get("properties", {})

        doc = FreeCAD.getDocument(doc_name) if doc_name else FreeCAD.ActiveDocument
        if doc is None:
            return {"error": "No document open"}

        try:
            obj = doc.addObject(obj_type, obj_name)
        except Exception as exc:
            return {
                "error": f"Failed to create '{obj_type}': {exc}. "
                         f"See manual('primitives') for supported types."
            }

        not_found = []
        for prop, val in properties.items():
            if hasattr(obj, prop):
                setattr(obj, prop, val)
            else:
                not_found.append(prop)

        doc.recompute()

        # Solo the new object for the screenshot so it's not occluded
        # by existing geometry.  Use isometric view for a clear 3D angle.
        other_objs = [o for o in doc.Objects if o.Name != obj.Name]
        saved_vis = {}
        for o in other_objs:
            if getattr(o, "Visibility", False):
                saved_vis[o.Name] = True
                o.Visibility = False

        set_view_direction("isometric")
        screenshot = capture_screenshot()

        # Restore visibility
        for o in other_objs:
            if o.Name in saved_vis:
                o.Visibility = True

        result = {
            "status": "created",
            "name": obj.Name,
            "label": obj.Label,
            "type": obj.TypeId,
        }
        if not_found:
            result["not_found"] = not_found
            result["warning"] = _property_hint(obj.TypeId, not_found)
        if screenshot:
            result["screenshot"] = screenshot
        return result

    def _do_modify_object(self, req: dict) -> dict:
        import FreeCAD

        doc_name = req.get("doc_name")
        obj_name = req.get("name")
        properties = req.get("properties", {})

        if not obj_name:
            return {"error": "Object name required"}

        doc = FreeCAD.getDocument(doc_name) if doc_name else FreeCAD.ActiveDocument
        if doc is None:
            return {"error": "No document open"}

        obj = doc.getObject(obj_name)
        if obj is None:
            return {"error": f"Object '{obj_name}' not found"}

        not_found = []
        set_props = []
        for prop, val in properties.items():
            if hasattr(obj, prop):
                setattr(obj, prop, val)
                set_props.append(prop)
            else:
                not_found.append(prop)

        doc.recompute()

        # Read back actual values for all properties that were set
        actual = {}
        for prop in set_props:
            try:
                actual[prop] = _safe_value(getattr(obj, prop))
            except Exception:
                pass

        screenshot = capture_screenshot()
        result = {
            "status": "modified",
            "name": obj.Name,
            "label": obj.Label,
            "properties": actual,
        }
        if not_found:
            result["not_found"] = not_found
            result["warning"] = _property_hint(obj.TypeId, not_found)
        if screenshot:
            result["screenshot"] = screenshot
        return result

    def _do_boolean_operation(self, req: dict) -> dict:
        import FreeCAD

        op = req.get("op", "")
        base_name = req.get("base", "")
        tool_name = req.get("tool", "")
        result_name = req.get("name", "")
        doc_name = req.get("doc_name")

        op_map = {
            "cut": "Part::Cut",
            "fuse": "Part::Fuse",
            "common": "Part::Common",
        }
        if op not in op_map:
            return {
                "error": f"Unknown boolean operation '{op}'. "
                         f"Must be one of: cut, fuse, common. "
                         f"See manual('booleans') for details."
            }

        doc = FreeCAD.getDocument(doc_name) if doc_name else FreeCAD.ActiveDocument
        if doc is None:
            return {"error": "No document open"}

        base_obj = doc.getObject(base_name)
        if base_obj is None:
            return {"error": f"Base object '{base_name}' not found"}

        tool_obj = doc.getObject(tool_name)
        if tool_obj is None:
            return {"error": f"Tool object '{tool_name}' not found"}

        bool_obj = doc.addObject(op_map[op], result_name or f"{op.capitalize()}")
        bool_obj.Base = base_obj
        bool_obj.Tool = tool_obj

        # Hide base and tool (standard FreeCAD convention)
        base_obj.Visibility = False
        tool_obj.Visibility = False

        doc.recompute()

        screenshot = capture_screenshot()
        result = {
            "status": "created",
            "name": bool_obj.Name,
            "label": bool_obj.Label,
            "type": bool_obj.TypeId,
            "operation": op,
        }
        if screenshot:
            result["screenshot"] = screenshot
        return result

    def _do_set_placement(self, req: dict) -> dict:
        import FreeCAD

        obj_name = req.get("name")
        position = req.get("position", [0, 0, 0])
        rotation = req.get("rotation")
        doc_name = req.get("doc_name")

        if not obj_name:
            return {"error": "Object name required"}

        doc = FreeCAD.getDocument(doc_name) if doc_name else FreeCAD.ActiveDocument
        if doc is None:
            return {"error": "No document open"}

        obj = doc.getObject(obj_name)
        if obj is None:
            return {"error": f"Object '{obj_name}' not found"}

        pos = FreeCAD.Vector(*position)
        if rotation:
            # Detect format: list-of-lists = sequential rotations,
            # flat list = single [axis_x, axis_y, axis_z, angle_deg]
            if isinstance(rotation[0], (list, tuple)):
                # Sequential rotations — multiply in order
                rot = FreeCAD.Rotation()
                for step in rotation:
                    axis = FreeCAD.Vector(step[0], step[1], step[2])
                    angle = step[3]
                    rot = FreeCAD.Rotation(axis, angle).multiply(rot)
            else:
                axis = FreeCAD.Vector(rotation[0], rotation[1], rotation[2])
                angle = rotation[3]
                rot = FreeCAD.Rotation(axis, angle)
        else:
            rot = FreeCAD.Rotation()

        obj.Placement = FreeCAD.Placement(pos, rot)
        doc.recompute()

        # Read back actual placement
        p = obj.Placement
        actual = {
            "position": [p.Base.x, p.Base.y, p.Base.z],
            "rotation": list(p.Rotation.Q),
        }

        screenshot = capture_screenshot()
        result = {
            "status": "placed",
            "name": obj.Name,
            "placement": actual,
        }
        if screenshot:
            result["screenshot"] = screenshot
        return result

    def _do_set_visibility(self, req: dict) -> dict:
        import FreeCAD

        obj_name = req.get("name")
        visible = req.get("visible", True)
        doc_name = req.get("doc_name")

        if not obj_name:
            return {"error": "Object name required"}

        doc = FreeCAD.getDocument(doc_name) if doc_name else FreeCAD.ActiveDocument
        if doc is None:
            return {"error": "No document open"}

        obj = doc.getObject(obj_name)
        if obj is None:
            return {"error": f"Object '{obj_name}' not found"}

        obj.Visibility = bool(visible)
        return {
            "status": "updated",
            "name": obj.Name,
            "visible": obj.Visibility,
        }

    def _do_delete_object(self, req: dict) -> dict:
        import FreeCAD

        obj_name = req.get("name")
        doc_name = req.get("doc_name")

        if not obj_name:
            return {"error": "Object name required"}

        doc = FreeCAD.getDocument(doc_name) if doc_name else FreeCAD.ActiveDocument
        if doc is None:
            return {"error": "No document open"}

        obj = doc.getObject(obj_name)
        if obj is None:
            return {"error": f"Object '{obj_name}' not found"}

        label = obj.Label
        doc.removeObject(obj_name)
        doc.recompute()

        return {
            "status": "deleted",
            "name": obj_name,
            "label": label,
        }

    def _do_undo(self, req: dict) -> dict:
        import FreeCAD

        doc_name = req.get("doc_name")
        doc = FreeCAD.getDocument(doc_name) if doc_name else FreeCAD.ActiveDocument
        if doc is None:
            return {"error": "No document open"}

        if not doc.HasPendingTransaction and len(doc.UndoNames) == 0:
            return {"error": "Nothing to undo"}

        undo_name = doc.UndoNames[0] if doc.UndoNames else "unknown"
        doc.undo()
        doc.recompute()

        screenshot = capture_screenshot()
        result = {
            "status": "undone",
            "undone_action": undo_name,
            "undo_remaining": len(doc.UndoNames),
        }
        if screenshot:
            result["screenshot"] = screenshot
        return result

    def _do_manage_document(self, req: dict) -> dict:
        import FreeCAD

        operation = req.get("operation")
        name = req.get("name")

        if operation == "create":
            doc = FreeCAD.newDocument(name or "Unnamed")
            return {"status": "created", "name": doc.Name, "label": doc.Label}

        elif operation == "list":
            docs = []
            for doc_name in FreeCAD.listDocuments():
                doc = FreeCAD.getDocument(doc_name)
                docs.append({
                    "name": doc.Name,
                    "label": doc.Label,
                    "object_count": len(doc.Objects),
                })
            return {"documents": docs}

        elif operation == "save":
            doc = FreeCAD.getDocument(name) if name else FreeCAD.ActiveDocument
            if doc is None:
                return {"error": "No document to save"}
            if not doc.FileName:
                return {"error": "Document has no file path — use save-as via execute_code"}
            doc.save()
            return {"status": "saved", "name": doc.Name, "path": doc.FileName}

        elif operation == "close":
            doc = FreeCAD.getDocument(name) if name else FreeCAD.ActiveDocument
            if doc is None:
                return {"error": "No document to close"}
            doc_name = doc.Name
            FreeCAD.closeDocument(doc_name)
            return {"status": "closed", "name": doc_name}

        else:
            return {"error": f"Unknown operation: {operation}"}


# Module-level singleton
_server: FreeCADSocketServer | None = None


def get_server() -> FreeCADSocketServer:
    global _server
    if _server is None:
        _server = FreeCADSocketServer()
    return _server
