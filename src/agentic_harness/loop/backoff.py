"""Guarded retry with exponential backoff and jitter.

Distinct from :func:`run_loop`: this retries a *flaky* call (transient errors)
up to a hard ceiling, whereas the loop iterates toward a verifier. ``sleep`` and
``rng`` are injectable so retry behavior is testable without real waiting.
"""

from __future__ import annotations

import random
import time
from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")


def backoff_delay(attempt: int, *, base_delay: float, factor: float, max_delay: float) -> float:
    """Un-jittered delay (seconds) for a 1-based ``attempt`` number, capped at ``max_delay``."""
    return min(max_delay, base_delay * (factor ** (attempt - 1)))


def retry_with_backoff(
    fn: Callable[[], T],
    *,
    max_attempts: int = 3,
    base_delay: float = 0.5,
    factor: float = 2.0,
    max_delay: float = 30.0,
    jitter: bool = True,
    retry_on: tuple[type[Exception], ...] = (Exception,),
    sleep: Callable[[float], None] = time.sleep,
    rng: random.Random | None = None,
) -> T:
    """Call ``fn`` until it succeeds or ``max_attempts`` is exhausted.

    Retries only on ``retry_on`` exceptions; anything else propagates immediately.
    On the final attempt the exception is re-raised (no extra sleep).
    """
    if max_attempts < 1:
        raise ValueError("max_attempts must be >= 1")
    rng = rng or random.Random()

    attempt = 0
    while True:
        try:
            return fn()
        except retry_on:
            attempt += 1
            if attempt >= max_attempts:
                raise
            delay = backoff_delay(
                attempt, base_delay=base_delay, factor=factor, max_delay=max_delay
            )
            if jitter:
                delay = rng.uniform(0, delay)
            sleep(delay)
