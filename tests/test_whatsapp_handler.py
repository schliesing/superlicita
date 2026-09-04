import asyncio

from app.schemas import NaturalLanguageResponse, WhatsAppInbound
from app.connectors.escriba import EscribaToolResult
from app.services.whatsapp_handler import (
    format_whatsapp_response,
    infer_document_tool,
    process_whatsapp_inbound,
)


def procurement_response() -> NaturalLanguageResponse:
    return NaturalLanguageResponse(
        intent="search_procurements",
        actor_mode="empresa",
        understood_as="Buscar limpeza.",
        answer="Encontrei 1 contratação.",
        data={
            "results": [
                {
                    "objeto": "Serviços continuados de limpeza",
                    "orgao": "COMANDO DA MARINHA",
                    "uasg": "731060",
                    "modalidade": "Pregão eletrônico",
                    "valor_estimado": 125000.5,
                    "data_encerramento": "2026-09-08T10:00:00",
                    "link_pncp": "https://pncp.gov.br/app/editais/exemplo",
                }
            ]
        },
    )


class FakeGateway:
    def __init__(self) -> None:
        self.texts = []
        self.media = []

    async def send_text(self, **kwargs):
        self.texts.append(kwargs)
        return {"ok": True}

    async def download_media(self, _media_id):
        return b"arquivo-real", "application/pdf"

    async def send_media(self, **kwargs):
        self.media.append(kwargs)
        return {"ok": True}


class FakeEscriba:
    async def execute(self, tool_id, files, params):
        assert tool_id == "convert/pdf/word"
        assert files[0][1] == "edital.pdf"
        assert params == {}
        return EscribaToolResult(
            b"docx-real",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "pdf-editavel.docx",
        )


async def fake_answerer(_request):
    return procurement_response()


def test_whatsapp_formatter_includes_procurement_operational_fields() -> None:
    message = "\n".join(format_whatsapp_response(procurement_response()))
    assert "UASG: 731060" in message
    assert "R$ 125.000,50" in message
    assert "08/09/2026 10:00" in message
    assert "https://pncp.gov.br/app/editais/exemplo" in message


def test_text_inbound_executes_gate_and_replies() -> None:
    gateway = FakeGateway()
    inbound = WhatsAppInbound.model_validate(
        {
            "agent": "dr-iago",
            "message": {
                "phoneNumberId": "1135594226314162",
                "from": "5521999999999",
                "type": "text",
                "id": "wamid.123",
                "text": "Busque pregão de limpeza",
            },
        }
    )
    result = asyncio.run(
        process_whatsapp_inbound(inbound, gateway=gateway, answerer=fake_answerer)
    )
    assert result == {"ok": True, "intent": "search_procurements", "messages_sent": 1}
    assert gateway.texts[0]["agent"] == "dr-iago"
    assert gateway.texts[0]["reply_to_id"] == "wamid.123"


def test_document_command_infers_escriba_tools() -> None:
    assert infer_document_tool("Transforme em Word", "edital.pdf").tool_id == "convert/pdf/word"
    assert infer_document_tool("Comprima este PDF", "edital.pdf").tool_id == "misc/compress-pdf"
    assert infer_document_tool("", "necessidade.docx").tool_id == "convert/file/pdf"


def test_document_inbound_converts_and_sends_result() -> None:
    gateway = FakeGateway()
    inbound = WhatsAppInbound.model_validate(
        {
            "agent": "dr-iago",
            "message": {
                "from": "5521999999999",
                "type": "document",
                "id": "wamid.documento",
                "media": {
                    "id": "media-1",
                    "mime": "application/pdf",
                    "filename": "edital.pdf",
                    "caption": "Transforme em Word",
                },
            },
        }
    )
    result = asyncio.run(
        process_whatsapp_inbound(inbound, gateway=gateway, escriba=FakeEscriba())
    )
    assert result["intent"] == "convert/pdf/word"
    assert gateway.media[0]["filename"] == "pdf-editavel.docx"
    assert gateway.media[0]["content"] == b"docx-real"
