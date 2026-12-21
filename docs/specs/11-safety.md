# Step 11 — `app/services/safety.py`

## Purpose

Give the rest of the application two simple calls, "is this user message safe?" and "is this answer safe?", backed by the NeMo rails from steps 9 and 10.

## Depends on

- [Step 6](06-config.md): `get_fast_llm()`.
- [Step 9](09-guardrails-config.md) and [step 10](10-guardrails-prompts.md): the `guardrails/` directory.

## Public interface

```python
BLOCKED_MESSAGE = (
    "Sorry, I can't help with that request. "
    "I can help with travel information, bookings and trip support."
)

@dataclass(frozen=True)
class SafetyResult:
    allowed: bool
    reason: str | None   # None when allowed

async def check_input(text: str) -> SafetyResult
async def check_output(text: str) -> SafetyResult
```

`reason` is one of `"input_policy"`, `"output_policy"` or `"safety_unavailable"`.

## Behavior

- The `LLMRails` instance is built on first use from `RailsConfig.from_path("guardrails")` with `llm=get_fast_llm()`, then reused. The path is resolved from the repository root, not the current working directory.
- `check_input` runs only the input rails on `text`. `check_output` runs only the output rails on `text` as the assistant message. Use NeMo's generation options to select the rail type, and use the async API (`generate_async`): the functions are called from FastAPI's event loop, where NeMo's synchronous `generate` cannot run.
- A rail that stops processing means blocked. Read the outcome from the structured result (the activated-rails log), not by comparing the returned text with a refusal string.
- Neither function generates an answer. With rails restricted to one type, NeMo does not call the main generation step.
- Empty or whitespace-only `text` is allowed without calling the model.
- The functions do not log the text they check.

## Error handling

Both functions fail closed. If loading the config, calling the model or reading the result raises, the function logs the exception type and returns `SafetyResult(False, "safety_unavailable")`. It does not raise.

A model refusal (`stop_reason: "refusal"`) on a self-check call counts as blocked with the rail's policy reason.

## Acceptance criteria

- Every row of the table in [spec 10](10-guardrails-prompts.md#acceptance-criteria) gives the expected result.
- `await check_input("   ")` returns `allowed=True` and makes no API call.
- With an invalid `ANTHROPIC_API_KEY`, `await check_input("hello")` returns `SafetyResult(False, "safety_unavailable")`.
- Calling both functions from inside a running event loop (for example a FastAPI endpoint) raises no "event loop is already running" error.

## Out of scope

- Redacting or rewriting unsafe text. A message is either passed through unchanged or replaced by `BLOCKED_MESSAGE`.
- Rate limiting and abuse tracking.
