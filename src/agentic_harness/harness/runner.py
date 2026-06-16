"""Runner: execute a verifier-gated task and capture a structured RunLog.

Wraps :func:`run_loop` with timing and error capture, and optionally emits each
RunLog to a sink (e.g. a JSONL file) so runs are observable and CI-comparable.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from agentic_harness.harness.runlog import RunLog
from agentic_harness.loop import run_loop
from agentic_harness.loop.engine import AttemptRecord, Step, Verifier


def _attempt_to_dict(record: AttemptRecord) -> dict[str, Any]:
    return {
        "index": record.index,
        "passed": record.passed,
        "score": record.score,
        "tokens": record.tokens,
        "feedback": record.feedback,
    }


@dataclass
class Runner:
    sink: Callable[[RunLog], None] | None = None

    def run(
        self,
        name: str,
        step: Step,
        verify: Verifier,
        *,
        max_steps: int = 5,
        token_budget: int | None = None,
        no_progress_patience: int | None = None,
    ) -> RunLog:
        start = time.perf_counter()
        started_at = datetime.now(UTC).isoformat()
        try:
            result = run_loop(
                step,
                verify,
                max_steps=max_steps,
                token_budget=token_budget,
                no_progress_patience=no_progress_patience,
            )
            log = RunLog(
                name=name,
                passed=result.converged,
                stop_reason=result.stop_reason.value,
                steps=result.steps,
                tokens=result.tokens_used,
                duration_s=time.perf_counter() - start,
                output=result.output,
                started_at=started_at,
                attempts=[_attempt_to_dict(a) for a in result.history],
            )
        except Exception as exc:
            log = RunLog(
                name=name,
                passed=False,
                stop_reason="error",
                duration_s=time.perf_counter() - start,
                error=f"{type(exc).__name__}: {exc}",
                started_at=started_at,
            )
        if self.sink is not None:
            self.sink(log)
        return log


class JsonlSink:
    """Append each RunLog as a JSON line — a simple, durable run history."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def __call__(self, log: RunLog) -> None:
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(log.to_json() + "\n")
