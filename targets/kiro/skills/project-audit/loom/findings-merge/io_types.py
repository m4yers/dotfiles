# generated from io.yaml v4 by $LOOM task io-python — do not edit
from dataclasses import dataclass
from typing import ClassVar


@dataclass
class FindingsMergeInput:
    VERSION: ClassVar[int] = 4
    workspace_abs: str
    audit_dir: str
    report_gs01: dict
    report_gs02: dict
    report_gs03: dict
    report_gs04: dict
    report_gs05: dict
    report_gs06: dict
    report_gs07: dict
    report_gs08: dict
    report_gd01: dict
    report_gd02: dict
    report_gd03: dict
    report_gd04: dict
    report_gd05: dict
    verdicts: dict
    history_key: str
    cache_mode: str

    @classmethod
    def from_dict(cls, d: dict) -> "FindingsMergeInput":
        return cls(
            workspace_abs=d["workspace_abs"],
            audit_dir=d["audit_dir"],
            report_gs01=d["report_gs01"],
            report_gs02=d["report_gs02"],
            report_gs03=d["report_gs03"],
            report_gs04=d["report_gs04"],
            report_gs05=d["report_gs05"],
            report_gs06=d["report_gs06"],
            report_gs07=d["report_gs07"],
            report_gs08=d["report_gs08"],
            report_gd01=d["report_gd01"],
            report_gd02=d["report_gd02"],
            report_gd03=d["report_gd03"],
            report_gd04=d["report_gd04"],
            report_gd05=d["report_gd05"],
            verdicts=d["verdicts"],
            history_key=d["history_key"],
            cache_mode=d["cache_mode"],
        )

    def to_dict(self) -> dict:
        out: dict = {}
        out["workspace_abs"] = self.workspace_abs
        out["audit_dir"] = self.audit_dir
        out["report_gs01"] = self.report_gs01
        out["report_gs02"] = self.report_gs02
        out["report_gs03"] = self.report_gs03
        out["report_gs04"] = self.report_gs04
        out["report_gs05"] = self.report_gs05
        out["report_gs06"] = self.report_gs06
        out["report_gs07"] = self.report_gs07
        out["report_gs08"] = self.report_gs08
        out["report_gd01"] = self.report_gd01
        out["report_gd02"] = self.report_gd02
        out["report_gd03"] = self.report_gd03
        out["report_gd04"] = self.report_gd04
        out["report_gd05"] = self.report_gd05
        out["verdicts"] = self.verdicts
        out["history_key"] = self.history_key
        out["cache_mode"] = self.cache_mode
        return out


@dataclass
class FindingsMergeOutput:
    VERSION: ClassVar[int] = 4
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
