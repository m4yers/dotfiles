#!/usr/bin/env bash
# video-check — run scripts/check.py as an inline-uv script on the loom argv
# contract: tool.sh <input.yaml> <output.yaml>, cwd = task workdir.
exec uv run --quiet --script "$(dirname "$0")/../../scripts/check.py" "$@"
