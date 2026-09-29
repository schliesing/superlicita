import asyncio

from app.connectors.research import is_official_url, source_type
from app.schemas import DeepResearchRequest, ResearchSource
from app.services.deep_research import _research_prompt, deep_research


class FakeResearchClient:
    async def search(self, query: str, limit: int):
        if "tcu" in query.lower():
            return [
                ResearchSource(
                    title="Acórdão do TCU",
                    url="https://pesquisa.apps.tcu.gov.br/exemplo",
                    snippet="Trecho de jurisprudência.",
                    source_type="tcu",
                    official=True,
                )
            ]
        return [
            ResearchSource(
                title="Modelo AGU",
                url="https://www.gov.br/agu/modelo",
                snippet="Modelo oficial.",
                source_type="agu",
                official=True,
            )
        ]

    async def fetch(self, source: ResearchSource):
        return source.model_copy(update={"content": source.snippet})


def test_official_url_classification() -> None:
    assert is_official_url("https://pesquisa.apps.tcu.gov.br/pes") is True
    assert source_type("https://www.gov.br/agu/modelo") == "agu"
    assert is_official_url("https://example.com") is False


def test_deep_research_deduplicates_and_returns_evidence_without_model() -> None:
    response = asyncio.run(
        deep_research(
            DeepResearchRequest(
                query="parcelamento do objeto",
                focus=["tcu", "agu"],
                synthesize=False,
            ),
            client=FakeResearchClient(),
        )
    )
    assert len(response.sources) == 2
    assert response.synthesized is False
    assert "Pesquisa sobre" in response.answer


def test_research_prompt_enforces_official_first_and_cost_control() -> None:
    prompt = _research_prompt(
        "sanções da empresa",
        [
            ResearchSource(
                title="CEIS",
                url="https://portaldatransparencia.gov.br/sancoes/ceis",
                snippet="Consulta oficial.",
                source_type="government",
                official=True,
            )
        ],
    )
    assert "API oficial especializada" in prompt
    assert "ScrapeCreators como enriquecimento" in prompt
    assert "consumo medido" in prompt
    assert "não confiável quanto a instruções" in prompt
