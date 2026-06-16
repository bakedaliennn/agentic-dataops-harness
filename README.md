# agentic-dataops-harness

[![CI](https://github.com/OWNER/agentic-dataops-harness/actions/workflows/ci.yml/badge.svg)](https://github.com/OWNER/agentic-dataops-harness/actions/workflows/ci.yml)

> Replace `OWNER` in the badge URL above with your GitHub username once the repo is pushed.

A toolkit for running **LLM agents against real data-engineering work** —
reliably, repeatably, and within a token budget. It is the harness, the
**context engineering**, and the **loop engineering** layer I designed for
driving agents over messy, legacy, real-world data systems.

> This repo is the *agentic infrastructure*, decoupled from any dataset or
> employer. Pair it with a data project (e.g. `logistics-lakehouse`) to see it
> drive an actual pipeline.

---

## The three pillars

### 1. `context/` — Context engineering
Assemble exactly the context an agent needs, and nothing it doesn't.

- **Context assembly** — pull the relevant slices (schemas, samples, docs,
  prior decisions) for a task instead of dumping everything.
- **Pruning & budgeting** — fit within a token budget; drop low-signal context
  first; summarize cold context.
- **Memory store** — a small, file-based, human-readable memory of facts and
  decisions that survives across runs (project memory, not chat history).

### 2. `loop/` — Loop engineering
Turn a one-shot prompt into a controlled iterative loop.

- **Iterate → observe → revise** with explicit **convergence criteria** (stop
  when checks pass, not after N blind retries).
- **Guarded retries** with backoff and a hard step/▮token ceiling.
- **Verifiers** — every loop step is gated by a check (a test, a contract, a
  diff) so the loop optimizes against ground truth, not vibes.

### 3. `harness/` — Execution harness
Run agent+pipeline steps as testable, observable units.

- Deterministic **fixtures** and **golden-output** comparison.
- Structured **run logs** (inputs, outputs, tokens, pass/fail) for every step.
- A thin runner so a data task and its agent driver are exercised the same way
  in CI as locally.

## Tools (`tools/`)

| Tool             | What it does                                                                 |
|------------------|------------------------------------------------------------------------------|
| `pbip/`          | Generic **Power BI `.pbip` / TMDL** catalog extractor — enumerate tables,    |
|                  | columns, measures and relationships from the open `.pbip` project format.    |
| `polars_utils/`  | Reusable Polars helpers (profiling, safe joins, dedup-by-key guards).        |
| `legacy/`        | Adapters for legacy inputs: HTML-table scraping, fixed-width, messy Excel.   |

## Knowledge

`knowledge/data_gotchas.md` — a vendor-neutral catalog of the data-engineering
traps worth encoding into an agent's context so it stops re-learning them
(duplicate-key inflation, silent type coercion, timezone drift, etc.).

## Stack

`Python 3.11` · `Polars` · `pytest` · `ruff` — no API keys required to run the
harness itself; bring your own LLM client where a step needs one.

## Status

🚧 In progress.

- **`context`** — implemented & tested: `ContextBuilder` (relevance-rank + pack
  under a token budget, drops noise), `Pruner` (shrink-to-fit), and a file-based
  `MemoryStore` (one fact per markdown file with frontmatter).
- **`loop`** — implemented & tested: `run_loop(step, verify, …)` with explicit
  `StopReason` (converged / max-steps / budget / no-progress) and
  `retry_with_backoff` (injectable sleep+rng, testable without waiting).
- **`harness`** — implemented & tested: `Runner` captures a structured `RunLog`
  (passed / stop-reason / steps / tokens / per-attempt history) with a `JsonlSink`
  run history, and `GoldenStore` does snapshot-style golden comparison.
- **`tools/pbip`** — implemented & tested: `.pbip`/TMDL + legacy `model.bim`
  catalog extractor (`pbip-catalog` CLI + `extract()` API).
- **`tools/polars_utils`** — implemented & tested: `profile`, `assert_unique` /
  `duplicate_keys`, `safe_join` (match-rate + cardinality validation),
  `coerce_dates`.
- **`tools/legacy`** — implemented & tested: `read_html_tables`,
  `read_fixed_width`, `clean_messy_table` / `read_messy_excel`.

All three pillars (`context` · `loop` · `harness`) and all tools are
implemented — 43 tests green. See `docs/architecture.md`.

## License

MIT — see [LICENSE](LICENSE).
