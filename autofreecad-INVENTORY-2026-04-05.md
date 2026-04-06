# Autofreecad - Inventory Report (2026-04-05)

## Summary

AutoFreecad is a Model Context Protocol (MCP) co-pilot server that gives Claude Code live, bidirectional control over FreeCAD for 3D parametric modeling. The architecture bridges two separate Python runtimes: an MCP server running in a project venv that speaks stdio to Claude Code, connected via TCP (port 19876) to a FreeCAD addon running inside FreeCAD's bundled AppImage Python. Claude can create and modify 3D primitives, perform boolean operations, position objects, capture screenshots, observe document changes, and execute arbitrary FreeCAD Python code. The addon uses a QTimer to drain a work queue on the main GUI thread, solving FreeCAD's requirement that all GUI operations run on the main thread.

## Technologies & Libraries

- **Python 3.11** with setuptools
- **MCP (mcp[cli] >=1.12.0)** — stdio MCP server protocol
- **FreeCAD 1.0.0 AppImage** — target application (AppImage Python 3.11 separate runtime)
- **TCP socket communication** — length-prefixed JSON (4-byte uint32 big-endian + JSON UTF-8)
- **QTimer** — Qt timer used inside FreeCAD addon for main-thread work queue dispatch
- **pytest** (dev dependency)
- `protocol.py` duplicated in both venv and FreeCAD addon (shared protocol definition)

## Timeline of Work

- **Started**: February 6, 2026 (based on file modification timestamps; single "initial commit" on March 22, 2026 capturing the full implementation)
- **Development**: February 6–7, 2026 — primary implementation of addon, MCP server, and eval scripts based on file timestamps
- **Committed to git**: March 22, 2026 — single initial commit
- **1 total commit** in git history
- Most recent file modification: March 22, 2026

## Current State

- **Functional**: The project appears complete and working as a v0.1.0. The setup script, addon symlink installer, verification script, and full MCP tool suite are all present. The CLAUDE.md documents 13 MCP tools covering all core FreeCAD operations.
- **Uncommitted changes**: Only build artifacts and cache directories are untracked (`.mcp.json`, `.venv/`, `__pycache__`, `egg-info`). No modified tracked files — the working tree is clean relative to the single commit.
- **Active branch**: `master` (up to date with `origin/master`)
- **Last worked on**: The initial implementation sprint (Feb 6–7, 2026), committed wholesale on March 22, 2026.

## Successes

- Solved the hard problem of two-process, two-Python-runtime communication cleanly using TCP with length-prefixed JSON framing.
- Main-thread dispatch via QTimer prevents FreeCAD GUI crashes from background thread calls.
- `execute_code` escape hatch allows arbitrary FreeCAD Python execution with auto-screenshot, providing maximum flexibility.
- `get_changes()` document observer enables Claude to detect manual edits made by the user in the FreeCAD GUI, enabling true bidirectional collaboration.
- `manual(topic)` tool provides 24-topic FreeCAD API reference inline, reducing LLM hallucination of nonexistent API calls.
- Object creation warns on invalid property names rather than silently failing.

## Open Items / Failures

- Only one git commit — the entire project was developed before being put under version control, making it impossible to trace the development history.
- No tests are implemented (pytest is listed as a dev dependency but no test files are visible).
- The `.mcp.json` file is untracked, which means the MCP configuration for Claude Code is not committed.
- The `eval/` and `scripts/` directories exist but their contents are not detailed; evaluation coverage of the MCP tools is unknown.
- The ROADMAP.md mentions more advanced FreeCAD operations (assemblies, FEM simulation, Path workbench for CNC) that are not yet implemented.
- No README.md at the root — CLAUDE.md serves as the only documentation.

## Long-term Vision

The intended goal is a natural-language 3D CAD co-pilot: describe a mechanical part in plain language and watch FreeCAD build it in real time, with the ability to inspect and iterate on designs interactively. The bidirectional architecture (Claude observes manual FreeCAD edits via `get_changes()`) suggests a vision of collaborative design where the human and Claude work on the same model simultaneously. Long-term, this could extend to assemblies, FEM analysis, and CAM toolpath generation.

## Portfolio Fit

AutoFreecad is a companion project to AutoKiCAD, demonstrating the same pattern (LLM-controlled engineering software via MCP) applied to mechanical CAD. Together they show a consistent approach to building AI co-pilots for specialized desktop applications. The dual-runtime TCP bridge architecture is a non-trivial systems engineering challenge. Skills demonstrated: inter-process communication, CAD domain knowledge, MCP server development, Python packaging, and practical problem-solving around GUI threading constraints.
