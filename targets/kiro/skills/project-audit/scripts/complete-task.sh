#!/usr/bin/env bash
# complete-task.sh <workdir> <task-address>
#     Check the task's output with check-output.sh; on pass, run
#     `loom runtime complete`. Each failed check counts one poll.
# complete-task.sh --redispatch <workdir> <task-address>
#     Record one re-dispatch of the task before dispatching it again.
#
# Exit codes:
#   0   completed, or re-dispatch allowed
#   10  output not ready: poll again in 5 minutes, or re-dispatch once
#       (--redispatch) if the agent already returned
#   20  BLOCKED: 6 polls or 1 re-dispatch already spent; report the task
#       address and its output_path
set -euo pipefail

# 6 polls at 5-minute spacing: 30 minutes for a sub-agent to write its output.
MAX_POLLS=6
# 1 re-dispatch: a second empty or invalid output means the prompt, not chance.
MAX_REDISPATCH=1

HERE="$(cd "$(dirname "$0")" && pwd)"
LOOM="$HOME/.kiro/skills/home/loomv2/scripts/loom.sh"

redispatch=0
if [[ "${1:-}" == "--redispatch" ]]; then
    redispatch=1
    shift
fi
if [[ $# -ne 2 ]]; then
    echo "usage: complete-task.sh [--redispatch] <workdir> <task-address>" >&2
    exit 2
fi
wd="$1"
task="$2"
state="$wd/.project-audit/attempts/${task//\//__}"
mkdir -p "$(dirname "$state")"

count() { [[ -f "$state.$1" ]] && cat "$state.$1" || echo 0; }

if (( redispatch )); then
    n=$(( $(count redispatch) + 1 ))
    if (( n > MAX_REDISPATCH )); then
        echo "BLOCKED: $task already re-dispatched $MAX_REDISPATCH time(s); report its output_path" >&2
        exit 20
    fi
    echo "$n" > "$state.redispatch"
    echo 0 > "$state.polls"
    echo "$task: re-dispatch $n of $MAX_REDISPATCH recorded"
    exit 0
fi

if "$HERE/check-output.sh" "$wd" "$task"; then
    "$LOOM" runtime complete "$wd" "$task"
    exit 0
fi

n=$(( $(count polls) + 1 ))
echo "$n" > "$state.polls"
if (( n >= MAX_POLLS )); then
    echo "BLOCKED: $task output still failing after $n polls; report its output_path" >&2
    exit 20
fi
echo "$task: output not ready (poll $n of $MAX_POLLS); poll again in 5 minutes," \
     "or run complete-task.sh --redispatch if the agent already returned" >&2
exit 10
