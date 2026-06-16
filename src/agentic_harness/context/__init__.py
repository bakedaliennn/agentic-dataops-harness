"""Context engineering.

Assemble the *minimum sufficient* context for a task and keep it within a token
budget, and persist project memory across runs.

    from agentic_harness.context import ContextBuilder, MemoryStore

    store = MemoryStore(".memory")
    items = store.as_context_items() + task_items
    selection = ContextBuilder().select(items, query="reconcile payments", budget=4000)
    prompt = selection.render()   # fits the budget; pinned items always kept

Pieces
------
- ContextItem / SelectionResult : the unit of context and a selection outcome.
- ContextBuilder                : relevance-rank and pack under a token budget.
- Pruner                        : shrink a single oversized item (summarize/truncate).
- MemoryStore / MemoryFact      : file-based, human-readable memory (one fact per file).
- estimate_tokens / tokenize / lexical_relevance : the swappable defaults.
"""

from agentic_harness.context.builder import ContextBuilder, Pruner
from agentic_harness.context.items import (
    ContextItem,
    SelectionResult,
    estimate_tokens,
    lexical_relevance,
    tokenize,
)
from agentic_harness.context.memory import MemoryFact, MemoryStore, slugify

__all__ = [
    "ContextBuilder",
    "Pruner",
    "ContextItem",
    "SelectionResult",
    "MemoryStore",
    "MemoryFact",
    "estimate_tokens",
    "tokenize",
    "lexical_relevance",
    "slugify",
]
