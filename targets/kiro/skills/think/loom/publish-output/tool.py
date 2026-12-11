"""Exit task: render the final user-facing markdown report.

Builds a vars dict from the rank-answers and rubric-build
outputs and invokes the `template` skill's `render.sh` against
`<skill>/templates/report.md.j2`. Writes the rendered markdown
to `<workdir>/report.md` and returns the path.

The report links back to the three answer outputs and the
rubric so the user can audit the ranking, and names the model
that wrote each answer (judges never see it).
"""
from __future__ import annotations

import json
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from io_types import PublishOutputInput, PublishOutputOutput


# Path layout: <skill>/loom/publish-output/tool.py — parents[2]
# is the skill directory. Used to locate the report template.
SKILL_ROOT = Path(__file__).resolve().parents[2]
REPORT_TEMPLATE = SKILL_ROOT / "templates" / "report.md.j2"


def publish_output(inp: PublishOutputInput) -> PublishOutputOutput:
    """Render the report and return its path."""
    workdir = Path(inp.loom.workdir)
    models = {
        "answer-1": inp.model_answer_1,
        "answer-2": inp.model_answer_2,
        "answer-3": inp.model_answer_3,
    }
    vars_dict = _build_vars(workdir, inp.rank, inp.rubric, models)

    out_path = workdir / "report.md"
    _render_via_template_skill(vars_dict, out_path)
    return PublishOutputOutput(report_path=str(out_path))


# ---------------------------------------------------------------------------
# Inputs
# ---------------------------------------------------------------------------

def _task_output_path(workdir: Path, task_id: str) -> Path:
    """Resolve a task's output.yaml via loom's own store layout."""
    from loom.engine.store import (
        output_read_path, read_plan_yaml, task_folder)

    plan = read_plan_yaml(workdir)
    return output_read_path(
        task_folder(workdir, plan, task_id), is_loop_body=False)


# ---------------------------------------------------------------------------
# Variables for the Jinja report template
# ---------------------------------------------------------------------------

def _build_vars(
    workdir: Path,
    rank: dict[str, Any],
    rubric: dict[str, Any],
    models: dict[str, str],
) -> dict[str, Any]:
    """Pre-format the values the template embeds.

    The template skill's renderer is strict-undefined so we
    supply every key the template references. Schema-required
    keys are indexed directly so an upstream rename fails
    loudly instead of rendering an empty report.
    """
    rejected = rank["rejected_judgments"]
    return {
        "question_restated": str(rubric["question_restated"]),
        "ranking_rows":     _ranking_rows(rank["ranking"], models),
        "dimension_rows":   _dimension_rows(rank["dimension_scores"]),
        "summary":          str(rank["summary"]),
        "rubric_path":      str(_task_output_path(workdir, "rubric-build")),
        "answer_links":     _answer_links(rank["ranking"], models),
        "confidence_gap":   _fmt_number(rank["confidence_gap"]),
        "intransitivity_cycles": int(rank["intransitivity_cycles"]),
        "rejected_judgments_count": len(rejected),
        "rejected_judgments_section":
            _rejected_section(rejected),
    }


def _fmt_number(val: Any) -> str:
    """Stable 4-decimal formatting for the report numbers."""
    try:
        return f"{round(float(val), 4)}"
    except (TypeError, ValueError):
        return str(val)


def _ranking_rows(ranking: list[dict], models: dict[str, str]) -> str:
    """Pre-rendered markdown table body rows for the ranking."""
    rows = []
    for i, entry in enumerate(ranking, start=1):
        aid = entry.get('answer_id', '')
        rows.append(
            f"| {i} | {aid} | "
            f"{models.get(aid, '')} | "
            f"{entry.get('score', 0)} | "
            f"[full report]({entry.get('link', '')}) | "
            f"{entry.get('headline', '')} |"
        )
    return "\n".join(rows)


def _dimension_rows(dim_scores: list[dict]) -> str:
    """Pre-rendered markdown table body rows for dimensions."""
    rows = []
    for d in dim_scores:
        avg = d.get("per_answer_averaged", {}) or {}
        weighted = d.get("per_answer_weighted", {}) or {}
        avg_str = ", ".join(
            f"{aid}: {('-' if v is None else round(v, 2))}"
            for aid, v in avg.items()
        )
        weighted_str = ", ".join(
            f"{aid}: {round(v, 4)}"
            for aid, v in weighted.items()
        )
        rows.append(
            f"| {d.get('dimension', '')} | "
            f"{d.get('weight', 0)} | "
            f"{avg_str} | "
            f"{weighted_str} |"
        )
    return "\n".join(rows)


def _rejected_section(rejected: list[dict]) -> str:
    """Bulleted list of rejected compares, or empty string when none."""
    if not rejected:
        return ""
    lines = ["**Rejected compares:**", ""]
    for entry in rejected:
        lines.append(
            f"- `{entry.get('compare_id', '')}` — "
            f"{entry.get('reason', '')}"
        )
    return "\n".join(lines)


def _answer_links(ranking: list[dict], models: dict[str, str]) -> str:
    """Bullet list linking to each answer's full report."""
    return "\n".join(
        f"- {entry.get('answer_id', '')} "
        f"({models.get(entry.get('answer_id', ''), '')}): "
        f"[{entry.get('headline', '')}]({entry.get('link', '')})"
        for entry in ranking
    )


# ---------------------------------------------------------------------------
# Template skill invocation
# ---------------------------------------------------------------------------

def _render_via_template_skill(
    vars_dict: dict[str, Any], out_path: Path,
) -> None:
    """Invoke `template/scripts/render.sh` with --json-vars.

    Going through the template skill keeps Jinja rendering in
    a single venv with strict-undefined and consistent error
    surface — see script-conventions.md § Rendering Jinja
    Templates.
    """
    skills_root = Path(
        os.environ.get("SKILLS",
                       str(Path.home() / ".kiro" / "skills")))
    render_sh = skills_root / "home" / "template" / "scripts" / "render.sh"

    # Hand vars over via a temp JSON file — preferred for
    # multi-line values, per script-conventions.
    with tempfile.NamedTemporaryFile(
        "w", suffix=".json", delete=False, encoding="utf-8",
    ) as fh:
        json.dump(vars_dict, fh)
        vars_path = fh.name

    try:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with out_path.open("w", encoding="utf-8") as out_fh:
            subprocess.run(
                [
                    str(render_sh),
                    "--template", str(REPORT_TEMPLATE),
                    "--include-dir", str(REPORT_TEMPLATE.parent),
                    "--include-dir",
                    str(skills_root / "home" / "secure-llm" / "templates"),
                    "--json-vars", vars_path,
                ],
                stdout=out_fh,
                check=True,
            )
    finally:
        try:
            os.unlink(vars_path)
        except OSError:
            pass
