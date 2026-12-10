# generated from io.yaml v1 by $LOOM task io-python — do not edit
from dataclasses import dataclass
from typing import ClassVar


@dataclass
class ScoreGuidelinesInput:
    VERSION: ClassVar[int] = 1
    surface_path: str
    audit_dir: str
    entrypoints: list
    fallback_build_cmd: str
    fallback_test_cmd: str

    @classmethod
    def from_dict(cls, d: dict) -> "ScoreGuidelinesInput":
        return cls(
            surface_path=d["surface_path"],
            audit_dir=d["audit_dir"],
            entrypoints=d["entrypoints"],
            fallback_build_cmd=d["fallback_build_cmd"],
            fallback_test_cmd=d["fallback_test_cmd"],
        )

    def to_dict(self) -> dict:
        out: dict = {}
        out["surface_path"] = self.surface_path
        out["audit_dir"] = self.audit_dir
        out["entrypoints"] = self.entrypoints
        out["fallback_build_cmd"] = self.fallback_build_cmd
        out["fallback_test_cmd"] = self.fallback_test_cmd
        return out


@dataclass
class ScoreGuidelinesOutput:
    VERSION: ClassVar[int] = 1
    scores_path: str
    g01: dict
    g02: dict
    g03: dict
    g04: dict
    g05: dict
    g06: dict
    g07: dict
    g08: dict
    g09: dict
    g10: dict
    g11: dict
    g12: dict
    g13: dict

    @classmethod
    def from_dict(cls, d: dict) -> "ScoreGuidelinesOutput":
        return cls(
            scores_path=d["scores_path"],
            g01=d["g01"],
            g02=d["g02"],
            g03=d["g03"],
            g04=d["g04"],
            g05=d["g05"],
            g06=d["g06"],
            g07=d["g07"],
            g08=d["g08"],
            g09=d["g09"],
            g10=d["g10"],
            g11=d["g11"],
            g12=d["g12"],
            g13=d["g13"],
        )

    def to_dict(self) -> dict:
        out: dict = {}
        out["scores_path"] = self.scores_path
        out["g01"] = self.g01
        out["g02"] = self.g02
        out["g03"] = self.g03
        out["g04"] = self.g04
        out["g05"] = self.g05
        out["g06"] = self.g06
        out["g07"] = self.g07
        out["g08"] = self.g08
        out["g09"] = self.g09
        out["g10"] = self.g10
        out["g11"] = self.g11
        out["g12"] = self.g12
        out["g13"] = self.g13
        return out
