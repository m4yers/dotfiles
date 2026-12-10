# generated from io.yaml v2 by $LOOM task io-python — do not edit
from dataclasses import dataclass
from typing import ClassVar


@dataclass
class ScanAgentSurfaceInput:
    VERSION: ClassVar[int] = 2
    workspace_abs: str
    audit_dir: str

    @classmethod
    def from_dict(cls, d: dict) -> "ScanAgentSurfaceInput":
        return cls(
            workspace_abs=d["workspace_abs"],
            audit_dir=d["audit_dir"],
        )

    def to_dict(self) -> dict:
        out: dict = {}
        out["workspace_abs"] = self.workspace_abs
        out["audit_dir"] = self.audit_dir
        return out


@dataclass
class ScanAgentSurfaceOutput:
    VERSION: ClassVar[int] = 2
    surface_path: str
    instruction_files: list
    lint_configs: list
    dep_rule_configs: list
    ci_files: list
    verification_tools: list
    cli_entrypoints: list
    feature_map_paths: list
    comment_stats: dict
    skill_files: list
    largest_files: list
    test_smells: dict
    self_verification_tools: list
    intent_doc_paths: list
    risk_zone_paths: list

    @classmethod
    def from_dict(cls, d: dict) -> "ScanAgentSurfaceOutput":
        return cls(
            surface_path=d["surface_path"],
            instruction_files=d["instruction_files"],
            lint_configs=d["lint_configs"],
            dep_rule_configs=d["dep_rule_configs"],
            ci_files=d["ci_files"],
            verification_tools=d["verification_tools"],
            cli_entrypoints=d["cli_entrypoints"],
            feature_map_paths=d["feature_map_paths"],
            comment_stats=d["comment_stats"],
            skill_files=d["skill_files"],
            largest_files=d["largest_files"],
            test_smells=d["test_smells"],
            self_verification_tools=d["self_verification_tools"],
            intent_doc_paths=d["intent_doc_paths"],
            risk_zone_paths=d["risk_zone_paths"],
        )

    def to_dict(self) -> dict:
        out: dict = {}
        out["surface_path"] = self.surface_path
        out["instruction_files"] = self.instruction_files
        out["lint_configs"] = self.lint_configs
        out["dep_rule_configs"] = self.dep_rule_configs
        out["ci_files"] = self.ci_files
        out["verification_tools"] = self.verification_tools
        out["cli_entrypoints"] = self.cli_entrypoints
        out["feature_map_paths"] = self.feature_map_paths
        out["comment_stats"] = self.comment_stats
        out["skill_files"] = self.skill_files
        out["largest_files"] = self.largest_files
        out["test_smells"] = self.test_smells
        out["self_verification_tools"] = self.self_verification_tools
        out["intent_doc_paths"] = self.intent_doc_paths
        out["risk_zone_paths"] = self.risk_zone_paths
        return out
