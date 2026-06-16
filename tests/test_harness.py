"""Tests for the execution harness: Runner, RunLog, JsonlSink, GoldenStore."""

from __future__ import annotations

import json

import pytest

from agentic_harness.harness import GoldenStore, JsonlSink, Runner
from agentic_harness.loop import StepResult, Verdict

SECRET = 42


def _make_solver():
    state = {"lo": 0, "hi": 100}

    def step(attempt):
        if attempt.last_output is not None:
            if attempt.feedback == "higher":
                state["lo"] = attempt.last_output + 1
            elif attempt.feedback == "lower":
                state["hi"] = attempt.last_output - 1
        return StepResult(output=(state["lo"] + state["hi"]) // 2, tokens=10)

    return step


def _verify(output):
    if output == SECRET:
        return Verdict(passed=True)
    return Verdict(
        passed=False,
        feedback="higher" if output < SECRET else "lower",
        score=float(-abs(output - SECRET)),
    )


def test_runner_captures_converged_run():
    log = Runner().run("seek", _make_solver(), _verify, max_steps=10)
    assert log.passed
    assert log.stop_reason == "converged"
    assert log.output == SECRET
    assert log.steps > 0
    assert log.tokens == log.steps * 10
    assert len(log.attempts) == log.steps
    assert log.attempts[-1]["passed"] is True
    assert log.started_at
    assert log.duration_s >= 0.0


def test_runner_captures_non_convergence():
    def stuck(attempt):
        return StepResult(output=0, tokens=1)

    log = Runner().run("stuck", stuck, _verify, max_steps=3)
    assert not log.passed
    assert log.stop_reason == "max_steps"
    assert log.steps == 3


def test_runner_captures_exception():
    def boom(attempt):
        raise RuntimeError("kaboom")

    log = Runner().run("boom", boom, _verify, max_steps=3)
    assert not log.passed
    assert log.stop_reason == "error"
    assert "RuntimeError" in (log.error or "")
    assert "kaboom" in (log.error or "")


def test_jsonl_sink_appends_one_line_per_run(tmp_path):
    sink = JsonlSink(tmp_path / "runs.jsonl")
    runner = Runner(sink=sink)
    runner.run("a", _make_solver(), _verify, max_steps=10)

    def stuck(attempt):
        return StepResult(output=0, tokens=1)

    runner.run("b", stuck, _verify, max_steps=2)

    lines = (tmp_path / "runs.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    records = [json.loads(line) for line in lines]
    assert {r["name"] for r in records} == {"a", "b"}


def test_golden_creates_then_matches(tmp_path):
    creating = GoldenStore(tmp_path, update=True)
    payload = {"tables": 3, "measures": ["Total Amount", "Order Count"]}
    first = creating.check("catalog", payload)
    assert first.created and first.matched

    verifying = GoldenStore(tmp_path, update=False)
    assert verifying.check("catalog", payload).matched
    # dict key order is irrelevant (keys are sorted in the canonical form)
    reordered = {"measures": ["Total Amount", "Order Count"], "tables": 3}
    assert verifying.check("catalog", reordered).matched


def test_golden_detects_mismatch(tmp_path):
    GoldenStore(tmp_path, update=True).check("x", {"v": 1})
    verifying = GoldenStore(tmp_path, update=False)

    result = verifying.check("x", {"v": 2})
    assert not result.matched
    assert result.expected == {"v": 1}
    with pytest.raises(AssertionError):
        verifying.assert_match("x", {"v": 2})


def test_golden_missing_without_update_fails(tmp_path):
    store = GoldenStore(tmp_path, update=False)
    assert not store.check("nope", {"a": 1}).matched
