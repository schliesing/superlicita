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
