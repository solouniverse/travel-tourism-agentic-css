# Step 19 — `README.md`

## Purpose

Let someone who has just cloned the repository understand what the project is, set it up, run it and try each feature.

## Depends on

All earlier steps. The README describes the finished application.

## Public interface

The repository's front page on GitHub.

## Behavior

Sections, in this order:

1. **Title and summary.** One paragraph: an AI customer-support assistant for travel and tourism that routes requests between specialist agents, searches the live web through Ateve, remembers the conversation, checks inputs and outputs for safety, and asks a human before sensitive actions.
2. **Architecture.** Embed `docs/Travel-Support-AI-Architecture.svg` and link to `docs/Travel-Support-AI-Documentation.md`.
3. **Tech stack.** A table: LangGraph, FastAPI, Anthropic Claude (Sonnet 5.5 and Haiku 5.5), Ateve Web Search, Pinecone with OpenAI embeddings, NVIDIA NeMo Guardrails.
4. **Prerequisites.** Python 3.12 and the four API keys, with where to get each.
5. **Setup.** Clone, create a virtual environment, `pip install -r requirements.txt`, copy `.env.example` to `.env`, fill in the keys.
6. **Run.** `uvicorn app.main:app --reload`, then open `http://127.0.0.1:8000`. Note that the first message creates the Pinecone index, which takes a little longer.
7. **Try it.** Four example messages, one per route, with what to expect:
   - a general question (Support Agent);
   - "How do refunds work if I cancel a hotel?" (Booking Agent);
   - a current-facts question such as a visa rule (Research Agent, with sources);
   - "Cancel my booking ABC123" (approval card, then approve or reject).
   Add one blocked example and the token-comparison checkbox.
8. **API.** The four endpoints with one `curl` example for `POST /api/chat`.
9. **Project structure.** A tree of `app/`, `guardrails/`, `tests/` and `docs/`, one line per file.
10. **Tests.** `pytest tests/test_ateve.py`.
11. **Limitations.** No real booking system behind approvals; approvals and sessions are held in memory and lost on restart; no authentication; English only.
12. **License.** Link to `LICENSE`.

Writing rules:

- Commands are in fenced code blocks and can be pasted as they are.
- No real keys, and no screenshots that show one.
- Do not repeat the specs. Link to `docs/specs/` for the detail.

## Error handling

None.

## Acceptance criteria

- A developer with the four keys can go from clone to a working chat page by following the README alone.
- Every command in the README runs as written.
- Every relative link and the embedded diagram resolve on GitHub.
- The model names match `.env.example`.

## Out of scope

- Deployment guides (Docker, cloud platforms).
- Contribution guidelines and a changelog.
