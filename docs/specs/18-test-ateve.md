# Step 18 — `tests/test_ateve.py`

## Purpose

Check the Ateve client's request building, result mapping, evidence formatting and error handling without calling the real API.

## Depends on

- [Step 7](07-ateve.md): the module under test.
- `pytest` from [step 2](02-requirements.md).

## Public interface

Run with `pytest tests/test_ateve.py` from the repository root. No network access and no `.env` are needed.

## Behavior

Setup shared by all tests:

- `requests.post` is replaced with a fake (pytest `monkeypatch`) that records its arguments and returns a canned response object with `status_code`, `headers` and `json()`.
- Settings are supplied by setting the environment variables with `monkeypatch.setenv` and clearing the `get_settings` cache, so the tests do not depend on a developer's `.env`. The Ateve key used is a dummy such as `sk_test`.
- The retry wait is patched out so the tests do not sleep.

Test cases:

| # | Case | Asserts |
|---|---|---|
| 1 | Request shape | URL is `https://api.ateve.ai/v1/search`; JSON body has `query`, `max_results`, and `content.highlights` equal to `true` |
| 2 | Auth header | `Authorization` is `Bearer sk_test` |
| 3 | Optional fields | `date_range` is absent by default and present when passed; `content.text` appears only with `include_text=True` |
| 4 | Result mapping | A two-result payload returns two `Evidence` objects with the right `title`, `url`, `published_at`, `score` and `highlights`, in order |
| 5 | Missing optional fields | A result without `highlights` or `text` maps to `[]` and `None` |
| 6 | Empty results | `{"results": []}` returns `[]` |
| 7 | Evidence formatting | `format_evidence` output has `[1]` and `[2]` blocks with title, URL and highlight bullets |
| 8 | Snippet fallback | An item with no highlights is formatted with its snippet |
| 9 | Unknown date | `published_at=None` is formatted as "unknown" |
| 10 | Sources | `extract_sources` returns title and URL pairs in evidence order |
| 11 | 401 | Raises `AteveError` with `status == 401` and `code == "invalid_api_key"`; one request made |
| 12 | 429 with short `Retry-After` | Retried once; a success on the second attempt returns results |
| 13 | 429 with long `Retry-After` | Raises at once with `retry_after` set; one request made |
| 14 | Timeout | `requests.Timeout` becomes `AteveError` with `code == "network"` |
| 15 | Malformed body | 200 without `results` raises `AteveError` with `code == "bad_response"` |
| 16 | Input validation | Empty query and `max_results=0` raise `ValueError`; no request made |
| 17 | Key not leaked | The string `sk_test` is not in `str(error)` for the 401 case |

Each test covers one case and is named for it, for example `test_search_sends_bearer_token`.

## Error handling

A test that would reach the network is a bug. The fake `requests.post` is installed by an autouse fixture, so a missed patch fails loudly rather than calling Ateve.

## Acceptance criteria

- `pytest tests/test_ateve.py` passes with the network disabled and no `.env` file.
- The run takes under two seconds.
- Changing `content.highlights` to `false` in `ateve.py` makes test 1 fail.

## Out of scope

- Live integration tests against Ateve.
- Tests for memory, safety, agents and the API. Their acceptance criteria are checked by hand in this build.
