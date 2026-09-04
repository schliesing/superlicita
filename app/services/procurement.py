import asyncio
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import httpx

from app.connectors.pncp import PNCPClient
from app.schemas import (
    PNCPNotice,
    PNCPProcurementBundle,
    ProcurementSearchRequest,
    ProcurementSearchResponse,
)
from app.services.business_days import business_day_window
from app.services.pncp_search import normalize_text, parse_pncp_datetime


BRASILIA = ZoneInfo("America/Sao_Paulo")
SEARCH_STOPWORDS = {
    "a",
    "as",
    "da",
    "das",
    "de",
    "do",
    "dos",
    "e",
    "em",
    "material",
    "materiais",
    "o",
    "os",
    "para",
    "servico",
    "servicos",
    "tabela",
}


def _matches_request(notice: PNCPNotice, request: ProcurementSearchRequest) -> bool:
    if notice.modalidade_codigo not in request.modality_codes:
        return False
    if request.uasg and notice.uasg != request.uasg:
        return False
    searchable = normalize_text(f"{notice.objeto} {notice.informacao_complementar or ''}")
    if request.procurement_kind == "servico" and not any(
        marker in searchable
        for marker in ("servico", "prestacao", "execucao", "empresa especializada")
    ):
        return False
    if request.procurement_kind == "material" and not any(
        marker in searchable
        for marker in ("aquisicao", "fornecimento", "material", "produto")
    ):
        return False
    terms = [
        term
        for term in normalize_text(request.query).split()
        if len(term) > 2 and term not in SEARCH_STOPWORDS and not term.isdigit()
    ]
    if not terms:
        return True
    return any(term in searchable for term in terms)


async def _enrich_notice(client: PNCPClient, notice: PNCPNotice) -> PNCPNotice:
    if notice.valor_estimado is not None:
        return notice
    if not notice.orgao_cnpj or notice.ano_compra is None or notice.sequencial_compra is None:
        return notice
    items = await client.procurement_items(
        notice.orgao_cnpj, notice.ano_compra, notice.sequencial_compra
    )
    totals = [item.get("valorTotal") for item in items if item.get("valorTotal") is not None]
    if totals:
        notice.valor_estimado = float(sum(totals))
    return notice


