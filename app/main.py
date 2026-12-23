"""FastAPI application: chat page, chat endpoint and approval endpoint.

Sessions are identified by an HTTP-only cookie and held in memory, as are the
per-session locks and pending approvals, so all of them are lost on restart.
"""

import secrets
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from app.config import ROOT
from app.graph import workflow, finish, pending
from app.services.safety import allowed
import logging
from fastapi import HTTPException
from pydantic import BaseModel, Field, StrictBool
from app.services.memory import clients
from app.services.memory import recall
from langgraph.types import Command

sessions = set()
locks = {}


def session(request):
    """Return the caller's session id, or raise 401 if the cookie is unknown."""
    sid = request.cookies.get("travel_session")
    if sid not in sessions:
        raise HTTPException(401, "Reload the application to start a session.")
    return sid


class ChatRequest(BaseModel):
    """Body of ``POST /api/chat``: the question and the comparison switch."""

    question: str = Field(min_length=1, max_length=4000)
    compare: bool = False


class ApprovalRequest(BaseModel):
    """Body of ``POST /api/approve``: a strict boolean decision and its token."""

    approved: StrictBool
    approval_id: str


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Connect to Pinecone at startup, creating the memory index if needed."""
    await asyncio.to_thread(clients)
    yield


app = FastAPI(title="Travel Support AI", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=ROOT / "app/static"), name="static")
templates = Jinja2Templates(directory=ROOT / "app/templates")


@app.get("/")
def home(request: Request):
    """Serve the chat page and start a session cookie if there is none."""
    response = templates.TemplateResponse(request=request, name="index.html")
    if request.cookies.get("travel_session") not in sessions:
        sid = secrets.token_urlsafe(32)
        sessions.add(sid)
        response.set_cookie("travel_session", sid, httponly=True, samesite="strict")
    return response


@app.post("/api/chat")
async def chat(body: ChatRequest, request: Request):
    """Answer one chat message.

    Requests are handled one at a time per session. A session with a pending
    approval gets 409 until it is resolved. The question is checked by the
    input guardrail, related past turns are recalled from memory, the graph is
    run, and ``finish`` builds the response. Any failure returns 502.
    """
    sid = session(request)
    async with locks.setdefault(sid, asyncio.Lock()):
        if sid in pending:
            raise HTTPException(409, "Resolve pending approval first.")
        try:
            q = body.question.strip()
            if not q or not await allowed([{"role": "user", "content": q}]):
                return {
                    "answer": "Request blocked by safety policy.",
                    "route": "guardrails",
                }

            history = await asyncio.to_thread(recall, sid, q)
            state = {
                "question": q,
                "compare": body.compare,
                "memory": history,
                "results": [],
                "context": "",
                "query": "",
                "error": "",
                "comparison": {},
                "usage": {},
                "answer": "",
            }
            result = await asyncio.to_thread(
                workflow().invoke, state, {"configurable": {"thread_id": sid}}
            )
            return await finish(result, sid, q)
        except Exception:
            logging.exception("Chat failed")
            raise HTTPException(
                502, "Agent, safety or memory service unavailable. Check server logs."
            )


@app.post("/api/approve")
async def approve(body: ApprovalRequest, request: Request):
    """Resume a paused approval with the human's decision.

    The ``approval_id`` must match the token issued for this session, otherwise
    409 is returned. The graph resumes from its checkpoint with the decision,
    and the pending approval is cleared once it completes.
    """
    sid = session(request)
    async with locks.setdefault(sid, asyncio.Lock()):
        if sid not in pending or pending[sid][0] != body.approval_id:
            raise HTTPException(409, "No matching pending approval.")
        _, q = pending[sid]
        try:
            result = await asyncio.to_thread(
                workflow().invoke,
                Command(resume=body.approved),
                {"configurable": {"thread_id": sid}},
            )
            pending.pop(sid, None)
            return await finish(result, sid, q)
        except Exception:
            logging.exception("Approval failed")
            raise HTTPException(502, "Approval workflow failed. Check server logs.")
