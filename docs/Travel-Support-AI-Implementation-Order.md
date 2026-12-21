# Travel Support AI — Implementation Order

Follow this file-by-file sequence to build the project. Each step has a spec under [specs/](specs/README.md) that says what the file must contain and how to check it.

| Step | File | Responsibility | Spec |
|---|---|---|---|
| 1 | `app/__init__.py` | Initialize the Python package. | [01](specs/01-app-init.md) |
| 2 | `requirements.txt` | Define project dependencies. | [02](specs/02-requirements.md) |
| 3 | `.env.example` | Define required API keys and settings. | [03](specs/03-env-example.md) |
| 4 | `.gitignore` | Exclude secrets and temporary files. | [04](specs/04-gitignore.md) |
| 5 | `.env` | Configure Anthropic, Ateve, Pinecone and OpenAI (embeddings) API keys. | [05](specs/05-env.md) |
| 6 | `app/config.py` | Load environment variables and initialize the LLM. | [06](specs/06-config.md) |
| 7 | `app/services/ateve.py` | Integrate Ateve Web Search, Highlights and source extraction. | [07](specs/07-ateve.md) |
| 8 | `app/services/memory.py` | Automatically initialize Pinecone and store/retrieve conversation memory. | [08](specs/08-memory.md) |
| 9 | `guardrails/config.yml` | Configure NeMo input and output safety checks. | [09](specs/09-guardrails-config.md) |
| 10 | `guardrails/prompts.yml` | Define AI safety policies and restrictions. | [10](specs/10-guardrails-prompts.md) |
| 11 | `app/services/safety.py` | Implement message safety validation. | [11](specs/11-safety.md) |
| 12 | `app/agents.py` | Implement Supervisor, Research, Booking, Support, Response and Approval nodes. | [12](specs/12-agents.md) |
| 13 | `app/graph.py` | Connect agents using LangGraph, conditional routing and human approval. | [13](specs/13-graph.md) |
| 14 | `app/main.py` | Build FastAPI endpoints, session management and workflow execution. | [14](specs/14-main.md) |
| 15 | `app/templates/index.html` | Create the chat interface and agent activity panels. | [15](specs/15-index-html.md) |
| 16 | `app/static/style.css` | Style the responsive, scrollable chat interface. | [16](specs/16-style-css.md) |
| 17 | `app/static/app.js` | Connect frontend to backend and handle chat and approval interactions. | [17](specs/17-app-js.md) |
| 18 | `tests/test_ateve.py` | Test Ateve search requests and evidence formatting. | [18](specs/18-test-ateve.md) |
| 19 | `README.md` | Document setup and application usage. | [19](specs/19-readme.md) |

Run: `uvicorn app.main:app --reload`
