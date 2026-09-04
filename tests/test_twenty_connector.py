import asyncio

import httpx

from app.connectors.twenty import TwentyClient


def test_twenty_searches_workspace_objects() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        plural = request.url.path.rsplit("/", 1)[-1]
        rows = {
            "companies": [{"id": "1", "name": "Acme Limpeza"}],
            "people": [{"id": "2", "name": {"firstName": "Rita"}}],
        }.get(plural, [])
        return httpx.Response(200, json={"data": {plural: rows}})

    client = TwentyClient(
        "http://twenty.local",
        "test-token",
        transport=httpx.MockTransport(handler),
    )
    result = asyncio.run(client.search("Acme", objects=("companies", "people")))
    assert result == [
        {"object": "companies", "record": {"id": "1", "name": "Acme Limpeza"}}
    ]


def test_twenty_registers_generated_document_idempotently() -> None:
    requests: list[tuple[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append((request.method, request.url.path))
        if request.method == "GET":
            return httpx.Response(200, json={"data": {"documentos": []}})
        return httpx.Response(200, json={"data": {"id": "doc-1"}})

    client = TwentyClient(
        "http://twenty.local",
        "test-token",
        transport=httpx.MockTransport(handler),
    )
    result = asyncio.run(
        client.register_document(
            name="ETP: carvão vegetal",
            document_type="etp",
            artifact_id="art-1",
            account_reference="rafa",
        )
    )
    assert result["data"]["id"] == "doc-1"
    assert requests == [("GET", "/rest/documentos"), ("POST", "/rest/documentos")]
