# generated from io.yaml v1 by $LOOM task io-python — do not edit
from dataclasses import dataclass
from typing import ClassVar


@dataclass
class StorySeedInput:
    VERSION: ClassVar[int] = 1
    subject: str
    brief: str
    sources: list
    slug: str
    prev_storyboard: dict | None
    prev_notes: list | None

    @classmethod
    def from_dict(cls, d: dict) -> "StorySeedInput":
        return cls(
            subject=d["subject"],
            brief=d["brief"],
            sources=d["sources"],
            slug=d["slug"],
            prev_storyboard=d["prev_storyboard"],
            prev_notes=d["prev_notes"],
        )

    def to_dict(self) -> dict:
        out: dict = {}
        out["subject"] = self.subject
        out["brief"] = self.brief
        out["sources"] = self.sources
        out["slug"] = self.slug
        out["prev_storyboard"] = self.prev_storyboard
        out["prev_notes"] = self.prev_notes
        return out


@dataclass
class StorySeedOutput:
    VERSION: ClassVar[int] = 1
    subject: str
    brief: str
    sources: list
    slug: str
    prev_storyboard: dict | None
    prev_notes: list | None

    @classmethod
    def from_dict(cls, d: dict) -> "StorySeedOutput":
        return cls(
            subject=d["subject"],
            brief=d["brief"],
            sources=d["sources"],
            slug=d["slug"],
            prev_storyboard=d["prev_storyboard"],
            prev_notes=d["prev_notes"],
        )

    def to_dict(self) -> dict:
        out: dict = {}
        out["subject"] = self.subject
        out["brief"] = self.brief
        out["sources"] = self.sources
        out["slug"] = self.slug
        out["prev_storyboard"] = self.prev_storyboard
        out["prev_notes"] = self.prev_notes
        return out
