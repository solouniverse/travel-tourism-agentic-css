# Token reduction in the research workflow

![Diagram of how compact search evidence reduces answer-model input](images/token-reduction.svg)

For research questions, the app searches for up to 10 results. It formats each result with its title, URL, publication date, and a compact body: highlights when available, otherwise a snippet. Full page text is not normally sent to the answer model.

The answer prompt combines the user's question, up to four relevant recalled conversation turns, and this compact evidence. This reduces input tokens when the excerpts are shorter than the full pages; it does not guarantee a fixed token limit or savings.

Selecting **Compare full text vs Highlights** makes an additional answer-model call using full page text. The app compares the two calls' reported input-token usage. This is an illustrative comparison, and the extra call also uses tokens.

The Ateve request currently uses the `hightlight` key, which may prevent highlights from being returned. In that case, the app falls back to snippets, so the comparison may not be a reliable highlights-versus-full-text measurement.

## Other implemented approaches

### Conditional workflow with structured decisions

In `app/agents.py`, a supervisor classifies the request into support, booking guidance, research, or approval. It returns a Pydantic-validated route and reason; LangGraph uses that route to choose which node runs. Research separately generates one query using a structured `Query` output. The routes share the configured chat model; they are separate workflow tasks, not separate specialist models.

This avoids running web search for every request and routes sensitive transaction requests away from ordinary answer generation. The booking node only gives procedural guidance because no booking system is connected.

### Semantic, session-scoped memory

`app/services/memory.py` embeds each question-and-answer turn with the model named by `OPENAI_EMBEDDING_MODEL` (default `text-embedding-3-small`) and stores it in Pinecone under the current session's namespace. On a new question, the app retrieves up to four similar turns by vector similarity (scores below 0.2 are dropped) and supplies them as prior context instead of appending the full conversation. Stored turn text is capped at 8,000 characters.

Memory is passed to the model as untrusted context. Session namespaces keep retrieval scoped, but session IDs and application state are held in process memory; they are lost on server restart.

### Grounded research and prompt-injection boundaries

For current or external facts, the research node creates a query aimed at primary sources (such as airlines, airports, governments, or transport operators). The response prompt asks the model to cite evidence by result number, distinguish publication date from event date, prefer official sources, and explain uncertainty. If search returns no results, the app returns a fixed verification-failure message instead of asking the answer model to guess.

Both recalled memory and retrieved web content are explicitly labeled untrusted in model prompts. This is a prompt-level boundary, not a guarantee that prompt injection will be defeated; the safety checks below provide another layer.

### Input and output guardrails

`app/services/safety.py` uses NeMo Guardrails before graph execution and again before generated answers are returned. The rules block instruction-override attempts, requests to extract secrets, fraud, harmful or unrelated requests, and sensitive credentials such as passport numbers, card data, and passwords. Output checks target harmful instructions, credential exposure, and false claims of completed bookings. A failed output check blocks the answer; a failed check on the optional full-text comparison removes that comparison.

These are configured self-checks, not deterministic policy enforcement, so they should not be treated as a substitute for human review or authorization.

### Human approval for sensitive requests

The supervisor routes requests such as cancellations, refunds, payments, and booking changes to a LangGraph interrupt. The API returns a one-time approval ID, requires an explicit approve/reject decision, and rejects new chat messages for that session while approval is pending. A mismatched or missing approval ID is rejected.

This is a demo workflow only: approval resumes the graph and returns a fixed message, but it does not execute an external booking change. Pending approvals and graph checkpoints are in memory and do not survive a restart.

### Session-level request handling

The app uses an HTTP-only, `SameSite=Strict` cookie to identify a session and an async lock to process one request at a time for that session. Chat request fields are validated with Pydantic, including a 4,000-character question limit and a strict boolean approval decision. These controls coordinate this demo's in-process sessions; they are not user authentication, and session state is not persistent across restarts.
