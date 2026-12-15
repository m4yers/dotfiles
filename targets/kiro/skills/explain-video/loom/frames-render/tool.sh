#!/usr/bin/env bash
# frames-render — run scripts/render.py as an inline-uv script on the loom argv
# contract: tool.sh <input.yaml> <output.yaml>, cwd = task workdir.
exec uv run --quiet --script "$(dirname "$0")/../../scripts/render.py" "$@"
