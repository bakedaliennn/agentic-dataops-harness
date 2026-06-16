"""Tests for the loop engine and the backoff retry helper."""

from __future__ import annotations

import pytest

from agentic_harness.loop import (
    Attempt,
    StepResult,
    StopReason,
    Verdict,
    backoff_delay,
    retry_with_backoff,
    run_loop,
)

SECRET = 42


class Bisection:
    """A feedback-driven solver: narrows [lo, hi] using the verifier's hint."""

    def __init__(self) -> None:
        self.lo, self.hi = 0, 100

    def __call__(self, attempt: Attempt) -> StepResult:
        if attempt.last_output is not None:
            if attempt.feedback == "higher":
                self.lo = attempt.last_output + 1
            elif attempt.feedback == "lower":
                self.hi = attempt.last_output - 1
        return StepResult(output=(self.lo + self.hi) // 2, tokens=10)


def _verify_secret(output: int) -> Verdict:
    if output == SECRET:
        return Verdict(passed=True, score=0.0)
    return Verdict(
        passed=False,
        feedback="higher" if output < SECRET else "lower",
        score=float(-abs(output - SECRET)),
    )


def test_loop_converges_with_feedback():
    result = run_loop(Bisection(), _verify_secret, max_steps=10)
    assert result.converged
    assert result.stop_reason is StopReason.CONVERGED
    assert result.output == SECRET
    assert result.steps <= 8  # bisection over 0..100
    assert result.tokens_used == result.steps * 10
    assert result.history[-1].passed


def test_loop_hits_max_steps():
    def const_zero(attempt: Attempt) -> StepResult:
        return StepResult(output=0, tokens=1)

    result = run_loop(const_zero, _verify_secret, max_steps=3)
    assert not result.converged
    assert result.stop_reason is StopReason.MAX_STEPS
    assert result.steps == 3
    assert len(result.history) == 3


def test_loop_stops_on_budget():
    def burn(attempt: Attempt) -> StepResult:
        return StepResult(output=0, tokens=10)

    result = run_loop(burn, _verify_secret, max_steps=100, token_budget=25)
    assert result.stop_reason is StopReason.BUDGET_EXCEEDED
    assert result.tokens_used >= 25


def test_loop_stops_on_no_progress():
    def step_one(attempt: Attempt) -> StepResult:
        return StepResult(output=0, tokens=1)

    def flat(output: int) -> Verdict:
        return Verdict(passed=False, score=-5.0)

    result = run_loop(step_one, flat, max_steps=100, no_progress_patience=2)
    assert result.stop_reason is StopReason.NO_PROGRESS


def test_loop_rejects_bad_max_steps():
    def any_step(attempt: Attempt) -> StepResult:
        return StepResult(output=0)

    with pytest.raises(ValueError):
        run_loop(any_step, _verify_secret, max_steps=0)


def test_retry_succeeds_after_transient_failures():
    calls = {"n": 0}
    slept: list[float] = []

    def flaky() -> str:
        calls["n"] += 1
        if calls["n"] < 3:
            raise ValueError("transient")
        return "ok"

    out = retry_with_backoff(
        flaky, max_attempts=5, base_delay=1.0, jitter=False, sleep=slept.append
    )
    assert out == "ok"
    assert calls["n"] == 3
    assert slept == [1.0, 2.0]  # 1*2^0, 1*2^1


def test_retry_raises_after_max_attempts():
    def always_fails() -> None:
        raise ValueError("always")

    with pytest.raises(ValueError):
        retry_with_backoff(always_fails, max_attempts=3, sleep=lambda _d: None)


def test_retry_only_catches_listed_exceptions():
    def wrong_error() -> None:
        raise KeyError("nope")

    with pytest.raises(KeyError):
        retry_with_backoff(wrong_error, retry_on=(ValueError,), sleep=lambda _d: None)


def test_backoff_delay_is_capped():
    assert backoff_delay(1, base_delay=1.0, factor=2.0, max_delay=10.0) == 1.0
    assert backoff_delay(5, base_delay=1.0, factor=2.0, max_delay=10.0) == 10.0
