# Step 8 — `app/services/memory.py`

## Purpose

Store each conversation turn in Pinecone and retrieve the turns most relevant to a new message, so the assistant remembers earlier context within a session.

## Depends on

- [Step 6](06-config.md): `get_settings()`, `get_embeddings()`.

## Public interface

```python
def recall(session_id: str, query: str, k: int = 4) -> list[str]

def save_turn(session_id: str, user_message: str, assistant_message: str) -> None
```

## Behavior

### Index initialization

- The Pinecone client and index handle are created on first use, not at import, and then reused.
- If the index named by `PINECONE_INDEX_NAME` does not exist, create a serverless index (cloud and region from `PINECONE_CLOUD` and `PINECONE_REGION`, metric `cosine`) and wait until it is ready. The dimension is the length of one embedding from `get_embeddings()`, so changing the embedding model needs no code change.
- If the index exists, use it as it is.

### `save_turn`

- Builds one record per turn with the text `User: <user_message>\nAssistant: <assistant_message>`.
- Embeds that text and upserts one vector into the namespace named by `session_id`.
- Vector id: a new UUID. Metadata: `text` (the combined text) and `created_at` (UTC, ISO 8601).
- Text longer than 8,000 characters is cut to 8,000 before embedding and storing.

### `recall`

- Embeds `query` and queries the `session_id` namespace for the top `k` matches with metadata.
- Returns the `text` of each match, best match first. Matches with a score below 0.2 are dropped.
- A session with no stored turns returns `[]`.

Sessions are isolated by namespace: a query for one `session_id` can never return another session's turns.

## Error handling

Memory is helpful, not essential. A failure here must not fail the chat request.

- Any exception from Pinecone or the embeddings API inside `recall` is logged as a warning and `[]` is returned.
- Any exception inside `save_turn` is logged as a warning and the function returns normally.
- Log lines include the session id and the exception type, and never the message text or a key.

## Acceptance criteria

- On a fresh Pinecone project, the first `save_turn` call creates the configured index (`travel-support-memory` by default) and stores one vector.
- After `save_turn("s1", "I am flying to Tokyo on 3 March", "Noted.")`, `recall("s1", "when is my flight?")` returns a list whose first item contains "3 March". Pinecone is eventually consistent, so allow a few seconds.
- `recall("s2", "when is my flight?")` returns `[]`.
- With an invalid `PINECONE_API_KEY`, `recall` returns `[]` and `save_turn` returns `None`; neither raises.

## Out of scope

- Memory across sessions or per-user profiles.
- Deleting or expiring stored turns.
- Summarizing long histories.
