import hashlib
import uuid
from datetime import date
from pathlib import Path

import magic
import httpx
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import Response
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.connectors.pncp import PNCPClient
from app.db import get_db
from app.models import Artifact, Document, PNCPMonitor, PNCPMonitorRun, ProcessingStatus
from app.schemas import (
    ArtifactOut,
    ArtifactRequest,
    DocumentOut,
    PNCPCuratedSearchRequest,
    PNCPCuratedSearchResponse,
    PNCPMonitorCreate,
    PNCPMonitorOut,
    PNCPMonitorRunOut,
    PNCPMonitorToggle,
    PNCPNotice,
    SearchHit,
    SearchRequest,
    SourceItem,
    SuperIagoProfile,
    SuperIagoRouteDecision,
    SuperIagoRouteRequest,
)
from app.security import require_internal_token
from app.services.artifacts import generate_artifact
from app.services.codex_provider import CodexUnavailable
from app.services.pncp_monitors import create_monitor, queue_monitor_run
from app.services.pncp_schedule import next_daily_run
from app.services.pncp_search import curated_pncp_search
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
def get_super_iago_profile() -> SuperIagoProfile:
    return super_iago_profile()


@router.post("/super-iago/route", response_model=SuperIagoRouteDecision)
def route_super_iago(request: SuperIagoRouteRequest) -> SuperIagoRouteDecision:
    try:
        return route_super_iago_request(request)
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
