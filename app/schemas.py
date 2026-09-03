from datetime import date, datetime
from typing import Any, Literal
from urllib.parse import urlsplit
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator


class SourceItem(BaseModel):
    id: str
    name: str
    authority: str
    domain: str
    access: str
    auth: str
    scope: list[str]
    status: str
    priority: int
    notes: str | None = None
    api_base: str | None = None
    documentation_url: str | None = None
    browser_url: str | None = None
    credential_env: str | None = None
    allowed_domains: list[str] = Field(default_factory=list)
    actor_modes: list[Literal["empresa", "orgao_publico"]] = Field(
        default_factory=lambda: ["empresa", "orgao_publico"]
    )
    read_only: bool = True

    @field_validator("domain", "api_base", "documentation_url", "browser_url")
    @classmethod
    def require_https(cls, value: str | None) -> str | None:
        if value is not None and urlsplit(value).scheme != "https":
            raise ValueError("Fontes externas devem usar HTTPS.")
        return value

    @field_validator("allowed_domains")
    @classmethod
    def clean_allowed_domains(cls, values: list[str]) -> list[str]:
        cleaned = list(dict.fromkeys(value.strip().lower() for value in values if value.strip()))
        if any("://" in value or "/" in value for value in cleaned):
            raise ValueError("allowed_domains aceita apenas nomes de host.")
        return cleaned

    @model_validator(mode="after")
    def browser_host_is_allowed(self) -> "SourceItem":
        if self.browser_url is None:
            return self
        host = urlsplit(self.browser_url).hostname
        if host not in self.allowed_domains:
            raise ValueError("O host de browser_url precisa constar em allowed_domains.")
        return self


class SuperIagoCapability(BaseModel):
    id: str
    name: str
    provider: str
    actor_modes: list[Literal["empresa", "orgao_publico"]]
    status: Literal["ready", "adapter_required", "quarantine"]
    human_approval_required: bool
    description: str
    operations: list[str]


class SuperIagoProfile(BaseModel):
    name: str
    role: str
    primary_channel: str
    web_channel: str
    actor_modes: list[Literal["empresa", "orgao_publico"]]
    browser_order: list[str]
    capabilities: list[SuperIagoCapability]


class SuperIagoRouteRequest(BaseModel):
    actor_mode: Literal["empresa", "orgao_publico"]
    channel: Literal["whatsapp", "web", "internal_api"]
    capability_id: str = Field(min_length=2, max_length=120)
    operation: str = Field(min_length=2, max_length=120)
    approval_ref: str | None = Field(default=None, min_length=8, max_length=200)


class SuperIagoRouteDecision(BaseModel):
    capability_id: str
    operation: str
    provider: str
    actor_mode: Literal["empresa", "orgao_publico"]
    channel: Literal["whatsapp", "web", "internal_api"]
    state: Literal["ready", "approval_required", "adapter_required", "quarantine"]
    can_execute: bool
    approval_ref: str | None = None


class DocumentOut(BaseModel):
    id: UUID
    filename: str
    media_type: str
    status: str
    sha256: str
    page_count: int | None = None
    error: str | None = None

    model_config = {"from_attributes": True}


class SearchRequest(BaseModel):
    query: str = Field(min_length=3, max_length=4000)
    top_k: int = Field(default=10, ge=1, le=30)
    document_ids: list[UUID] | None = None


class SearchHit(BaseModel):
    chunk_id: UUID
    document_id: UUID
    filename: str
    content: str
    page_start: int | None
    page_end: int | None
    score: float


class ArtifactRequest(BaseModel):
    artifact_type: str
    title: str = Field(min_length=3, max_length=500)
    instructions: str = Field(min_length=10, max_length=30000)
    research_query: str | None = None
    document_ids: list[UUID] | None = None
    output_formats: list[Literal["md", "docx", "pdf"]] = Field(
        default_factory=lambda: ["md", "docx", "pdf"]
    )
    facts: dict[str, Any] = Field(default_factory=dict)


class ArtifactOut(BaseModel):
    id: UUID
    artifact_type: str
    title: str
    status: str
    content_markdown: str
    evidence_json: list
    output_keys: dict

    model_config = {"from_attributes": True}


class PNCPNotice(BaseModel):
    numero_controle_pncp: str
    objeto: str
    orgao: str
    unidade: str | None = None
    modalidade: str | None = None
    data_publicacao: str | None = None
    data_abertura: str | None = None
    data_encerramento: str | None = None
    valor_estimado: float | None = None
    uf: str | None = None
    municipio: str | None = None
    situacao_oficial: str | None = None
    informacao_complementar: str | None = None
    link_pncp: str | None = None
    link_sistema_origem: str | None = None
    link_processo_eletronico: str | None = None
    raw: dict[str, Any]


