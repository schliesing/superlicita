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
    status: Literal["ready", "unavailable", "adapter_required", "quarantine"]
    human_approval_required: bool
    description: str
    operations: list[str]


class IntegrationProbe(BaseModel):
    status: Literal["ready", "unavailable"]
    detail: str
    checked_at: datetime


class ResearchProvider(BaseModel):
    id: str
    name: str
    endpoint: str
    credential_envs: list[str] = Field(default_factory=list)
    execution: Literal["integrated", "adapter_required"]
    evidence_role: Literal["primary", "discovery", "corroboration", "executor"]
    cost_policy: str
    use_for: list[str]
    never_use_as: list[str] = Field(default_factory=list)


class SuperIagoProfile(BaseModel):
    name: str
    role: str
    primary_channel: str
    web_channel: str
    actor_modes: list[Literal["empresa", "orgao_publico"]]
    browser_order: list[str]
    capabilities: list[SuperIagoCapability]
    research_rules: list[str]
    research_providers: list[ResearchProvider]
    integrations: dict[str, IntegrationProbe] = Field(default_factory=dict)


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
    state: Literal[
        "ready", "unavailable", "approval_required", "adapter_required", "quarantine"
    ]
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
    uasg: str | None = None
    modalidade: str | None = None
    modalidade_codigo: int | None = None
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
    orgao_cnpj: str | None = None
    ano_compra: int | None = None
    sequencial_compra: int | None = None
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
        default_factory=lambda: list(range(1, 20)), min_length=1, max_length=19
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
        if any(value < 1 or value > 19 for value in unique):
            raise ValueError("Os códigos de modalidade do PNCP devem estar entre 1 e 19.")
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
    uasg: str | None = None
    modalidade: str | None = None
    modalidade_codigo: int | None = None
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
    orgao_cnpj: str | None = None
    ano_compra: int | None = None
    sequencial_compra: int | None = None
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
        default_factory=lambda: list(range(1, 20)), min_length=1, max_length=19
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
        if any(value < 1 or value > 19 for value in unique):
            raise ValueError("Os códigos de modalidade do PNCP devem estar entre 1 e 19.")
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


class UASGResult(BaseModel):
    codigo: str
    nome: str
    id_pncp: str | None = None
    total_documentos: int | None = None
    uf: str | None = None
    municipio: str | None = None
    orgao_cnpj: str | None = None
    ativa: bool | None = None


class ProcurementSearchRequest(BaseModel):
    query: str = Field(min_length=2, max_length=500)
    actor_mode: Literal["empresa", "orgao_publico"] = "empresa"
    procurement_kind: Literal["servico", "material", "qualquer"] = "qualquer"
    status: Literal["recebendo_proposta", "encerradas", "todos"] = "recebendo_proposta"
    modality_codes: list[int] = Field(default_factory=lambda: [4, 6, 8])
    uasg: str | None = Field(default=None, pattern=r"^\d{6}$")
    page: int = Field(default=1, ge=1, le=200)
    page_size: int = Field(default=50, ge=1, le=100)
    all_pages: bool = False
    max_records: int = Field(default=1000, ge=1, le=5000)
    next_business_days: int | None = Field(default=None, ge=1, le=60)
    year: int | None = Field(default=None, ge=2021, le=2100)
    local_holidays: list[date] = Field(default_factory=list, max_length=30)
    enrich: bool = True

    @field_validator("modality_codes")
    @classmethod
    def procurement_modalities(cls, values: list[int]) -> list[int]:
        unique = list(dict.fromkeys(values))
        if not unique or any(value < 1 or value > 19 for value in unique):
            raise ValueError("Informe modalidades do PNCP entre 1 e 19.")
        return unique


class ProcurementSearchResponse(BaseModel):
    searched_at: datetime
    source: str
    query: str
    actor_mode: Literal["empresa", "orgao_publico"]
    procurement_kind: Literal["servico", "material", "qualquer"]
    modality_codes: list[int]
    status: str
    start_date: date | None = None
    end_date: date | None = None
    business_days: int | None = None
    year: int | None = None
    total: int
    source_total: int | None = None
    returned: int
    page: int
    page_size: int
    fetched: int
    complete: bool
    results: list[PNCPNotice]
    warnings: list[str] = Field(default_factory=list)


class NaturalLanguageRequest(BaseModel):
    message: str = Field(min_length=2, max_length=4000)
    actor_mode: Literal["empresa", "orgao_publico"] = "empresa"
    channel: Literal["whatsapp", "web", "internal_api"] = "web"
    sender_id: str = Field(default="superlicita-web", min_length=3, max_length=80)
    local_holidays: list[date] = Field(default_factory=list, max_length=30)


class NaturalLanguageResponse(BaseModel):
    intent: str
    actor_mode: Literal["empresa", "orgao_publico"]
    understood_as: str
    answer: str
    data: dict[str, Any] = Field(default_factory=dict)
    sources: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    suggested_actions: list[str] = Field(default_factory=list)


class PNCPAttachment(BaseModel):
    title: str
    url: str
    media_type: str | None = None
    sequence: int | None = None


class PNCPPriceRecord(BaseModel):
    sequence: int | None = None
    number: str | None = None
    signed_at: str | None = None
    valid_from: str | None = None
    valid_until: str | None = None
    cancelled: bool | None = None
    attachments: list[PNCPAttachment] = Field(default_factory=list)


