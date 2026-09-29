from functools import lru_cache
from os import environ
from pathlib import Path
from typing import Mapping
from uuid import UUID

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


def resolve_portal_transparencia_token(
    configured: str | None = None,
    env: Mapping[str, str] | None = None,
) -> str | None:
    """Aceita TOKEN (nome do container) ou KEY (nome no cofre). String vazia não conta."""
    source = environ if env is None else env
    for candidate in (
        configured,
        source.get("PORTAL_TRANSPARENCIA_TOKEN"),
        source.get("PORTAL_TRANSPARENCIA_KEY"),
    ):
        if candidate and candidate.strip():
            return candidate.strip()
    return None


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "LicitaCore"
    app_env: str = "development"
    app_secret: str = Field(min_length=32)
    default_tenant_id: UUID = UUID("00000000-0000-0000-0000-000000000001")
    database_url: str
    redis_url: str = "redis://redis:6379/0"
    s3_endpoint: str = "http://minio:9000"
    s3_access_key: str = Field(min_length=3)
    s3_secret_key: str = Field(min_length=16)
    s3_bucket: str = "licitacore"
    s3_secure: bool = False
    codex_home: Path = Path("/var/lib/codex")
    codex_model: str = "gpt-5.6-terra"
    codex_timeout_seconds: int = 600
    embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    embedding_dimension: int = 384
    max_upload_mb: int = 80
    max_audio_mb: int = 25
    max_pdf_pages: int = 1500
    web_origin: str
    portal_transparencia_token: str | None = None
    searxng_url: str = "http://host.docker.internal:8888/search"
    minimax_api_key: str | None = None
    minimax_search_url: str = "https://api.minimax.io/v1/coding_plan/search"
    scrapecreators_api_key: str | None = None
    scrapecreators_url: str = "https://api.scrapecreators.com/v1"
    driago_url: str = "http://host.docker.internal:5001"
    tts_local_url: str = "http://host.docker.internal:8791"
    escriba_url: str = "http://host.docker.internal:8090"
    escriba_service_token: str | None = None
    wa_gateway_url: str = "http://host.docker.internal:3020"
    internal_service_token: str | None = None
    twenty_url: str = "http://host.docker.internal:3025"
    twenty_api_key: str | None = None
    twenty_write_enabled: bool = False
    source_registry_path: Path = Path("config/sources.yml")
    output_dir: Path = Path("output")
    allowed_upload_types: set[str] = Field(
        default={
            "application/pdf",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "text/plain",
            "text/markdown",
            "text/html",
        }
    )

    def transparencia_token(self) -> str | None:
        return resolve_portal_transparencia_token(self.portal_transparencia_token)


@lru_cache
def get_settings() -> Settings:
    return Settings()
