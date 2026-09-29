import asyncio

import httpx

from app.connectors.compras_gov import ComprasGovClient


def test_uasg_lookup_uses_official_open_data_contract() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/modulo-uasg/1_consultarUasg"
        assert request.url.params["codigoUasg"] == "731060"
        assert request.url.params["statusUasg"] == "true"
        return httpx.Response(
            200,
            json={"resultado": [{"codigoUasg": "731060", "nomeUasg": "CENTRO DA MARINHA"}]},
        )

    client = ComprasGovClient("https://dados.example", transport=httpx.MockTransport(handler))
    result = asyncio.run(client.uasg("731060"))
    assert result and result["nomeUasg"] == "CENTRO DA MARINHA"


def test_material_price_query_uses_catalog_item() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.params["tipo"] == "codigoItemCatalogo"
        assert request.url.params["codigo"] == "123456"
        return httpx.Response(200, json={"resultado": [{"codigoItemCatalogo": 123456}]})

    client = ComprasGovClient("https://dados.example", transport=httpx.MockTransport(handler))
    result = asyncio.run(client.material_prices("123456"))
    assert result["resultado"][0]["codigoItemCatalogo"] == 123456
