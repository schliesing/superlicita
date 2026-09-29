import asyncio
from datetime import date

import httpx

from app.connectors.pncp import PNCPClient
from app.schemas import NaturalLanguageRequest, PNCPNotice, ProcurementSearchRequest
from app.services.natural_language import parse_procurement_command
from app.services.procurement import search_procurements


class FakePNCPClient:
    async def portal_search(self, *args, **kwargs):
        return [
            PNCPNotice(
                numero_controle_pncp="00394502000144-1-000123/2026",
                objeto="Serviços continuados de limpeza",
                orgao="COMANDO DA MARINHA",
                unidade="CENTRO DE INTELIGÊNCIA",
                uasg="731060",
                modalidade="Pregão - Eletrônico",
                modalidade_codigo=6,
                data_encerramento="2026-09-08T10:00:00",
                orgao_cnpj="00394502000144",
                ano_compra=2026,
                sequencial_compra=123,
                raw={},
            ),
            PNCPNotice(
                numero_controle_pncp="00394502000144-1-000124/2026",
                objeto="Limpeza fora da janela",
                orgao="COMANDO DA MARINHA",
                data_encerramento="2026-09-30T10:00:00",
                raw={},
            ),
        ], 75

    async def procurement_items(self, *args, **kwargs):
        return [{"valorTotal": 125000.50}]

    async def search_by_proposal(self, _start, _end, modality_code, **_kwargs):
        if modality_code != 6:
            return [], 0, True
        notices, total = await self.portal_search()
        return notices, total, False

    async def search_by_publication(self, _start, _end, modality_code, **_kwargs):
        return await self.search_by_proposal(_start, _end, modality_code, **_kwargs)


def test_search_filters_business_window_and_enriches_value() -> None:
    request = ProcurementSearchRequest(
        query="limpeza",
        uasg="731060",
        next_business_days=3,
        page_size=50,
    )
    result = asyncio.run(
        search_procurements(request, today=date(2026, 9, 3), client=FakePNCPClient())
    )
    assert result.end_date == date(2026, 9, 8)
    assert result.total == 75
    assert result.source_total == 75
    assert result.returned == 1
    assert result.fetched == 2
    assert result.results[0].uasg == "731060"
    assert result.results[0].valor_estimado == 125000.50
    assert result.complete is False


def test_portal_normalization_keeps_uasg_and_official_link() -> None:
    notice = PNCPClient._normalize_portal(
        {
            "numero_controle_pncp": "00394502000144-1-011038/2026",
            "description": "Aquisição de insígnia",
            "orgao_cnpj": "00394502000144",
            "orgao_nome": "COMANDO DA MARINHA",
            "unidade_codigo": "731060",
            "unidade_nome": "CENTRO DE INT. DA MARINHA",
            "ano": "2026",
            "numero_sequencial": "11038",
            "modalidade_licitacao_id": "8",
            "modalidade_licitacao_nome": "Dispensa",
        }
    )
    assert notice.uasg == "731060"
    assert notice.modalidade_codigo == 8
    assert notice.link_pncp == "https://pncp.gov.br/app/editais/00394502000144/2026/11038"


def test_natural_language_parses_business_days_modality_and_uasg() -> None:
    parsed = parse_procurement_command(
        NaturalLanguageRequest(
            message=(
                "Iago, busque pregão para participação nos próximos 8 dias úteis de "
                "serviço de limpeza na UASG 731060"
            ),
            actor_mode="empresa",
            channel="whatsapp",
        )
    )
    assert parsed is not None
    assert parsed.query == "limpeza"
    assert parsed.next_business_days == 8
    assert parsed.modality_codes == [6]
    assert parsed.uasg == "731060"
    assert parsed.procurement_kind == "servico"


def test_natural_language_understands_last_year_procurement() -> None:
    request = NaturalLanguageRequest(
        message=(
            "Iago, busca no PNCP pelo pregão da UASG 731060 de material da tabela SINAPI "
            "que foi do ano passado"
        )
    )
    parsed = parse_procurement_command(request, today=date(2026, 9, 3))
    assert parsed is not None
    assert parsed.uasg == "731060"
    assert parsed.year == 2025
    assert parsed.status == "encerradas"
    assert parsed.all_pages is True
    assert parsed.query == "tabela SINAPI"
    assert parsed.procurement_kind == "material"


def test_plural_modality_and_schedule_clause_are_cleaned() -> None:
    parsed = parse_procurement_command(
        NaturalLanguageRequest(
            message=(
                "Iago, busque no PNCP os pregões de serviço de limpeza com sessão "
                "nos próximos 8 dias úteis"
            )
        ),
        today=date(2026, 9, 3),
    )
    assert parsed is not None
    assert parsed.query == "limpeza"
    assert parsed.modality_codes == [6]
    assert parsed.next_business_days == 8
    assert parsed.procurement_kind == "servico"


def test_plural_procurement_with_open_proposals_routes_to_pncp() -> None:
    parsed = parse_procurement_command(
        NaturalLanguageRequest(
            message="Busque pregões de software com propostas abertas nos próximos 30 dias úteis"
        ),
        today=date(2026, 9, 4),
    )
    assert parsed is not None
    assert parsed.query == "software"
    assert parsed.modality_codes == [6]
    assert parsed.status == "recebendo_proposta"
    assert parsed.next_business_days == 30
    assert parsed.enrich is False


