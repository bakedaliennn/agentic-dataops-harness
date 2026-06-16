# Architecture

The harness drives an LLM agent over a data task as a **verified loop** fed by
**engineered context**, and records every step.

```mermaid
flowchart TB
    subgraph context [context engineering]
        A[assemble relevant slices] --> P[prune / budget]
        M[(memory store)] --> A
    end
    subgraph loop [loop engineering]
        S[step: agent acts] --> V{verifier passes?}
        V -- no --> S
        V -- yes --> D[done: CONVERGED]
        S -. ceiling .-> X[BUDGET / MAX_STEPS]
    end
    subgraph harness [execution harness]
        R[runner + fixtures] --> L[(structured run logs)]
        G[golden compare]
    end
    P --> S
    S --> R
```

## Design principles

1. **Minimum sufficient context.** Relevance-select and budget; don't dump.
2. **Verify, don't hope.** Every loop step is gated by a real check (test,
   data contract, diff). Convergence is defined by a passing verifier.
3. **Hard ceilings.** Steps and tokens are bounded; loops terminate with an
   explicit `StopReason`.
4. **Everything is observable.** Each run emits a structured log (inputs,
   outputs, tokens, pass/fail) so behavior is auditable and CI-comparable.
5. **Bring your own model.** The harness is provider-agnostic; LLM clients plug
   in at the step boundary. No keys required to run the harness itself.

## Why decoupled from data

Keeping the agentic infrastructure separate from any dataset means it can drive
*any* pipeline. The companion `logistics-lakehouse` project is one such target.
