# generated from io.yaml v1 by $LOOM task io-python — do not edit
from dataclasses import dataclass
from typing import ClassVar


@dataclass
class IngestInputInput:
    VERSION: ClassVar[int] = 1
    subject: str
    brief: str | None = None
    sources: list | None = None

    @classmethod
    def from_dict(cls, d: dict) -> "IngestInputInput":
        return cls(
            subject=d["subject"],
            brief=d.get("brief"),
            sources=d.get("sources"),
        )

    def to_dict(self) -> dict:
        out: dict = {}
        out["subject"] = self.subject
        if self.brief is not None:
            out["brief"] = self.brief
        if self.sources is not None:
            out["sources"] = self.sources
        return out


@dataclass
class IngestInputOutput:
    VERSION: ClassVar[int] = 1
    subject: str
    brief: str
    sources: list
    slug: str
    out_path: str

    @classmethod
    def from_dict(cls, d: dict) -> "IngestInputOutput":
        return cls(
            subject=d["subject"],
            brief=d["brief"],
            sources=d["sources"],
            slug=d["slug"],
            out_path=d["out_path"],
        )

    def to_dict(self) -> dict:
        out: dict = {}
        out["subject"] = self.subject
        out["brief"] = self.brief
        out["sources"] = self.sources
        out["slug"] = self.slug
        out["out_path"] = self.out_path
        return out
