"""Conversation memory in Pinecone.

Each chat turn is embedded with the OpenAI model named by
``OPENAI_EMBEDDING_MODEL`` and stored in a namespace named after the session,
so sessions never see each other's turns.
"""

import os
from functools import lru_cache
from uuid import uuid4
from datetime import datetime, timezone
from pinecone import Pinecone, PineconeApiException, ServerlessSpec
import time
import logging
from app.config import get_embeddings

# Recalled turns scoring below this cosine similarity are dropped.
MIN_SCORE = 0.2


def initialize_index(pc, dimension, timeout=180):
    """Return the memory index, creating it first if it does not exist.

    The index is serverless, dense and cosine, named by
    ``PINECONE_INDEX_NAME``. ``dimension`` is the length of one embedding from
    the configured model. Waits until it is ready, polling every 2 seconds.

    Raises ``RuntimeError`` if an existing index has a different shape, and
    ``TimeoutError`` if it is not ready within ``timeout`` seconds.
    """
    name = os.getenv("PINECONE_INDEX_NAME", "travel-support-memory")
    if name not in pc.list_indexes().names():
        try:
            pc.create_index(
                name=name,
                dimension=dimension,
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
            info.dimension != dimension
            or info.metric != "cosine"
            or info.vector_type != "dense"
        ):
            raise RuntimeError(
                f"Index {name} must be dense, {dimension}-dimensional and cosine "
                "to match the embedding model. Choose another PINECONE_INDEX_NAME."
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
    """Return the Pinecone index and the embedding model, created once.

    One text is embedded to learn the model's dimension, so the index always
    matches the model named by ``OPENAI_EMBEDDING_MODEL``.
    """
    embed = get_embeddings()
    dimension = len(embed.embed_query("dimension probe"))
    pc = Pinecone(api_key=os.environ["PINECONE_API_KEY"])
    return initialize_index(pc, dimension), embed


def recall(session, question):
    """Return the session's stored turns most similar to the question.

    At most 4 turns are returned, best match first, and matches scoring below
    ``MIN_SCORE`` are dropped. The turns are joined into one string, which is
    empty for a new session.

    Memory is helpful, not essential: if Pinecone or the embeddings API fails,
    a warning is logged and an empty string is returned.
    """
    try:
        index, embed = clients()
        matches = index.query(
            namespace=session,
            vector=embed.embed_query(question),
            top_k=4,
            include_metadata=True,
        ).matches
    except Exception as exc:
        # The session id is the login cookie, so only a prefix is logged.
        logging.warning(
            "Memory recall failed for session %s...: %s",
            session[:8],
            type(exc).__name__,
        )
        return ""
    return "\n".join(
        m.metadata.get("text", "")
        for m in matches
        if m.metadata and m.score >= MIN_SCORE
    )


def remember(session, question, answer):
    """Store one question-and-answer turn in the session's namespace.

    The text is cut to 8000 characters and saved with a UTC timestamp.
    """
    index, embed = clients()
    text = f"User: {question}\nAssistant: {answer}"[:8000]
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
