# generated from io.yaml v1 by $LOOM task io-python — do not edit
from dataclasses import dataclass
from typing import ClassVar
from loom.engine.reserved import LoomMeta, TaskMeta


@dataclass
class PublishOutputInput:
    VERSION: ClassVar[int] = 1
    rank: dict
    rubric: dict
    model_answer_1: str
    model_answer_2: str
    model_answer_3: str
    loom: LoomMeta

    @classmethod
    def from_dict(cls, d: dict) -> "PublishOutputInput":
        return cls(
            rank=d["rank"],
            rubric=d["rubric"],
            model_answer_1=d["model_answer_1"],
            model_answer_2=d["model_answer_2"],
            model_answer_3=d["model_answer_3"],
            loom=LoomMeta.from_dict(d["__loom"]),
        )

    def to_dict(self) -> dict:
        out: dict = {}
        out["rank"] = self.rank
        out["rubric"] = self.rubric
        out["model_answer_1"] = self.model_answer_1
        out["model_answer_2"] = self.model_answer_2
        out["model_answer_3"] = self.model_answer_3
        out["__loom"] = self.loom.to_dict()
        return out


@dataclass
class PublishOutputOutput:
    VERSION: ClassVar[int] = 1
    report_path: str

    @classmethod
    def from_dict(cls, d: dict) -> "PublishOutputOutput":
        return cls(
            report_path=d["report_path"],
        )

    def to_dict(self) -> dict:
        out: dict = {}
        out["report_path"] = self.report_path
        return out
