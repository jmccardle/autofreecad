"""Track document changes via FreeCAD's DocumentObserver API.

Records object creation, deletion, property changes, and undo/redo events
into a list that can be drained by the MCP server via get_changes().
"""

import threading
import time


class EventObserver:
    """Observes all open FreeCAD documents for changes."""

    def __init__(self):
        self._changes: list[dict] = []
        self._lock = threading.Lock()
        self._installed = False

    def install(self) -> None:
        """Register with FreeCAD's observer system."""
        if self._installed:
            return
        import FreeCAD
        FreeCAD.addDocumentObserver(self)
        self._installed = True

    def uninstall(self) -> None:
        """Unregister from FreeCAD's observer system."""
        if not self._installed:
            return
        import FreeCAD
        FreeCAD.removeDocumentObserver(self)
        self._installed = False

    def get_changes(self) -> list[dict]:
        """Return and clear all accumulated changes (thread-safe).

        Raw events are collapsed into per-object summaries:
        - Multiple property changes on the same object become one entry
          with a deduplicated ``changed_properties`` list.
        - Internal properties (``Shape``, ``ExpressionEngine``) are filtered
          out since they're recompute artifacts.
        - ``created`` and ``deleted`` events are kept as-is.
        - Document-level events (undo/redo/doc_created/doc_deleted) pass through.
        """
        with self._lock:
            raw = self._changes[:]
            self._changes.clear()

        # Properties to suppress — these fire on every recompute
        _INTERNAL_PROPS = {"Shape", "ExpressionEngine"}

        # Collapse into per-object summaries
        # Key: (document, object_name)
        obj_summaries: dict[tuple[str, str], dict] = {}
        doc_events: list[dict] = []

        for event in raw:
            if "object" not in event:
                # Document-level event (undo, redo, doc_created, doc_deleted)
                doc_events.append(event)
                continue

            key = (event["document"], event["object"])
            ev_type = event["event"]

            if ev_type in ("created", "deleted"):
                # These override any prior property changes
                obj_summaries[key] = {
                    "event": ev_type,
                    "document": event["document"],
                    "object": event["object"],
                    "type": event.get("type", ""),
                }
            elif ev_type == "changed":
                prop = event.get("property", "")
                if prop in _INTERNAL_PROPS:
                    continue
                if key not in obj_summaries:
                    obj_summaries[key] = {
                        "event": "changed",
                        "document": event["document"],
                        "object": event["object"],
                        "type": event.get("type", ""),
                        "changed_properties": [],
                    }
                summary = obj_summaries[key]
                # Don't add property changes to created/deleted summaries
                if summary["event"] == "changed":
                    if prop and prop not in summary["changed_properties"]:
                        summary["changed_properties"].append(prop)

        return doc_events + list(obj_summaries.values())

    # -- Observer callbacks (called by FreeCAD on the main thread) --
    # FreeCAD's App-level DocumentObserver does NOT pass doc separately;
    # object callbacks receive (obj) or (obj, prop), and doc-level
    # callbacks receive (doc).

    def slotCreatedObject(self, obj):
        self._record("created", obj)

    def slotDeletedObject(self, obj):
        self._record("deleted", obj)

    def slotChangedObject(self, obj, prop):
        self._record("changed", obj, prop=prop)

    def slotUndoDocument(self, doc):
        self._record_doc("undo", doc)

    def slotRedoDocument(self, doc):
        self._record_doc("redo", doc)

    def slotCreatedDocument(self, doc):
        self._record_doc("doc_created", doc)

    def slotDeletedDocument(self, doc):
        self._record_doc("doc_deleted", doc)

    # -- Internal helpers --

    def _record(self, event_type: str, obj, prop: str | None = None):
        entry = {
            "event": event_type,
            "document": obj.Document.Name,
            "object": obj.Name,
            "type": obj.TypeId,
            "timestamp": time.time(),
        }
        if prop is not None:
            entry["property"] = prop
        with self._lock:
            self._changes.append(entry)

    def _record_doc(self, event_type: str, doc):
        entry = {
            "event": event_type,
            "document": doc.Name,
            "timestamp": time.time(),
        }
        with self._lock:
            self._changes.append(entry)
