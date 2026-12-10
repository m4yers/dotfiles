# generated from io.yaml v2 by $LOOM task io-python — do not edit
from dataclasses import dataclass
from typing import ClassVar


@dataclass
class ScoreGuidelinesInput:
    VERSION: ClassVar[int] = 2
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
    VERSION: ClassVar[int] = 2
    scores_path: str
    gs01: dict
    gs02: dict
    gs03: dict
    gs04: dict
    gs05: dict
    gs06: dict
    gs07: dict
    gs08: dict
    gd01: dict
    gd02: dict
    gd03: dict
    gd04: dict
    gd05: dict

    @classmethod
    def from_dict(cls, d: dict) -> "ScoreGuidelinesOutput":
        return cls(
            scores_path=d["scores_path"],
            gs01=d["gs01"],
            gs02=d["gs02"],
            gs03=d["gs03"],
            gs04=d["gs04"],
            gs05=d["gs05"],
            gs06=d["gs06"],
            gs07=d["gs07"],
            gs08=d["gs08"],
            gd01=d["gd01"],
            gd02=d["gd02"],
            gd03=d["gd03"],
            gd04=d["gd04"],
            gd05=d["gd05"],
        )

    def to_dict(self) -> dict:
        out: dict = {}
        out["scores_path"] = self.scores_path
        out["gs01"] = self.gs01
        out["gs02"] = self.gs02
        out["gs03"] = self.gs03
        out["gs04"] = self.gs04
        out["gs05"] = self.gs05
        out["gs06"] = self.gs06
        out["gs07"] = self.gs07
        out["gs08"] = self.gs08
        out["gd01"] = self.gd01
        out["gd02"] = self.gd02
        out["gd03"] = self.gd03
        out["gd04"] = self.gd04
        out["gd05"] = self.gd05
        return out