async def search_procurements(
    request: ProcurementSearchRequest,
    *,
    today: date | None = None,
    client: PNCPClient | None = None,
) -> ProcurementSearchResponse:
    client = client or PNCPClient()
    search_date = today or datetime.now(BRASILIA).date()
    start_date: date | None = None
    end_date: date | None = None
    warnings: list[str] = []
    if request.next_business_days:
        start_date, end_date = business_day_window(
            search_date, request.next_business_days, set(request.local_holidays)
        )
        warnings.append(
            "Janela de dias úteis considera fins de semana, feriados nacionais, "
            "fechamentos do serviço público federal e os feriados locais informados."
        )

    notices: list[PNCPNotice] = []
    source_total = 0
    source_complete = False
    source_label = "índice público"
    source_name = "PNCP - índice público com fallback na API oficial"
    portal_used = False

    try:
        portal_page = request.page if not request.all_pages else 1
        notices, source_total = await client.portal_search(
            request.query,
            status=request.status,
            modality_codes=request.modality_codes,
            uasg=request.uasg,
            page=portal_page,
            page_size=request.page_size,
        )
        if request.all_pages and source_total > len(notices):
            last_page = min(
                (source_total + request.page_size - 1) // request.page_size,
                (request.max_records + request.page_size - 1) // request.page_size,
            )
            semaphore = asyncio.Semaphore(4)

            async def fetch_portal_page(page: int) -> list[PNCPNotice]:
                async with semaphore:
                    batch, _ = await client.portal_search(
                        request.query,
                        status=request.status,
                        modality_codes=request.modality_codes,
                        uasg=request.uasg,
                        page=page,
                        page_size=request.page_size,
                    )
                    return batch

            batches = await asyncio.gather(
                *(fetch_portal_page(page) for page in range(2, last_page + 1)),
                return_exceptions=True,
            )
            for page, batch in zip(range(2, last_page + 1), batches, strict=True):
                if isinstance(batch, BaseException):
                    warnings.append(
                        f"Página {page} do índice público falhou: {type(batch).__name__}."
                    )
                else:
                    notices.extend(batch)
        portal_used = True
        source_complete = (
            len(notices) >= source_total
            if request.all_pages
            else request.page * request.page_size >= source_total
        )
    except (httpx.HTTPError, ValueError) as exc:
        warnings.append(
            f"Índice público do PNCP indisponível ({type(exc).__name__}); "
            "usada a API oficial de Consultas."
        )

    if not portal_used:
        if request.status == "recebendo_proposta":
            source_start = search_date
            source_end = end_date or (search_date + timedelta(days=60))
            search_method = client.search_by_proposal
            source_label = "propostas abertas"
        else:
            if request.year is not None:
                source_start = date(request.year, 1, 1)
                source_end = date(request.year, 12, 31)
                if request.year == search_date.year:
                    source_end = search_date
            else:
                source_start = search_date - timedelta(days=90)
                source_end = search_date
            search_method = client.search_by_publication
            source_label = "publicações"

        pages_per_modality = request.page
        if request.all_pages:
            requested_pages = (
                request.max_records + request.page_size * len(request.modality_codes) - 1
            ) // (request.page_size * len(request.modality_codes))
            pages_per_modality = max(pages_per_modality, requested_pages)
        pages_per_modality = min(max(pages_per_modality, 1), 20)
        semaphore = asyncio.Semaphore(3)

        async def fetch_modality(modality: int):
            async with semaphore:
                return await search_method(
                    source_start,
                    source_end,
                    modality,
                    administrative_unit_code=request.uasg,
                    pages=pages_per_modality,
                    page_size=request.page_size,
                )

        batches = await asyncio.gather(
            *(fetch_modality(modality) for modality in request.modality_codes),
            return_exceptions=True,
        )
        source_complete = True
        successful_modalities = 0
        first_error: BaseException | None = None
        for modality, batch in zip(request.modality_codes, batches, strict=True):
            if isinstance(batch, BaseException):
                first_error = first_error or batch
                source_complete = False
                warnings.append(
                    f"Modalidade {modality} falhou na API oficial: {type(batch).__name__}."
                )
                continue
            successful_modalities += 1
            items, modality_total, modality_complete = batch
            notices.extend(items)
            source_total += modality_total
            source_complete = source_complete and modality_complete
        if successful_modalities == 0 and first_error is not None:
            raise first_error

    unique: dict[str, PNCPNotice] = {}
    for notice in notices:
        key = notice.numero_controle_pncp or (
            f"{notice.orgao}|{notice.objeto}|{notice.data_publicacao}"
        )
        unique[key] = notice
    notices = list(unique.values())
    fetched = len(notices)
    if start_date and end_date:
        filtered: list[PNCPNotice] = []
        for notice in notices:
            closing = parse_pncp_datetime(notice.data_encerramento)
            if closing and start_date <= closing.date() <= end_date:
                filtered.append(notice)
        notices = filtered
    if request.year is not None:
        notices = [notice for notice in notices if notice.ano_compra == request.year]
    notices = [notice for notice in notices if _matches_request(notice, request)]
    notices.sort(key=lambda notice: notice.data_encerramento or "9999")
    total = source_total if portal_used else len(notices)

    start_index = 0 if portal_used or request.all_pages else (request.page - 1) * request.page_size
    limit = request.max_records if request.all_pages else request.page_size
    notices = notices[start_index : start_index + limit]

    if request.enrich and notices:
        semaphore = asyncio.Semaphore(6)

        async def enrich(item: PNCPNotice) -> PNCPNotice:
            async with semaphore:
                try:
                    return await _enrich_notice(client, item)
                except Exception as exc:
                    warnings.append(
                        f"Valor de {item.numero_controle_pncp} não pôde ser enriquecido: "
                        f"{type(exc).__name__}."
                    )
                    return item

        notices = list(await asyncio.gather(*(enrich(item) for item in notices)))

    complete = source_complete and start_index + len(notices) >= total
    if not complete:
        warnings.append(
            f"PNCP informou {source_total} registro(s) no recorte de {source_label}; "
            f"{fetched} foram lidos antes do filtro. Amplie a paginação para cobertura integral."
        )
    return ProcurementSearchResponse(
        searched_at=datetime.now(BRASILIA),
        source=source_name,
        query=request.query,
        actor_mode=request.actor_mode,
        procurement_kind=request.procurement_kind,
        modality_codes=request.modality_codes,
        status=request.status,
        start_date=start_date,
        end_date=end_date,
        business_days=request.next_business_days,
        year=request.year,
        total=total,
        source_total=source_total,
        returned=len(notices),
        page=request.page,
        page_size=request.page_size,
        fetched=fetched,
        complete=complete,
        results=notices,
        warnings=warnings,
    )


async def procurement_bundle(
    cnpj: str, year: int, sequence: int, *, client: PNCPClient | None = None
) -> PNCPProcurementBundle:
    client = client or PNCPClient()
    normalized_cnpj = "".join(character for character in cnpj if character.isdigit())
    if len(normalized_cnpj) != 14:
        raise ValueError("CNPJ do órgão deve conter 14 dígitos.")
    query = f"{normalized_cnpj}-1-{sequence:06d}/{year}"
    results, _ = await client.portal_search(
        query, status="todos", modality_codes=list(range(1, 20)), page_size=10
    )
    notice = next(
        (
            item
            for item in results
            if item.orgao_cnpj == normalized_cnpj
            and item.ano_compra == year
            and item.sequencial_compra == sequence
        ),
        None,
    )
    if notice is None:
        notice = PNCPNotice(
            numero_controle_pncp=query,
            objeto="Objeto não recuperado no índice do PNCP",
            orgao="Órgão não recuperado no índice do PNCP",
            orgao_cnpj=normalized_cnpj,
            ano_compra=year,
            sequencial_compra=sequence,
            link_pncp=f"https://pncp.gov.br/app/editais/{normalized_cnpj}/{year}/{sequence}",
            raw={},
        )

    parts = await asyncio.gather(
        client.procurement_items(normalized_cnpj, year, sequence),
        client.procurement_documents(normalized_cnpj, year, sequence),
        client.price_records(normalized_cnpj, year, sequence),
        return_exceptions=True,
    )
    warnings: list[str] = []
    values: list = []
    for label, part in zip(("itens", "documentos", "atas"), parts, strict=True):
        if isinstance(part, BaseException):
            warnings.append(f"Não foi possível consultar {label}: {type(part).__name__}.")
            values.append([])
        else:
            values.append(part)
    items, documents, price_records = values
    if notice.valor_estimado is None:
        totals = [item.get("valorTotal") for item in items if item.get("valorTotal") is not None]
        if totals:
            notice.valor_estimado = float(sum(totals))
    return PNCPProcurementBundle(
        notice=notice,
        items=items,
        documents=documents,
        price_records=price_records,
        warnings=warnings,
    )
