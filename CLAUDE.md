# AutoFreecad Copilot

Interactive co-piloting interface: describe 3D parts to Claude and watch FreeCAD build them in real-time. Make manual edits in FreeCAD and ask Claude to analyze your changes.

## Architecture

```
Claude Code  --stdio-->  MCP Server (.venv Python)  --TCP:19876-->  FreeCAD Addon (AppImage Python)
                         src/autofreecad/                           addon/AutoFreecadCopilot/
```

Two independent processes:
- **MCP Server** (`src/autofreecad/`): Runs in the project venv, speaks MCP stdio to Claude Code and TCP to FreeCAD.
- **FreeCAD Addon** (`addon/AutoFreecadCopilot/`): Runs inside FreeCAD's bundled Python. Symlinked into `~/.local/share/FreeCAD/Mod/`. Auto-starts on FreeCAD launch.

## Key Constraints

- **Main-thread only**: All FreeCAD GUI operations must run on the main thread. The addon uses a QTimer(50ms) to drain a work queue on the main thread.
- **Two Python runtimes**: The venv Python and FreeCAD's AppImage Python are separate. The addon cannot import from the venv and vice versa. `protocol.py` is duplicated in both.
- **TCP framing**: Uses length-prefixed JSON (4-byte uint32 big-endian + JSON UTF-8). This avoids TCP fragmentation bugs.

## Setup

```bash
# 1. Create venv and install
python3 -m venv .venv
.venv/bin/pip install -e .

# 2. Symlink addon into FreeCAD
python3 scripts/install_addon.py

# 3. Start FreeCAD — addon auto-starts, console shows "Copilot service started"

# 4. Verify
.venv/bin/python scripts/verify_setup.py

# 5. Register the MCP server with Claude Code (opt-in; .mcp.json is gitignored)
sed "s|{your home or projects directory}/autofreecad|$PWD|" .mcp.json.example > .mcp.json
```

If the server shows `CONNECTION_CLOSED` after rebuilding the venv, the package
isn't installed in it: rerun step 1 (`python3 -m venv` may omit pip on newer
Pythons — `.venv/bin/python -m ensurepip` first).

## MCP Tools

| Tool | Purpose |
|------|---------|
| `execute_code(code)` | Run Python in FreeCAD (escape hatch) — returns output + auto-screenshot |
| `get_scene(doc_name?, detail?, include_hidden?)` | Document snapshot (brief/full, hidden objects collapsed by default) |
| `get_screenshot(view?, width?, height?)` | Capture 3D viewport as PNG |
| `get_changes()` | Changes since last call (from document observer) |
| `create_object(type, name, properties?)` | Create Part::Box, Part::Cylinder, etc. — warns on bad property names |
| `modify_object(name, properties)` | Edit object properties — returns actual values, warns on bad names |
| `boolean_operation(op, base, tool, name?)` | Cut, fuse, or intersect two objects (parametric) |
| `set_placement(name, position, rotation?)` | Position and rotate an object (supports sequential rotations) |
| `set_visibility(name, visible)` | Show/hide an object |
| `delete_object(name)` | Remove an object from the document |
| `undo(doc_name?)` | Undo last operation (Ctrl+Z equivalent) |
| `manual(topic?)` | Look up FreeCAD API reference (24 topics: primitives, advanced, shell, loft, sweep, revolution, mirror, helix, arrays, color, etc.) |
| `manage_document(operation, name?)` | create/list/save/close documents |
| `heatset_insert(body, point, axis, size?, through?, hole_d?)` | Threaded side of a joint: melt-fit insert bore + lead-in chamfer |
| `screw_hole(body, point, axis, size?, through?, access_d?, access_len?, overrides?)` | Head side of a joint: counterbore (pan heads) or measured cone seat (flat heads) + clearance; optional access bore for recessed seats |

Fastener specs live in `addon/AutoFreecadCopilot/heatset.py` (`INSERT_SPECS`, `SCREW_SPECS`, keyed by fastener; the screw's `head` type picks the seat shape). Give an insert and its screw hole the same point/axis for a coaxial joint.

## FreeCAD Environment

- AppImage at `/home/john/.appimage/freecad` (FreeCAD 1.0.0, Python 3.11)
- Mod dir: `~/.local/share/FreeCAD/Mod/`