class PNCPKeywordGroup(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    terms: list[str] = Field(min_length=1, max_length=20)
    match_mode: Literal["any", "all"] = "any"
    excluded_terms: list[str] = Field(default_factory=list, max_length=20)

    @field_validator("terms", "excluded_terms")
    @classmethod
    def clean_terms(cls, values: list[str]) -> list[str]:
        cleaned = list(dict.fromkeys(value.strip() for value in values if value.strip()))
        if not cleaned and values:
            raise ValueError("Informe pelo menos um termo não vazio.")
        return cleaned


class PNCPCuratedSearchRequest(BaseModel):
    groups: list[PNCPKeywordGroup] = Field(min_length=1, max_length=10)
    start: date
    end: date
    modality_codes: list[int] = Field(
        default_factory=lambda: list(range(1, 14)), min_length=1, max_length=13
    )
    uf: str | None = Field(default=None, min_length=2, max_length=2)
    municipality_ibge: str | None = Field(default=None, min_length=7, max_length=7)
    organization_cnpj: str | None = None
    include_closed: bool = True
    min_value: float | None = Field(default=None, ge=0)
    max_value: float | None = Field(default=None, ge=0)
    pages_per_modality: int = Field(default=3, ge=1, le=20)
    page_size: int = Field(default=200, ge=1, le=500)
    limit: int = Field(default=50, ge=1, le=200)

    @field_validator("modality_codes")
    @classmethod
    def valid_modalities(cls, values: list[int]) -> list[int]:
        unique = list(dict.fromkeys(values))
        if any(value < 1 or value > 13 for value in unique):
            raise ValueError("Os códigos de modalidade do PNCP devem estar entre 1 e 13.")
        return unique

    @model_validator(mode="after")
    def valid_ranges(self) -> "PNCPCuratedSearchRequest":
        if self.end < self.start:
            raise ValueError("A data final deve ser igual ou posterior à inicial.")
        if (self.end - self.start).days > 366:
            raise ValueError("Consulte no máximo 366 dias por requisição.")
        if (
            self.min_value is not None
            and self.max_value is not None
            and self.max_value < self.min_value
        ):
            raise ValueError("O valor máximo deve ser igual ou superior ao mínimo.")
        return self


class PNCPCuratedNotice(BaseModel):
    numero_controle_pncp: str
    objeto: str
    orgao: str
    unidade: str | None = None
    modalidade: str | None = None
    uf: str | None = None
    municipio: str | None = None
    valor_estimado: float | None = None
    data_publicacao: str | None = None
    data_abertura: str | None = None
    data_encerramento: str | None = None
    situacao_oficial: str | None = None
    situacao_temporal: Literal[
        "aguardando_abertura", "recebendo_propostas", "encerrada", "sem_cronograma"
    ]
    dias_ate_encerramento: int | None = None
    link_pncp: str | None = None
    link_sistema_origem: str | None = None
    link_processo_eletronico: str | None = None
    matched_groups: list[str]
    matched_terms: list[str]
    score: float
    curation_reasons: list[str]


class PNCPCuratedSearchResponse(BaseModel):
    searched_at: datetime
    total_scanned: int
    total_unique: int
    total_matched: int
    awaiting_opening: int
    receiving_proposals: int
    closed: int
    without_schedule: int
    results: list[PNCPCuratedNotice]
    warnings: list[str] = Field(default_factory=list)


class PNCPMonitorCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    groups: list[PNCPKeywordGroup] = Field(min_length=1, max_length=10)
    modality_codes: list[int] = Field(
        default_factory=lambda: list(range(1, 14)), min_length=1, max_length=13
    )
    uf: str | None = Field(default=None, min_length=2, max_length=2)
    municipality_ibge: str | None = Field(default=None, min_length=7, max_length=7)
    organization_cnpj: str | None = None
    include_closed: bool = False
    min_value: float | None = Field(default=None, ge=0)
    max_value: float | None = Field(default=None, ge=0)
    lookback_days: int = Field(default=90, ge=1, le=366)
    pages_per_modality: int = Field(default=3, ge=1, le=20)
    page_size: int = Field(default=200, ge=1, le=500)
    limit: int = Field(default=100, ge=1, le=200)
    run_time: str = Field(default="07:00", pattern=r"^(?:[01]\d|2[0-3]):[0-5]\d$")
    is_active: bool = True

    @field_validator("modality_codes")
    @classmethod
    def monitor_modalities(cls, values: list[int]) -> list[int]:
        unique = list(dict.fromkeys(values))
        if any(value < 1 or value > 13 for value in unique):
            raise ValueError("Os códigos de modalidade do PNCP devem estar entre 1 e 13.")
        return unique

    @model_validator(mode="after")
    def monitor_value_range(self) -> "PNCPMonitorCreate":
        if (
            self.min_value is not None
            and self.max_value is not None
            and self.max_value < self.min_value
        ):
            raise ValueError("O valor máximo deve ser igual ou superior ao mínimo.")
        return self


class PNCPMonitorToggle(BaseModel):
    is_active: bool


class PNCPMonitorOut(BaseModel):
    id: UUID
    name: str
    is_active: bool
    run_time: str
    timezone: str
    configuration_json: dict[str, Any]
    last_status: str | None = None
    last_new_count: int = 0
    last_run_at: datetime | None = None
    next_run_at: datetime | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class PNCPMonitorRunOut(BaseModel):
    id: UUID
    monitor_id: UUID
    status: str
    total_matched: int
    new_count: int
    results_json: list[dict[str, Any]]
    new_results_json: list[dict[str, Any]]
    warnings_json: list[str]
    error: str | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
    created_at: datetime

    model_config = {"from_attributes": True}
