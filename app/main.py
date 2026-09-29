from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from app.api.router import router
from app.api.whatsapp import router as whatsapp_router
from app.config import get_settings
from app.db import Base, SessionLocal, engine
from app.models import Tenant


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        tenant = db.scalar(select(Tenant).where(Tenant.id == settings.default_tenant_id))
        if tenant is None:
            db.add(Tenant(id=settings.default_tenant_id, name="Ambiente privado"))
            db.commit()
    yield


settings = get_settings()
app = FastAPI(title=settings.app_name, version="0.4.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.web_origin],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)
app.include_router(router)
app.include_router(whatsapp_router)
