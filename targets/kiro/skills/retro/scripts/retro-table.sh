#!/usr/bin/env bash
# Shim for the retro_table package: runs `python -m retro_table` under uv so
# its dependency (rich) is always available.
set -euo pipefail
SCRIPTS_DIR="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
exec env PYTHONPATH="${SCRIPTS_DIR}${PYTHONPATH:+:${PYTHONPATH}}" \
    uv run --quiet --project "$SCRIPTS_DIR/retro_table" \
    python -m retro_table "$@"
