import hashlib
import re
import uuid
from datetime import date
from pathlib import Path

import magic
import httpx
from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile, status
from fastapi.responses import Response
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.connectors.compras_gov import ComprasGovClient
from app.connectors.driago import DriagoCompatibilityClient
from app.connectors.escriba import EscribaClient
from app.connectors.pncp import PNCPClient
from app.connectors.scrapecreators import ScrapeCreatorsClient
from app.connectors.speech import LocalSpeechClient
from app.db import get_db
from app.models import (
    Artifact,
    Document,
    PNCPMonitor,
    PNCPMonitorRun,
    PlanningSession,
    ProcessingStatus,
)
from app.schemas import (
    ArtifactOut,
    ArtifactRequest,
    AudioConversationResponse,
    CNPJRequest,
    DriagoMessageRequest,
    DocumentOut,
    DeepResearchRequest,
    DeepResearchResponse,
    NaturalLanguageRequest,
    NaturalLanguageResponse,
    PNCPCuratedSearchRequest,
    PNCPCuratedSearchResponse,
    PNCPMonitorCreate,
    PNCPMonitorOut,
    PNCPMonitorRunOut,
    PNCPMonitorToggle,
    PNCPNotice,
    PNCPProcurementBundle,
    PlanningAnswerRequest,
    PlanningFinalizeRequest,
    PlanningSchema,
    PlanningSessionCreate,
    PlanningWizardState,
    PersonDossierRequest,
    ProcurementSearchRequest,
    ProcurementSearchResponse,
    PublicWebEnrichmentRequest,
    PublicWebEnrichmentResponse,
    SearchHit,
    SearchRequest,
    SpeechSynthesisRequest,
    SpeechTranscription,
    SourceItem,
    SuperIagoProfile,
    SuperIagoRouteDecision,
    SuperIagoRouteRequest,
    UASGResult,
)
from app.security import require_internal_token
from app.services.artifacts import generate_artifact
from app.services.audio_conversation import handle_audio_message
from app.services.cnpj_dossier import build_cnpj_dossier
from app.services.codex_provider import CodexUnavailable
from app.services.conversation import answer_contextual_command
from app.services.deep_research import deep_research
from app.services.integration_health import probe_integrations
from app.services.pncp_monitors import create_monitor, queue_monitor_run
from app.services.pncp_schedule import next_daily_run
from app.services.pncp_search import curated_pncp_search
from app.services.planning_documents import (
    finalize_planning_artifact,
    planning_schema,
    wizard_state,
)
from app.services.procurement import procurement_bundle, search_procurements
from app.services.rag import hybrid_search
from app.services.source_registry import load_sources
from app.services.super_iago import route_super_iago_request, super_iago_profile
from app.storage import get_storage
from app.worker import ingest_document_task

router = APIRouter(prefix="/api/v1", dependencies=[Depends(require_internal_token)])


@router.get("/health")
def health() -> dict:
    return {"status": "ok", "service": get_settings().app_name}


@router.get("/sources", response_model=list[SourceItem])
def sources() -> list[SourceItem]:
    return sorted(load_sources(), key=lambda item: (item.priority, item.name))


@router.get("/super-iago/profile", response_model=SuperIagoProfile)
async def get_super_iago_profile() -> SuperIagoProfile:
    # Perfil e decisões são gates operacionais. Não podem reutilizar um estado
    # "ready" depois que uma dependência caiu.
    integrations = await probe_integrations(force=True)
    return super_iago_profile(integrations)


@router.post("/super-iago/route", response_model=SuperIagoRouteDecision)
async def route_super_iago(request: SuperIagoRouteRequest) -> SuperIagoRouteDecision:
    try:
        integrations = await probe_integrations(force=True)
        return route_super_iago_request(request, integrations)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/super-iago/message", response_model=NaturalLanguageResponse)
async def super_iago_message(
    request: NaturalLanguageRequest, db: Session = Depends(get_db)
) -> NaturalLanguageResponse:
    try:
        return (await answer_contextual_command(db, request)).response
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"Falha em fonte oficial: {exc}") from exc


