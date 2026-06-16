"""Context engineering.

Assemble the *minimum sufficient* context for a task and keep it within a token
budget.

Intended surface
----------------
- ContextBuilder : collect candidate context items (schemas, samples, docs,
  prior decisions), score by relevance, select under a budget.
- Pruner         : drop/summarize low-signal items when over budget.
- MemoryStore    : file-based, human-readable project memory (facts & decisions)
  that persists across runs — one fact per file with frontmatter.
"""
