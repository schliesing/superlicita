from app.services.source_registry import load_sources


def test_registry_has_core_official_sources():
    ids = {source.id for source in load_sources()}
    assert {
        "pncp-public-api",
        "compras-dados-abertos",
        "transparencia-api",
        "agu-modelos-14133",
        "tcu-jurisprudencia",
        "lexml",
        "camara-dados-abertos",
        "senado-legislacao",
        "transferegov-dados-abertos",
        "inlabs-dou",
    } <= ids


def test_registry_has_safe_browser_and_api_metadata():
    sources = {source.id: source for source in load_sources()}
    assert sources["pncp-public-api"].api_base == "https://pncp.gov.br/api/consulta"
    assert "pncp.gov.br" in sources["pncp-public-api"].allowed_domains
    assert sources["transparencia-api"].credential_env == "PORTAL_TRANSPARENCIA_TOKEN"
    assert sources["sicaf"].api_base is None
    assert sources["sicaf"].browser_url.startswith("https://")
    assert all(source.read_only for source in sources.values())
    for source in sources.values():
        if source.browser_url:
            assert source.allowed_domains


def test_lexml_records_current_browser_fallback():
    source = {item.id: item for item in load_sources()}["lexml"]
    assert source.status == "ativo_com_fallback_browser"
    assert "desafio JavaScript" in source.notes
