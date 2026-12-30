"""Tests for app/services/memory.py. Pinecone and OpenAI are replaced by fakes."""

from types import SimpleNamespace

import pytest

from app import config
from app.config import Settings
from app.services import memory


class FakeEmbeddings:
    def __init__(self, dimension=8):
        self.dimension = dimension

    def embed_query(self, text):
        return [0.1] * self.dimension


class FakeIndex:
    def __init__(self, matches=(), error=None):
        self.matches = list(matches)
        self.error = error
        self.queries = []

    def query(self, **kwargs):
        self.queries.append(kwargs)
        if self.error:
            raise self.error
        return SimpleNamespace(matches=self.matches)


class FakePinecone:
    """Holds at most one index description, like a small Pinecone project."""

    def __init__(self, existing=None):
        self.info = existing
        self.created = None

    def list_indexes(self):
        names = ["travel-support-memory"] if self.info else []
        return SimpleNamespace(names=lambda: names)

    def create_index(self, **kwargs):
        self.created = kwargs
        self.info = describe(kwargs["dimension"])

    def describe_index(self, name):
        return self.info

    def Index(self, host):
        return f"index at {host}"


def describe(dimension):
    return SimpleNamespace(
        dimension=dimension,
        metric="cosine",
        vector_type="dense",
        status={"ready": True},
        host="example-host",
    )


def match(text, score):
    return SimpleNamespace(metadata={"text": text}, score=score)


@pytest.fixture(autouse=True)
def isolated(monkeypatch):
    for name in list(Settings.model_fields):
        monkeypatch.delenv(name.upper(), raising=False)
    for name in ("ANTHROPIC", "ATEVE", "OPENAI", "PINECONE"):
        monkeypatch.setenv(f"{name}_API_KEY", "test-key")
    monkeypatch.setitem(Settings.model_config, "env_file", None)
    real_clients = memory.clients
    config.reset_cache()
    real_clients.cache_clear()
    yield
    config.reset_cache()
    real_clients.cache_clear()


def use(monkeypatch, index, embed=None):
    monkeypatch.setattr(memory, "clients", lambda: (index, embed or FakeEmbeddings()))


def test_embedding_model_comes_from_the_setting(monkeypatch):
    monkeypatch.setenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-large")
    assert config.get_embeddings().model == "text-embedding-3-large"
    assert config.get_embeddings() is config.get_embeddings()


def test_clients_uses_the_configured_embeddings_and_its_dimension(monkeypatch):
    embed = FakeEmbeddings(dimension=12)
    pc = FakePinecone()
    monkeypatch.setattr(memory, "get_embeddings", lambda: embed)
    monkeypatch.setattr(memory, "Pinecone", lambda api_key: pc)
    index, used = memory.clients()
    assert used is embed
    assert pc.created["dimension"] == 12
    assert index == "index at example-host"


def test_existing_index_with_another_dimension_is_rejected():
    pc = FakePinecone(existing=describe(1536))
    with pytest.raises(RuntimeError, match="3072-dimensional"):
        memory.initialize_index(pc, 3072)


def test_existing_index_with_the_same_dimension_is_used():
    pc = FakePinecone(existing=describe(3072))
    assert memory.initialize_index(pc, 3072) == "index at example-host"
    assert pc.created is None


def test_recall_drops_matches_below_the_cutoff(monkeypatch):
    index = FakeIndex([match("close", 0.9), match("edge", 0.2), match("far", 0.19)])
    use(monkeypatch, index)
    assert memory.recall("session-1", "when is my flight?") == "close\nedge"
    assert index.queries[0]["namespace"] == "session-1"
    assert index.queries[0]["top_k"] == 4


def test_recall_returns_empty_text_for_a_new_session(monkeypatch):
    use(monkeypatch, FakeIndex())
    assert memory.recall("session-1", "hello") == ""


def test_recall_failure_returns_empty_text_and_logs_safely(monkeypatch, caplog):
    use(monkeypatch, FakeIndex(error=ConnectionError("secret detail")))
    with caplog.at_level("WARNING"):
        assert memory.recall("session-token-abcdef", "my passport question") == ""
    assert "ConnectionError" in caplog.text
    assert "session-" in caplog.text
    for hidden in ("session-token-abcdef", "passport", "secret detail"):
        assert hidden not in caplog.text


def test_recall_survives_a_client_setup_failure(monkeypatch):
    def broken():
        raise RuntimeError("no index")

    monkeypatch.setattr(memory, "clients", broken)
    assert memory.recall("session-1", "hello") == ""
