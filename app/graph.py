"""LangGraph workflow: state, graph wiring and post-run handling.

The graph is ``supervisor -> (support | booking | research) -> response``, or
``supervisor -> approval`` for sensitive requests. ``finish`` turns a graph
result into the API response: it handles pending approvals, runs the output
guardrail and saves the turn to memory.
"""

from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import StateGraph, START, END
from app.agents import supervisor
from app.agents import approval
from app.agents import support
from app.agents import booking
from app.agents import research
from app.agents import response


import asyncio
import logging
import secrets
from functools import lru_cache

pending = {}
from app.services.safety import allowed


class State(TypedDict, total=False):
    """Shared state passed between graph nodes. Every key is optional.

    ``question`` and ``memory`` are inputs; ``route`` and ``reason`` come from
    the supervisor; ``query``, ``results``, ``context`` and ``error`` from the
    specialist nodes; ``answer``, ``usage`` and ``comparison`` from the
    response node. ``compare`` asks for the full-text comparison.
    """

    question: str
    route: str
    reason: str
    query: str
    results: list
    context: str
    answer: str
    error: str
    usage: dict
    comparison: dict
    compare: bool
    memory: str
    operation: str


def build_graph():
    """Build and compile the workflow graph.

    The supervisor's ``route`` selects the next node. Support, booking and
    research all lead to the response node; approval ends the run directly.
    An in-memory checkpointer keeps each thread's state so an interrupted
    approval can be resumed. That state is lost when the process restarts.
    """
    g = StateGraph(State)
    for name, func in [
        ("supervisor", supervisor),
        ("support", support),
        ("booking", booking),
        ("research", research),
        ("response", response),
        ("approval", approval),
    ]:
        g.add_node(name, func)
    g.add_edge(START, "supervisor")
    g.add_conditional_edges(
        "supervisor",
        lambda s: s["route"],
        {x: x for x in ["support", "booking", "research", "approval"]},
    )
    for name in ["support", "booking", "research"]:
        g.add_edge(name, "response")
    g.add_edge("response", END)
    g.add_edge("approval", END)
    return g.compile(checkpointer=InMemorySaver())


@lru_cache(maxsize=1)
def workflow():
    """Return the compiled graph, built once and reused for every request."""
    return build_graph()


async def finish(result, sid, question):
    """Turn a graph result into the response sent to the browser.

    If the graph stopped at the approval interrupt, a one-time approval token
    is stored in ``pending`` for the session and returned with the approval
    notice. Otherwise the answer is checked by the output guardrail and blocked
    if it fails. The two fixed approval messages skip that check because they
    are not generated text. A comparison answer that fails the check is
    dropped. Finally the turn is saved to memory; a failed save is logged and
    reported as ``memory_status: unavailable`` without failing the request.
    """
    if result.get("__interrupt__"):
        token = secrets.token_urlsafe(24)
        pending[sid] = (token, question)
        return {
            "approval_id": token,
            "approval": result["__interrupt__"][0].value,
            "route": "approval",
        }
    answer = result.get("answer", "")
    messages = [
        {"role": "user", "content": question},
        {"role": "assistant", "content": answer},
    ]
    # Check both displayed answers; fail closed if a guardrail fails.
    # Approval node returns fixed, reviewed messages, not generated content.
    trusted_approval = result.get("route") == "approval" and answer in {
        "Your request has been approved. No external booking changes have been made.",
        "Your request was declined. No changes have been made.",
    }
    if not trusted_approval and not await allowed(messages):
        return {"answer": "Response blocked by safety policy.", "route": "guardrails"}
    if result.get("comparison") and not await allowed(
        [
            messages[0],
            {"role": "assistant", "content": result["comparison"]["full_answer"]},
        ]
    ):
        result.pop("comparison", None)
    result.pop("memory", None)
    result["guardrails"] = (
        "input passed; fixed approval response" if trusted_approval else "passed"
    )
    try:
        from app.services.memory import remember

        await asyncio.to_thread(remember, sid, question, answer)
        result["memory_status"] = "saved"
    except Exception:
        logging.exception("Memory write failed")
        result["memory_status"] = "unavailable"
    return result
