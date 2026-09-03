from functools import lru_cache
from pathlib import Path
from uuid import UUID

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "LicitaCore"
    app_env: str = "development"
    app_secret: str = "change-me-before-production"
    default_tenant_id: UUID = UUID("00000000-0000-0000-0000-000000000001")
    database_url: str = "postgresql+psycopg://licita:licita@db:5432/licita"
    redis_url: str = "redis://redis:6379/0"
    s3_endpoint: str = "http://minio:9000"
    s3_access_key: str = "licita"
    s3_secret_key: str = "change-this-minio-secret"
    s3_bucket: str = "licitacore"
    s3_secure: bool = False
    codex_home: Path = Path("/var/lib/codex")
    codex_model: str = "gpt-5.6-terra"
    codex_timeout_seconds: int = 600
    embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    embedding_dimension: int = 384
    max_upload_mb: int = 80
    max_pdf_pages: int = 1500
    web_origin: str = "http://localhost:3000"
    portal_transparencia_token: str | None = None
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


@lru_cache
def get_settings() -> Settings:
    return Settings()
