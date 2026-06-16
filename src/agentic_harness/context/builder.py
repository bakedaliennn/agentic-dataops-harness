"""Assemble the minimum sufficient context under a token budget.

``ContextBuilder`` always keeps pinned items, then fills the remaining budget with
the most relevant of the rest (greedy by ``relevance * weight``, cheaper first on
ties). ``Pruner`` shrinks a single oversized item to fit, by summarizing (if a
summarizer is provided) or truncating.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace

from agentic_harness.context.items import (
    ContextItem,
    SelectionResult,
    estimate_tokens,
    lexical_relevance,
)


@dataclass
class ContextBuilder:
    token_estimator: Callable[[str], int] = estimate_tokens
    scorer: Callable[[str, ContextItem], float] = lexical_relevance

    def select(
        self,
        items: list[ContextItem],
        query: str,
        *,
        budget: int,
        min_relevance: float = 0.0,
    ) -> SelectionResult:
        """Keep pinned items, then fill the budget with the most relevant of the rest.

        Non-pinned items scoring ``<= min_relevance`` are dropped as noise (the
        default of ``0.0`` excludes items with no query overlap), so leftover
        budget is never padded with irrelevant context.
        """
        pinned = [it for it in items if it.pinned]
        rest = [it for it in items if not it.pinned]
        scored = [(self.scorer(query, it) * it.weight, it) for it in rest]
        scored.sort(
            key=lambda pair: (pair[0], -pair[1].cost(self.token_estimator)),
            reverse=True,
        )

        selected = list(pinned)
        total = sum(it.cost(self.token_estimator) for it in pinned)
        dropped: list[ContextItem] = []
        for score, it in scored:
            cost = it.cost(self.token_estimator)
            if score <= min_relevance or total + cost > budget:
                dropped.append(it)
            else:
                selected.append(it)
                total += cost
        return SelectionResult(items=selected, total_tokens=total, budget=budget, dropped=dropped)


@dataclass
class Pruner:
    token_estimator: Callable[[str], int] = estimate_tokens
    summarizer: Callable[[str, int], str] | None = None
    ellipsis: str = " …"

    def fit(self, item: ContextItem, max_tokens: int) -> ContextItem:
        if item.cost(self.token_estimator) <= max_tokens:
            return item
        if self.summarizer is not None:
            content = self.summarizer(item.content, max_tokens)
        else:
            keep = max(0, max_tokens * 4 - len(self.ellipsis))
            content = item.content[:keep].rstrip() + self.ellipsis
        return replace(item, content=content, tokens=None)
