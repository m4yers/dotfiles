# generated from io.yaml v1 by $LOOM task io-python — do not edit
from dataclasses import dataclass
from typing import ClassVar
from loom.engine.reserved import LoomMeta, TaskMeta


@dataclass
class RankAnswersInput:
    VERSION: ClassVar[int] = 1
    rubric: dict
    answer_1: dict
    answer_2: dict
    answer_3: dict
    compare_1v2: dict
    compare_1v3: dict
    compare_2v3: dict
    loom: LoomMeta

    @classmethod
    def from_dict(cls, d: dict) -> "RankAnswersInput":
        return cls(
            rubric=d["rubric"],
            answer_1=d["answer_1"],
            answer_2=d["answer_2"],
            answer_3=d["answer_3"],
            compare_1v2=d["compare_1v2"],
            compare_1v3=d["compare_1v3"],
            compare_2v3=d["compare_2v3"],
            loom=LoomMeta.from_dict(d["__loom"]),
        )

    def to_dict(self) -> dict:
        out: dict = {}
        out["rubric"] = self.rubric
        out["answer_1"] = self.answer_1
        out["answer_2"] = self.answer_2
        out["answer_3"] = self.answer_3
        out["compare_1v2"] = self.compare_1v2
        out["compare_1v3"] = self.compare_1v3
        out["compare_2v3"] = self.compare_2v3
        out["__loom"] = self.loom.to_dict()
        return out


@dataclass
class RankAnswersOutput:
    VERSION: ClassVar[int] = 1
    ranking: list
    dimension_scores: list
    confidence_gap: float
    intransitivity_cycles: int
    rejected_judgments: list
    summary: str

    @classmethod
    def from_dict(cls, d: dict) -> "RankAnswersOutput":
        return cls(
            ranking=d["ranking"],
            dimension_scores=d["dimension_scores"],
            confidence_gap=d["confidence_gap"],
            intransitivity_cycles=d["intransitivity_cycles"],
            rejected_judgments=d["rejected_judgments"],
            summary=d["summary"],
        )

    def to_dict(self) -> dict:
        out: dict = {}
        out["ranking"] = self.ranking
        out["dimension_scores"] = self.dimension_scores
        out["confidence_gap"] = self.confidence_gap
        out["intransitivity_cycles"] = self.intransitivity_cycles
        out["rejected_judgments"] = self.rejected_judgments
        out["summary"] = self.summary
        return out
