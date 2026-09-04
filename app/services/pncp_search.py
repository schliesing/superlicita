import asyncio
import math
import re
import unicodedata
from datetime import datetime
from zoneinfo import ZoneInfo

from app.connectors.pncp import PNCPClient
from app.schemas import (
    PNCPCuratedNotice,
    PNCPCuratedSearchRequest,
    PNCPCuratedSearchResponse,
    PNCPKeywordGroup,
    PNCPNotice,
)

BRASILIA = ZoneInfo("America/Sao_Paulo")


def normalize_text(value: str | None) -> str:
    text = unicodedata.normalize("NFKD", value or "")
    text = "".join(char for char in text if not unicodedata.combining(char)).lower()
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


def parse_pncp_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed.replace(tzinfo=BRASILIA) if parsed.tzinfo is None else parsed.astimezone(BRASILIA)


def temporal_status(notice: PNCPNotice, now: datetime) -> tuple[str, int | None]:
    opening = parse_pncp_datetime(notice.data_abertura)
    closing = parse_pncp_datetime(notice.data_encerramento)
    days = math.ceil((closing - now).total_seconds() / 86400) if closing else None
    if closing and now > closing:
        return "encerrada", days
    if opening and now < opening:
        return "aguardando_abertura", days
    if closing and now <= closing:
        return "recebendo_propostas", days
    return "sem_cronograma", None


def _term_matches(term: str, fields: list[str]) -> tuple[bool, int, str | None]:
    normalized = normalize_text(term)
    if not normalized:
        return False, 0, None
    object_text, complementary, organization = fields
    if normalized in object_text:
        return True, 30, f'“{term}” no objeto'
    if normalized in complementary:
        return True, 18, f'“{term}” nas informações complementares'
    tokens = [token for token in normalized.split() if len(token) > 2]
    combined = " ".join(fields)
    if tokens and all(token in combined for token in tokens):
        return True, 14, f'termos de “{term}” encontrados'
    if normalized in organization:
        return True, 8, f'“{term}” no órgão ou unidade'
    return False, 0, None


def _match_group(
    group: PNCPKeywordGroup, fields: list[str]
) -> tuple[bool, list[str], int, list[str]]:
    combined = " ".join(fields[:2])
    excluded = [normalize_text(term) for term in group.excluded_terms]
    if any(term in combined for term in excluded if term):
        return False, [], 0, []
    evaluations = [(term, *_term_matches(term, fields)) for term in group.terms]
    matched = [term for term, found, _, _ in evaluations if found]
    accepted = bool(matched) if group.match_mode == "any" else len(matched) == len(group.terms)
    if not accepted:
        return False, [], 0, []
    relevance = min(55, sum(points for _, found, points, _ in evaluations if found))
    reasons = [reason for _, found, _, reason in evaluations if found and reason]
    if group.match_mode == "all" and len(matched) > 1:
        relevance = min(60, relevance + 5)
        reasons.append("todos os termos obrigatórios encontrados")
    return True, matched, relevance, reasons


