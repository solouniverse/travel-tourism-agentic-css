# Travel Support AI — Specs

One spec per step of the [implementation order](../Travel-Support-AI-Implementation-Order.md). Build the files in this order; each spec lists the earlier steps it depends on.

For the product overview and architecture, see the [documentation](../Travel-Support-AI-Documentation.md) and the [architecture diagram](../Travel-Support-AI-Architecture.svg).

## Index

| Step | Target file | Spec | Depends on |
|---|---|---|---|
| 1 | `app/__init__.py` | [01-app-init](01-app-init.md) | — |
| 2 | `requirements.txt` | [02-requirements](02-requirements.md) | — |
| 3 | `.env.example` | [03-env-example](03-env-example.md) | — |
| 4 | `.gitignore` | [04-gitignore](04-gitignore.md) | — |
| 5 | `.env` | [05-env](05-env.md) | 3, 4 |
| 6 | `app/config.py` | [06-config](06-config.md) | 1, 2, 5 |
| 7 | `app/services/ateve.py` | [07-ateve](07-ateve.md) | 6 |
| 8 | `app/services/memory.py` | [08-memory](08-memory.md) | 6 |
| 9 | `guardrails/config.yml` | [09-guardrails-config](09-guardrails-config.md) | 2 |
| 10 | `guardrails/prompts.yml` | [10-guardrails-prompts](10-guardrails-prompts.md) | 9 |
| 11 | `app/services/safety.py` | [11-safety](11-safety.md) | 6, 9, 10 |
| 12 | `app/agents.py` | [12-agents](12-agents.md) | 6, 7 |
| 13 | `app/graph.py` | [13-graph](13-graph.md) | 12 |
| 14 | `app/main.py` | [14-main](14-main.md) | 8, 11, 13 |
| 15 | `app/templates/index.html` | [15-index-html](15-index-html.md) | 14 |
| 16 | `app/static/style.css` | [16-style-css](16-style-css.md) | 15 |
| 17 | `app/static/app.js` | [17-app-js](17-app-js.md) | 14, 15 |
| 18 | `tests/test_ateve.py` | [18-test-ateve](18-test-ateve.md) | 7 |
| 19 | `README.md` | [19-readme](19-readme.md) | all |

Run: `uvicorn app.main:app --reload`

## Spec format

Every spec has the same sections: **Purpose**, **Depends on**, **Public interface**, **Behavior**, **Error handling**, **Acceptance criteria**, **Out of scope**. Specs are contract-level: they fix names, signatures, data shapes and rules, and leave the implementation to the author of the file.

## Shared conventions

These apply to every spec. Individual specs refer back here instead of repeating them.

### Models

The reasoning and response LLM is Anthropic Claude, used through `langchain-anthropic` (`ChatAnthropic`).

| Role | Model ID | Used by |
|---|---|---|
| Main | `claude-sonnet-5-5` | Response Agent (the one generation call per turn) |
| Fast | `claude-haiku-5-5` | Supervisor intent classification, NeMo self-check rails |
| Embeddings | `text-embedding-3-small` (OpenAI) | Pinecone conversation memory |

Each role has its own variable holding one model ID: `ANTHROPIC_MODEL_MAIN`, `ANTHROPIC_MODEL_FAST` and `ANTHROPIC_MODEL_DEEP`. `get_model(role)` looks the role up; nothing is inferred from model names or ordering. The `deep` role (default `claude-opus-5-5`) is configured but no agent uses it yet.

`ANTHROPIC_MODELS` is an optional comma-separated allow-list. When set, the three role models must be in it. `.env.example` fills it with every model the official overview shows as available on the Claude API: Sonnet 5.5, 5 and 4.6; Opus 5.5, 5, 4.8, 4.7, 4.6 and 4.5; Haiku 5.5 and 4.5; Fable 5.2, 5.1 and 5. Retired models and the limited-availability Mythos models are left out. `claude-opus-4-5-20251101` is deprecated and retires on 22 January 2027; remove it from the list then.

Embeddings stay on OpenAI because Anthropic has no embeddings API; `OPENAI_API_KEY` is used for nothing else.

Sources for model IDs and prices:

