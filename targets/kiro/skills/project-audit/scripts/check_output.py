#!/usr/bin/env python3
"""Dry-run of `loom runtime complete`'s output check, without the status flip.

Validates the task's current output.yaml against its io.yaml/output (every
`required` key included) and exits non-zero with the schema error, so a
bad output is re-dispatched instead of failing the run at `runtime complete`.

CLI (via check-output.sh, which supplies loom's environment):
    check-output.sh <workdir> <task-address>
"""
from __future__ import annotations

import sys
from pathlib import Path

import jsonschema
import yaml

from loom.discovery import load_io_yaml
from loom.engine.loops import region_members
from loom.engine.models import Task
from loom.engine.runner import task_source_folder
from loom.engine.store import output_read_path, read_plan_yaml, task_folder


def main(workdir: str, task_id: str) -> int:
    plan = read_plan_yaml(Path(workdir))
    task = next((t for t in plan.tasks if isinstance(t, Task) and t.id == task_id), None)
    if task is None:
        print(f"{task_id}: no such task in {workdir}/plan.yaml", file=sys.stderr)
        return 2
    io = load_io_yaml(task_source_folder(plan.loom_root, task))
    folder = task_folder(Path(workdir), plan, task_id)
    path = output_read_path(folder, is_loop_body=task_id in region_members(plan))
    output = yaml.safe_load(path.read_text()) if path.exists() else {}
    try:
        jsonschema.validate(output, io.output_schema)
    except jsonschema.ValidationError as exc:
        print(f"{task_id}: {path}: {exc.message}", file=sys.stderr)
        return 1
    print(f"{task_id}: {path}: ok")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("usage: check-output.sh <workdir> <task-address>", file=sys.stderr)
        sys.exit(2)
    sys.exit(main(sys.argv[1], sys.argv[2]))
