"""Tests for app/config.py. No network access and no .env file are used."""

import pytest

from app import config
from app.config import ConfigError, Settings

KEYS = {
    "ANTHROPIC_API_KEY": "sk-ant-test",
    "ATEVE_API_KEY": "sk_test",
    "OPENAI_API_KEY": "sk-openai-test",
    "PINECONE_API_KEY": "pc-test",
}


@pytest.fixture(autouse=True)
def isolated_env(monkeypatch):
    """Start every test from a known environment that ignores the developer's .env."""
    for name in list(Settings.model_fields):
        monkeypatch.delenv(name.upper(), raising=False)
    for name, value in KEYS.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setitem(Settings.model_config, "env_file", None)
    config.reset_cache()
    yield
    config.reset_cache()


def test_defaults_apply_when_only_keys_are_set():
    settings = config.get_settings()
    assert settings.role_models == {
        "main": "claude-sonnet-5-5",
        "fast": "claude-haiku-5-5",
        "deep": "claude-opus-5-5",
    }
    assert settings.ateve_base_url == "https://api.ateve.ai"
    assert settings.ateve_media_base_url is None
    assert settings.openai_embedding_model == "text-embedding-3-small"
    assert settings.app_env == "development"
    assert not settings.is_production


def test_role_model_is_read_from_its_own_variable(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_MODEL_FAST", "claude-sonnet-5-5")
    assert config.get_settings().role_models["fast"] == "claude-sonnet-5-5"


def test_blank_value_falls_back_to_default(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_MODEL_MAIN", "")
    assert config.get_settings().anthropic_model_main == "claude-sonnet-5-5"


def test_missing_keys_are_all_reported(monkeypatch):
    monkeypatch.delenv("ATEVE_API_KEY")
    monkeypatch.delenv("PINECONE_API_KEY")
    with pytest.raises(ConfigError) as error:
        config.get_settings()
    message = str(error.value)
    assert "ATEVE_API_KEY" in message
    assert "PINECONE_API_KEY" in message


def test_secrets_never_appear_in_repr_or_errors(monkeypatch):
    settings = config.get_settings()
    assert "sk-ant-test" not in repr(settings)
    assert settings.anthropic_api_key.get_secret_value() == "sk-ant-test"

    config.reset_cache()
    monkeypatch.setenv("ATEVE_BASE_URL", "not-a-url")
    with pytest.raises(ConfigError) as error:
        config.get_settings()
    for secret in KEYS.values():
        assert secret not in str(error.value)


def test_allow_list_rejects_a_model_outside_it(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_MODELS", "claude-sonnet-5-5, claude-haiku-5-5")
    with pytest.raises(ConfigError) as error:
        config.get_settings()
    assert "ANTHROPIC_MODEL_DEEP=claude-opus-5-5" in str(error.value)


def test_allow_list_accepts_models_inside_it(monkeypatch):
    monkeypatch.setenv(
        "ANTHROPIC_MODELS", "claude-sonnet-5-5,claude-haiku-5-5,claude-opus-5-5"
    )
    assert len(config.get_settings().allowed_models) == 3


def test_base_url_trailing_slash_is_removed(monkeypatch):
    monkeypatch.setenv("ATEVE_BASE_URL", "https://api.ateve.ai/")
    assert config.get_settings().ateve_base_url == "https://api.ateve.ai"


def test_invalid_values_are_rejected(monkeypatch):
    monkeypatch.setenv("APP_ENV", "prod")
    monkeypatch.setenv("ANTHROPIC_TIMEOUT_SECONDS", "0")
    with pytest.raises(ConfigError) as error:
        config.get_settings()
    assert "APP_ENV" in str(error.value)
    assert "ANTHROPIC_TIMEOUT_SECONDS" in str(error.value)


def test_settings_are_immutable():
    settings = config.get_settings()
    with pytest.raises(Exception):
        settings.anthropic_model_main = "something-else"


def test_get_model_uses_the_role_model_and_is_cached(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_MODEL_FAST", "claude-haiku-4-5-20251001")
    fast = config.get_fast_llm()
    assert fast.model == "claude-haiku-4-5-20251001"
    assert config.get_llm().model == "claude-sonnet-5-5"
    assert config.get_model("fast") is fast
    assert fast.max_tokens == 1024


def test_unknown_role_is_rejected():
    with pytest.raises(ValueError):
        config.get_model("cheap")
