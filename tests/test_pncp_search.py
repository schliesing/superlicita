from datetime import date, datetime
from zoneinfo import ZoneInfo

from app.connectors.pncp import PNCPClient
from app.schemas import PNCPCuratedSearchRequest, PNCPKeywordGroup, PNCPNotice
from app.services.pncp_search import curate_notice, normalize_text, temporal_status


def make_notice(**changes) -> PNCPNotice:
    values = {
        "numero_controle_pncp": "12345678000199-1-000042/2026",
        "objeto": "Contratação de manutenção predial preventiva e corretiva",
        "orgao": "Município de Exemplo",
        "unidade": "Secretaria de Obras",
        "modalidade": "Pregão Eletrônico",
        "data_publicacao": "2026-08-30T10:00:00",
        "data_abertura": "2026-09-05T09:00:00",
        "data_encerramento": "2026-09-10T18:00:00",
        "valor_estimado": 250000.0,
        "uf": "SP",
        "municipio": "Exemplo",
        "situacao_oficial": "Divulgada no PNCP",
        "informacao_complementar": "Inclui pintura e cobertura",
        "link_pncp": "https://pncp.gov.br/app/editais/12345678000199/2026/42",
        "raw": {},
    }
    values.update(changes)
    return PNCPNotice(**values)


def request(include_closed: bool = False) -> PNCPCuratedSearchRequest:
    return PNCPCuratedSearchRequest(
        groups=[PNCPKeywordGroup(name="Predial", terms=["manutenção predial", "reforma"])],
        start=date(2026, 8, 1),
        end=date(2026, 9, 3),
        include_closed=include_closed,
    )


def test_builds_official_detail_link_from_control_number() -> None:
    assert PNCPClient.detail_url({"numeroControlePNCP": "12345678000199-1-000042/2026"}) == (
        "https://pncp.gov.br/app/editais/12345678000199/2026/42"
    )


def test_normalization_removes_accents_and_punctuation() -> None:
    assert normalize_text("Manutenção – CLIMATIZAÇÃO") == "manutencao climatizacao"


def test_temporal_status_uses_proposal_window() -> None:
    zone = ZoneInfo("America/Sao_Paulo")
    notice = make_notice()
    assert temporal_status(notice, datetime(2026, 9, 3, tzinfo=zone))[0] == "aguardando_abertura"
    assert temporal_status(notice, datetime(2026, 9, 7, tzinfo=zone))[0] == "recebendo_propostas"
    assert temporal_status(notice, datetime(2026, 9, 11, tzinfo=zone))[0] == "encerrada"


def test_curated_result_is_explainable_and_keeps_link() -> None:
    result = curate_notice(
        make_notice(), request(), datetime(2026, 9, 7, tzinfo=ZoneInfo("America/Sao_Paulo"))
    )
    assert result is not None
    assert result.situacao_temporal == "recebendo_propostas"
    assert result.link_pncp.endswith("/2026/42")
    assert "manutenção predial" in result.matched_terms
    assert any("objeto" in reason for reason in result.curation_reasons)


def test_closed_notice_can_be_excluded() -> None:
    result = curate_notice(
        make_notice(), request(), datetime(2026, 9, 11, tzinfo=ZoneInfo("America/Sao_Paulo"))
    )
    assert result is None


def test_all_mode_requires_every_term() -> None:
    search = request()
    search.groups = [
        PNCPKeywordGroup(
            name="Obrigatória",
            terms=["manutenção predial", "equipamento hospitalar"],
            match_mode="all",
        )
    ]
    assert curate_notice(
        make_notice(), search, datetime(2026, 9, 7, tzinfo=ZoneInfo("America/Sao_Paulo"))
    ) is None
