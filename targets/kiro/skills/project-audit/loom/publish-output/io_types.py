# generated from io.yaml v1 by $LOOM task io-python — do not edit
from dataclasses import dataclass
from typing import ClassVar
from loom.engine.reserved import LoomMeta, TaskMeta


@dataclass
class PublishOutputInput:
    VERSION: ClassVar[int] = 1
    workspace_abs: str
    workspace_fingerprint: str
    verdict: str
    note: str
    report_path: str
    patch_path: str
    proposed_dir: str
    finding_count: int
    loom: LoomMeta

    @classmethod
    def from_dict(cls, d: dict) -> "PublishOutputInput":
        return cls(
            workspace_abs=d["workspace_abs"],
            workspace_fingerprint=d["workspace_fingerprint"],
            verdict=d["verdict"],
            note=d["note"],
            report_path=d["report_path"],
            patch_path=d["patch_path"],
            proposed_dir=d["proposed_dir"],
            finding_count=d["finding_count"],
            loom=LoomMeta.from_dict(d["__loom"]),
        )

    def to_dict(self) -> dict:
        out: dict = {}
        out["workspace_abs"] = self.workspace_abs
        out["workspace_fingerprint"] = self.workspace_fingerprint
        out["verdict"] = self.verdict
        out["note"] = self.note
        out["report_path"] = self.report_path
        out["patch_path"] = self.patch_path
        out["proposed_dir"] = self.proposed_dir
        out["finding_count"] = self.finding_count
        out["__loom"] = self.loom.to_dict()
        return out


@dataclass
class PublishOutputOutput:
    VERSION: ClassVar[int] = 1
    report_path: str
    patch_path: str
    proposed_dir: str
    verdict: str
    finding_count: int
    rounds: int
    gate_exhausted: bool
    workspace_unchanged: bool

    @classmethod
    def from_dict(cls, d: dict) -> "PublishOutputOutput":
        return cls(
            report_path=d["report_path"],
            patch_path=d["patch_path"],
            proposed_dir=d["proposed_dir"],
            verdict=d["verdict"],
            finding_count=d["finding_count"],
            rounds=d["rounds"],
            gate_exhausted=d["gate_exhausted"],
            workspace_unchanged=d["workspace_unchanged"],
        )

    def to_dict(self) -> dict:
        out: dict = {}
        out["report_path"] = self.report_path
        out["patch_path"] = self.patch_path
        out["proposed_dir"] = self.proposed_dir
        out["verdict"] = self.verdict
        out["finding_count"] = self.finding_count
        out["rounds"] = self.rounds
        out["gate_exhausted"] = self.gate_exhausted
        out["workspace_unchanged"] = self.workspace_unchanged
        return out
