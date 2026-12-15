# generated from io.yaml v1 by $LOOM task io-python — do not edit
from dataclasses import dataclass
from typing import ClassVar


@dataclass
class VideoLatchInput:
    VERSION: ClassVar[int] = 1
    video_path: str
    check: dict
    verdict: str
    notes: list
    storyboard: dict

    @classmethod
    def from_dict(cls, d: dict) -> "VideoLatchInput":
        return cls(
            video_path=d["video_path"],
            check=d["check"],
            verdict=d["verdict"],
            notes=d["notes"],
            storyboard=d["storyboard"],
        )

    def to_dict(self) -> dict:
        out: dict = {}
        out["video_path"] = self.video_path
        out["check"] = self.check
        out["verdict"] = self.verdict
        out["notes"] = self.notes
        out["storyboard"] = self.storyboard
        return out


@dataclass
class VideoLatchOutput:
    VERSION: ClassVar[int] = 1
    video_path: str
    check: dict
    verdict: str
    notes: list
    storyboard: dict

    @classmethod
    def from_dict(cls, d: dict) -> "VideoLatchOutput":
        return cls(
            video_path=d["video_path"],
            check=d["check"],
            verdict=d["verdict"],
            notes=d["notes"],
            storyboard=d["storyboard"],
        )

    def to_dict(self) -> dict:
        out: dict = {}
        out["video_path"] = self.video_path
        out["check"] = self.check
        out["verdict"] = self.verdict
        out["notes"] = self.notes
        out["storyboard"] = self.storyboard
        return out
