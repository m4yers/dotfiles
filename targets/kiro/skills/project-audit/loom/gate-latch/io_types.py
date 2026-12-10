# generated from io.yaml v3 by $LOOM task io-python — do not edit
from dataclasses import dataclass
from typing import ClassVar


@dataclass
class GateLatchInput:
    VERSION: ClassVar[int] = 3
    verdict: str
    note: str
    report_path: str
    audit_dir: str
    finding_count: int
    issues: list

    @classmethod
    def from_dict(cls, d: dict) -> "GateLatchInput":
        return cls(
            verdict=d["verdict"],
            note=d["note"],
            report_path=d["report_path"],
            audit_dir=d["audit_dir"],
            finding_count=d["finding_count"],
            issues=d["issues"],
        )

    def to_dict(self) -> dict:
        out: dict = {}
        out["verdict"] = self.verdict
        out["note"] = self.note
        out["report_path"] = self.report_path
        out["audit_dir"] = self.audit_dir
        out["finding_count"] = self.finding_count
        out["issues"] = self.issues
        return out


@dataclass
class GateLatchOutput:
    VERSION: ClassVar[int] = 3
    verdict: str
    note: str
    report_path: str
    finding_count: int
    issues: list

    @classmethod
    def from_dict(cls, d: dict) -> "GateLatchOutput":
        return cls(
            verdict=d["verdict"],
            note=d["note"],
            report_path=d["report_path"],
            finding_count=d["finding_count"],
            issues=d["issues"],
        )

    def to_dict(self) -> dict:
        out: dict = {}
        out["verdict"] = self.verdict
        out["note"] = self.note
        out["report_path"] = self.report_path
        out["finding_count"] = self.finding_count
        out["issues"] = self.issues
        return out