async def _read_audio(upload: UploadFile) -> tuple[bytes, str]:
    maximum = get_settings().max_audio_mb * 1024 * 1024
    content = await upload.read(maximum + 1)
    if len(content) > maximum:
        raise HTTPException(
            status_code=413,
            detail=f"Áudio excede o limite de {get_settings().max_audio_mb} MB.",
        )
    return content, upload.content_type or "application/octet-stream"


@router.post("/speech/transcribe", response_model=SpeechTranscription)
async def transcribe_audio(file: UploadFile = File(...)) -> SpeechTranscription:
    content, media_type = await _read_audio(file)
    try:
        result = await LocalSpeechClient().transcribe(content, media_type)
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"Whisper local indisponível: {exc}") from exc
    return SpeechTranscription.model_validate(result)


@router.post("/speech/synthesize")
async def synthesize_audio(request: SpeechSynthesisRequest) -> Response:
    try:
        result = await LocalSpeechClient().synthesize(
            request.text,
            language=request.language,
            gender=request.gender,
            output_format=request.output_format,
        )
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"TTS local indisponível: {exc}") from exc
    headers = {"X-TTS-Engine": result.engine} if result.engine else None
    return Response(content=result.content, media_type=result.media_type, headers=headers)


@router.post("/super-iago/audio", response_model=AudioConversationResponse)
async def super_iago_audio(
    file: UploadFile = File(...),
    actor_mode: str = Query(default="empresa", pattern="^(empresa|orgao_publico)$"),
    sender_id: str = Query(default="superlicita-whatsapp", min_length=3, max_length=80),
    db: Session = Depends(get_db),
) -> AudioConversationResponse:
    content, media_type = await _read_audio(file)

    async def contextual_answer(request: NaturalLanguageRequest) -> NaturalLanguageResponse:
        return (await answer_contextual_command(db, request)).response

    try:
        return await handle_audio_message(
            content,
            media_type=media_type,
            actor_mode=actor_mode,
            sender_id=sender_id,
            channel="web",
            answerer=contextual_answer,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except (RuntimeError, httpx.HTTPError) as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.get("/government/uasg/{code}", response_model=UASGResult)
async def lookup_uasg(code: str) -> UASGResult:
    try:
        compras_unit = await ComprasGovClient().uasg(code)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except httpx.HTTPError:
        compras_unit = None
    if compras_unit is not None:
        return UASGResult(
            codigo=str(compras_unit.get("codigoUasg") or code),
            nome=str(compras_unit.get("nomeUasg") or "UASG sem nome"),
            uf=compras_unit.get("siglaUf"),
            municipio=compras_unit.get("nomeMunicipioIbge"),
            orgao_cnpj=compras_unit.get("cnpjCpfOrgao"),
            ativa=compras_unit.get("statusUasg"),
        )
    try:
        unit = await PNCPClient().resolve_uasg(code)
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"Falha ao consultar UASG: {exc}") from exc
    if unit is None:
        raise HTTPException(status_code=404, detail="UASG não encontrada no índice do PNCP.")
    return unit


@router.get("/government/prices/material/{code}", response_model=dict)
async def lookup_material_prices(
    code: str,
    code_type: str = Query(default="codigoItemCatalogo", pattern="^(codigoItemCatalogo|codigoPdm)$"),
    uasg: str | None = Query(default=None, pattern=r"^\d{6}$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=500),
) -> dict:
    try:
        return await ComprasGovClient().material_prices(
            code, code_type=code_type, uasg=uasg, page=page, page_size=page_size
        )
    except (ValueError, httpx.HTTPError) as exc:
        raise HTTPException(status_code=502, detail=f"Falha no Compras.gov.br: {exc}") from exc


@router.get("/government/prices/service/{code}", response_model=dict)
async def lookup_service_prices(
    code: int,
    uasg: str | None = Query(default=None, pattern=r"^\d{6}$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=500),
) -> dict:
    try:
        return await ComprasGovClient().service_prices(
            code, uasg=uasg, page=page, page_size=page_size
        )
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"Falha no Compras.gov.br: {exc}") from exc


@router.post("/procurements/search", response_model=ProcurementSearchResponse)
async def search_public_procurements(
    request: ProcurementSearchRequest,
) -> ProcurementSearchResponse:
    try:
        return await search_procurements(request)
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"Falha ao consultar o PNCP: {exc}") from exc


