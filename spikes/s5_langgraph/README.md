# Spike S5 — LangGraph Multi-Agent Orchestration

**Goal**: Validate the LangGraph Supervisor + 3-agent topology, AsyncPostgresSaver
multi-turn memory, and establish the thread naming convention.

**Status**: ✅ Complete — graph structure and thread naming migrated in Task 0.6.

## Key findings

- LangGraph 0.2.x with `AsyncPostgresSaver` successfully persists conversation
  threads across requests with zero additional infrastructure
- Single `GlobalState` (TypedDict with `add_messages` reducer) is sufficient for
  the MVP; sub-graphs can share state cleanly
- Thread naming convention: `{family_id}:{user_id}:{session_type}` provides
  natural multi-tenant isolation without extra filtering
- Supervisor → conditional routing adds ~50 ms overhead (acceptable)

## Thread naming convention (locked)

```
{family_id}:{user_id}:analyst    — Analyst Agent conversation
{family_id}:{user_id}:planner    — Planner Agent conversation
{family_id}:{user_id}:bookkeeper — Bookkeeper one-shot flows
```

## Artefacts produced

| File | Description |
|---|---|
| `supervisor_poc.py` | Proof-of-concept Supervisor graph |
| `thread_naming.py` | Thread naming utility (migrated in Task 0.6) |
| `memory_test.py` | Multi-turn memory round-trip tests |
