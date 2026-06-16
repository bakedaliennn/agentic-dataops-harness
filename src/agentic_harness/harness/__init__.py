"""Execution harness.

Run agent + pipeline steps as testable, observable units, and pin their outputs
against goldens.

    from agentic_harness.harness import Runner, JsonlSink, GoldenStore

    runner = Runner(sink=JsonlSink("runs/history.jsonl"))
    log = runner.run("reconcile", step, verify, max_steps=8, token_budget=2000)
    # log: passed / stop_reason / steps / tokens / duration / per-attempt history

    goldens = GoldenStore("tests/goldens")
    goldens.assert_match("catalog", catalog.to_polars()["measures"].to_dicts())

Pieces
------
- Runner / RunLog : execute a verifier-gated task; capture a structured log.
- JsonlSink       : durable, append-only run history (one JSON line per run).
- GoldenStore     : snapshot-style golden comparison with an update mode.

Fixtures (deterministic inputs) are kept as plain files plus seeded RNGs — see
the synthetic generators in companion projects for the pattern.
"""

from agentic_harness.harness.golden import GoldenResult, GoldenStore
from agentic_harness.harness.runlog import RunLog
from agentic_harness.harness.runner import JsonlSink, Runner

__all__ = [
    "Runner",
    "RunLog",
    "JsonlSink",
    "GoldenStore",
    "GoldenResult",
]
