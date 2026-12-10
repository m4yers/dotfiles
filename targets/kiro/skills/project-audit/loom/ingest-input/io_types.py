# generated from io.yaml v3 by $LOOM task io-python — do not edit
from dataclasses import dataclass
from typing import ClassVar
from loom.engine.reserved import LoomMeta, TaskMeta


@dataclass
class IngestInputInput:
    VERSION: ClassVar[int] = 3
    workspace: str
    cache_mode: str
    build_system_override: str
    test_system_override: str
    loom: LoomMeta | None = None

    @classmethod
    def from_dict(cls, d: dict) -> "IngestInputInput":
        return cls(
            workspace=d["workspace"],
            cache_mode=d["cache_mode"],
            build_system_override=d["build_system_override"],
            test_system_override=d["test_system_override"],
            loom=(LoomMeta.from_dict(d["__loom"]) if "__loom" in d else None),
        )

    def to_dict(self) -> dict:
        out: dict = {}
        out["workspace"] = self.workspace
        out["cache_mode"] = self.cache_mode
        out["build_system_override"] = self.build_system_override
        out["test_system_override"] = self.test_system_override
        if self.loom is not None:
            out["__loom"] = self.loom.to_dict()
        return out


@dataclass
class IngestInputOutput:
    VERSION: ClassVar[int] = 3
    workspace_abs: str
    description: str
    audit_dir: str
    workspace_fingerprint: str
    is_git: bool
    build_system_override: str
    test_system_override: str
    cache_mode: str
    history_key: str

    @classmethod
    def from_dict(cls, d: dict) -> "IngestInputOutput":
        return cls(
            workspace_abs=d["workspace_abs"],
            description=d["description"],
            audit_dir=d["audit_dir"],
            workspace_fingerprint=d["workspace_fingerprint"],
            is_git=d["is_git"],
            build_system_override=d["build_system_override"],
            test_system_override=d["test_system_override"],
            cache_mode=d["cache_mode"],
            history_key=d["history_key"],
        )

    def to_dict(self) -> dict:
        out: dict = {}
        out["workspace_abs"] = self.workspace_abs
        out["description"] = self.description
        out["audit_dir"] = self.audit_dir
        out["workspace_fingerprint"] = self.workspace_fingerprint
        out["is_git"] = self.is_git
        out["build_system_override"] = self.build_system_override
        out["test_system_override"] = self.test_system_override
        out["cache_mode"] = self.cache_mode
        out["history_key"] = self.history_key
        return out