def curate_notice(
    notice: PNCPNotice, request: PNCPCuratedSearchRequest, now: datetime
) -> PNCPCuratedNotice | None:
    value = notice.valor_estimado
    if request.min_value is not None and (value is None or value < request.min_value):
        return None
    if request.max_value is not None and (value is None or value > request.max_value):
        return None

    fields = [
        normalize_text(notice.objeto),
        normalize_text(notice.informacao_complementar),
        normalize_text(f"{notice.orgao} {notice.unidade or ''}"),
    ]
    groups: list[str] = []
    terms: list[str] = []
    reasons: list[str] = []
    relevance = 0
    for group in request.groups:
        accepted, matched_terms, points, group_reasons = _match_group(group, fields)
        if accepted:
            groups.append(group.name)
            terms.extend(matched_terms)
            relevance = max(relevance, points)
            reasons.extend(group_reasons)
    if not groups:
        return None

    status, days = temporal_status(notice, now)
    if status == "encerrada" and not request.include_closed:
        return None
    status_points = {
        "recebendo_propostas": 20,
        "aguardando_abertura": 14,
        "sem_cronograma": 3,
        "encerrada": 0,
    }[status]
    reasons.append({
        "recebendo_propostas": "recebendo propostas",
        "aguardando_abertura": "abertura ainda não ocorreu",
        "encerrada": "prazo de propostas encerrado",
        "sem_cronograma": "cronograma não informado pelo PNCP",
    }[status])
    if status == "recebendo_propostas" and days is not None and 0 <= days <= 7:
        status_points += 7
        reasons.append(f"prazo encerra em {days} dia(s)")

    publication = parse_pncp_datetime(notice.data_publicacao)
    age = max(0, (now - publication).days) if publication else 365
    recency_points = max(0, 10 - min(10, age // 15))
    completeness = sum(
        value is not None
        for value in (
            notice.link_pncp,
            notice.valor_estimado,
            notice.data_encerramento,
            notice.situacao_oficial,
        )
    )
    score = min(100.0, float(relevance + status_points + recency_points + completeness))
    return PNCPCuratedNotice(
        numero_controle_pncp=notice.numero_controle_pncp,
        objeto=notice.objeto,
        orgao=notice.orgao,
        unidade=notice.unidade,
        uasg=notice.uasg,
        modalidade=notice.modalidade,
        modalidade_codigo=notice.modalidade_codigo,
        uf=notice.uf,
        municipio=notice.municipio,
        valor_estimado=notice.valor_estimado,
        data_publicacao=notice.data_publicacao,
        data_abertura=notice.data_abertura,
        data_encerramento=notice.data_encerramento,
        situacao_oficial=notice.situacao_oficial,
        situacao_temporal=status,
        dias_ate_encerramento=days,
        link_pncp=notice.link_pncp,
        link_sistema_origem=notice.link_sistema_origem,
        link_processo_eletronico=notice.link_processo_eletronico,
        orgao_cnpj=notice.orgao_cnpj,
        ano_compra=notice.ano_compra,
        sequencial_compra=notice.sequencial_compra,
        matched_groups=groups,
        matched_terms=list(dict.fromkeys(terms)),
        score=score,
        curation_reasons=list(dict.fromkeys(reasons))[:8],
    )


async def curated_pncp_search(request: PNCPCuratedSearchRequest) -> PNCPCuratedSearchResponse:
    client = PNCPClient()
    semaphore = asyncio.Semaphore(4)

    async def fetch(modality: int) -> list[PNCPNotice]:
        async with semaphore:
            return await client.notices_by_publication(
                request.start,
                request.end,
                modality,
                uf=request.uf,
                municipality_ibge=request.municipality_ibge,
                organization_cnpj=request.organization_cnpj,
                pages=request.pages_per_modality,
                page_size=request.page_size,
            )

    batches = await asyncio.gather(
        *(fetch(modality) for modality in request.modality_codes), return_exceptions=True
    )
    warnings: list[str] = []
    scanned: list[PNCPNotice] = []
    for modality, batch in zip(request.modality_codes, batches, strict=True):
        if isinstance(batch, BaseException):
            warnings.append(f"Modalidade {modality} não pôde ser consultada: {batch}")
        else:
            scanned.extend(batch)
            page_cap = request.pages_per_modality * request.page_size
            if len(batch) >= page_cap:
                warnings.append(
                    f"Modalidade {modality} atingiu o limite de {page_cap} registros; "
                    "amplie pages_per_modality para aprofundar o recorte."
                )

    unique: dict[str, PNCPNotice] = {}
    for notice in scanned:
        key = notice.numero_controle_pncp or (
            f"{notice.orgao}|{notice.objeto}|{notice.data_publicacao}"
        )
        unique[key] = notice

    now = datetime.now(BRASILIA)
    curated = [
        result
        for notice in unique.values()
        if (result := curate_notice(notice, request, now))
    ]
    priority = {
        "recebendo_propostas": 0,
        "aguardando_abertura": 1,
        "sem_cronograma": 2,
        "encerrada": 3,
    }
    curated.sort(
        key=lambda item: (
            -item.score,
            priority[item.situacao_temporal],
            item.data_encerramento or "9999",
        )
    )
    counts = {
        status: sum(item.situacao_temporal == status for item in curated)
        for status in priority
    }
    return PNCPCuratedSearchResponse(
        searched_at=now,
        total_scanned=len(scanned),
        total_unique=len(unique),
        total_matched=len(curated),
        awaiting_opening=counts["aguardando_abertura"],
        receiving_proposals=counts["recebendo_propostas"],
        closed=counts["encerrada"],
        without_schedule=counts["sem_cronograma"],
        results=curated[: request.limit],
        warnings=warnings,
    )
