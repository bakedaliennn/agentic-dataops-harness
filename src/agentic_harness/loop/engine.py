"""Loop engineering: a controlled, verifier-gated iteration loop.

Turns a one-shot call into an ``iterate -> observe -> revise`` loop that stops
when a verifier passes — never after N blind retries. Hard ceilings on steps and
tokens guarantee termination; an optional no-progress patience stops a stalled
loop early.

Provider-agnostic: a ``step`` is any callable (wrap your LLM or tool call); a
``verifier`` is any callable returning a :class:`Verdict`. No SDK or API key is
required to run the loop itself.
"""

from __future__ import annotations

import enum
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Protocol


class StopReason(enum.Enum):
    CONVERGED = "converged"
    MAX_STEPS = "max_steps"
    BUDGET_EXCEEDED = "budget_exceeded"
    NO_PROGRESS = "no_progress"


@dataclass
class Attempt:
    """What a step receives: its index, and feedback/output from the prior try."""

    index: int
    feedback: str | None = None
    last_output: Any = None


@dataclass
class StepResult:
    """What a step returns: its output and the tokens it consumed (for budgeting)."""

    output: Any
    tokens: int = 0


@dataclass
class Verdict:
    """A verifier's judgment of an output."""

    passed: bool
    feedback: str | None = None
    score: float | None = None  # higher = better; used for no-progress detection


@dataclass
class AttemptRecord:
    index: int
    passed: bool
    score: float | None
    tokens: int
    feedback: str | None


@dataclass
class LoopResult:
    output: Any
    stop_reason: StopReason
    steps: int
    tokens_used: int
    history: list[AttemptRecord] = field(default_factory=list)

    @property
    def converged(self) -> bool:
        return self.stop_reason is StopReason.CONVERGED


class Step(Protocol):
    def __call__(self, attempt: Attempt) -> StepResult: ...


class Verifier(Protocol):
    def __call__(self, output: Any) -> Verdict: ...


def run_loop(
    step: Step,
    verify: Verifier,
    *,
    max_steps: int = 5,
    token_budget: int | None = None,
    no_progress_patience: int | None = None,
    on_attempt: Callable[[AttemptRecord], None] | None = None,
) -> LoopResult:
    """Iterate ``step`` until ``verify`` passes or a ceiling is reached.

    Parameters
    ----------
    max_steps : hard ceiling on iterations.
    token_budget : stop once accumulated step tokens reach this (None = no limit).
    no_progress_patience : stop after this many steps without a better score.
    on_attempt : optional observer called with each :class:`AttemptRecord`.
    """
    if max_steps <= 0:
        raise ValueError("max_steps must be >= 1")

    tokens_used = 0
    feedback: str | None = None
    last_output: Any = None
    history: list[AttemptRecord] = []
    best_score: float | None = None
    stale = 0

    for index in range(max_steps):
        if token_budget is not None and tokens_used >= token_budget:
            return LoopResult(last_output, StopReason.BUDGET_EXCEEDED, index, tokens_used, history)

        result = step(Attempt(index=index, feedback=feedback, last_output=last_output))
        tokens_used += max(0, result.tokens)
        last_output = result.output

        verdict = verify(result.output)
        record = AttemptRecord(
            index, verdict.passed, verdict.score, result.tokens, verdict.feedback
        )
        history.append(record)
        if on_attempt is not None:
            on_attempt(record)

        if verdict.passed:
            return LoopResult(result.output, StopReason.CONVERGED, index + 1, tokens_used, history)

        feedback = verdict.feedback

        if token_budget is not None and tokens_used >= token_budget:
            return LoopResult(
                last_output, StopReason.BUDGET_EXCEEDED, index + 1, tokens_used, history
            )

        if no_progress_patience is not None and verdict.score is not None:
            if best_score is None or verdict.score > best_score:
                best_score = verdict.score
                stale = 0
            else:
                stale += 1
                if stale >= no_progress_patience:
                    return LoopResult(
                        last_output, StopReason.NO_PROGRESS, index + 1, tokens_used, history
                    )

    return LoopResult(last_output, StopReason.MAX_STEPS, max_steps, tokens_used, history)