class PNCPProcurementBundle(BaseModel):
    notice: PNCPNotice
    items: list[dict[str, Any]] = Field(default_factory=list)
    documents: list[PNCPAttachment] = Field(default_factory=list)
    price_records: list[PNCPPriceRecord] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class PlanningField(BaseModel):
    key: str
    title: str
    question: str
    required: bool
    legal_reference: str


class PlanningSchema(BaseModel):
    document_type: Literal["dfd", "etp"]
    name: str
    legal_basis: list[str]
    fields: list[PlanningField]


class PlanningSessionCreate(BaseModel):
    document_type: Literal["dfd", "etp"]
    title: str = Field(min_length=3, max_length=500)
    actor_mode: Literal["orgao_publico"] = "orgao_publico"
    initial_answers: dict[str, str] = Field(default_factory=dict)


class PlanningAnswerRequest(BaseModel):
    field: str = Field(min_length=2, max_length=120)
    value: str = Field(min_length=1, max_length=30000)


class PlanningWizardState(BaseModel):
    id: UUID
    document_type: Literal["dfd", "etp"]
    title: str
    actor_mode: Literal["orgao_publico"]
    answers: dict[str, str]
    is_complete: bool
    next_field: str | None = None
    next_question: str | None = None
    missing_required: list[str] = Field(default_factory=list)
    missing_optional: list[str] = Field(default_factory=list)
    progress_percent: int
    created_at: datetime
    updated_at: datetime


class PlanningFinalizeRequest(BaseModel):
    output_formats: list[Literal["md", "docx", "pdf"]] = Field(
        default_factory=lambda: ["md", "docx", "pdf"]
    )


class ResearchSource(BaseModel):
    title: str
    url: str
    snippet: str = ""
    content: str = ""
    source_type: Literal["tcu", "agu", "planalto", "government", "web"] = "web"
    official: bool = False
    fetched_at: datetime | None = None
    search_backend: Literal["searxng", "minimax-search", "scrapecreators"] | None = None
    retrieval_backend: Literal["direct", "agent-reach-jina"] = "direct"


class DeepResearchRequest(BaseModel):
    query: str = Field(min_length=3, max_length=2000)
    actor_mode: Literal["empresa", "orgao_publico"] = "empresa"
    focus: list[Literal["tcu", "agu", "planalto", "government", "web"]] = Field(
        default_factory=lambda: ["tcu", "agu", "planalto", "government"]
    )
    max_sources: int = Field(default=12, ge=3, le=30)
    synthesize: bool = True


class DeepResearchResponse(BaseModel):
    query: str
    actor_mode: Literal["empresa", "orgao_publico"]
    answer: str
    sources: list[ResearchSource]
    warnings: list[str] = Field(default_factory=list)
    contradictions: list[str] = Field(default_factory=list)
    synthesized: bool = False


class PublicWebEnrichmentRequest(BaseModel):
    query: str = Field(min_length=3, max_length=500)
    region: Literal["BR"] = "BR"
    limit: int = Field(default=10, ge=1, le=10)
    credit_budget: Literal[1]


class PublicWebEnrichmentResponse(BaseModel):
    provider: Literal["scrapecreators"] = "scrapecreators"
    query: str
    sources: list[ResearchSource]
    credits_charged: int
    credits_remaining: int | None = None


class PersonDossierRequest(BaseModel):
    name: str = Field(min_length=5, max_length=100)

    @field_validator("name")
    @classmethod
    def full_person_name(cls, value: str) -> str:
        normalized = " ".join(value.split())
        if len(normalized.split()) < 2 or any(character.isdigit() for character in normalized):
            raise ValueError("Informe nome completo sem números.")
        return normalized


class CNPJRequest(BaseModel):
    cnpj: str = Field(min_length=14, max_length=20)


class DriagoMessageRequest(BaseModel):
    phone: str = Field(min_length=8, max_length=30)
    message: str = Field(min_length=1, max_length=10000)
    document_context: str | None = Field(default=None, max_length=100000)
    is_image_mode: bool = False
    conversation_history: list[dict[str, Any]] = Field(default_factory=list, max_length=50)


class SpeechTranscription(BaseModel):
    text: str
    language: str | None = None
    engine: str
    model: str | None = None


class SpeechSynthesisRequest(BaseModel):
    text: str = Field(min_length=1, max_length=5000)
    language: Literal["pt-BR", "en-US"] = "pt-BR"
    gender: Literal["m", "f"] = "m"
    output_format: Literal["ogg", "mp3", "wav"] = "ogg"


class AudioConversationResponse(BaseModel):
    transcript: str
    transcription_engine: str
    answer: NaturalLanguageResponse
    audio_base64: str
    audio_media_type: str
    synthesis_engine: str | None = None


class WhatsAppMedia(BaseModel):
    id: str = Field(min_length=1, max_length=300)
    mime: str | None = Field(default=None, max_length=200)
    caption: str | None = Field(default=None, max_length=4000)
    filename: str | None = Field(default=None, max_length=300)


class WhatsAppMessage(BaseModel):
    phone_number_id: str | None = Field(default=None, alias="phoneNumberId")
    from_: str = Field(alias="from", min_length=8, max_length=30)
    type: str = Field(min_length=1, max_length=30)
    id: str = Field(min_length=1, max_length=300)
    text: str = Field(default="", max_length=10000)
    media: WhatsAppMedia | None = None

    model_config = {"populate_by_name": True, "extra": "ignore"}


class WhatsAppInbound(BaseModel):
    agent: str = Field(min_length=2, max_length=80)
    actor_mode: Literal["empresa", "orgao_publico"] = "empresa"
    message: WhatsAppMessage
