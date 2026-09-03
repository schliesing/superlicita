from app.services.source_registry import load_sources


def test_registry_has_core_official_sources():
    ids = {source.id for source in load_sources()}
    assert {"pncp-public-api", "compras-dados-abertos", "transparencia-api", "agu-modelos-14133", "tcu-jurisprudencia"} <= ids

