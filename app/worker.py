import asyncio
from datetime import UTC, datetime
from uuid import UUID

from celery import Celery
from sqlalchemy import delete, select

from app.config import get_settings
from app.db import SessionLocal
from app.models import Chunk, Document, PNCPMonitor, PNCPMonitorRun, ProcessingStatus
from app.services.chunking import chunk_document
from app.services.embeddings import get_embeddings
from app.services.extraction import extract_document
from app.storage import get_storage

settings = get_settings()
celery_app = Celery("licitacore", broker=settings.redis_url, backend=settings.redis_url)
celery_app.conf.update(task_track_started=True, task_acks_late=True, worker_prefetch_multiplier=1)
celery_app.conf.beat_schedule = {
    "dispatch-due-pncp-monitors": {
        "task": "pncp_monitors.dispatch_due",
        "schedule": 300.0,
    }
}


@celery_app.task(
    name="whatsapp.process",
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_jitter=True,
    max_retries=3,
)
def process_whatsapp_task(payload: dict) -> dict:
    from app.schemas import WhatsAppInbound
    from app.services.whatsapp_handler import process_whatsapp_inbound

    inbound = WhatsAppInbound.model_validate(payload)
    return asyncio.run(process_whatsapp_inbound(inbound))


@celery_app.task(name="documents.ingest", autoretry_for=(OSError,), retry_backoff=True, max_retries=3)
def ingest_document_task(document_id: str) -> None:
    db = SessionLocal()
    document = db.get(Document, UUID(document_id))
    if document is None:
        db.close()
        return
    try:
        document.status = ProcessingStatus.processing
        document.error = None
        db.commit()
        payload = get_storage().get_bytes(document.object_key)
        extracted = extract_document(payload, document.media_type)
        chunks = chunk_document(extracted)
        vectors = get_embeddings().embed_documents([chunk.content for chunk in chunks])
        db.execute(delete(Chunk).where(Chunk.document_id == document.id))
        for item, vector in zip(chunks, vectors, strict=True):
            db.add(
                Chunk(
                    tenant_id=document.tenant_id,
                    document_id=document.id,
                    ordinal=item.ordinal,
                    page_start=item.page_start,
                    page_end=item.page_end,
                    heading=item.heading,
                    content=item.content,
                    embedding=vector,
                    metadata_json={},
                )
            )
        document.page_count = len(extracted.pages)
        document.metadata_json = extracted.metadata
        document.status = ProcessingStatus.ready
        db.commit()
    except Exception as exc:
        db.rollback()
        document = db.get(Document, UUID(document_id))
        if document is not None:
            document.status = ProcessingStatus.failed
            document.error = str(exc)[:4000]
            db.commit()
        raise
    finally:
        db.close()


@celery_app.task(name="pncp_monitors.dispatch_due")
def dispatch_due_pncp_monitors() -> int:
    from app.services.pncp_monitors import queue_monitor_run
    from app.services.pncp_schedule import next_daily_run

    now = datetime.now(UTC)
    queued = 0
    with SessionLocal() as db:
        monitors = list(
            db.scalars(
                select(PNCPMonitor).where(
                    PNCPMonitor.is_active.is_(True),
                    PNCPMonitor.next_run_at <= now,
                )
            )
        )
        for monitor in monitors:
            monitor.next_run_at = next_daily_run(monitor.run_time, monitor.timezone, now)
        db.commit()
        for monitor in monitors:
            queue_monitor_run(db, monitor)
            queued += 1
    return queued


@celery_app.task(
    name="pncp_monitors.run",
    autoretry_for=(Exception,),
    retry_backoff=True,
    max_retries=2,
)
def run_pncp_monitor_task(run_id: str) -> None:
    from app.services.pncp_monitors import monitor_search_request
    from app.services.pncp_search import curated_pncp_search

    db = SessionLocal()
    run = db.get(PNCPMonitorRun, UUID(run_id))
    if run is None:
        db.close()
        return
    if run.status == "cancelled":
        db.close()
        return
    monitor = db.get(PNCPMonitor, run.monitor_id)
    if monitor is None:
        run.status = "failed"
        run.error = "Monitor inexistente."
        db.commit()
        db.close()
        return
    try:
        run.status = "running"
        run.started_at = datetime.now(UTC)
        db.commit()
        response = asyncio.run(curated_pncp_search(monitor_search_request(monitor)))
        results = [item.model_dump(mode="json") for item in response.results]
        seen = set(monitor.seen_notice_ids or [])
        new_results = [item for item in results if item["numero_controle_pncp"] not in seen]
        current_ids = [item["numero_controle_pncp"] for item in results]
        monitor.seen_notice_ids = list(dict.fromkeys([*current_ids, *seen]))[:10000]
        monitor.last_run_at = datetime.now(UTC)
        monitor.last_status = "completed"
        monitor.last_new_count = len(new_results)
        run.status = "completed"
        run.total_matched = response.total_matched
        run.new_count = len(new_results)
        run.results_json = results
        run.new_results_json = new_results
        run.warnings_json = response.warnings
        run.finished_at = monitor.last_run_at
        db.commit()
    except Exception as exc:
        db.rollback()
        run = db.get(PNCPMonitorRun, UUID(run_id))
        monitor = db.get(PNCPMonitor, run.monitor_id) if run else None
        if run:
            run.status = "failed"
            run.error = str(exc)[:4000]
            run.finished_at = datetime.now(UTC)
        if monitor:
            monitor.last_status = "failed"
            monitor.last_run_at = datetime.now(UTC)
        db.commit()
        raise
    finally:
        db.close()
