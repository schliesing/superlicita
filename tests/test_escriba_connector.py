import asyncio

import httpx

from app.connectors.escriba import EscribaClient


def test_escriba_client_executes_internal_tool_and_keeps_filename() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["x-super-iago-token"] == "segredo"
        assert request.url.path.endswith("/convert/file/pdf")
        return httpx.Response(
            200,
            content=b"%PDF-real",
            headers={
                "content-type": "application/pdf",
                "content-disposition": 'attachment; filename="convert-file.pdf"',
            },
        )

    client = EscribaClient(base_url="https://escriba.invalid", token="segredo")

    async def run():
        original = httpx.AsyncClient

        class TestAsyncClient(httpx.AsyncClient):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, transport=httpx.MockTransport(handler), **kwargs)

        httpx.AsyncClient = TestAsyncClient
        try:
            return await client.execute(
                "convert/file/pdf",
                [("fileInput", "entrada.docx", b"docx-real", "application/docx")],
            )
        finally:
            httpx.AsyncClient = original

    result = asyncio.run(run())
    assert result.content == b"%PDF-real"
    assert result.media_type == "application/pdf"
    assert result.filename == "convert-file.pdf"