def test_search_rejects_wrong_modality_and_unrelated_object() -> None:
    class NoisyPNCPClient(FakePNCPClient):
        async def portal_search(self, *args, **kwargs):
            return [
                PNCPNotice(
                    numero_controle_pncp="noise-1",
                    objeto="Aquisição de material elétrico",
                    orgao="Órgão A",
                    modalidade_codigo=8,
                    data_encerramento="2026-09-08T10:00:00",
                    raw={},
                ),
                PNCPNotice(
                    numero_controle_pncp="noise-2",
                    objeto="Pregão de vigilância patrimonial",
                    orgao="Órgão B",
                    modalidade_codigo=6,
                    data_encerramento="2026-09-08T10:00:00",
                    raw={},
                ),
                PNCPNotice(
                    numero_controle_pncp="noise-3",
                    objeto="Contratação de empresa para fornecimento de materiais de limpeza",
                    orgao="Órgão B",
                    modalidade_codigo=6,
                    data_encerramento="2026-09-08T10:00:00",
                    raw={},
                ),
                PNCPNotice(
                    numero_controle_pncp="match-1",
                    objeto="Serviços continuados de limpeza",
                    orgao="Órgão C",
                    modalidade_codigo=6,
                    data_encerramento="2026-09-08T10:00:00",
                    raw={},
                ),
            ], 3

    request = ProcurementSearchRequest(
        query="limpeza",
        modality_codes=[6],
        procurement_kind="servico",
        next_business_days=3,
        enrich=False,
    )
    result = asyncio.run(
        search_procurements(request, today=date(2026, 9, 3), client=NoisyPNCPClient())
    )
    assert result.returned == 1
    assert result.results[0].objeto == "Serviços continuados de limpeza"


def test_pncp_retries_connection_reset() -> None:
    class ResetOnceClient:
        calls = 0

        async def get(self, url, params):
            self.calls += 1
            if self.calls == 1:
                raise httpx.ReadError("reset")
            return httpx.Response(200, request=httpx.Request("GET", url), json={"ok": True})

    client = ResetOnceClient()
    response = asyncio.run(PNCPClient._get_with_retry(client, "https://pncp.gov.br", {}))
    assert response.status_code == 200
    assert client.calls == 2


def test_portal_search_encodes_modalities_as_repeated_query_values() -> None:
    class CapturingPNCPClient(PNCPClient):
        captured = None

        async def _get_json(self, url, params=None):
            self.captured = params
            return {"items": [], "total": 0}

    client = CapturingPNCPClient()
    asyncio.run(client.portal_search("limpeza", modality_codes=[4, 6, 8]))
    assert client.captured["modalidades"] == ["4", "6", "8"]


def test_official_proposal_search_uses_supported_query_contract() -> None:
    captured: dict = {}

    class Response:
        status_code = 200

        @staticmethod
        def raise_for_status():
            return None

        @staticmethod
        def json():
            return {"data": [], "totalRegistros": 0, "totalPaginas": 1}

    class AsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def get(self, url, params):
            captured.update({"url": url, "params": dict(params)})
            return Response()

    original = httpx.AsyncClient
    httpx.AsyncClient = AsyncClient
    try:
        result = asyncio.run(
            PNCPClient().search_by_proposal(
                date(2026, 9, 3),
                date(2026, 9, 8),
                6,
                administrative_unit_code="731060",
            )
        )
    finally:
        httpx.AsyncClient = original

    assert result == ([], 0, True)
    assert captured["url"].endswith("/v1/contratacoes/proposta")
    assert captured["params"]["codigoUnidadeAdministrativa"] == "731060"
    assert "tamanhoPagina" not in captured["params"]


def test_official_search_treats_204_as_complete_empty_page() -> None:
    class Response:
        status_code = 204

    class AsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def get(self, url, params):
            return Response()

    original = httpx.AsyncClient
    httpx.AsyncClient = AsyncClient
    try:
        result = asyncio.run(
            PNCPClient().search_by_publication(
                date(2026, 9, 3),
                date(2026, 9, 3),
                6,
            )
        )
    finally:
        httpx.AsyncClient = original

    assert result == ([], 0, True)


def test_search_falls_back_to_official_api_when_public_index_disconnects() -> None:
    class FallbackPNCPClient(FakePNCPClient):
        async def portal_search(self, *args, **kwargs):
            raise httpx.ReadError("disconnected")

        async def search_by_proposal(self, _start, _end, modality_code, **_kwargs):
            if modality_code != 6:
                return [], 0, True
            notices, total = await FakePNCPClient.portal_search(self)
            return notices, total, False

    result = asyncio.run(
        search_procurements(
            ProcurementSearchRequest(
                query="limpeza",
                modality_codes=[6],
                next_business_days=3,
                enrich=False,
            ),
            today=date(2026, 9, 3),
            client=FallbackPNCPClient(),
        )
    )
    assert result.returned == 1
    assert result.results[0].numero_controle_pncp.endswith("000123/2026")
    assert any("API oficial de Consultas" in warning for warning in result.warnings)
