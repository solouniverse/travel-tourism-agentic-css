# Step 1 — `app/__init__.py`

## Purpose

Mark `app` as a Python package so that `uvicorn app.main:app` and imports such as `from app.config import get_settings` resolve.

## Depends on

Nothing.

## Public interface

None. The file is empty.

## Behavior

- `app/__init__.py` stays empty. It must not import submodules, because importing `app` should not load settings or contact any external service.
- Add an empty `app/services/__init__.py` as well. The implementation order does not list it, but steps 7, 8 and 11 import from `app.services`.

## Error handling

None.

## Acceptance criteria

- `python -c "import app, app.services"` exits with status 0 from the repository root, with no `.env` present.

## Out of scope

- The `src/travel_tourism_agentic_css/` package created by `uv init`. It is not used by this application; leave it alone.
