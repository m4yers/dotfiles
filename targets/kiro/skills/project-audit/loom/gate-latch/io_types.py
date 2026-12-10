# generated from io.yaml v2 by $LOOM task io-python — do not edit
from dataclasses import dataclass
from typing import ClassVar


@dataclass
class GateLatchInput:
    VERSION: ClassVar[int] = 2
    verdict: str
    note: str
    report_path: str
    patch_path: str
    audit_dir: str
    finding_count: int
    issues: list

    @classmethod
    def from_dict(cls, d: dict) -> "GateLatchInput":
        return cls(
            verdict=d["verdict"],
            note=d["note"],
            report_path=d["report_path"],
            patch_path=d["patch_path"],
            audit_dir=d["audit_dir"],
            finding_count=d["finding_count"],
            issues=d["issues"],
        )

    def to_dict(self) -> dict:
        out: dict = {}
        out["verdict"] = self.verdict
        out["note"] = self.note
        out["report_path"] = self.report_path
        out["patch_path"] = self.patch_path
        out["audit_dir"] = self.audit_dir
        out["finding_count"] = self.finding_count
        out["issues"] = self.issues
        return out


@dataclass
class GateLatchOutput:
    VERSION: ClassVar[int] = 2
    verdict: str
    note: str
    report_path: str
    patch_path: str
    proposed_dir: str
    finding_count: int
    issues: list

    @classmethod
    def from_dict(cls, d: dict) -> "GateLatchOutput":
        return cls(
            verdict=d["verdict"],
            note=d["note"],
            report_path=d["report_path"],
            patch_path=d["patch_path"],
            proposed_dir=d["proposed_dir"],
            finding_count=d["finding_count"],
            issues=d["issues"],
        )

    def to_dict(self) -> dict:
        out: dict = {}
        out["verdict"] = self.verdict
        out["note"] = self.note
        out["report_path"] = self.report_path
        out["patch_path"] = self.patch_path
        out["proposed_dir"] = self.proposed_dir
        out["finding_count"] = self.finding_count
        out["issues"] = self.issues
        return out