@router.get(
    "/procurements/{cnpj}/{year}/{sequence}", response_model=PNCPProcurementBundle
)
async def get_procurement_bundle(cnpj: str, year: int, sequence: int) -> PNCPProcurementBundle:
    try:
        return await procurement_bundle(cnpj, year, sequence)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"Falha ao consultar o PNCP: {exc}") from exc


@router.get("/planning/{document_type}/schema", response_model=PlanningSchema)
def get_planning_schema(document_type: str) -> PlanningSchema:
    try:
        return planning_schema(document_type)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/research/deep", response_model=DeepResearchResponse)
async def run_deep_research(request: DeepResearchRequest) -> DeepResearchResponse:
    return await deep_research(request)


@router.post("/research/public-enrichment", response_model=PublicWebEnrichmentResponse)
async def run_public_web_enrichment(
    request: PublicWebEnrichmentRequest,
) -> PublicWebEnrichmentResponse:
    try:
        return await ScrapeCreatorsClient().public_web_search(
            request.query,
            region=request.region,
            limit=request.limit,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"ScrapeCreators indisponível: {exc}") from exc


@router.get("/documents/tools", response_model=dict)
async def document_tools() -> dict:
    try:
        return await EscribaClient().catalog()
    except (RuntimeError, httpx.HTTPError) as exc:
        raise HTTPException(status_code=502, detail=f"Escriba indisponível: {exc}") from exc


async def _escriba_form(request: Request) -> tuple[list[tuple[str, str, bytes, str]], dict]:
    form = await request.form()
    files: list[tuple[str, str, bytes, str]] = []
    params: dict[str, str] = {}
    maximum = get_settings().max_upload_mb * 1024 * 1024
    for field, value in form.multi_items():
        if isinstance(value, UploadFile):
            content = await value.read(maximum + 1)
            if len(content) > maximum:
                raise HTTPException(status_code=413, detail="Arquivo excede o limite permitido.")
            files.append(
                (
                    field,
                    Path(value.filename or "arquivo.bin").name,
                    content,
                    value.content_type or "application/octet-stream",
                )
            )
        else:
            params[field] = str(value)[:10000]
    if not files:
        raise HTTPException(status_code=422, detail="Envie ao menos um arquivo.")
    return files, params


@router.post("/documents/tools/{tool_id:path}")
async def execute_document_tool(tool_id: str, request: Request) -> Response:
    if not re.fullmatch(r"[a-z0-9_-]+(?:/[a-z0-9_-]+)+", tool_id):
        raise HTTPException(status_code=404, detail="Ferramenta inválida.")
    files, params = await _escriba_form(request)
    try:
        result = await EscribaClient().execute(tool_id, files, params)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except (RuntimeError, httpx.HTTPError) as exc:
        raise HTTPException(status_code=502, detail=f"Escriba indisponível: {exc}") from exc
    return Response(
        content=result.content,
        media_type=result.media_type,
        headers={"Content-Disposition": f'attachment; filename="{result.filename}"'},
    )


@router.post("/documents/convert/{target}")
async def convert_document(target: str, file: UploadFile = File(...)) -> Response:
    tools = {"pdf": "convert/file/pdf", "word": "convert/pdf/word", "docx": "convert/pdf/word"}
    tool_id = tools.get(target.lower())
    if not tool_id:
        raise HTTPException(status_code=404, detail="Destino deve ser pdf ou word.")
    maximum = get_settings().max_upload_mb * 1024 * 1024
    content = await file.read(maximum + 1)
    if len(content) > maximum:
        raise HTTPException(status_code=413, detail="Arquivo excede o limite permitido.")
    try:
        result = await EscribaClient().execute(
            tool_id,
            [
                (
                    "fileInput",
                    Path(file.filename or "arquivo.bin").name,
                    content,
                    file.content_type or "application/octet-stream",
                )
            ],
        )
    except (RuntimeError, ValueError, httpx.HTTPError) as exc:
        raise HTTPException(status_code=502, detail=f"Conversão indisponível: {exc}") from exc
    return Response(
        content=result.content,
        media_type=result.media_type,
        headers={"Content-Disposition": f'attachment; filename="{result.filename}"'},
    )


