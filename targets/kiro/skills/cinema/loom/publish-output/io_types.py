# generated from io.yaml v2 by $LOOM task io-python — do not edit
from dataclasses import dataclass
from typing import ClassVar


@dataclass
class PublishOutputInput:
    VERSION: ClassVar[int] = 2
    video_path: str
    check: dict
    verdict: str
    notes: list
    storyboard: dict
    out_path: str

    @classmethod
    def from_dict(cls, d: dict) -> "PublishOutputInput":
        return cls(
            video_path=d["video_path"],
            check=d["check"],
            verdict=d["verdict"],
            notes=d["notes"],
            storyboard=d["storyboard"],
            out_path=d["out_path"],
        )

    def to_dict(self) -> dict:
        out: dict = {}
        out["video_path"] = self.video_path
        out["check"] = self.check
        out["verdict"] = self.verdict
        out["notes"] = self.notes
        out["storyboard"] = self.storyboard
        out["out_path"] = self.out_path
        return out


@dataclass
class PublishOutputOutput:
    VERSION: ClassVar[int] = 2
    status: str
    video_path: str
    duration_s: float
    open_notes: list
    pronunciations: dict

    @classmethod
    def from_dict(cls, d: dict) -> "PublishOutputOutput":
        return cls(
            status=d["status"],
            video_path=d["video_path"],
            duration_s=d["duration_s"],
            open_notes=d["open_notes"],
            pronunciations=d["pronunciations"],
        )

    def to_dict(self) -> dict:
        out: dict = {}
        out["status"] = self.status
        out["video_path"] = self.video_path
        out["duration_s"] = self.duration_s
        out["open_notes"] = self.open_notes
        out["pronunciations"] = self.pronunciations
        return out
