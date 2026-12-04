"""The data that describes one generated task, before and after validation."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass
class FeatureIdea:
    slug: str
    title: str
    category: str  # one of the variation axes in ideas.AXES
    summary: str
    touches: list[str]  # source files expected to change
    behaviours: list[str]  # concrete, testable behaviours


@dataclass
class TaskSpec:
    idea: FeatureIdea
    base_commit: str
    instruction: str = ""
    solution_patch: str = ""
    feature_tests: str = ""  # contents of tests/test_task_feature.py
    fail_to_pass: list[str] = field(default_factory=list)
    pass_to_pass: list[str] = field(default_factory=list)
    validation: dict = field(default_factory=dict)
    attempts: int = 0
    model: str = ""

    def save(self, path: Path) -> None:
        path.write_text(json.dumps(asdict(self), indent=2))

    @classmethod
    def load(cls, path: Path) -> "TaskSpec":
        raw = json.loads(path.read_text())
        raw["idea"] = FeatureIdea(**raw["idea"])
        return cls(**raw)
