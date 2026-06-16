"""Golden-file comparison for outputs (snapshot testing).

Compares an output against a stored canonical JSON artifact. Dict key order is
irrelevant (keys are sorted); update mode (re)writes goldens, gated by the
``UPDATE_GOLDENS`` env var or an explicit flag.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, indent=2, default=str) + "\n"


def _env_update() -> bool:
    return os.environ.get("UPDATE_GOLDENS", "").lower() in {"1", "true", "yes"}


@dataclass
class GoldenResult:
    name: str
    matched: bool
    expected: Any = None
    actual: Any = None
    created: bool = False  # golden was (re)written in update mode


class GoldenStore:
    def __init__(self, root: str | Path, *, update: bool | None = None) -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.update = _env_update() if update is None else update

    def _path(self, name: str) -> Path:
        return self.root / f"{name}.json"

    def check(self, name: str, actual: Any) -> GoldenResult:
        path = self._path(name)
        canonical = _canonical(actual)

        if not path.exists():
            if self.update:
                path.write_text(canonical, encoding="utf-8")
                return GoldenResult(
                    name, matched=True, expected=actual, actual=actual, created=True
                )
            return GoldenResult(name, matched=False, expected=None, actual=actual)

        expected_text = path.read_text(encoding="utf-8")
        if expected_text == canonical:
            return GoldenResult(
                name, matched=True, expected=json.loads(expected_text), actual=actual
            )
        if self.update:
            path.write_text(canonical, encoding="utf-8")
            return GoldenResult(name, matched=True, expected=actual, actual=actual, created=True)
        return GoldenResult(name, matched=False, expected=json.loads(expected_text), actual=actual)

    def assert_match(self, name: str, actual: Any) -> GoldenResult:
        result = self.check(name, actual)
        if not result.matched:
            raise AssertionError(
                f"golden mismatch for {name!r} (set UPDATE_GOLDENS=1 to (re)create)"
            )
        return result
