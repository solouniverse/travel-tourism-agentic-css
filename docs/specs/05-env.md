# Step 5 — `.env`

## Purpose

Hold the real API keys for local development. The file is never committed.

## Depends on

- [Step 3](03-env-example.md): the template to copy.
- [Step 4](04-gitignore.md): `.env` is ignored.

## Public interface

Same variables as `.env.example`.

## Behavior

1. Copy `.env.example` to `.env`.
2. Fill in the four keys:

| Variable | Where to get it |
|---|---|
| `ANTHROPIC_API_KEY` | Claude Console, API keys page |
| `ATEVE_API_KEY` | `https://ateve.ai/keys`; the key starts with `sk_` |
| `OPENAI_API_KEY` | OpenAI platform, API keys page; needs access to the embedding model only |
| `PINECONE_API_KEY` | Pinecone console; a serverless project on the free tier is enough |

3. Leave everything else at its default. To try another model, change the variable for that role (for example `ANTHROPIC_MODEL_MAIN`); if `ANTHROPIC_MODELS` is set, the new model must be in that list.

`ChatAnthropic` reads `ANTHROPIC_API_KEY`, so this application needs a key in `.env`. A browser sign-in from `ant auth login` is not picked up by it.

## Error handling

A missing or empty required key is reported at startup by `get_settings()` ([spec 06](06-config.md)), which names the variable.

## Acceptance criteria

- `git status` does not show `.env`.
- `python -c "from app.config import get_settings; get_settings()"` exits with status 0 once step 6 is done.

## Out of scope

- Production secret management. Deployments should inject these variables from the platform's secret store, not ship a `.env` file.
