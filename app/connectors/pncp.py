import asyncio
import re
from datetime import date
from typing import Any

import httpx

from app.schemas import PNCPNotice


class PNCPClient:
    base_url = "https://pncp.gov.br/api/consulta"

    def __init__(self, timeout: float = 30.0) -> None:
        self.timeout = timeout

    @staticmethod
    def _date(value: date) -> str:
        return value.strftime("%Y%m%d")

    async def notices_by_publication(
        self,
        start: date,
        end: date,
        modality_code: int,
        *,
        uf: str | None = None,
        municipality_ibge: str | None = None,
        organization_cnpj: str | None = None,
        pages: int = 1,
        page_size: int = 50,
    ) -> list[PNCPNotice]:
        if end < start:
            raise ValueError("A data final deve ser igual ou posterior à inicial.")
        if (end - start).days > 366:
            raise ValueError("Consulte no máximo 366 dias por requisição.")
        page_size = min(max(page_size, 1), 500)
        pages = min(max(pages, 1), 20)
        params: dict[str, Any] = {
            "dataInicial": self._date(start),
            "dataFinal": self._date(end),
            "codigoModalidadeContratacao": modality_code,
            "tamanhoPagina": page_size,
        }
        if uf:
            params["uf"] = uf.upper()
        if municipality_ibge:
            params["codigoMunicipioIbge"] = municipality_ibge
        if organization_cnpj:
            params["cnpj"] = "".join(filter(str.isdigit, organization_cnpj))

        records: list[dict] = []
        async with httpx.AsyncClient(
            timeout=self.timeout, headers={"Accept": "application/json"}
        ) as client:
            for page in range(1, pages + 1):
                params["pagina"] = page
                response = await self._get_with_retry(
                    client, f"{self.base_url}/v1/contratacoes/publicacao", params
                )
                if response.status_code == 204:
                    break
                response.raise_for_status()
                payload = response.json()
                current = payload.get("data") or payload.get("resultado") or []
                records.extend(current)
                if page >= int(payload.get("totalPaginas", page)):
                    break
        return [self._normalize(item) for item in records]

    @staticmethod
    async def _get_with_retry(
        client: httpx.AsyncClient, url: str, params: dict[str, Any]
    ) -> httpx.Response:
        for attempt in range(3):
            response = await client.get(url, params=params)
            if response.status_code not in {429, 500, 502, 503, 504} or attempt == 2:
                return response
            await asyncio.sleep(0.5 * (2**attempt))
        raise RuntimeError("Fluxo de repetição do PNCP terminou inesperadamente.")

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
            modalidade=modality,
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
            raw=item,
        )
