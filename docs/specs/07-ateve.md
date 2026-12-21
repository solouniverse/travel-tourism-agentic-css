# Step 7 — `app/services/ateve.py`

## Purpose

Search the live web through Ateve and turn the results into evidence the Response Agent can read and cite.

## Depends on

- [Step 6](06-config.md): `get_settings()`.
- The [Ateve contract](README.md#ateve-web-search-contract).

## Public interface

```python
@dataclass(frozen=True)
class Evidence:
    title: str
    url: str
    published_at: str | None
    score: float
    snippet: str
    highlights: list[str]
    text: str | None            # set only when include_text=True

class AteveError(Exception):
    code: str                   # Ateve error code, or "network" / "bad_response"
    status: int | None          # HTTP status, None for network failures
    retry_after: float | None   # seconds, from Retry-After on a 429

def search(
    query: str,
    *,
    max_results: int = 5,
    date_range: str | None = None,
    include_text: bool = False,
) -> list[Evidence]

def format_evidence(evidence: list[Evidence], *, use_full_text: bool = False) -> str

def extract_sources(evidence: list[Evidence]) -> list[dict[str, str]]
```

## Behavior

### `search`

- Sends one `POST {ateve_base_url}/v1/search` with `requests.post`, a JSON body and the timeout from `ATEVE_TIMEOUT_SECONDS` (15 seconds by default).
- Body: `query` (trimmed), `max_results`, `content: {"highlights": true}`. `date_range` is added only when given. With `include_text=True`, `content.text` is `{"format": "text", "max_characters": 5000}`.
- Headers: `Authorization: Bearer <ateve_api_key>` and `Content-Type: application/json`.
- Maps each item of `results` to `Evidence`. Missing `highlights` becomes `[]`; missing `text` becomes `None`.
- Returns results in the order Ateve sent them. An empty `results` array returns `[]`.
- Raises `ValueError` before any request if the trimmed query is empty or longer than 2,000 characters, or if `max_results` is outside 1–100.

### `format_evidence`

Returns one numbered block per item, blocks separated by a blank line:

```text
[1] <title>
URL: <url>
Published: <published_at or "unknown">
- <highlight 1>
- <highlight 2>
```

- If an item has no highlights, its `snippet` is used as the single bullet.
- With `use_full_text=True`, the bullets are replaced by the item's `text` (falling back to highlights when `text` is `None`).
- An empty list returns an empty string.
- The numbers are the citation markers the Response Agent uses (`[1]`, `[2]`).

### `extract_sources`

Returns `[{"title": ..., "url": ...}]` in evidence order, so that index `n-1` matches marker `[n]`. Items are not deduplicated, because that would break the numbering.

## Error handling

- Non-2xx response: raise `AteveError` with `status` and the `error.code` from the body. If the body is not the documented error shape, `code` is `"bad_response"`.
- Timeout or connection failure: raise `AteveError` with `code="network"` and `status=None`.
- 2xx with a body that is not JSON or has no `results` list: raise `AteveError` with `code="bad_response"`.
- Retry once, and only once, in two cases: a 429 whose `Retry-After` is 5 seconds or less (wait that long first), and a 502 or 504 (wait 1 second). Every other failure is raised at once.
- The API key never appears in an exception message or log line.

## Acceptance criteria

- `search("Japan visa requirements for Indian citizens")` returns at least one `Evidence` with a non-empty `url`.
- The request body always contains `"content": {"highlights": true}`.
- A 401 raises `AteveError` with `status == 401` and `code == "invalid_api_key"`.
- `format_evidence` on two items produces blocks starting `[1]` and `[2]`; `extract_sources` on the same items returns two entries in the same order.
- All cases in [spec 18](18-test-ateve.md) pass.

## Out of scope

- Image and video search, and `ATEVE_MEDIA_BASE_URL`.
- The Ateve Fetch and Decisions APIs.
- Caching of search results.
