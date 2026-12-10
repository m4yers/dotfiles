"""score-guidelines: exact metrics and 0-3 adherence per guideline.

Computes every metric from surface.json `facts` (plus the overview's
entrypoints and fallback commands), then applies the adherence scale parsed
from each references/guidelines/guideline-<id>-*.md file. A level holds when its
conditions and every lower level's hold; adherence is the highest level that
holds. Fails when a scale names a metric the file's `## Metrics` section does
not define, or the defined metrics differ from the ones computed here, so the
guideline files and this tool cannot drift.

Writes <audit_dir>/scores.json with the 13 verdicts.
"""
from __future__ import annotations

import json
import operator
import re
from pathlib import Path

from io_types import ScoreGuidelinesInput, ScoreGuidelinesOutput

GUIDELINES_DIR = Path(__file__).resolve().parents[2] / "references" / "guidelines"

# 3 blocks: guideline-gd01 `recipe_skill_share` counts skills with this many
# inline command blocks and no scripts.
RECIPE_SKILL_MIN_BLOCKS = 3

# 4 decimals: enough to compare against two-decimal thresholds without float noise.
ROUND_DIGITS = 4

METRIC_BULLET_RE = re.compile(r"^- `([a-z_]+)`:", re.MULTILINE)
SCALE_BLOCK_RE = re.compile(r"## Adherence scale\n.*?```yaml\n(.*?)```", re.DOTALL)
CONDITION_RE = re.compile(r"^([a-z_]+) (<=|>=|==|<|>) (-?\d+(?:\.\d+)?)$")
OPS = {"<": operator.lt, "<=": operator.le, "==": operator.eq, ">=": operator.ge, ">": operator.gt}

VERBS = {
    "build": re.compile(r"build", re.I),
    "test": re.compile(r"test", re.I),
    "run": re.compile(r"\brun\b|start|serve|dev", re.I),
    "inspect": re.compile(r"inspect|status|show|dump", re.I),
}


def _share(part: float, whole: float, empty: float = 0.0) -> float:
    return part / whole if whole else empty


def _per_kloc(count: int, code_lines: int) -> float:
    return count * 1000 / max(code_lines, 1)


def _metrics(surface: dict, inp: ScoreGuidelinesInput) -> dict[str, dict[str, float]]:
    f = surface["facts"]
    code = surface["comment_stats"]["code_lines"]
    n_src = f["source_file_count"]
    n_dirs = len(f["source_dirs"])
    checks = f["custom_checks"]
    cli = f["cli_flags"]
    scripts = [c for c in cli if c["script"]]
    skills = surface["skill_files"]
    maps = f["feature_maps"]
    listed = sum(m["listed_paths"] for m in maps)
    map_dirs = {d for m in maps for d in m["named_dirs"]}
    intent = surface["intent_doc_paths"]
    taut = set(surface["test_smells"]["no_assert_files"]) | set(surface["test_smells"]["snapshot_only_files"])
    fallbacks = [c for c in (inp.fallback_build_cmd, inp.fallback_test_cmd) if c]
    runs = f["ci_run_commands"]
    local_runs = [r for r in runs if r["local"] or any(cmd in r["command"] for cmd in fallbacks)]
    verify = f["verification_entries"]
    zones = f["risk_zones"]
    return {
        "GS01": {
            "source_dirs": n_dirs,
            "dep_rule_configs": len(surface["dep_rule_configs"]),
            "uncovered_dir_share": _share(n_dirs - len(f["dep_rule_named_dirs"]), max(n_dirs, 1)),
            "catch_all_file_share": _share(f["catch_all_files"], n_src),
        },
        "GS02": {
            "risk_zones": len(zones),
            "listed_share": _share(len(f["listed_risk_zones"]), len(zones), 1.0),
            "gated_share": _share(len(f["gated_risk_zones"]), len(zones), 1.0),
        },
        "GS03": {
            "feature_maps": len(maps),
            "map_path_exist_share": _share(sum(m["existing_paths"] for m in maps), max(listed, 1)),
            "map_dir_coverage": _share(len(map_dirs), max(n_dirs, 1)),
            "map_checked": int(any(m["checked"] for m in maps)),
            "intent_linked_share": _share(sum(1 for d in intent if d["referenced_from"]), len(intent)),
        },
        "GS04": {
            "instruction_rules": f["instruction_rules"],
            "enforceable_rules": f["enforceable_rules"],
            "unbacked_enforceable_share": _share(len(f["unbacked_enforceable_rules"]),
                                                 max(f["enforceable_rules"], 1)),
        },
        "GS05": {
            "raw_api_file_share": _share(len(f["raw_api"]["files"]), n_src),
            "raw_api_dirs": len({p.split("/")[0] for p in f["raw_api"]["files"]}),
            "restricted_import_rules": f["restricted_import_rules"],
        },
        "GS06": {
            "custom_checks": len(checks),
            "fix_named_share": _share(sum(c["fix_named"] for c in checks),
                                      max(sum(c["messages"] for c in checks), 1)),
            "tested_check_share": _share(sum(1 for c in checks if c["tested"]), max(len(checks), 1)),
        },
        "GS07": {
            "lint_configs": len(surface["lint_configs"]),
            "suppressions_per_kloc": _per_kloc(f["suppressions"]["count"], code),
            "baseline_entries": f["baseline_entries"],
            "god_file_share": _share(len(f["god_files"]), n_src),
        },
        "GS08": {
            "comment_ratio": _share(surface["comment_stats"]["comment_lines"], max(code, 1)),
            "untracked_markers_per_kloc": _per_kloc(f["untracked_markers"], code),
            "commented_out_lines_per_kloc": _per_kloc(f["commented_out_lines"], code),
            "marker_check": int(f["marker_check"]),
        },
        "GD01": {
            "cli_entrypoints": len(cli),
            "cli_verbs_covered": sum(1 for r in VERBS.values() if any(r.search(c["name"]) for c in cli)),
            "tested_cli_share": _share(sum(1 for c in cli if c["tested"]), max(len(cli), 1)),
            "structured_output_share": _share(sum(1 for c in scripts if c["structured"]),
                                              max(len(scripts), 1)),
            "recipe_skill_share": _share(
                sum(1 for s in skills if s["inline_command_blocks"] >= RECIPE_SKILL_MIN_BLOCKS and s["script_count"] == 0),
                max(len(skills), 1)),
        },
        "GD02": {
            "local_check_cmds": len(f["local_check_cmds"]) + int(bool(inp.fallback_test_cmd)),
            "ci_local_parity": _share(len(local_runs), max(len(runs), 1)),
            "fast_target": int(bool(f["fast_targets"]) and len(f["local_check_cmds"]) > len(f["fast_targets"])),
        },
        "GD03": {
            "property_test_files": len(f["property_test_files"]),
            "tautological_test_share": _share(len(taut), max(f["test_file_count"], 1)),
            "risk_module_coverage": _share(len(f["covered_risk_modules"]), len(f["risk_modules"]), 1.0),
        },
        "GD04": {
            "self_verification_tools": len(surface["self_verification_tools"]),
            "verification_entries": len(verify),
            "structured_verification_entries": sum(1 for v in verify if v["structured"]),
            "app_coverage": min(1.0, _share(len(verify), max(len(inp.entrypoints), 1))),
            "benchmark_json": int(any(v["structured"] and re.search(r"bench|perf", v["name"], re.I)
                                      for v in verify)),
        },
        "GD05": {
            "ci_test_commands": f["ci_test_commands"],
            "artifact_steps": f["artifact_steps"],
            "artifact_required": int(f["artifact_required"]),
            "pr_template_evidence": int(f["pr_template_evidence"]),
        },
    }


