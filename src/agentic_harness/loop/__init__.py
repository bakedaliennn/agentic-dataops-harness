"""Loop engineering.

Turn a one-shot call into a controlled, verifiable loop.

Intended surface
----------------
- Loop        : iterate(step, verify, *, max_steps, token_budget) -> Result.
- Verifier    : protocol for a check that gates each step (test, contract, diff).
- StopReason  : CONVERGED | MAX_STEPS | BUDGET_EXCEEDED | NO_PROGRESS.
- backoff     : guarded retry policy with jitter and a hard ceiling.

Principle: stop when a verifier passes, never after N blind retries.
"""
