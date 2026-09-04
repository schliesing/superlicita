from datetime import date
from typing import Any

import httpx


class ComprasGovClient:
    def __init__(
        self,
        base_url: str = "https://dadosabertos.compras.gov.br",
        *,
        timeout: float = 45.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.transport = transport

    async def _get(self, path: str, params: dict[str, Any]) -> dict[str, Any]:
        async with httpx.AsyncClient(
            timeout=self.timeout,
            transport=self.transport,
            follow_redirects=True,
            headers={"Accept-Encoding": "identity", "User-Agent": "Super-Iago/0.5"},
        ) as client:
            response = await client.get(f"{self.base_url}{path}", params=params)
            response.raise_for_status()
            return response.json()

    async def uasg(self, code: str, *, active: bool = True) -> dict[str, Any] | None:
        if not code.isdigit() or len(code) != 6:
            raise ValueError("UASG deve conter seis dígitos.")
        payload = await self._get(
            "/modulo-uasg/1_consultarUasg",
            {"codigoUasg": code, "statusUasg": str(active).lower(), "pagina": 1},
        )
        rows = payload.get("resultado") or []
        return rows[0] if rows else None

    async def procurements(
        self,
        *,
        publication_start: date,
        publication_end: date,
        modality_code: int,
        uasg: str | None = None,
        page: int = 1,
        page_size: int = 50,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {
            "dataPublicacaoPncpInicial": publication_start.isoformat(),
            "dataPublicacaoPncpFinal": publication_end.isoformat(),
            "codigoModalidade": modality_code,
            "pagina": page,
            "tamanhoPagina": page_size,
        }
        if uasg:
            params["unidadeOrgaoCodigoUnidade"] = uasg
        return await self._get(
            "/modulo-contratacoes/1_consultarContratacoes_PNCP_14133", params
        )

    async def material_prices(
        self,
        code: str,
        *,
        code_type: str = "codigoItemCatalogo",
        uasg: str | None = None,
        page: int = 1,
        page_size: int = 50,
    ) -> dict[str, Any]:
        if code_type not in {"codigoItemCatalogo", "codigoPdm"}:
            raise ValueError("Tipo deve ser codigoItemCatalogo ou codigoPdm.")
        params: dict[str, Any] = {
            "tipo": code_type,
            "codigo": code,
            "pagina": page,
            "tamanhoPagina": page_size,
            "dataResultado": True,
        }
        if uasg:
            params["codigoUasg"] = uasg
        return await self._get("/modulo-pesquisa-preco/1_consultarMaterial", params)

    async def service_prices(
        self,
        code: int,
        *,
        uasg: str | None = None,
        page: int = 1,
        page_size: int = 50,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {
            "codigoItemCatalogo": code,
            "pagina": page,
            "tamanhoPagina": page_size,
            "dataResultado": True,
        }
        if uasg:
            params["codigoUasg"] = uasg
        return await self._get("/modulo-pesquisa-preco/3_consultarServico", params)
