"""Input and output safety checks using NVIDIA NeMo Guardrails."""

from functools import lru_cache
from pathlib import Path
from nemoguardrails import LLMRails, RailsConfig


@lru_cache(maxsize=1)
def rails():
    """Return the guardrails engine, loaded once from the ``guardrails`` folder."""
    return LLMRails(
        RailsConfig.from_path(str(Path(__file__).resolve().parents[2] / "guardrails"))
    )


async def allowed(messages):
    """Return True if the messages pass the guardrail checks.

    A lone user message runs the input check; a user and assistant pair also
    runs the output check on the assistant's reply.
    """
    result = await rails().check_async(messages=messages)
    return getattr(result.status, "value", result.status).lower() == "passed"
