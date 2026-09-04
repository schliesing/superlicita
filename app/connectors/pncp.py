import asyncio
import re
from datetime import date
from typing import Any

import httpx

from app.schemas import PNCPAttachment, PNCPNotice, PNCPPriceRecord, UASGResult


class PNCPClient:
    base_url = "https://pncp.gov.br/api/consulta"
    integration_url = "https://pncp.gov.br/api/pncp/v1"
    portal_search_url = "https://pncp.gov.br/api/search"
    _uasg_cache: dict[str, UASGResult] = {}

    def __init__(self, timeout: float = 30.0) -> None:
        self.timeout = timeout

    @staticmethod
    def _date(value: date) -> str:
        return value.strftime("%Y%m%d")

    async def _notices_by_period(
        self,
        endpoint: str,
        start: date,
        end: date,
        modality_code: int,
        *,
        uf: str | None = None,
        municipality_ibge: str | None = None,
        organization_cnpj: str | None = None,
        administrative_unit_code: str | None = None,
        pages: int = 1,
        page_size: int = 50,
    ) -> tuple[list[PNCPNotice], int, bool]:
        if end < start:
            raise ValueError("A data final deve ser igual ou posterior à inicial.")
        if (end - start).days > 366:
            raise ValueError("Consulte no máximo 366 dias por requisição.")
        if endpoint not in {"proposta", "publicacao"}:
            raise ValueError("Recorte oficial do PNCP inválido.")
        # A API de Consultas define paginação fixa e rejeita tamanhoPagina.
        # Mantemos o argumento por compatibilidade com os chamadores.
        _ = min(max(page_size, 1), 500)
        pages = min(max(pages, 1), 20)
        params: dict[str, Any] = {
            "dataInicial": self._date(start),
            "dataFinal": self._date(end),
            "codigoModalidadeContratacao": modality_code,
        }
        if uf:
            params["uf"] = uf.upper()
        if municipality_ibge:
            params["codigoMunicipioIbge"] = municipality_ibge
        if organization_cnpj:
            params["cnpj"] = "".join(filter(str.isdigit, organization_cnpj))
        if administrative_unit_code:
            params["codigoUnidadeAdministrativa"] = administrative_unit_code

        records: list[dict] = []
        total_records = 0
        total_pages: int | None = None
        last_page = 0
        async with httpx.AsyncClient(
            timeout=self.timeout,
            headers={
                "Accept": "application/json",
                "Accept-Encoding": "identity",
                "User-Agent": "Superlicita/0.5 (+https://github.com/schliesing/superlicita)",
            },
        ) as client:
            for page in range(1, pages + 1):
                params["pagina"] = page
                response = await self._get_with_retry(
                    client, f"{self.base_url}/v1/contratacoes/{endpoint}", params
                )
                last_page = page
                if response.status_code == 204:
                    total_pages = page
                    break
                response.raise_for_status()
                payload = response.json()
                current = payload.get("data") or payload.get("resultado") or []
                records.extend(current)
                total_records = int(payload.get("totalRegistros") or len(records))
                total_pages = int(payload.get("totalPaginas") or page)
                if page >= total_pages:
                    break
        complete = total_pages is not None and last_page >= total_pages
        return [self._normalize(item) for item in records], total_records, complete

    async def search_by_publication(
        self,
        start: date,
        end: date,
        modality_code: int,
        **kwargs: Any,
    ) -> tuple[list[PNCPNotice], int, bool]:
        return await self._notices_by_period(
            "publicacao", start, end, modality_code, **kwargs
        )

    async def search_by_proposal(
        self,
        start: date,
        end: date,
        modality_code: int,
        **kwargs: Any,
    ) -> tuple[list[PNCPNotice], int, bool]:
        return await self._notices_by_period("proposta", start, end, modality_code, **kwargs)

    async def notices_by_publication(
        self,
        start: date,
        end: date,
        modality_code: int,
        **kwargs: Any,
    ) -> list[PNCPNotice]:
        notices, _, _ = await self.search_by_publication(
            start, end, modality_code, **kwargs
        )
        return notices

    @staticmethod
    async def _get_with_retry(
        client: httpx.AsyncClient, url: str, params: dict[str, Any]
    ) -> httpx.Response:
        for attempt in range(3):
            try:
                response = await client.get(url, params=params)
            except httpx.TransportError:
                if attempt == 2:
                    raise
                await asyncio.sleep(0.5 * (2**attempt))
                continue
            if response.status_code not in {429, 500, 502, 503, 504} or attempt == 2:
                return response
            await asyncio.sleep(0.5 * (2**attempt))
        raise RuntimeError("Fluxo de repetição do PNCP terminou inesperadamente.")

    async def _get_json(
        self, url: str, params: dict[str, Any] | None = None
    ) -> dict[str, Any] | list[dict[str, Any]] | None:
        headers = {
            "Accept": "application/json, text/plain, */*",
            "Origin": "https://pncp.gov.br",
            "Referer": "https://pncp.gov.br/app/editais",
            "User-Agent": "Superlicita/0.5 (+https://github.com/schliesing/superlicita)",
        }
        async with httpx.AsyncClient(timeout=self.timeout, headers=headers) as client:
            response = await self._get_with_retry(client, url, params or {})
            if response.status_code == 204:
                return None
            response.raise_for_status()
            if not response.content:
                return None
            return response.json()

    async def portal_filters(self) -> dict[str, Any]:
        payload = await self._get_json(
            f"{self.portal_search_url}/filters", {"tipos_documento": "edital"}
        )
        return payload.get("filters", {}) if isinstance(payload, dict) else {}

    async def resolve_uasg(self, code: str) -> UASGResult | None:
        normalized = re.sub(r"\D", "", code)
        if len(normalized) != 6:
            raise ValueError("UASG deve conter seis dígitos.")
        cached = self._uasg_cache.get(normalized)
        if cached:
            return cached
        lightweight = await self._get_json(
            f"{self.portal_search_url}/",
            {
                "q": normalized,
                "tipos_documento": "edital",
                "ordenacao": "-data",
                "pagina": 1,
                "tam_pagina": 20,
                "status": "encerradas",
            },
        )
        if isinstance(lightweight, dict):
            match = next(
                (
                    item
                    for item in lightweight.get("items") or []
                    if str(item.get("unidade_codigo") or "").zfill(6) == normalized
                ),
                None,
            )
            if match:
                result = UASGResult(
                    codigo=normalized,
                    nome=match.get("unidade_nome") or "Unidade sem nome",
                    id_pncp=str(match.get("unidade_id"))
                    if match.get("unidade_id") is not None
                    else None,
                    total_documentos=None,
                )
                self._uasg_cache[normalized] = result
                return result
        filters = await self.portal_filters()
        units = filters.get("unidades") or []
        match = next(
            (item for item in units if str(item.get("codigo") or "").zfill(6) == normalized),
            None,
        )
        if match is None:
            return None
        result = UASGResult(
            codigo=normalized,
            nome=match.get("nome") or "Unidade sem nome",
            id_pncp=str(match.get("id")) if match.get("id") is not None else None,
            total_documentos=match.get("total"),
        )
        self._uasg_cache[normalized] = result
        return result

    async def portal_search(
        self,
        query: str,
        *,
        status: str = "recebendo_proposta",
        modality_codes: list[int] | None = None,
        uasg: str | None = None,
        page: int = 1,
        page_size: int = 50,
    ) -> tuple[list[PNCPNotice], int]:
        params: dict[str, Any] = {
            "q": query.strip(),
            "tipos_documento": "edital",
            "ordenacao": "-data",
            "pagina": max(page, 1),
            "tam_pagina": min(max(page_size, 1), 100),
            "status": status,
        }
        if modality_codes:
            params["modalidades"] = [str(code) for code in modality_codes]
        if uasg:
            unit = await self.resolve_uasg(uasg)
            if unit is None or unit.id_pncp is None:
                return [], 0
            params["unidades"] = unit.id_pncp
        payload = await self._get_json(f"{self.portal_search_url}/", params)
        if not isinstance(payload, dict):
            return [], 0
        items = payload.get("items") or []
        return [self._normalize_portal(item) for item in items], int(payload.get("total") or 0)

    async def procurement_items(self, cnpj: str, year: int, sequence: int) -> list[dict]:
        payload = await self._get_json(
            f"{self.integration_url}/orgaos/{cnpj}/compras/{year}/{sequence}/itens"
        )
        return payload if isinstance(payload, list) else []

    async def procurement_documents(
        self, cnpj: str, year: int, sequence: int
    ) -> list[PNCPAttachment]:
        payload = await self._get_json(
            f"{self.integration_url}/orgaos/{cnpj}/compras/{year}/{sequence}/arquivos"
        )
        if not isinstance(payload, list):
            return []
        return [
            PNCPAttachment(
                title=item.get("titulo") or item.get("tipoDocumentoNome") or "Documento",
                url=item.get("url") or item.get("uri"),
                media_type=item.get("tipoDocumentoNome"),
                sequence=item.get("sequencialDocumento"),
            )
            for item in payload
            if item.get("url") or item.get("uri")
        ]

    async def price_records(
        self, cnpj: str, year: int, sequence: int
    ) -> list[PNCPPriceRecord]:
        payload = await self._get_json(
            f"{self.integration_url}/orgaos/{cnpj}/compras/{year}/{sequence}/atas"
        )
        if not isinstance(payload, list):
            return []
        records: list[PNCPPriceRecord] = []
        for item in payload:
            ata_sequence = item.get("sequencialAta")
            attachments: list[PNCPAttachment] = []
            if ata_sequence is not None:
                files = await self._get_json(
                    f"{self.integration_url}/orgaos/{cnpj}/compras/{year}/{sequence}"
                    f"/atas/{ata_sequence}/arquivos"
                )
                if isinstance(files, list):
                    attachments = [
                        PNCPAttachment(
                            title=file.get("titulo") or "Ata de registro de preços",
                            url=file.get("url") or file.get("uri"),
                            media_type=file.get("tipoDocumentoNome"),
                            sequence=file.get("sequencialDocumento"),
                        )
                        for file in files
                        if file.get("url") or file.get("uri")
                    ]
            records.append(
                PNCPPriceRecord(
                    sequence=ata_sequence,
                    number=item.get("numeroAtaRegistroPreco"),
                    signed_at=item.get("dataAssinatura"),
                    valid_from=item.get("vigenciaInicio"),
                    valid_until=item.get("vigenciaFim"),
                    cancelled=item.get("cancelado"),
                    attachments=attachments,
                )
            )
        return records

    @staticmethod
    def detail_url(item: dict) -> str | None:
        control = str(item.get("numeroControlePNCP") or "")
        match = re.match(r"^(\d{14})-\d-(\d+)/(\d{4})$", control)
        if match:
            cnpj, sequence, year = match.groups()
            return f"https://pncp.gov.br/app/editais/{cnpj}/{year}/{int(sequence)}"
        org = item.get("orgaoEntidade") or {}
        cnpj = re.sub(r"\D", "", str(org.get("cnpj") or ""))
        year = item.get("anoCompra")
        sequence = item.get("sequencialCompra")
        if len(cnpj) == 14 and year and sequence is not None:
            return f"https://pncp.gov.br/app/editais/{cnpj}/{year}/{int(sequence)}"
        return None

    @staticmethod
    def _normalize(item: dict) -> PNCPNotice:
        org = item.get("orgaoEntidade") or {}
        unit = item.get("unidadeOrgao") or {}
        modality = item.get("modalidadeNome") or (item.get("modalidadeId") or {}).get("nome")
        return PNCPNotice(
            numero_controle_pncp=item.get("numeroControlePNCP", ""),
            objeto=(
                item.get("objetoCompra")
                or item.get("informacaoComplementar")
                or "Objeto não informado"
            ),
            orgao=(
                org.get("razaoSocial")
                or item.get("orgaoEntidadeRazaoSocial")
                or "Órgão não informado"
            ),
            unidade=unit.get("nomeUnidade") or item.get("unidadeOrgaoNomeUnidade"),
            uasg=unit.get("codigoUnidade") or item.get("unidadeOrgaoCodigoUnidade"),
            modalidade=modality,
            modalidade_codigo=item.get("modalidadeId")
            if isinstance(item.get("modalidadeId"), int)
            else None,
            data_publicacao=item.get("dataPublicacaoPncp"),
            data_abertura=item.get("dataAberturaProposta"),
            data_encerramento=item.get("dataEncerramentoProposta"),
            valor_estimado=item.get("valorTotalEstimado"),
            uf=unit.get("ufSigla") or item.get("unidadeOrgaoUfSigla"),
            municipio=unit.get("municipioNome") or item.get("unidadeOrgaoMunicipioNome"),
            situacao_oficial=item.get("situacaoCompraNome"),
            informacao_complementar=item.get("informacaoComplementar"),
            link_pncp=PNCPClient.detail_url(item),
            link_sistema_origem=item.get("linkSistemaOrigem"),
            link_processo_eletronico=item.get("linkProcessoEletronico"),
            orgao_cnpj=org.get("cnpj") or item.get("orgaoEntidadeCnpj"),
            ano_compra=item.get("anoCompra"),
            sequencial_compra=item.get("sequencialCompra"),
            raw=item,
        )

    @staticmethod
    def _normalize_portal(item: dict) -> PNCPNotice:
        cnpj = str(item.get("orgao_cnpj") or "")
        year = int(item["ano"]) if str(item.get("ano") or "").isdigit() else None
        sequence_value = item.get("numero_sequencial")
        sequence = int(sequence_value) if str(sequence_value or "").isdigit() else None
        link = (
            f"https://pncp.gov.br/app/editais/{cnpj}/{year}/{sequence}"
            if len(cnpj) == 14 and year is not None and sequence is not None
            else None
        )
        modality = item.get("modalidade_licitacao_id")
        modality_code = int(modality) if str(modality or "").isdigit() else None
        return PNCPNotice(
            numero_controle_pncp=item.get("numero_controle_pncp") or "",
            objeto=item.get("description") or "Objeto não informado",
            orgao=item.get("orgao_nome") or "Órgão não informado",
            unidade=item.get("unidade_nome"),
            uasg=item.get("unidade_codigo"),
            modalidade=item.get("modalidade_licitacao_nome"),
            modalidade_codigo=modality_code,
            data_publicacao=item.get("data_publicacao_pncp"),
            data_abertura=item.get("data_inicio_vigencia"),
            data_encerramento=item.get("data_fim_vigencia"),
            valor_estimado=item.get("valor_global"),
            uf=item.get("uf"),
            municipio=item.get("municipio_nome"),
            situacao_oficial=item.get("situacao_nome"),
            link_pncp=link,
            orgao_cnpj=cnpj or None,
            ano_compra=year,
            sequencial_compra=sequence,
            raw=item,
        )
