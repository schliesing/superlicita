import asyncio

import httpx

from app.connectors import research
from app.connectors.research import ResearchClient
from app.schemas import ResearchSource


def test_fetch_uses_agent_reach_jina_after_direct_http_failure(monkeypatch) -> None:
    monkeypatch.setattr(research, "_reject_private_destination", lambda _url: None)

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "r.jina.ai":
            return httpx.Response(200, text="Conteúdo oficial recuperado")
        return httpx.Response(403, text="bloqueado")

    client = ResearchClient(transport=httpx.MockTransport(handler))
    source = ResearchSource(
        title="Acórdão",
        url="https://pesquisa.apps.tcu.gov.br/acordao/123",
        source_type="tcu",
        official=True,
    )
    result = asyncio.run(client.fetch(source))
    assert result.retrieval_backend == "agent-reach-jina"
    assert "Conteúdo oficial" in result.content


def test_search_uses_native_fallback_when_searxng_returns_empty() -> None:
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        if request.method == "GET":
            return httpx.Response(200, json={"results": []})
        assert request.headers["Authorization"] == "Bearer canary-key"
        return httpx.Response(
            200,
            json={
                "organic": [
                    {
                        "title": "Lei 14.133",
                        "link": "https://www.planalto.gov.br/lei-14133",
                        "snippet": "Fonte oficial.",
                    }
                ]
            },
        )

    client = ResearchClient(
        transport=httpx.MockTransport(handler),
        minimax_api_key="canary-key",
    )
    result = asyncio.run(client.search("Lei 14.133", limit=3))
    assert calls == ["/search", "/v1/coding_plan/search"]
    assert len(result) == 1
    assert result[0].official is True
    assert result[0].search_backend == "minimax-search"
