"""RunLog: a structured, serializable record of a single run."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class RunLog:
    name: str
    passed: bool
    stop_reason: str | None = None
    steps: int = 0
    tokens: int = 0
    duration_s: float = 0.0
    output: Any = None
    error: str | None = None
    started_at: str = ""
    attempts: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def to_json(self) -> str:
        # default=str keeps non-JSON-native outputs serializable for the run history.
        return json.dumps(self.to_dict(), default=str, sort_keys=True)