def _number(value: float) -> int | float:
    rounded = round(float(value), ROUND_DIGITS)
    return int(rounded) if rounded.is_integer() else rounded


def _guideline_file(gid: str) -> Path:
    matches = sorted(GUIDELINES_DIR.glob(f"guideline-{gid.lower()}-*.md"))
    if len(matches) != 1:
        raise RuntimeError(f"{gid}: expected one {GUIDELINES_DIR}/guideline-{gid.lower()}-*.md, "
                           f"found {len(matches)}; keep exactly one file per guideline")
    return matches[0]


def _scale(gid: str, text: str, metrics: dict) -> dict[int, list[tuple]]:
    path = _guideline_file(gid)
    defined = set(METRIC_BULLET_RE.findall(text.split("## Metrics", 1)[-1].split("\n## ", 1)[0]))
    if defined != set(metrics):
        raise RuntimeError(
            f"{path}: `## Metrics` defines {sorted(defined)} but score-guidelines computes "
            f"{sorted(metrics)}; add or remove the bullet or the metric in score-guidelines/tool.py")
    block = SCALE_BLOCK_RE.search(text)
    if not block:
        raise RuntimeError(f"{path}: no ```yaml block under `## Adherence scale`; "
                           "see references/guidelines.md#adherence-scale-format")
    levels: dict[int, list[tuple]] = {}
    level = None
    for line in block.group(1).splitlines():
        if not line.strip():
            continue
        head = re.match(r"^([123]):\s*$", line)
        item = re.match(r"^\s+-\s+(.+?)\s*$", line)
        cond = CONDITION_RE.match(item.group(1)) if item else None
        if head:
            level = int(head.group(1))
            levels[level] = []
        elif cond and level is not None and cond.group(1) in metrics:
            levels[level].append((item.group(1), cond.group(1), cond.group(2), float(cond.group(3))))
        else:
            raise RuntimeError(f"{path}: bad adherence-scale line {line!r}; write `<level>:` or "
                               "`  - <defined metric> <op> <number>`")
    if sorted(levels) != [1, 2, 3]:
        raise RuntimeError(f"{path}: adherence scale needs levels 1, 2, and 3, found {sorted(levels)}")
    return levels


def _verdict(gid: str, metrics: dict) -> dict:
    levels = _scale(gid, _guideline_file(gid).read_text(encoding="utf-8"), metrics)
    failed, adherence, holding = [], 0, True
    for level in (1, 2, 3):
        misses = [c for c in levels[level] if not OPS[c[2]](metrics[c[1]], c[3])]
        failed += [{"level": level, "condition": c[0], "metric": c[1], "value": metrics[c[1]]}
                   for c in misses]
        holding = holding and not misses
        if holding:
            adherence = level
    return {"guideline_id": gid, "adherence": adherence, "metrics": metrics,
            "failed_conditions": failed}


def score_guidelines(inp: ScoreGuidelinesInput) -> ScoreGuidelinesOutput:
    surface = json.loads(Path(inp.surface_path).read_text(encoding="utf-8"))
    computed = _metrics(surface, inp)
    verdicts = {
        gid.lower(): _verdict(gid, {k: _number(v) for k, v in m.items()})
        for gid, m in computed.items()
    }
    scores_path = Path(inp.audit_dir) / "scores.json"
    scores_path.write_text(json.dumps(verdicts, indent=2) + "\n", encoding="utf-8")
    return ScoreGuidelinesOutput(scores_path=str(scores_path), **verdicts)