- [Claude models overview](https://platform.claude.com/docs/en/about-claude/models/overview): the official list of models and headline prices.
- [Claude pricing](https://platform.claude.com/docs/en/about-claude/pricing): the source of truth for cost per million tokens, including cache, batch and long-prompt rates.
- [LangChain `ChatAnthropic`](https://docs.langchain.com/oss/python/integrations/chat/anthropic): the integration this project uses. It passes the `model` string to the Anthropic API and points to the overview page above for supported names.
- `anthropic.Anthropic().models.list()` returns the IDs your own API key can call.


Rules for every Claude call:

- Use the model IDs exactly as written. Do not append date suffixes.
- Do not set `temperature`, `top_p` or `top_k`. Both models reject non-default sampling values with a 400.
- Do not force a tool call (`tool_choice` of `any` or a named tool). `claude-sonnet-5-5` rejects it. For structured output, use `with_structured_output(schema, method="json_schema")`; the default method forces a tool call.
- Do not prefill the assistant turn. Both models reject it.
- A response can end with `stop_reason: "refusal"`. Treat it as "no answer produced" and return the fallback message for that step; never show an empty reply.

### Environment variables

| Variable | Required | Default | Use |
|---|---|---|---|
| `APP_ENV` | No | `development` | `development`, `staging` or `production`. |
| `LOG_LEVEL` | No | `INFO` | Standard logging level. |
| `ANTHROPIC_API_KEY` | Yes | — | Claude API key. |
| `ANTHROPIC_MODEL_MAIN` | No | `claude-sonnet-5-5` | Writes the customer-facing answer. |
| `ANTHROPIC_MODEL_FAST` | No | `claude-haiku-5-5` | Supervisor routing and safety checks. |
| `ANTHROPIC_MODEL_DEEP` | No | `claude-opus-5-5` | Hardest reasoning. Unused for now. |
| `ANTHROPIC_MODELS` | No | none | Allow-list, comma-separated. Empty means no restriction. |
| `ANTHROPIC_TIMEOUT_SECONDS` | No | `60` | Per-request timeout. |
| `ANTHROPIC_MAX_RETRIES` | No | `2` | Automatic retries on transient failures. |
| `ATEVE_API_KEY` | Yes | — | Ateve key (`sk_…`), sent as `Authorization: Bearer`. |
| `ATEVE_BASE_URL` | No | `https://api.ateve.ai` | Ateve API root. |
| `ATEVE_MEDIA_BASE_URL` | No | none | Reserved for image and video search. Not used in this build. |
| `ATEVE_TIMEOUT_SECONDS` | No | `15` | Per-request timeout. |
| `OPENAI_API_KEY` | Yes | — | Embeddings only. |
| `OPENAI_EMBEDDING_MODEL` | No | `text-embedding-3-small` | Embedding model for conversation memory. |
| `PINECONE_API_KEY` | Yes | — | Conversation memory index. |
| `PINECONE_INDEX_NAME` | No | `travel-support-memory` | Created on first use. |
| `PINECONE_CLOUD`, `PINECONE_REGION` | No | `aws`, `us-east-1` | Where a new serverless index is created. |

Real environment variables override `.env`. A blank value means "use the default". The settings are defined and validated in `app/config.py` ([spec 06](06-config.md)).

### Ateve Web Search contract

Source: `docs.ateve.ai`, API reference for Search.

Request: `POST {ATEVE_BASE_URL}/v1/search`, headers `Authorization: Bearer <ATEVE_API_KEY>` and `Content-Type: application/json`.

| Body field | Type | Notes |
|---|---|---|
| `query` | string | Required, 1–2,000 characters. |
| `max_results` | integer | 1–100. |
| `date_range` | string | `day`, `week`, `month`, `year`, or `YYYY-MM-DD..YYYY-MM-DD`. |
| `include_domains`, `exclude_domains` | string[] | Host names only. |
| `content.highlights` | boolean | `true` returns query-relevant excerpts. |
| `content.text` | object | `{"format": "text", "max_characters": 5000}` returns page text. |

Response: `{"id", "created", "latency_ms", "query", "results": [...]}`. Each result has `title`, `url`, `display_url`, `published_at` (string or `null`), `score` (0–1), `snippet`, and, when requested, `highlights` (string[]) and `text`.

Errors: `{"id", "error": {"code", "message", "type"}}`. Codes used here: 400 `invalid_parameter`, 401 `invalid_api_key`, 402 `insufficient_credit`, 429 `rate_limit_exceeded` (with a `Retry-After` header in seconds), 502 `service_unavailable`, 504 `timeout`.

### Cross-file names

These names are used across specs and must not drift.

| Name | Defined in | Used by |
|---|---|---|
| `get_settings`, `get_model`, `get_llm`, `get_fast_llm`, `get_embeddings`, `validate_models`, `ConfigError` | [06](06-config.md) | 07, 08, 11, 12, 14 |
| `search`, `format_evidence`, `extract_sources`, `Evidence`, `AteveError` | [07](07-ateve.md) | 12, 18 |
| `recall`, `save_turn` | [08](08-memory.md) | 14 |
| `check_input`, `check_output`, `SafetyResult`, `BLOCKED_MESSAGE` | [11](11-safety.md) | 14 |
| `TravelState`, the six node functions, `route_after_supervisor` | [12](12-agents.md) | 13 |
| `build_graph` | [13](13-graph.md) | 14 |
| `POST /api/chat`, `POST /api/approve`, `ChatResponse` | [14](14-main.md) | 17 |
| Element ids (`#messages`, `#approval-card`, …) | [15](15-index-html.md) | 16, 17 |
