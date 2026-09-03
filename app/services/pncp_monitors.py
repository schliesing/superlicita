from datetime import date, datetime, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import PNCPMonitor, PNCPMonitorRun
from app.schemas import PNCPCuratedSearchRequest, PNCPMonitorCreate
from app.services.pncp_schedule import next_daily_run


def monitor_search_request(monitor: PNCPMonitor, today: date | None = None) -> PNCPCuratedSearchRequest:
    config = monitor.configuration_json
    end = today or datetime.now(ZoneInfo(monitor.timezone)).date()
    start = end - timedelta(days=int(config.get("lookback_days", 90)) - 1)
    return PNCPCuratedSearchRequest(
        groups=config["groups"],
        start=start,
        end=end,
        modality_codes=config.get("modality_codes", list(range(1, 14))),
        uf=config.get("uf"),
        municipality_ibge=config.get("municipality_ibge"),
        organization_cnpj=config.get("organization_cnpj"),
        include_closed=config.get("include_closed", False),
        min_value=config.get("min_value"),
        max_value=config.get("max_value"),
        pages_per_modality=config.get("pages_per_modality", 3),
        page_size=config.get("page_size", 200),
        limit=config.get("limit", 100),
    )


def create_monitor(db: Session, tenant_id: UUID, payload: PNCPMonitorCreate) -> PNCPMonitor:
    configuration = payload.model_dump(mode="json", exclude={"name", "run_time", "is_active"})
    monitor = PNCPMonitor(
        tenant_id=tenant_id,
        name=payload.name,
        is_active=payload.is_active,
        run_time=payload.run_time,
        configuration_json=configuration,
        next_run_at=(next_daily_run(payload.run_time, "America/Sao_Paulo") if payload.is_active else None),
    )
    db.add(monitor)
    db.commit()
    db.refresh(monitor)
    return monitor


def queue_monitor_run(db: Session, monitor: PNCPMonitor) -> PNCPMonitorRun:
    pending = db.scalar(
        select(PNCPMonitorRun).where(
            PNCPMonitorRun.monitor_id == monitor.id,
            PNCPMonitorRun.status.in_(["pending", "running"]),
        )
    )
    if pending is not None:
        return pending
    run = PNCPMonitorRun(monitor_id=monitor.id, status="pending")
    db.add(run)
    db.commit()
    db.refresh(run)
    from app.worker import run_pncp_monitor_task

    run_pncp_monitor_task.delay(str(run.id))
    return run