@router.post("/dossiers/cnpj", response_model=dict)
async def create_cnpj_dossier(request: CNPJRequest) -> dict:
    try:
        return await build_cnpj_dossier(request.cnpj)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/dossiers/person", response_model=dict)
async def create_person_dossier(request: PersonDossierRequest) -> dict:
    try:
        return await DriagoCompatibilityClient().person_dossier(request.name)
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"Dossiê Dr. Iago indisponível: {exc}") from exc


@router.post("/compat/driago/message", response_model=dict)
async def run_driago_compatibility(request: DriagoMessageRequest) -> dict:
    try:
        return await DriagoCompatibilityClient().message(request)
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"Dr. Iago indisponível: {exc}") from exc


def _planning_session_or_404(db: Session, session_id: uuid.UUID) -> PlanningSession:
    session = db.scalar(
        select(PlanningSession).where(
            PlanningSession.id == session_id,
            PlanningSession.tenant_id == get_settings().default_tenant_id,
        )
    )
    if session is None:
        raise HTTPException(status_code=404, detail="Sessão de planejamento não encontrada.")
    return session


@router.post(
    "/planning/sessions",
    response_model=PlanningWizardState,
    status_code=status.HTTP_201_CREATED,
)
def create_planning_session(
    request: PlanningSessionCreate, db: Session = Depends(get_db)
) -> PlanningWizardState:
    schema = planning_schema(request.document_type)
    allowed = {field.key for field in schema.fields}
    unknown = set(request.initial_answers) - allowed
    if unknown:
        raise HTTPException(
            status_code=422,
            detail=f"Campos desconhecidos: {', '.join(sorted(unknown))}.",
        )
    session = PlanningSession(
        tenant_id=get_settings().default_tenant_id,
        document_type=request.document_type,
        actor_mode=request.actor_mode,
        title=request.title,
        answers_json=request.initial_answers,
    )
    db.add(session)
    db.flush()
    state = wizard_state(session)
    db.commit()
    db.refresh(session)
    return state.model_copy(update={"created_at": session.created_at, "updated_at": session.updated_at})


@router.get("/planning/sessions/{session_id}", response_model=PlanningWizardState)
def get_planning_session(
    session_id: uuid.UUID, db: Session = Depends(get_db)
) -> PlanningWizardState:
    return wizard_state(_planning_session_or_404(db, session_id))


@router.patch("/planning/sessions/{session_id}", response_model=PlanningWizardState)
def answer_planning_question(
    session_id: uuid.UUID,
    request: PlanningAnswerRequest,
    db: Session = Depends(get_db),
) -> PlanningWizardState:
    session = _planning_session_or_404(db, session_id)
    allowed = {field.key for field in planning_schema(session.document_type).fields}
    if request.field not in allowed:
        raise HTTPException(status_code=422, detail="Campo não pertence ao documento.")
    answers = dict(session.answers_json or {})
    answers[request.field] = request.value.strip()
    session.answers_json = answers
    state = wizard_state(session)
    db.commit()
    db.refresh(session)
    return state.model_copy(update={"updated_at": session.updated_at})


