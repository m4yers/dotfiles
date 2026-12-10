# generated from io.yaml v3 by $LOOM task io-python — do not edit
from dataclasses import dataclass
from typing import ClassVar


@dataclass
class FindingsMergeInput:
    VERSION: ClassVar[int] = 3
    workspace_abs: str
    audit_dir: str
    report_g01: dict
    report_g02: dict
    report_g03: dict
    report_g04: dict
    report_g05: dict
    report_g06: dict
    report_g07: dict
    report_g08: dict
    report_g09: dict
    report_g10: dict
    report_g11: dict
    report_g12: dict
    report_g13: dict
    verdicts: dict
    history_key: str
    cache_mode: str

    @classmethod
    def from_dict(cls, d: dict) -> "FindingsMergeInput":
        return cls(
            workspace_abs=d["workspace_abs"],
            audit_dir=d["audit_dir"],
            report_g01=d["report_g01"],
            report_g02=d["report_g02"],
            report_g03=d["report_g03"],
            report_g04=d["report_g04"],
            report_g05=d["report_g05"],
            report_g06=d["report_g06"],
            report_g07=d["report_g07"],
            report_g08=d["report_g08"],
            report_g09=d["report_g09"],
            report_g10=d["report_g10"],
            report_g11=d["report_g11"],
            report_g12=d["report_g12"],
            report_g13=d["report_g13"],
            verdicts=d["verdicts"],
            history_key=d["history_key"],
            cache_mode=d["cache_mode"],
        )

    def to_dict(self) -> dict:
        out: dict = {}
        out["workspace_abs"] = self.workspace_abs
        out["audit_dir"] = self.audit_dir
        out["report_g01"] = self.report_g01
        out["report_g02"] = self.report_g02
        out["report_g03"] = self.report_g03
        out["report_g04"] = self.report_g04
        out["report_g05"] = self.report_g05
        out["report_g06"] = self.report_g06
        out["report_g07"] = self.report_g07
        out["report_g08"] = self.report_g08
        out["report_g09"] = self.report_g09
        out["report_g10"] = self.report_g10
        out["report_g11"] = self.report_g11
        out["report_g12"] = self.report_g12
        out["report_g13"] = self.report_g13
        out["verdicts"] = self.verdicts
        out["history_key"] = self.history_key
        out["cache_mode"] = self.cache_mode
        return out


@dataclass
class FindingsMergeOutput:
    VERSION: ClassVar[int] = 3
    findings_path: str
    total: int
    by_severity: dict
    by_guideline: list
    dropped_citations: list
    empty_auditors: list
    trend: dict
    codemod_candidates: list

    @classmethod
    def from_dict(cls, d: dict) -> "FindingsMergeOutput":
        return cls(
            findings_path=d["findings_path"],
            total=d["total"],
            by_severity=d["by_severity"],
            by_guideline=d["by_guideline"],
            dropped_citations=d["dropped_citations"],
            empty_auditors=d["empty_auditors"],
            trend=d["trend"],
            codemod_candidates=d["codemod_candidates"],
        )

    def to_dict(self) -> dict:
        out: dict = {}
        out["findings_path"] = self.findings_path
        out["total"] = self.total
        out["by_severity"] = self.by_severity
        out["by_guideline"] = self.by_guideline
        out["dropped_citations"] = self.dropped_citations
        out["empty_auditors"] = self.empty_auditors
        out["trend"] = self.trend
        out["codemod_candidates"] = self.codemod_candidates
        return out
