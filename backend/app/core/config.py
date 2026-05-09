from functools import lru_cache
from typing import Any

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "VectorMind AI"
    api_prefix: str = "/api"

    database_url: str = "postgresql+asyncpg://vectormind:vectormind@postgres:5432/vectormind"
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])

    vector_backend: str = "qdrant"
    qdrant_url: str = "http://qdrant:6333"
    qdrant_collection: str = "vectormind_chunks"
    vector_size: int = 1536
    data_dir: str = "/app/data"

    ai_base_url: str = "https://api.openai.com/v1"
    ai_api_key: str | None = None
    embedding_model: str = "text-embedding-3-small"
    chat_model: str = "gpt-4o-mini"
    ai_force_mock: bool = False
    ai_allow_mock: bool = True
    ai_request_timeout: float = 60.0

    chunk_size: int = 450
    chunk_overlap: int = 80
    upload_max_bytes: int = 10 * 1024 * 1024

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: Any) -> list[str]:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @property
    def normalized_ai_base_url(self) -> str:
        return self.ai_base_url.rstrip("/")

    @property
    def should_try_remote_ai(self) -> bool:
        if self.ai_force_mock:
            return False
        if self.ai_api_key:
            return True
        return self.normalized_ai_base_url != "https://api.openai.com/v1"


@lru_cache
def get_settings() -> Settings:
    return Settings()
