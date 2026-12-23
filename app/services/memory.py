"""Conversation memory in Pinecone.

Each chat turn is embedded with OpenAI ``text-embedding-3-small`` and stored in
a namespace named after the session, so sessions never see each other's turns.
"""

import os
from functools import lru_cache
from typing import Any, Dict, List, Optional
from uuid import uuid4
from datetime import datetime, timezone
from pinecone import Pinecone, PineconeApiException, ServerlessSpec
from pinecone.exceptions import PineconeException
import time
import logging
from langchain_openai import OpenAIEmbeddings


def initialize_index(pc, timeout=180):
    """Return the memory index, creating it first if it does not exist.

    The index is serverless, dense, 1536-dimensional and cosine, named by
    ``PINECONE_INDEX_NAME``. Waits until it is ready, polling every 2 seconds.

    Raises ``RuntimeError`` if an existing index has a different shape, and
    ``TimeoutError`` if it is not ready within ``timeout`` seconds.
    """
    name = os.getenv("PINECONE_INDEX_NAME", "travel-support-memory")
    if name not in pc.list_indexes().names():
        try:
            pc.create_index(
                name=name,
                dimension=1536,
                metric="cosine",
                spec=ServerlessSpec(
                    cloud=os.getenv("PINECONE_CLOUD", "aws"),
                    region=os.getenv("PINECONE_REGION", "us-east-1"),
                ),
                timeout=timeout,
            )
        except PineconeApiException as exc:
            if exc.status != 409:
                raise
    deadline = time.monotonic() + timeout
    while True:
        info = pc.describe_index(name)
        if (
            info.dimension != 1536
            or info.metric != "cosine"
            or info.vector_type != "dense"
        ):
            raise RuntimeError(
                f"Index {name} must be dense, 1536-dimensional and cosine. Choose another PINECONE_INDEX_NAME."
            )
        if info.status["ready"]:
            logging.info("Pinecone index %s is ready", name)
            return pc.Index(host=info.host)
        if time.monotonic() >= deadline:
            raise TimeoutError(
                f"Pinecone index {name} is not ready yet. Restart to retry."
            )
        time.sleep(2)


@lru_cache(maxsize=1)
def clients():
    """Return the Pinecone index and the embedding model, created once."""
    pc = Pinecone(api_key=os.environ["PINECONE_API_KEY"])
    return initialize_index(pc), OpenAIEmbeddings(model="text-embedding-3-small")


def recall(session, question):
    """Return the session's 4 stored turns most similar to the question.

    The turns are joined into one string, which is empty for a new session.
    """
    index, embed = clients()
    matches = index.query(
        namespace=session,
        vector=embed.embed_query(question),
        top_k=4,
        include_metadata=True,
    ).matches
    return "\n".join(m.metadata.get("text", "") for m in matches if m.metadata)


def remember(session, question, answer):
    """Store one question-and-answer turn in the session's namespace.

    The text is cut to 6000 characters and saved with a UTC timestamp.
    """
    index, embed = clients()
    text = f"User: {question}\nAssistant: {answer}"[:6000]
    index.upsert(
        namespace=session,
        vectors=[
            {
                "id": str(uuid4()),
                "values": embed.embed_query(text),
                "metadata": {
                    "text": text,
                    "created_at": datetime.now(timezone.utc).isoformat(),
                },
            }
        ],
    )
