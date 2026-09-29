from typing import Any

import httpx

from app.config import get_settings
from app.connectors.research import is_official_url, source_type
from app.schemas import PublicWebEnrichmentResponse, ResearchSource


class ScrapeCreatorsClient:
    def __init__(
        self,
        timeout: float = 20.0,
        transport: httpx.AsyncBaseTransport | None = None,
        api_key: str | None = None,
    ) -> None:
        self.timeout = timeout
        self.transport = transport
        self.api_key = api_key

    def configured(self) -> bool:
        api_key = (
            get_settings().scrapecreators_api_key if self.api_key is None else self.api_key
        )
        return bool(api_key)

    async def public_web_search(
        self, query: str, *, region: str = "BR", limit: int = 10
    ) -> PublicWebEnrichmentResponse:
        settings = get_settings()
        api_key = settings.scrapecreators_api_key if self.api_key is None else self.api_key
        if not api_key:
            raise RuntimeError("SCRAPECREATORS_API_KEY não configurada.")
        async with httpx.AsyncClient(timeout=self.timeout, transport=self.transport) as client:
            response = await client.get(
                f"{settings.scrapecreators_url.rstrip('/')}/google/search",
                headers={"x-api-key": api_key, "Accept": "application/json"},
                params={"query": query, "region": region, "page": 1},
            )
            response.raise_for_status()
        payload: dict[str, Any] = response.json()
        if payload.get("success") is False:
            raise RuntimeError("ScrapeCreators recusou a pesquisa.")
        sources: list[ResearchSource] = []
        for item in (payload.get("results") or [])[:limit]:
            if not isinstance(item, dict):
                continue
            url = str(item.get("url") or "").strip()
            title = str(item.get("title") or "").strip()
            if not url or not title:
                continue
            sources.append(
                ResearchSource(
                    title=title,
                    url=url,
                    snippet=str(item.get("description") or "")[:1000],
                    source_type=source_type(url),
                    official=is_official_url(url),
                    search_backend="scrapecreators",
                )
            )
        remaining = payload.get("credits_remaining")
        return PublicWebEnrichmentResponse(
            query=query,
            sources=sources,
            credits_charged=int(payload.get("credits_charged") or 0),
            credits_remaining=int(remaining) if remaining is not None else None,
        )
