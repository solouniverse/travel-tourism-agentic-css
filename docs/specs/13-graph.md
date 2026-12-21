# Step 13 — `app/graph.py`

## Purpose

Wire the nodes from step 12 into a LangGraph workflow with conditional routing and a human-approval pause.

## Depends on

- [Step 12](12-agents.md): `TravelState`, the node functions, `route_after_supervisor`.

## Public interface

```python
def build_graph(checkpointer: BaseCheckpointSaver | None = None) -> CompiledStateGraph
```

With no argument, `build_graph` uses an in-memory checkpointer (`InMemorySaver`).

## Behavior

Nodes: `supervisor`, `support`, `booking`, `research`, `response`, `approval`.

| From | To | Condition |
|---|---|---|
| `START` | `supervisor` | always |
| `supervisor` | `support` / `booking` / `research` / `approval` | `route_after_supervisor` |
| `support` | `response` | always |
| `booking` | `response` | always |
| `research` | `response` | always |
| `response` | `END` | always |
| `approval` | `END` | always |

```mermaid
flowchart TD
    S([START]) --> SUP[supervisor]
    SUP -->|support| A[support]
    SUP -->|booking| B[booking]
    SUP -->|research| R[research]
    SUP -->|approval| H[approval]
    A --> RESP[response]
    B --> RESP
    R --> RESP
    RESP --> E([END])
    H -. interrupt / resume .-> H
    H --> E
```

- The approval path does not pass through `response`. Its messages are fixed text, so there is nothing to generate and nothing for the output rail to check.
- A checkpointer is required: `interrupt()` in the approval node saves state there, and the graph is resumed later with the same `thread_id`.
- The caller passes `config={"configurable": {"thread_id": session_id}}` on every invoke. One session is one thread.
- A paused graph is resumed with `Command(resume={"decision": ...})`. A new turn on the same thread is started by invoking with a fresh input dict, which replaces the per-turn keys.
- Input and output guardrails and memory are not graph nodes. `main.py` runs them around the graph ([spec 14](14-main.md)), so a blocked message never reaches an agent.

## Error handling

- Node failures are handled inside the nodes. `build_graph` adds no retry policy.
- An exception that still escapes a node propagates to the caller of `invoke`.

## Acceptance criteria

- `build_graph()` compiles without error.
- Invoking with a research question ends with `final_response` set and `agent_trace` naming `supervisor`, `research` and `response` in that order.
- Invoking with "Cancel my booking ABC123" returns with a pending interrupt whose value has `action` and `summary`; `final_response` is not set.
- Resuming that thread with `{"decision": "approve"}` ends with the fixed approved message; with `{"decision": "reject"}`, the fixed rejected message.
- Two different `thread_id`s do not see each other's pending approval.

## Out of scope

- Durable checkpointing (SQLite, Postgres). Pending approvals are lost when the process restarts.
- Streaming node updates to the client.
- Parallel agents.
