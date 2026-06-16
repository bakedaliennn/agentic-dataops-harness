"""Execution harness.

Run agent + pipeline steps as testable, observable units.

Intended surface
----------------
- Runner       : execute a step with fixtures and capture a structured RunLog.
- RunLog       : inputs, outputs, token usage, pass/fail, timing — one per step.
- golden       : compare an output against a stored golden artifact.
- fixtures     : deterministic inputs for repeatable runs (local & CI).
"""
