# Step 12 — `app/agents.py`

## Purpose

Define the shared graph state and the six nodes: Supervisor, Support, Booking, Research, Response and Approval.

## Depends on

- [Step 6](06-config.md): `get_llm()`, `get_fast_llm()`.
- [Step 7](07-ateve.md): `search`, `format_evidence`, `extract_sources`, `AteveError`.
- [Model rules](README.md#models).

## Public interface

```python
Route = Literal["support", "booking", "research", "approval"]

class TravelState(TypedDict, total=False):
    # input, set by main.py
    session_id: str
    user_message: str
    memory: list[str]
    compare_tokens: bool
    # set by supervisor
    route: Route
    approval: dict | None        # {"action", "summary", "status"}
    # set by specialist nodes
    instructions: str            # role guidance for the Response Agent
    evidence_text: str           # formatted evidence, "" if none
    sources: list[dict]          # [{"title", "url"}]
    token_usage: dict | None     # {"highlights", "full_text", "saved_pct"}
    # set by response or approval node
    final_response: str
    # appended by every node
    agent_trace: list[str]

def supervisor_node(state: TravelState) -> dict
def support_node(state: TravelState) -> dict
def booking_node(state: TravelState) -> dict
def research_node(state: TravelState) -> dict
def response_node(state: TravelState) -> dict
def approval_node(state: TravelState) -> dict
def route_after_supervisor(state: TravelState) -> Route
```

Each node returns only the keys it changes. Each node also returns `agent_trace` as the incoming list plus one short entry describing what it did (for example `"Supervisor: routed to research"`). `agent_trace` has no reducer; `main.py` starts every turn with `[]`.

## Behavior

There is one generation call per turn, made by the Response Agent. Support, Booking and Research prepare its inputs and make no LLM call of their own. This matches the architecture, where all three feed a single Response Agent, and keeps cost and latency to one fast call plus one main call.

### Supervisor

- Calls the fast model with structured output (`method="json_schema"`) for this schema: `route: Route`, `action: "cancel" | "refund" | "change" | None`, `summary: str`.
- Input: the user message and the recalled memory.
- Routing rules, in priority order:
  1. `approval`: the user asks the assistant to carry out a cancellation, a refund or a change to an existing booking.
  2. `research`: the answer depends on current facts, such as visa and entry rules, travel advisories, flight disruptions, strikes, weather, opening times or prices.
  3. `booking`: guidance on how booking, cancellation or refunds work, with no request to carry one out.
  4. `support`: everything else, including greetings and general travel help.
- For `approval`, sets `approval = {"action", "summary", "status": "pending"}`, where `summary` is one sentence a human approver can act on (what, which booking reference if given). Otherwise `approval` is `None`.

### Support

Sets `instructions` to guidance for a friendly general travel-help answer. Sets `evidence_text = ""` and `sources = []`.

### Booking

Sets `instructions` to guidance for explaining booking, cancellation and refund processes. The guidance must say that the assistant cannot see or change real bookings, and that carrying out a cancellation or refund needs human approval. Sets `evidence_text = ""` and `sources = []`.

### Research

- Calls `search(user_message, max_results=5, include_text=state["compare_tokens"])`.
- Sets `evidence_text = format_evidence(results)` and `sources = extract_sources(results)`.
- Sets `instructions` to: answer only from the evidence, cite with `[n]` markers that match the evidence numbers, give the publication date when it matters, and say so plainly if the evidence does not answer the question.
- When `compare_tokens` is true, counts the input tokens of the response prompt built with Highlights and again with full text (`format_evidence(results, use_full_text=True)`), using the model's token counting through `ChatAnthropic`. Sets `token_usage = {"highlights": int, "full_text": int, "saved_pct": float}`. The answer is always generated from Highlights.

### Response

- Calls the main model once. System prompt: the assistant's role, the node `instructions`, and standing rules (be concise, do not invent booking details, do not claim an action was carried out). User content: recalled memory, the evidence text if any, and the user message.
- Sets `final_response` to the model's text.
- Does not append a source list to the text. Sources travel in `sources` and are rendered by the UI.

### Approval

- Calls LangGraph's `interrupt()` with `{"action", "summary"}` from `state["approval"]`. Execution pauses here until `main.py` resumes the graph.
- On resume, the value is `{"decision": "approve" | "reject"}`.
- Sets `approval.status` to `"approved"` or `"rejected"` and `final_response` to a fixed message:
  - approved: "Your {action} request has been approved and passed to our support team. You will receive a confirmation by email."
  - rejected: "Your {action} request was not approved. Please contact our support team if you would like it reviewed."
- Makes no LLM call. Code before the `interrupt()` call runs again on resume, so it must have no side effects.

### `route_after_supervisor`

Returns `state["route"]`.

## Error handling

- Supervisor: if the model call fails, returns malformed output or refuses, route to `support` and record the fallback in `agent_trace`.
- Research: on `AteveError`, continue with `evidence_text = ""`, `sources = []` and instructions telling the Response Agent to say that live information is unavailable right now and to avoid answering from memory as if it were current.
- Research: a failure in token counting sets `token_usage = None` and does not affect the answer.
- Response: if the model call fails or ends with `stop_reason: "refusal"`, set `final_response` to "Sorry, I couldn't prepare an answer to that. Please try rephrasing your question." Do not raise.

## Acceptance criteria

| User message | Expected route |
|---|---|
| "Hi, can you help me plan a trip?" | `support` |
| "How do refunds work if I cancel a hotel?" | `booking` |
| "Is there a rail strike in France this week?" | `research` |
| "Cancel my booking ABC123." | `approval`, with `action == "cancel"` and "ABC123" in `summary` |

- A research turn produces a `final_response` containing at least one `[n]` marker and a `sources` list with at least `n` entries.
- With the Ateve key removed, a research turn still returns a `final_response`, and `sources` is `[]`.
- Each completed turn has at least two entries in `agent_trace`: the supervisor and one other node.
- No call in this file sets `temperature` or forces a tool choice.

## Out of scope

- A real booking system. Approval records a decision; it does not cancel or refund anything.
- Multi-step tool loops, or agents handing work to each other.
- Rewriting the search query. The user message is the query.
