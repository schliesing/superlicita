import asyncio
import re
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

import httpx

from app.config import get_settings
from app.connectors.research import ResearchClient


BRASILIA = ZoneInfo("America/Sao_Paulo")


def normalize_cnpj(value: str) -> str:
    return re.sub(r"\D", "", value)


def valid_cnpj(value: str) -> bool:
    cnpj = normalize_cnpj(value)
    if len(cnpj) != 14 or len(set(cnpj)) == 1:
        return False

    def digit(base: str, weights: list[int]) -> str:
        total = sum(int(number) * weight for number, weight in zip(base, weights, strict=True))
        remainder = total % 11
        return "0" if remainder < 2 else str(11 - remainder)

    first = digit(cnpj[:12], [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2])
    second = digit(cnpj[:12] + first, [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2])
    return cnpj[-2:] == first + second


def _canonical_company(payload: dict[str, Any], source: str) -> dict[str, Any]:
    return {
        "cnpj": normalize_cnpj(str(payload.get("cnpj") or "")),
        "razao_social": payload.get("razao_social") or payload.get("nome"),
        "nome_fantasia": payload.get("nome_fantasia") or payload.get("fantasia"),
        "situacao_cadastral": payload.get("descricao_situacao_cadastral")
        or payload.get("situacao"),
        "data_abertura": payload.get("data_inicio_atividade") or payload.get("abertura"),
        "capital_social": payload.get("capital_social"),
        "porte": payload.get("porte") or payload.get("descricao_porte"),
        "natureza_juridica": payload.get("natureza_juridica")
        or payload.get("descricao_natureza_juridica"),
        "cnae_principal": payload.get("cnae_fiscal_descricao")
        or payload.get("atividade_principal"),
        "municipio": payload.get("municipio"),
        "uf": payload.get("uf"),
        "socios": payload.get("qsa") or payload.get("socios") or [],
        "fonte": source,
        "raw": payload,
    }


async def _fetch_company(cnpj: str) -> tuple[dict[str, Any], list[str]]:
    providers = [
        ("BrasilAPI", f"https://brasilapi.com.br/api/cnpj/v1/{cnpj}"),
        ("ReceitaWS", f"https://www.receitaws.com.br/v1/cnpj/{cnpj}"),
        ("OpenCNPJ", f"https://api.opencnpj.org/{cnpj}"),
    ]
    warnings: list[str] = []
    async with httpx.AsyncClient(timeout=30, headers={"Accept-Encoding": "identity"}) as client:
        for source, url in providers:
            try:
                response = await client.get(url)
                response.raise_for_status()
                payload = response.json()
                if payload.get("status") == "ERROR":
                    raise ValueError(payload.get("message") or "registro não encontrado")
                return _canonical_company(payload, source), warnings
            except (httpx.HTTPError, ValueError) as exc:
                warnings.append(f"{source} falhou: {type(exc).__name__}.")
    raise RuntimeError("CNPJ indisponível nas três fontes públicas.")


async def _sanctions(cnpj: str) -> tuple[dict[str, Any], list[str]]:
    token = get_settings().portal_transparencia_token
    empty = {
        "disponivel": False,
        "ceis": [],
        "cnep": [],
        "cepim": [],
        "acordos_leniencia": [],
        "total": 0,
    }
    if not token:
        return empty, ["Sanções não consultadas: token do Portal da Transparência ausente."]
    specs = {
        "ceis": ("ceis", "codigoSancionado"),
        "cnep": ("cnep", "codigoSancionado"),
        "cepim": ("cepim", "cnpjSancionado"),
        "acordos_leniencia": ("acordos-leniencia", "cnpjSancionado"),
    }

    async def fetch(path: str, parameter: str) -> list[dict[str, Any]]:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(
                f"https://api.portaldatransparencia.gov.br/api-de-dados/{path}",
                params={parameter: cnpj, "pagina": 1},
                headers={"chave-api-dados": token, "Accept": "application/json"},
            )
            response.raise_for_status()
            data = response.json()
            return data if isinstance(data, list) else []

    results = await asyncio.gather(
        *(fetch(path, parameter) for path, parameter in specs.values()),
        return_exceptions=True,
    )
    output: dict[str, Any] = {"disponivel": True}
    warnings: list[str] = []
    for name, result in zip(specs, results, strict=True):
        if isinstance(result, BaseException):
            output[name] = []
            warnings.append(f"Consulta {name} falhou: {type(result).__name__}.")
        else:
            output[name] = result
    output["total"] = sum(len(output[name]) for name in specs)
    return output, warnings


async def build_cnpj_dossier(cnpj_value: str) -> dict[str, Any]:
    cnpj = normalize_cnpj(cnpj_value)
    if not valid_cnpj(cnpj):
        raise ValueError("CNPJ inválido.")
    company, company_warnings = await _fetch_company(cnpj)
    company_name = company.get("razao_social") or cnpj
    client = ResearchClient()
    signals_result, sanctions_result = await asyncio.gather(
        client.search(f'"{company_name}" OR "{cnpj}" licitação contrato fornecedor', limit=12),
        _sanctions(cnpj),
        return_exceptions=True,
    )
    warnings = list(company_warnings)
    if isinstance(signals_result, BaseException):
        public_signals = []
        warnings.append(f"Sinais públicos falharam: {type(signals_result).__name__}.")
    else:
        public_signals = [item.model_dump(mode="json") for item in signals_result]
    if isinstance(sanctions_result, BaseException):
        sanctions = {"disponivel": False, "total": 0}
        warnings.append(f"Sanções falharam: {type(sanctions_result).__name__}.")
    else:
        sanctions, sanction_warnings = sanctions_result
        warnings.extend(sanction_warnings)
    generated_at = datetime.now(BRASILIA)
    return {
        "cnpj": cnpj,
        "empresa": company,
        "sancoes": sanctions,
        "sinais_publicos": public_signals,
        "resumo": (
            f"{company_name}: situação {company.get('situacao_cadastral') or 'não informada'}, "
            f"{sanctions.get('total', 0)} registro(s) de sanções localizado(s) e "
            f"{len(public_signals)} sinal(is) público(s)."
        ),
        "fontes": [
            "https://brasilapi.com.br/",
            "https://api.portaldatransparencia.gov.br/",
        ],
        "avisos": warnings,
        "gerado_em": generated_at.isoformat(),
    }
