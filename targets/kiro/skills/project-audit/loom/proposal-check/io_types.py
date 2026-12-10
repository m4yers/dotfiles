# generated from io.yaml v2 by $LOOM task io-python — do not edit
from dataclasses import dataclass
from typing import ClassVar


@dataclass
class ProposalCheckInput:
    VERSION: ClassVar[int] = 2
    workspace_abs: str
    audit_dir: str
    surface_path: str
    findings_path: str
    proposal: dict
    codemod_candidates: list

    @classmethod
    def from_dict(cls, d: dict) -> "ProposalCheckInput":
        return cls(
            workspace_abs=d["workspace_abs"],
            audit_dir=d["audit_dir"],
            surface_path=d["surface_path"],
            findings_path=d["findings_path"],
            proposal=d["proposal"],
            codemod_candidates=d["codemod_candidates"],
        )

    def to_dict(self) -> dict:
        out: dict = {}
        out["workspace_abs"] = self.workspace_abs
        out["audit_dir"] = self.audit_dir
        out["surface_path"] = self.surface_path
        out["findings_path"] = self.findings_path
        out["proposal"] = self.proposal
        out["codemod_candidates"] = self.codemod_candidates
        return out


@dataclass
class ProposalCheckOutput:
    VERSION: ClassVar[int] = 2
    patch_path: str
    files_changed: int
    lines_added: int
    lines_removed: int
    issues: list

    @classmethod
    def from_dict(cls, d: dict) -> "ProposalCheckOutput":
        return cls(
            patch_path=d["patch_path"],
            files_changed=d["files_changed"],
            lines_added=d["lines_added"],
            lines_removed=d["lines_removed"],
            issues=d["issues"],
        )

    def to_dict(self) -> dict:
        out: dict = {}
        out["patch_path"] = self.patch_path
        out["files_changed"] = self.files_changed
        out["lines_added"] = self.lines_added
        out["lines_removed"] = self.lines_removed
        out["issues"] = self.issues
        return out
