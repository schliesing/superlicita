import asyncio

import httpx

from app.connectors.scrapecreators import ScrapeCreatorsClient


def test_public_web_search_is_normalized_and_bounded_to_one_request() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        assert request.url.path == "/v1/google/search"
        assert request.url.params["query"] == "Empresa Exemplo"
        assert request.url.params["region"] == "BR"
        assert request.headers["x-api-key"] == "canary-key"
        return httpx.Response(
            200,
            json={
                "success": True,
                "credits_charged": 1,
                "credits_remaining": 9,
                "results": [
                    {
                        "url": "https://empresa.gov.br/perfil",
                        "title": "Empresa Exemplo",
                        "description": "Cadastro público.",
                    }
                ],
            },
        )

    client = ScrapeCreatorsClient(
        transport=httpx.MockTransport(handler),
        api_key="canary-key",
    )
    result = asyncio.run(client.public_web_search("Empresa Exemplo", limit=1))
    assert calls == 1
    assert result.credits_charged == 1
    assert result.credits_remaining == 9
    assert result.sources[0].official is True
    assert result.sources[0].search_backend == "scrapecreators"


def test_public_web_search_refuses_missing_credential(monkeypatch) -> None:
    monkeypatch.delenv("SCRAPECREATORS_API_KEY", raising=False)
    client = ScrapeCreatorsClient(api_key="")
    try:
        asyncio.run(client.public_web_search("Empresa Exemplo"))
    except RuntimeError as exc:
        assert "não configurada" in str(exc)
    else:
        raise AssertionError("deveria recusar pesquisa sem credencial")
