import ipaddress
import socket
from datetime import datetime
from io import BytesIO
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

import httpx
from bs4 import BeautifulSoup
from pypdf import PdfReader

from app.config import get_settings
from app.schemas import ResearchSource


BRASILIA = ZoneInfo("America/Sao_Paulo")
OFFICIAL_SUFFIXES = (
    ".gov.br",
    ".tcu.gov.br",
    ".planalto.gov.br",
    ".leg.br",
    ".jus.br",
    ".lexml.gov.br",
)


def is_official_url(url: str) -> bool:
    host = (urlsplit(url).hostname or "").lower()
    return host == "gov.br" or any(host.endswith(suffix) for suffix in OFFICIAL_SUFFIXES)


def source_type(url: str) -> str:
    host = (urlsplit(url).hostname or "").lower()
    if "tcu.gov.br" in host:
        return "tcu"
    if "agu.gov.br" in host or (host == "www.gov.br" and "/agu/" in url):
        return "agu"
    if "planalto.gov.br" in host:
        return "planalto"
    if is_official_url(url):
        return "government"
    return "web"


def _reject_private_destination(url: str) -> None:
    parsed = urlsplit(url)
    if parsed.scheme != "https" or not parsed.hostname:
        raise ValueError("Pesquisa só pode abrir URL HTTPS pública.")
    try:
        addresses = socket.getaddrinfo(parsed.hostname, 443, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise ValueError("O domínio da fonte não pôde ser resolvido.") from exc
    for address in addresses:
        ip = ipaddress.ip_address(address[4][0])
        if not ip.is_global:
            raise ValueError("Destino privado bloqueado.")


class ResearchClient:
    def __init__(
        self,
        timeout: float = 30.0,
        transport: httpx.AsyncBaseTransport | None = None,
        minimax_api_key: str | None = None,
    ) -> None:
        self.timeout = timeout
        self.transport = transport
        self.minimax_api_key = minimax_api_key

    @staticmethod
    def _sources(items: list[dict], limit: int, *, native: bool = False) -> list[ResearchSource]:
        results: list[ResearchSource] = []
        for item in items[:limit]:
            url = str(item.get("link" if native else "url") or item.get("url") or "").strip()
            title = str(item.get("title") or "").strip()
            snippet = str(item.get("snippet" if native else "content") or "").strip()
            if not url or not title:
                continue
            results.append(
                ResearchSource(
                    title=title,
                    url=url,
                    snippet=snippet[:1000],
                    source_type=source_type(url),
                    official=is_official_url(url),
                    search_backend="minimax-search" if native else "searxng",
                )
            )
        return results

    async def search(self, query: str, limit: int = 10) -> list[ResearchSource]:
        async with httpx.AsyncClient(timeout=self.timeout, transport=self.transport) as client:
            response = await client.get(
                get_settings().searxng_url,
                params={"q": query, "format": "json", "language": "pt-BR"},
                headers={"User-Agent": "Super-Iago/0.5 pesquisa-publica"},
            )
            response.raise_for_status()
            results = self._sources(response.json().get("results") or [], limit)
            if results:
                return results

            settings = get_settings()
            api_key = self.minimax_api_key
            if api_key is None:
                api_key = settings.minimax_api_key
            if not api_key:
                return []
            fallback = await client.post(
                settings.minimax_search_url,
                headers={"Authorization": f"Bearer {api_key}"},
                json={"q": query},
            )
            fallback.raise_for_status()
            return self._sources(fallback.json().get("organic") or [], limit, native=True)

    async def fetch(self, source: ResearchSource, max_bytes: int = 8_000_000) -> ResearchSource:
        _reject_private_destination(source.url)
        try:
            async with httpx.AsyncClient(
                timeout=self.timeout,
                transport=self.transport,
                follow_redirects=True,
                headers={"Accept-Encoding": "identity", "User-Agent": "Super-Iago/0.5"},
            ) as client:
                response = await client.get(source.url)
                response.raise_for_status()
                if len(response.content) > max_bytes:
                    raise ValueError("Fonte excede o limite de leitura.")
                final_url = str(response.url)
                _reject_private_destination(final_url)
                media_type = response.headers.get("content-type", "").lower()
                if "pdf" in media_type or final_url.lower().endswith(".pdf"):
                    reader = PdfReader(BytesIO(response.content))
                    content = "\n".join((page.extract_text() or "") for page in reader.pages[:80])
                else:
                    soup = BeautifulSoup(response.text, "html.parser")
                    for element in soup(["script", "style", "nav", "footer", "noscript"]):
                        element.decompose()
                    content = "\n".join(
                        line.strip()
                        for line in soup.get_text("\n").splitlines()
                        if line.strip()
                    )
            backend = "direct"
        except httpx.HTTPError:
            async with httpx.AsyncClient(
                timeout=self.timeout,
                transport=self.transport,
                follow_redirects=True,
                headers={"Accept-Encoding": "identity", "User-Agent": "Super-Iago/0.5"},
            ) as client:
                response = await client.get(f"https://r.jina.ai/{source.url}")
                response.raise_for_status()
                if len(response.content) > max_bytes:
                    raise ValueError("Fonte excede o limite de leitura.")
                content = response.text
            final_url = source.url
            backend = "agent-reach-jina"
        return source.model_copy(
            update={
                "url": final_url,
                "content": content[:20_000],
                "fetched_at": datetime.now(BRASILIA),
                "official": is_official_url(final_url),
                "source_type": source_type(final_url),
                "retrieval_backend": backend,
            }
        )
