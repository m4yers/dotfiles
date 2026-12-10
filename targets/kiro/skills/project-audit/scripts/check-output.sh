#!/usr/bin/env bash
# check-output.sh <workdir> <task-address> — exit 0 when the task's
# output.yaml holds every io.yaml/output required key; non-zero otherwise.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
LOOM_PY="$HOME/.kiro/skills/home/loomv2/scripts/loom"
exec env PYTHONPATH="$LOOM_PY${PYTHONPATH:+:$PYTHONPATH}" \
    uv run --project "$LOOM_PY" python "$HERE/check_output.py" "$@"
