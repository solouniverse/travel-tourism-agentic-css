# Step 6 — `app/config.py`

Status: implemented, with tests in `tests/test_config.py`.

## Purpose

Load settings from the environment once, validate them, and build the model clients the rest of the application shares.

## Depends on

- [Step 1](01-app-init.md), [step 2](02-requirements.md) (`pydantic-settings`), [step 5](05-env.md).
- [Shared conventions](README.md#shared-conventions) for models and environment variables.

## Public interface

```python
Role = Literal["main", "fast", "deep"]

class ConfigError(RuntimeError): ...

class Settings(BaseSettings):        # immutable; one field per environment variable
    role_models: dict[str, str]      # property: {"main": ..., "fast": ..., "deep": ...}
    allowed_models: frozenset[str]   # property: the allow-list, empty = no restriction
    is_production: bool              # property

def get_settings() -> Settings
def get_model(role: Role = "main") -> ChatAnthropic
def get_llm() -> ChatAnthropic          # get_model("main")
def get_fast_llm() -> ChatAnthropic     # get_model("fast")
def get_embeddings() -> OpenAIEmbeddings
def validate_models() -> None           # startup check against the Anthropic Models API
def reset_cache() -> None               # for tests
```

`get_settings`, `get_model` and `get_embeddings` are cached: each returns the same object for the same arguments within a process.

## Behavior

### Loading

- `Settings` is a `pydantic-settings` model. Each field maps to the environment variable of the same name in upper case; the full list is in the [environment table](README.md#environment-variables).
- Values come from real environment variables first, then from `.env` at the repository root. Deployments set real variables and ship no `.env`.
- A blank value (`KEY=`) counts as unset, so the default applies.
- Variables the application does not know are ignored.
- API keys are `SecretStr`: they are masked in `repr`, logs and error messages.
- Importing `app.config` reads nothing and builds nothing. Settings load on the first `get_settings()` call.

### Models

- Each role has its own variable holding one model ID: `ANTHROPIC_MODEL_MAIN`, `ANTHROPIC_MODEL_FAST`, `ANTHROPIC_MODEL_DEEP`. `get_model(role)` is a lookup; there is no name matching and no dependence on order.
- Defaults are `claude-sonnet-5-5`, `claude-haiku-5-5` and `claude-opus-5-5`, so a checkout with only the four keys set runs.
- `ANTHROPIC_MODELS` is an optional comma-separated allow-list. When it is set, every role model must be in it, or loading fails.
- `get_model(role)` builds `ChatAnthropic` with the role's model, the API key, the configured timeout and retry count, and `max_tokens` of 4096 (`main`), 1024 (`fast`) or 8192 (`deep`). No role sets sampling parameters; see the [model rules](README.md#models).
- `get_embeddings()` builds `OpenAIEmbeddings` with `OPENAI_EMBEDDING_MODEL` and the OpenAI key.
- `validate_models()` makes one call to the Anthropic Models API and checks that each role model is available to this key. `main.py` calls it at startup ([spec 14](14-main.md)).

### Validation rules

- The four API keys are required.
- `APP_ENV` is `development`, `staging` or `production`. `LOG_LEVEL` is a standard logging level name.
- `ATEVE_BASE_URL` and `ATEVE_MEDIA_BASE_URL` must start with `https://` or `http://`; a trailing `/` is removed.
- Timeouts are greater than zero; the retry count is zero or more.

### Extending

- A new setting: add one field to `Settings` and one line to `.env.example`.
- A new model role: add an `anthropic_model_<role>` field, then extend `Role` and the `max_tokens` table.

## Error handling

- `get_settings()` raises `ConfigError` listing every invalid or missing variable by name with the reason, not only the first. The message contains no values.
- `get_model` raises `ValueError` for an unknown role.
- `validate_models()` raises `ConfigError` if the Anthropic key is rejected or a role model is not available to it. If the Models API cannot be reached, it logs a warning and returns, so an Anthropic outage does not block a restart.

## Acceptance criteria

- `pytest tests/test_config.py` passes with no network access and no `.env`.
- With only the four keys set, `get_settings().role_models` is `{"main": "claude-sonnet-5-5", "fast": "claude-haiku-5-5", "deep": "claude-opus-5-5"}`.
- With `ATEVE_API_KEY` and `PINECONE_API_KEY` unset, `get_settings()` raises `ConfigError` naming both.
- With `ANTHROPIC_MODELS=claude-sonnet-5-5,claude-haiku-5-5` and the default deep model, `get_settings()` raises `ConfigError` naming `ANTHROPIC_MODEL_DEEP`.
- No API key appears in `repr(get_settings())` or in any `ConfigError` message.
- With a real `.env`, `validate_models()` returns without error and `get_fast_llm().invoke("Reply with the word ok.")` returns a message.
- `python -c "import app.config"` succeeds with no `.env` file.

## Out of scope

- Runtime model switching per request.
- Refusal fallback routing to another model. Refusals are handled where the call is made ([spec 12](12-agents.md)).
- Reading secrets from a vault or cloud secret manager. Deployments inject them as environment variables.
