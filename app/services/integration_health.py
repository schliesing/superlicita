import asyncio
import time
from collections.abc import Awaitable, Callable
from datetime import date, datetime
from zoneinfo import ZoneInfo

from app.connectors.driago import DriagoCompatibilityClient
from app.connectors.escriba import EscribaClient
from app.connectors.pncp import PNCPClient
from app.connectors.research import ResearchClient
from app.connectors.scrapecreators import ScrapeCreatorsClient
from app.connectors.speech import LocalSpeechClient
from app.connectors.twenty import TwentyClient
from app.connectors.whatsapp import WhatsAppGatewayClient
from app.schemas import IntegrationProbe


BRASILIA = ZoneInfo("America/Sao_Paulo")
CACHE_SECONDS = 60.0
_cache: tuple[float, dict[str, IntegrationProbe]] | None = None
_lock = asyncio.Lock()


async def _pncp() -> object:
    notices, _, _ = await PNCPClient(timeout=12.0).search_by_publication(
        date.today(), date.today(), 6, pages=1
    )
    return notices


async def _driago() -> object:
    return await DriagoCompatibilityClient(timeout=12.0).health()


async def _escriba() -> object:
    return await EscribaClient(timeout=12.0).catalog()


async def _twenty() -> object:
    return await TwentyClient(timeout=12.0).records("companies", limit=1)


async def _whatsapp() -> object:
    return await WhatsAppGatewayClient(timeout=12.0).health()


async def _research() -> object:
    sources = await ResearchClient(timeout=12.0).search("site:gov.br licitação", limit=1)
    if not sources:
        raise RuntimeError("no_sources")
    return sources


async def _scrapecreators() -> object:
    if not ScrapeCreatorsClient().configured():
        raise RuntimeError("credential_missing")
    return {"configured": True, "probe": "credit_free"}


async def _speech() -> object:
    return await LocalSpeechClient(timeout=12.0).health()


PROBES: dict[str, Callable[[], Awaitable[object]]] = {
    "pncp": _pncp,
    "driago": _driago,
    "escriba": _escriba,
    "twenty": _twenty,
    "whatsapp": _whatsapp,
    "research": _research,
    "scrapecreators": _scrapecreators,
    "speech": _speech,
}


async def _run_probe(name: str, probe: Callable[[], Awaitable[object]]) -> IntegrationProbe:
    checked_at = datetime.now(BRASILIA)
    try:
        await asyncio.wait_for(probe(), timeout=15.0)
    except Exception as exc:
        return IntegrationProbe(
            status="unavailable",
            detail=type(exc).__name__,
            checked_at=checked_at,
        )
    return IntegrationProbe(status="ready", detail="ok", checked_at=checked_at)


async def probe_integrations(*, force: bool = False) -> dict[str, IntegrationProbe]:
    global _cache
    now = time.monotonic()
    if not force and _cache and now - _cache[0] < CACHE_SECONDS:
        return _cache[1]
    async with _lock:
        now = time.monotonic()
        if not force and _cache and now - _cache[0] < CACHE_SECONDS:
            return _cache[1]
        results = await asyncio.gather(
            *(_run_probe(name, probe) for name, probe in PROBES.items())
        )
        _cache = (now, dict(zip(PROBES, results, strict=True)))
        return _cache[1]
