"""Application configuration and chat model factories."""

from functools import lru_cache
from pathlib import Path
from typing import Optional

from langchain_anthropic import ChatAnthropic
from langchain_openai import OpenAIEmbeddings
from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[1]


class ConfigError(RuntimeError):
    """Raised when application configuration is missing or invalid."""


class Settings(BaseSettings):
    """Validated environment settings for local and deployed runtimes."""

    model_config = SettingsConfigDict(
        env_file=ROOT / ".env",
        extra="ignore",
        frozen=True,
    )

    app_env: str = "development"
    log_level: str = "INFO"

    anthropic_api_key: Optional[SecretStr] = None
    anthropic_model_main: str = "claude-sonnet-5-5"
    anthropic_model_fast: str = "claude-haiku-5-5"
    anthropic_model_deep: str = "claude-opus-5-5"
    anthropic_models: str = ""
    anthropic_timeout_seconds: int = 60
    anthropic_max_retries: int = 1

    ateve_api_key: Optional[SecretStr] = None
    ateve_base_url: str = "https://api.ateve.ai"
    ateve_media_base_url: Optional[str] = None
    ateve_timeout_seconds: int = 30
    ateve_api_version: str = "v1"

    openai_api_key: Optional[SecretStr] = None
    openai_embedding_model: str = "text-embedding-3-small"

    pinecone_api_key: Optional[SecretStr] = None
    pinecone_index_name: str = "travel-support-memory"
    pinecone_cloud: str = "aws"
    pinecone_region: str = "us-east-1"

    @field_validator("ateve_base_url", "ateve_media_base_url")
    @classmethod
    def normalize_url(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        value = value.strip()
        if not value:
            return None
        if not value.startswith(("http://", "https://")):
            raise ValueError("must be an http(s) URL")
        return value.rstrip("/")

    @field_validator(
        "anthropic_model_main",
        "anthropic_model_fast",
        "anthropic_model_deep",
    )
    @classmethod
    def blank_model_uses_default(cls, value: str, info) -> str:
        if value.strip():
            return value.strip()
        defaults = {
            "anthropic_model_main": "claude-sonnet-5-5",
            "anthropic_model_fast": "claude-haiku-5-5",
            "anthropic_model_deep": "claude-opus-5-5",
        }
        return defaults[info.field_name]

    @property
    def role_models(self) -> dict[str, str]:
        return {
            "main": self.anthropic_model_main,
            "fast": self.anthropic_model_fast,
            "deep": self.anthropic_model_deep,
        }

    @property
    def allowed_models(self) -> set[str]:
        if not self.anthropic_models.strip():
            return set(self.role_models.values())
        return {
            name.strip()
            for name in self.anthropic_models.split(",")
            if name.strip()
        }

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


def get_settings() -> Settings:
    """Return and validate settings, reporting all configuration errors safely."""
    try:
        settings = Settings()
    except Exception as exc:
        message = str(exc)
        for secret_name in (
            "ANTHROPIC_API_KEY",
            "ATEVE_API_KEY",
            "OPENAI_API_KEY",
            "PINECONE_API_KEY",
        ):
            import os

            secret = os.getenv(secret_name)
            if secret:
                message = message.replace(secret, "***")
        raise ConfigError(message) from exc

    errors = []
    if settings.app_env not in {"development", "staging", "production"}:
        errors.append(f"APP_ENV={settings.app_env}")
    if settings.anthropic_timeout_seconds <= 0:
        errors.append("ANTHROPIC_TIMEOUT_SECONDS must be greater than 0")
    if settings.anthropic_max_retries < 0:
        errors.append("ANTHROPIC_MAX_RETRIES must be at least 0")
    if settings.ateve_timeout_seconds <= 0:
        errors.append("ATEVE_TIMEOUT_SECONDS must be greater than 0")

    missing = []
    for name, value in (
        ("ANTHROPIC_API_KEY", settings.anthropic_api_key),
        ("ATEVE_API_KEY", settings.ateve_api_key),
        ("OPENAI_API_KEY", settings.openai_api_key),
        ("PINECONE_API_KEY", settings.pinecone_api_key),
    ):
        if value is None or not value.get_secret_value():
            missing.append(name)
    if missing:
        errors.append("missing required settings: " + ", ".join(missing))

    if settings.anthropic_models.strip():
        allowed = settings.allowed_models
        outside = {
            name: model
            for name, model in settings.role_models.items()
            if model not in allowed
        }
        for role, model in sorted(outside.items()):
            variable = f"ANTHROPIC_MODEL_{role.upper()}"
            errors.append(
                f"{variable}={model} is not in ANTHROPIC_MODELS"
            )

    if errors:
        raise ConfigError("; ".join(errors))
    return settings


@lru_cache(maxsize=1)
def get_main_llm() -> ChatAnthropic:
    settings = get_settings()
    return ChatAnthropic(
        model=settings.anthropic_model_main,
        api_key=settings.anthropic_api_key,
        timeout=settings.anthropic_timeout_seconds,
        max_retries=settings.anthropic_max_retries,
        max_tokens=1024,
    )


@lru_cache(maxsize=1)
def get_fast_llm() -> ChatAnthropic:
    settings = get_settings()
    return ChatAnthropic(
        model=settings.anthropic_model_fast,
        api_key=settings.anthropic_api_key,
        timeout=settings.anthropic_timeout_seconds,
        max_retries=settings.anthropic_max_retries,
        max_tokens=1024,
    )


@lru_cache(maxsize=1)
def get_llm() -> ChatAnthropic:
    return get_main_llm()


@lru_cache(maxsize=1)
def get_embeddings() -> OpenAIEmbeddings:
    """Return the embedding model named by ``OPENAI_EMBEDDING_MODEL``."""
    settings = get_settings()
    return OpenAIEmbeddings(
        model=settings.openai_embedding_model,
        api_key=settings.openai_api_key,
    )


def get_model(role: str) -> ChatAnthropic:
    if role == "main":
        return get_main_llm()
    if role == "fast":
        return get_fast_llm()
    raise ValueError(f"unknown model role: {role}")


def reset_cache() -> None:
    get_llm.cache_clear()
    get_main_llm.cache_clear()
    get_fast_llm.cache_clear()
    get_embeddings.cache_clear()
