"""Loop engineering.

Turn a one-shot call into a controlled, verifier-gated loop:

    from agentic_harness.loop import run_loop, StepResult, Verdict, StopReason

    def step(attempt):
        guess = propose(attempt.feedback)          # your LLM / tool call
        return StepResult(output=guess, tokens=42)

    def verify(output):
        if is_good(output):
            return Verdict(passed=True)
        return Verdict(passed=False, feedback="try X", score=quality(output))

    result = run_loop(step, verify, max_steps=8, token_budget=2000)
    assert result.converged  # stopped because the verifier passed, not by luck

Principle: stop when a verifier passes, never after N blind retries. Hard
ceilings (``max_steps``, ``token_budget``) and ``no_progress_patience`` guarantee
termination, each surfaced as an explicit :class:`StopReason`.

See :func:`retry_with_backoff` for guarded retries of flaky calls (a different
concern from converging a loop).
"""

from agentic_harness.loop.backoff import backoff_delay, retry_with_backoff
from agentic_harness.loop.engine import (
    Attempt,
    AttemptRecord,
    LoopResult,
    StepResult,
    StopReason,
    Verdict,
    run_loop,
)

__all__ = [
    "run_loop",
    "StopReason",
    "Attempt",
    "StepResult",
    "Verdict",
    "AttemptRecord",
    "LoopResult",
    "retry_with_backoff",
    "backoff_delay",
]
