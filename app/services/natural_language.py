import re
import unicodedata
from datetime import date

from app.schemas import (
    DriagoMessageRequest,
    DeepResearchRequest,
    NaturalLanguageRequest,
    NaturalLanguageResponse,
    ProcurementSearchRequest,
)
from app.connectors.driago import DriagoCompatibilityClient
from app.services.cnpj_dossier import build_cnpj_dossier
from app.services.deep_research import deep_research
from app.services.procurement import search_procurements


MODALITY_TERMS = {
    4: ("concorrencia eletronica", "concorrencias eletronicas", "concorrencia", "concorrencias"),
    6: ("pregao eletronico", "pregoes eletronicos", "pregao", "pregoes"),
    8: ("dispensa eletronica", "dispensas eletronicas", "dispensa", "dispensas"),
}


def normalize_command(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    return " ".join(
        "".join(character for character in normalized if not unicodedata.combining(character))
        .lower()
        .split()
    )


def parse_procurement_command(
    request: NaturalLanguageRequest,
    *,
    today: date | None = None,
) -> ProcurementSearchRequest | None:
    text = normalize_command(request.message)
    procurement_terms = (
        "licitacao",
        "licitacoes",
        "pregao",
        "pregoes",
        "dispensa",
        "dispensas",
        "concorrencia",
        "concorrencias",
        "pncp",
        "uasg",
    )
    if not any(term in text for term in procurement_terms):
        return None

    modalities = [
        code for code, terms in MODALITY_TERMS.items() if any(term in text for term in terms)
    ] or [4, 6, 8]
    day_match = re.search(r"proxim(?:o|os|a|as)\s+(\d{1,2})\s+dias?\s+uteis", text)
    business_days = int(day_match.group(1)) if day_match else None
    uasg_match = re.search(r"(?:u|w|a)?asg\s*(?:n[ou]mero\s*)?(\d{6})", text)
    uasg = uasg_match.group(1) if uasg_match else None
    current_year = (today or date.today()).year
    year_match = re.search(r"\b(20\d{2})\b", text)
    target_year = int(year_match.group(1)) if year_match else None
    if "ano passado" in text:
        target_year = current_year - 1
    status = (
        "encerradas"
        if (target_year is not None and target_year < current_year)
        or any(term in text for term in ("historico", "realizado", "encerrad"))
        else "recebendo_proposta"
    )

    subject = request.message.strip()
    procurement_kind = "qualquer"
    patterns = (
        ("servico", r"servi[cç]os?\s+de\s+([^,.!?]+)"),
        ("material", r"aquisi[cç][aã]o\s+de\s+([^,.!?]+)"),
        ("material", r"material\s+([^,.!?]+)"),
        (
            "qualquer",
            r"preg(?:[aã]o|[oõ]es)(?:\s+eletr[oô]nic(?:o|os|a|as))?"
            r"\s+(?:de|para|sobre)\s+([^,.!?]+)",
        ),
        ("qualquer", r"licita[cç](?:[aã]o|[oõ]es)\s+(?:de|para|sobre)\s+([^,.!?]+)"),
        ("qualquer", r"sobre\s+([^,.!?]+)"),
    )
    for kind, pattern in patterns:
        match = re.search(pattern, request.message, re.IGNORECASE)
        if match:
            subject = match.group(1).strip()
            procurement_kind = kind
            break
    subject = re.sub(
        r"\s+(?:com\s+(?:(?:sess[aã]o)|(?:propostas?\s+abertas?))\s+)?"
        r"n(?:o|a|os|as)\s+pr[oó]xim(?:o|a|os|as)"
        r"\s+\d{1,2}\s+dias?\s+[uú]teis.*$",
        "",
        subject,
        flags=re.IGNORECASE,
    ).strip()
    subject = re.sub(
        r"\s+(?:na|da|pela)\s+(?:u|w|a)?asg\s*(?:n[ou]mero\s*)?\d{6}.*$",
        "",
        subject,
        flags=re.IGNORECASE,
    ).strip()
    subject = re.sub(
        r"\s+que\s+foi\s+do\s+ano\s+passado.*$", "", subject, flags=re.IGNORECASE
    ).strip()
    subject = re.sub(r"^(?:da|do|de)\s+", "", subject, flags=re.IGNORECASE).strip()
    if len(subject) < 2:
        subject = request.message.strip()

    return ProcurementSearchRequest(
        query=subject,
        actor_mode=request.actor_mode,
        procurement_kind=procurement_kind,
        status=status,
        modality_codes=modalities,
        uasg=uasg,
        next_business_days=business_days,
        year=target_year,
        local_holidays=request.local_holidays,
        page_size=50,
        all_pages=target_year is not None or "todos" in text or "todas" in text,
        # A primeira resposta conversacional precisa ser rápida. Itens, valores e
        # anexos completos são buscados sob demanda quando o usuário abre a contratação.
        enrich=False,
    )


async def answer_natural_language(
    request: NaturalLanguageRequest,
    *,
    today: date | None = None,
) -> NaturalLanguageResponse:
    normalized = normalize_command(request.message)
    cnpj_match = re.search(
        r"\b\d{2}[.\s]?\d{3}[.\s]?\d{3}[/\s]?\d{4}-?\d{2}\b", request.message
    )
    if cnpj_match:
        result = await build_cnpj_dossier(cnpj_match.group(0))
        return NaturalLanguageResponse(
            intent="cnpj_dossier",
            actor_mode=request.actor_mode,
            understood_as=f"Montar dossiê público do CNPJ {result['cnpj']}.",
            answer=result["resumo"],
            data=result,
            sources=result["fontes"],
            warnings=result["avisos"],
        )
    legal_terms = (
        "jurisprudencia",
        "acordao",
        "sumula",
        "tcu",
        "agu",
        "modelo",
        "lei ",
        "decreto",
        "instrucao normativa",
    )
    if any(term in normalized for term in legal_terms):
        focus = ["tcu", "agu", "planalto", "government"]
        if "modelo" in normalized or "agu" in normalized:
            focus = ["agu", "government"]
        elif any(term in normalized for term in ("tcu", "jurisprudencia", "acordao", "sumula")):
            focus = ["tcu", "government"]
        result = await deep_research(
            DeepResearchRequest(
                query=request.message,
                actor_mode=request.actor_mode,
                focus=focus,
                max_sources=12,
                synthesize=True,
            )
        )
        return NaturalLanguageResponse(
            intent="deep_research",
            actor_mode=request.actor_mode,
            understood_as=f"Pesquisa profunda nas fontes: {', '.join(focus)}.",
            answer=result.answer,
            data=result.model_dump(mode="json"),
            sources=[source.url for source in result.sources],
            warnings=result.warnings,
        )

    procurement = parse_procurement_command(request, today=today)
    if procurement is None:
        legacy = await DriagoCompatibilityClient().message(
            DriagoMessageRequest(phone=request.sender_id, message=request.message)
        )
        evidence = legacy.get("evidence") or {}
        sources = [
            str(item.get("url"))
            for group in evidence.values()
            if isinstance(group, list)
            for item in group
            if isinstance(item, dict) and item.get("url")
        ]
        return NaturalLanguageResponse(
            intent="driago_compatibility",
            actor_mode=request.actor_mode,
            understood_as="Executar capacidade compatível do Dr. Iago pelo gate Super-Iago.",
            answer=str(legacy.get("text") or "O Dr. Iago não retornou texto."),
            data=legacy,
            sources=list(dict.fromkeys(sources)),
            warnings=["Capacidade executada pelo adapter de compatibilidade durante a migração."],
        )

    result = await search_procurements(procurement, today=today)
    window = (
        f" entre {result.start_date:%d/%m/%Y} e {result.end_date:%d/%m/%Y}"
        if result.start_date and result.end_date
        else ""
    )
    answer = (
        f"Encontrei {result.returned} contratação(ões) nesta página para "
        f"'{result.query}'{window}. Há {result.total} resultado(s) compatível(is) "
        "no recorte oficial analisado."
    )
    actions = []
    if any(item.sequencial_compra for item in result.results):
        actions.append("Abrir detalhes, itens, edital e atas de registro de preços")
    if not result.complete:
        actions.append("Buscar todas as páginas restantes")
    return NaturalLanguageResponse(
        intent="search_procurements",
        actor_mode=request.actor_mode,
        understood_as=(
            f"Buscar '{procurement.query}', modalidades {procurement.modality_codes}, "
            f"status {procurement.status}, UASG {procurement.uasg or 'qualquer'}"
        ),
        answer=answer,
        data=result.model_dump(mode="json"),
        sources=["https://pncp.gov.br/app/editais", "https://pncp.gov.br/api/consulta"],
        warnings=result.warnings,
        suggested_actions=actions,
    )
