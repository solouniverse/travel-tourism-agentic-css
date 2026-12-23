"""Application configuration.

Loads ``.env`` from the repository root and builds the shared chat model.
"""

from pathlib import Path
from dotenv import load_dotenv
import os
from functools import lru_cache
from langchain_openai import ChatOpenAI

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


@lru_cache(maxsize=1)
def get_llm() -> ChatOpenAI:
    """Return the chat model used by every agent, created once and cached.

    Configured from ``OPENAI_API_KEY``, ``OPENAI_MODEL`` (default
    ``gpt-4o-mini``), ``OPENAI_TEMPERATURE``, ``OPENAI_MAX_TOKENS``,
    ``OPENAI_TIMEOUT`` and ``OPENAI_MAX_RETRIES``.
    """
    return ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        temperature=float(os.getenv("OPENAI_TEMPERATURE", 0)),
        max_tokens=int(os.getenv("OPENAI_MAX_TOKENS", 1000)),
        timeout=float(os.getenv("OPENAI_TIMEOUT", 60)),
        openai_api_key=os.getenv("OPENAI_API_KEY"),
        max_retries=int(os.getenv("OPENAI_MAX_RETRIES", 1)),
    )