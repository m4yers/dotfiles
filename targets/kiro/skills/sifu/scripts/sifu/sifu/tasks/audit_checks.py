"""Tool task: the review checks for a skill.

Parses sifu's annotated references (sifu.rules), keeps the files whose
``Applies`` meets the detected topics, drops autocheck-backed rules and
those below the Info band (Warning for `small` skills), and orders by
severity within file order.
"""
from __future__ import annotations

from sifu import rules

# Reference order: cross-cutting files first, then the type file(s).
_FILE_ORDER = ["AUT", "STY", "CMP", "TRG", "MOD", "SCR", "SEC", "RUL",
               "WFL", "IFC", "TOL", "REF", "FLW"]


def run(topics: list[str]) -> dict:
    refs = sorted(rules.rule_files(),
                  key=lambda r: _FILE_ORDER.index(r["code"])
                  if r["code"] in _FILE_ORDER else len(_FILE_ORDER))
    # A `small` skill (rule-codes.md §4) is judged on the Error and
    # Warning bands only, which fits one shard wave.
    floor = rules.WARNING_MIN if "small" in topics else rules.INFO_MIN
    checks = rules.select(refs, topics, min_severity=floor)
    return {"checks": checks, "total": len(checks)}
