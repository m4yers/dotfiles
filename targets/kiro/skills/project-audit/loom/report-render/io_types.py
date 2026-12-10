# generated from io.yaml v3 by $LOOM task io-python — do not edit
from dataclasses import dataclass
from typing import ClassVar


@dataclass
class ReportRenderInput:
    VERSION: ClassVar[int] = 3
    workspace_abs: str
    audit_dir: str
    findings_path: str
    surface_path: str
    by_guideline: list
    dropped_citations: list
    empty_auditors: list
    proposal: dict
    patch_path: str
    issues: list
    comment_stats: dict
    languages: list
    build_system: str
    test_system: str
    trend: dict
    top_dirs: list

    @classmethod
    def from_dict(cls, d: dict) -> "ReportRenderInput":
        return cls(
            workspace_abs=d["workspace_abs"],
            audit_dir=d["audit_dir"],
            findings_path=d["findings_path"],
            surface_path=d["surface_path"],
            by_guideline=d["by_guideline"],
            dropped_citations=d["dropped_citations"],
            empty_auditors=d["empty_auditors"],
            proposal=d["proposal"],
            patch_path=d["patch_path"],
            issues=d["issues"],
            comment_stats=d["comment_stats"],
            languages=d["languages"],
            build_system=d["build_system"],
            test_system=d["test_system"],
            trend=d["trend"],
            top_dirs=d["top_dirs"],
        )

    def to_dict(self) -> dict:
        out: dict = {}
        out["workspace_abs"] = self.workspace_abs
        out["audit_dir"] = self.audit_dir
        out["findings_path"] = self.findings_path
        out["surface_path"] = self.surface_path
        out["by_guideline"] = self.by_guideline
        out["dropped_citations"] = self.dropped_citations
        out["empty_auditors"] = self.empty_auditors
        out["proposal"] = self.proposal
        out["patch_path"] = self.patch_path
        out["issues"] = self.issues
        out["comment_stats"] = self.comment_stats
        out["languages"] = self.languages
        out["build_system"] = self.build_system
        out["test_system"] = self.test_system
        out["trend"] = self.trend
        out["top_dirs"] = self.top_dirs
        return out


@dataclass
class ReportRenderOutput:
    VERSION: ClassVar[int] = 3
    report_path: str
    finding_count: int

    @classmethod
    def from_dict(cls, d: dict) -> "ReportRenderOutput":
        return cls(
            report_path=d["report_path"],
            finding_count=d["finding_count"],
        )

    def to_dict(self) -> dict:
        out: dict = {}
        out["report_path"] = self.report_path
        out["finding_count"] = self.finding_count
        return out