@router.post("/planning/sessions/{session_id}/finalize", response_model=ArtifactOut)
def finalize_planning_document(
    session_id: uuid.UUID,
    request: PlanningFinalizeRequest,
    db: Session = Depends(get_db),
) -> Artifact:
    session = _planning_session_or_404(db, session_id)
    try:
        return finalize_planning_artifact(
            db, session, list(dict.fromkeys(request.output_formats))
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/opportunities/pncp", response_model=list[PNCPNotice])
async def pncp_opportunities(
    start: date,
    end: date,
    modality_code: int = Query(ge=1),
    uf: str | None = Query(default=None, min_length=2, max_length=2),
    municipality_ibge: str | None = Query(default=None, min_length=7, max_length=7),
    organization_cnpj: str | None = None,
    pages: int = Query(default=1, ge=1, le=20),
    page_size: int = Query(default=50, ge=1, le=500),
) -> list[PNCPNotice]:
    try:
        return await PNCPClient().notices_by_publication(
            start,
            end,
            modality_code,
            uf=uf,
            municipality_ibge=municipality_ibge,
            organization_cnpj=organization_cnpj,
            pages=pages,
            page_size=page_size,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"Falha ao consultar o PNCP: {exc}") from exc


@router.post("/opportunities/pncp/search", response_model=PNCPCuratedSearchResponse)
async def pncp_curated_search(request: PNCPCuratedSearchRequest) -> PNCPCuratedSearchResponse:
    """Pesquisa vários conjuntos de palavras e modalidades, com ranking explicável."""
    return await curated_pncp_search(request)


@router.post("/opportunities/pncp/monitors", response_model=PNCPMonitorOut)
def create_pncp_monitor(
    request: PNCPMonitorCreate, db: Session = Depends(get_db)
) -> PNCPMonitor:
    settings = get_settings()
    monitor = create_monitor(db, settings.default_tenant_id, request)
    if monitor.is_active:
        queue_monitor_run(db, monitor)
    return monitor


@router.get("/opportunities/pncp/monitors", response_model=list[PNCPMonitorOut])
def list_pncp_monitors(db: Session = Depends(get_db)) -> list[PNCPMonitor]:
    return list(
        db.scalars(
            select(PNCPMonitor)
            .where(PNCPMonitor.tenant_id == get_settings().default_tenant_id)
            .order_by(PNCPMonitor.created_at.desc())
        )
    )


@router.patch("/opportunities/pncp/monitors/{monitor_id}", response_model=PNCPMonitorOut)
def toggle_pncp_monitor(
    monitor_id: uuid.UUID,
    request: PNCPMonitorToggle,
    db: Session = Depends(get_db),
) -> PNCPMonitor:
    monitor = db.scalar(
        select(PNCPMonitor).where(
            PNCPMonitor.id == monitor_id,
            PNCPMonitor.tenant_id == get_settings().default_tenant_id,
        )
    )
    if monitor is None:
        raise HTTPException(status_code=404, detail="Monitor não encontrado.")
    changed = monitor.is_active != request.is_active
    monitor.is_active = request.is_active
    monitor.next_run_at = (
        next_daily_run(monitor.run_time, monitor.timezone) if request.is_active else None
    )
    if not request.is_active:
        db.execute(
            update(PNCPMonitorRun)
            .where(
                PNCPMonitorRun.monitor_id == monitor.id,
                PNCPMonitorRun.status == "pending",
            )
            .values(status="cancelled")
        )
    db.commit()
    db.refresh(monitor)
    if changed and request.is_active:
        queue_monitor_run(db, monitor)
    return monitor


@router.post(
    "/opportunities/pncp/monitors/{monitor_id}/run",
    response_model=PNCPMonitorRunOut,
    status_code=status.HTTP_202_ACCEPTED,
)
def run_pncp_monitor_now(
    monitor_id: uuid.UUID, db: Session = Depends(get_db)
) -> PNCPMonitorRun:
    monitor = db.scalar(
        select(PNCPMonitor).where(
            PNCPMonitor.id == monitor_id,
            PNCPMonitor.tenant_id == get_settings().default_tenant_id,
        )
    )
    if monitor is None:
        raise HTTPException(status_code=404, detail="Monitor não encontrado.")
    return queue_monitor_run(db, monitor)


@router.get(
    "/opportunities/pncp/monitors/{monitor_id}/runs",
    response_model=list[PNCPMonitorRunOut],
)
def list_pncp_monitor_runs(
    monitor_id: uuid.UUID,
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[PNCPMonitorRun]:
    monitor = db.scalar(
        select(PNCPMonitor).where(
            PNCPMonitor.id == monitor_id,
            PNCPMonitor.tenant_id == get_settings().default_tenant_id,
        )
    )
    if monitor is None:
        raise HTTPException(status_code=404, detail="Monitor não encontrado.")
    return list(
        db.scalars(
            select(PNCPMonitorRun)
            .where(PNCPMonitorRun.monitor_id == monitor.id)
            .order_by(PNCPMonitorRun.created_at.desc())
            .limit(limit)
        )
    )


@router.post("/documents", response_model=DocumentOut, status_code=status.HTTP_202_ACCEPTED)
async def upload_document(file: UploadFile = File(...), db: Session = Depends(get_db)) -> Document:
    settings = get_settings()
    payload = await file.read(settings.max_upload_mb * 1024 * 1024 + 1)
    if len(payload) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(status_code=413, detail=f"Arquivo excede {settings.max_upload_mb} MB.")
    media_type = magic.from_buffer(payload[:8192], mime=True)
    aliases = {
        "application/octet-stream": file.content_type or "application/octet-stream",
        "application/zip": file.content_type or "application/zip",
    }
    media_type = aliases.get(media_type, media_type)
    if media_type not in settings.allowed_upload_types:
        raise HTTPException(status_code=415, detail=f"Formato não permitido: {media_type}")

    digest = hashlib.sha256(payload).hexdigest()
    safe_name = Path(file.filename or "arquivo").name.replace("..", "_")
    object_key = f"tenants/{settings.default_tenant_id}/documents/{digest}/{safe_name}"
    document = Document(
        tenant_id=settings.default_tenant_id,
        filename=safe_name,
        media_type=media_type,
        object_key=object_key,
        sha256=digest,
        status=ProcessingStatus.pending,
    )
    db.add(document)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        existing = db.scalar(
            select(Document).where(
                Document.tenant_id == settings.default_tenant_id,
                Document.sha256 == digest,
            )
        )
        if existing is None:
            raise
        return existing
    get_storage().put_bytes(object_key, payload, media_type)
    db.commit()
    db.refresh(document)
    ingest_document_task.delay(str(document.id))
    return document


@router.get("/documents", response_model=list[DocumentOut])
def list_documents(db: Session = Depends(get_db)) -> list[Document]:
    return list(
        db.scalars(
            select(Document)
            .where(Document.tenant_id == get_settings().default_tenant_id)
            .order_by(Document.created_at.desc())
        )
    )


@router.post("/search", response_model=list[SearchHit])
def search(request: SearchRequest, db: Session = Depends(get_db)) -> list[SearchHit]:
    return hybrid_search(db, request.query, request.top_k, request.document_ids)


@router.post("/artifacts", response_model=ArtifactOut, status_code=status.HTTP_201_CREATED)
async def create_artifact(request: ArtifactRequest, db: Session = Depends(get_db)) -> Artifact:
    try:
        return await generate_artifact(db, request)
    except CodexUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/artifacts", response_model=list[ArtifactOut])
def list_artifacts(db: Session = Depends(get_db)) -> list[Artifact]:
    return list(
        db.scalars(
            select(Artifact)
            .where(Artifact.tenant_id == get_settings().default_tenant_id)
            .order_by(Artifact.created_at.desc())
        )
    )


@router.get("/artifacts/{artifact_id}/files/{format_name}")
def download_artifact(
    artifact_id: uuid.UUID,
    format_name: str,
    db: Session = Depends(get_db),
) -> Response:
    if format_name not in {"md", "docx", "pdf"}:
        raise HTTPException(status_code=404, detail="Formato inexistente.")
    artifact = db.scalar(
        select(Artifact).where(
            Artifact.id == artifact_id,
            Artifact.tenant_id == get_settings().default_tenant_id,
        )
    )
    if artifact is None or format_name not in artifact.output_keys:
        raise HTTPException(status_code=404, detail="Artefato não encontrado.")
    media_types = {
        "md": "text/markdown; charset=utf-8",
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "pdf": "application/pdf",
    }
    filename = f"{artifact.artifact_type}-{artifact.id}.{format_name}"
    return Response(
        content=get_storage().get_bytes(artifact.output_keys[format_name]),
        media_type=media_types[format_name],
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
