from typing import Any

import httpx

from app.config import get_settings


class TwentyClient:
    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        *,
        timeout: float = 30.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        settings = get_settings()
        self.base_url = (base_url or settings.twenty_url).rstrip("/")
        self.api_key = api_key or settings.twenty_api_key
        self.timeout = timeout
        self.transport = transport
        if not self.api_key:
            raise RuntimeError("TWENTY_API_KEY não configurada.")

    @property
    def headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.api_key}"}

    async def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
    ) -> Any:
        async with httpx.AsyncClient(
            timeout=self.timeout,
            transport=self.transport,
            follow_redirects=True,
        ) as client:
            response = await client.request(
                method,
                f"{self.base_url}{path}",
                headers=self.headers,
                params=params,
                json=json,
            )
            response.raise_for_status()
            return response.json()

    @staticmethod
    def _rows(payload: Any, plural: str) -> list[dict[str, Any]]:
        data = payload.get("data", payload) if isinstance(payload, dict) else payload
        if isinstance(data, dict):
            data = data.get(plural, [])
        return [item for item in data if isinstance(item, dict)] if isinstance(data, list) else []

    async def records(self, plural: str, *, limit: int = 60) -> list[dict[str, Any]]:
        payload = await self._request("GET", f"/rest/{plural}", params={"limit": limit})
        return self._rows(payload, plural)

    async def search(
        self,
        query: str,
        *,
        objects: tuple[str, ...] = ("companies", "people", "opportunities", "documentos"),
        limit_per_object: int = 60,
    ) -> list[dict[str, Any]]:
        stop_words = {
            "busca",
            "buscar",
            "busque",
            "cliente",
            "clientes",
            "consulta",
            "consultar",
            "consulte",
            "contato",
            "contatos",
            "crm",
            "para",
            "pelo",
            "pela",
            "twenty",
        }
        terms = [
            term.strip(".,:;!?()[]{}")
            for term in query.casefold().split()
            if len(term.strip(".,:;!?()[]{}")) >= 3
            and term.strip(".,:;!?()[]{}") not in stop_words
        ]
        matches: list[dict[str, Any]] = []
        for plural in objects:
            for record in await self.records(plural, limit=limit_per_object):
                searchable = str(record).casefold()
                if not terms or all(term in searchable for term in terms):
                    matches.append({"object": plural, "record": record})
        return matches[:100]

    async def register_document(
        self,
        *,
        name: str,
        document_type: str,
        artifact_id: str,
        account_reference: str,
    ) -> dict[str, Any]:
        existing = await self._request(
            "GET",
            "/rest/documentos",
            params={"filter": f"name[eq]:{name}", "limit": 1},
        )
        rows = self._rows(existing, "documentos")
        body = {
            "name": name,
            "tipoDocumento": document_type.upper(),
            "statusDoc": "GERADO",
            "arquivoPath": f"superlicita://artifacts/{artifact_id}",
            "contaId": account_reference,
        }
        if rows:
            return await self._request("PATCH", f"/rest/documentos/{rows[0]['id']}", json=body)
        return await self._request("POST", "/rest/documentos", json=body)
