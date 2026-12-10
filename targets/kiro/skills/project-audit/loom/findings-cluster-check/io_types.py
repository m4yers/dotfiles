# generated from io.yaml v1 by $LOOM task io-python — do not edit
from dataclasses import dataclass
from typing import ClassVar


@dataclass
class FindingsClusterCheckInput:
    VERSION: ClassVar[int] = 1
    findings_path: str
    clustering: dict
    codemod_candidates: list

    @classmethod
    def from_dict(cls, d: dict) -> "FindingsClusterCheckInput":
        return cls(
            findings_path=d["findings_path"],
            clustering=d["clustering"],
            codemod_candidates=d["codemod_candidates"],
        )

    def to_dict(self) -> dict:
        out: dict = {}
        out["findings_path"] = self.findings_path
        out["clustering"] = self.clustering
        out["codemod_candidates"] = self.codemod_candidates
        return out


@dataclass
class FindingsClusterCheckOutput:
    VERSION: ClassVar[int] = 1
    issues: list

    @classmethod
    def from_dict(cls, d: dict) -> "FindingsClusterCheckOutput":
        return cls(
            issues=d["issues"],
        )

    def to_dict(self) -> dict:
        out: dict = {}
        out["issues"] = self.issues
        return out
