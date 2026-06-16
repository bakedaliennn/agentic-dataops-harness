"""Context items, token estimation and lexical relevance.

Deliberately dependency-light: token cost is a character heuristic and relevance
is lexical term-overlap, both **injectable** so a real tokenizer or an embedding
scorer can be dropped in without touching the selection logic.
"""

from __future__ import annotations

import math
import re
from collections.abc import Callable
from dataclasses import dataclass, field

_WORD = re.compile(r"[a-z0-9]+")


def estimate_tokens(text: str) -> int:
    """Rough token count (~4 chars/token). Good enough for budgeting; swappable."""
    if not text:
        return 0
    return max(1, math.ceil(len(text) / 4))


def tokenize(text: str) -> set[str]:
    """Lowercase word set used for lexical relevance."""
    return set(_WORD.findall(text.lower()))


@dataclass
class ContextItem:
    id: str
    content: str
    kind: str = "doc"  # schema | sample | doc | decision | memory ...
    title: str | None = None
    weight: float = 1.0  # prior importance multiplier
    pinned: bool = False  # always include (e.g. the task instructions)
    tokens: int | None = None  # cached cost; computed from content if None

    def cost(self, estimator: Callable[[str], int] = estimate_tokens) -> int:
        return self.tokens if self.tokens is not None else estimator(self.content)


def lexical_relevance(query: str, item: ContextItem) -> float:
    """Fraction of query terms present in the item's title+content (0..1)."""
    q = tokenize(query)
    if not q:
        return 0.0
    text = tokenize(f"{item.title or ''} {item.content}")
    if not text:
        return 0.0
    return len(q & text) / len(q)


@dataclass
class SelectionResult:
    items: list[ContextItem]
    total_tokens: int
    budget: int
    dropped: list[ContextItem] = field(default_factory=list)

    @property
    def over_budget(self) -> bool:
        return self.total_tokens > self.budget

    def render(self, *, separator: str = "\n\n") -> str:
        blocks = []
        for it in self.items:
            header = f"# {it.title}\n" if it.title else ""
            blocks.append(f"{header}{it.content}")
        return separator.join(blocks)
