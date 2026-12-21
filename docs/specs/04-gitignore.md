# Step 4 — `.gitignore`

## Purpose

Keep secrets, virtual environments and generated files out of the repository.

## Depends on

Nothing.

## Public interface

None.

## Behavior

The file already exists (the standard GitHub Python template) and needs no change. This step is a check that these entries are present:

| Entry | Why |
|---|---|
| `.env`, `.envrc` | API keys |
| `.venv`, `venv/`, `env/` | Local environments |
| `__pycache__/`, `*.py[codz]` | Bytecode |
| `.pytest_cache/` | Test cache from step 18 |
| `.ruff_cache/`, `.mypy_cache/` | Tool caches |

`.env.example` must not be ignored, and neither must `uv.lock`.

## Error handling

None.

## Acceptance criteria

- `git check-ignore .env` prints `.env`.
- `git check-ignore .env.example uv.lock` prints nothing.
- After creating `.env` in step 5, `git status` does not list it.

## Out of scope

- Editor folders (`.vscode/`, `.idea/`). The template leaves them tracked by default.
