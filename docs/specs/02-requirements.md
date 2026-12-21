# Step 2 — `requirements.txt`

## Purpose

List the packages the application and its tests need, with version ranges that keep installs reproducible.

## Depends on

Nothing.

## Public interface

The file is installed with `pip install -r requirements.txt` (or `uv pip install -r requirements.txt`) on Python 3.12, the version pinned in `.python-version`.

## Behavior

Keep the packages already listed, each with its one-line comment:

| Package | Range | Used for |
|---|---|---|
| `langgraph` | `>=1,<2` | Agent graph, interrupts, checkpointing |
| `langchain-anthropic` | `>=1,<2` | `ChatAnthropic` for all chat calls |
| `langchain-openai` | `>=1,<2` | `OpenAIEmbeddings` only |
| `fastapi` | `>=0.115,<1` | HTTP API |
| `uvicorn` | `>=0.30,<1` | ASGI server |
| `jinja2` | `>=3.1,<4` | `index.html` template |
| `pydantic-settings` | `>=2.6,<3` | Typed, validated settings in `app/config.py` |
| `python-dotenv` | `>=1,<2` | Reads `.env` for `pydantic-settings` |
| `requests` | `>=2.32,<3` | Ateve REST calls |
| `nemoguardrails` | `>=0.24.1,<0.26` | Input and output rails |
| `pinecone` | `>=7,<9` | Vector memory |

Changes this step makes:

- Add `pydantic-settings>=2.6,<3` for step 6 and `pytest>=8,<9` for the tests. Both are done.
- Change the comment on `langchain-openai` to say it is used for embeddings only.
- End the file with a newline (the current last line has none).

Do not add the `ateve` SDK. The Ateve client uses `requests` ([spec 07](07-ateve.md)).

## Error handling

None.

## Acceptance criteria

- `pip install -r requirements.txt` succeeds in a clean Python 3.12 environment.
- `python -c "import langgraph, langchain_anthropic, langchain_openai, fastapi, nemoguardrails, pinecone, requests, dotenv, jinja2, pytest"` exits with status 0.

## Out of scope

- `pyproject.toml` and `uv.lock`. `pyproject.toml` has an empty `dependencies` list; keeping it in step with `requirements.txt` is a separate decision.
