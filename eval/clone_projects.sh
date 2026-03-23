#!/usr/bin/env bash
# Clone the three reference FreeCAD MCP projects for evaluation.
set -euo pipefail

EVAL_DIR="$(cd "$(dirname "$0")" && pwd)"

clone_if_missing() {
    local repo="$1"
    local dir="$2"
    if [ -d "$EVAL_DIR/$dir" ]; then
        echo "Already cloned: $dir"
    else
        echo "Cloning $repo -> $dir"
        git clone --depth 1 "https://github.com/$repo.git" "$EVAL_DIR/$dir"
    fi
}

clone_if_missing "neka-nat/freecad-mcp"      "neka-nat-freecad-mcp"
clone_if_missing "bonninr/freecad_mcp"        "bonninr-freecad-mcp"
clone_if_missing "contextform/freecad-mcp"    "contextform-freecad-mcp"

echo "Done. All reference projects cloned into $EVAL_DIR/"
