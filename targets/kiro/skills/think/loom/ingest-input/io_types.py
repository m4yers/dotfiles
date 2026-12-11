# generated from io.yaml v1 by $LOOM task io-python — do not edit
from dataclasses import dataclass
from typing import ClassVar


@dataclass
class IngestInputInput:
    VERSION: ClassVar[int] = 1
    question: str
    context: str

    @classmethod
    def from_dict(cls, d: dict) -> "IngestInputInput":
        return cls(
            question=d["question"],
            context=d["context"],
        )

    def to_dict(self) -> dict:
        out: dict = {}
        out["question"] = self.question
        out["context"] = self.context
        return out


@dataclass
class IngestInputOutput:
    VERSION: ClassVar[int] = 1
    question: str
    context: str

    @classmethod
    def from_dict(cls, d: dict) -> "IngestInputOutput":
        return cls(
            question=d["question"],
            context=d["context"],
        )

    def to_dict(self) -> dict:
        out: dict = {}
        out["question"] = self.question
        out["context"] = self.context
        return out
