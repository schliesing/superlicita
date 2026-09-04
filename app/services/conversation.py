from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.schemas import NaturalLanguageRequest, NaturalLanguageResponse
from app.services.natural_language import answer_natural_language, normalize_command
from app.services.planning_documents import (
    finalize_planning_artifact,
    planning_schema,
    wizard_state,
)
from app.services.procurement import procurement_bundle

if TYPE_CHECKING:
    from app.models import Artifact, ConversationState, PlanningSession


@dataclass(frozen=True)
class RemoteAttachment:
    title: str
    url: str
    media_type: str | None = None


@dataclass
class ConversationTurn:
    response: NaturalLanguageResponse
    artifact: Artifact | None = None
    attachments: list[RemoteAttachment] = field(default_factory=list)


def _conversation(db: Session, request: NaturalLanguageRequest) -> ConversationState:
    from app.models import ConversationState

    settings = get_settings()
    conversation = db.scalar(
        select(ConversationState).where(
            ConversationState.tenant_id == settings.default_tenant_id,
            ConversationState.channel == request.channel,
            ConversationState.sender_id == request.sender_id,
        )
    )
    if conversation is None:
        conversation = ConversationState(
            tenant_id=settings.default_tenant_id,
            channel=request.channel,
            sender_id=request.sender_id,
            actor_mode=request.actor_mode,
            state_json={},
        )
        db.add(conversation)
        db.flush()
    conversation.actor_mode = request.actor_mode
    return conversation


def _planning_type(command: str) -> str | None:
    normalized = normalize_command(command)
    creation_verbs = ("elabor", "crie", "criar", "monte", "montar", "preciso", "faca")
    if not any(verb in normalized for verb in creation_verbs):
        return None
    if re.search(r"\bdfd\b|documento de formalizacao da demanda", normalized):
        return "dfd"
    if re.search(r"\betp\b|estudo tecnico preliminar", normalized):
        return "etp"
    return None


def _planning_title(command: str, document_type: str) -> str:
    match = re.search(
        r"(?:\bdfd\b|\betp\b|documento de formaliza[cç][aã]o da demanda|"
        r"estudo t[eé]cnico preliminar)\s*(?:para|de|sobre)?\s*(.+)$",
        command.strip(),
        flags=re.IGNORECASE,
    )
    subject = match.group(1).strip(" .") if match else "nova contratação"
    if not subject:
        subject = "nova contratação"
    return f"{document_type.upper()}: {subject[:440]}"


def _planning_response(
    request: NaturalLanguageRequest,
    session: PlanningSession,
    *,
    started: bool,
) -> NaturalLanguageResponse:
    state = wizard_state(session)
    schema = planning_schema(session.document_type)
    completed = len(state.answers)
    prefix = (
        f"Iniciei o {schema.name}. Vou fazer uma pergunta por vez."
        if started
        else f"Resposta registrada. Avançamos para {completed} de {len(schema.fields)} seções."
    )
    return NaturalLanguageResponse(
        intent="planning_wizard",
        actor_mode=request.actor_mode,
        understood_as=f"Elaborar {schema.name} em modo guiado.",
        answer=f"{prefix}\n\n{state.next_question}",
        data=state.model_dump(mode="json"),
        sources=[
            "https://www.planalto.gov.br/ccivil_03/_ato2019-2022/2021/lei/l14133.htm",
            "https://www.gov.br/compras/pt-br/acesso-a-informacao/legislacao/",
        ],
        suggested_actions=["Responder a pergunta atual", "Cancelar este documento"],
    )


def _procurement_references(response: NaturalLanguageResponse) -> list[dict[str, Any]]:
    references: list[dict[str, Any]] = []
    for item in response.data.get("results", []):
        cnpj = "".join(character for character in str(item.get("orgao_cnpj") or "") if character.isdigit())
        year = item.get("ano_compra")
        sequence = item.get("sequencial_compra")
        if len(cnpj) == 14 and isinstance(year, int) and isinstance(sequence, int):
            references.append(
                {
                    "cnpj": cnpj,
                    "year": year,
                    "sequence": sequence,
                    "object": str(item.get("objeto") or "Licitação PNCP"),
                }
            )
    return references[:20]


def _wants_procurement_files(command: str, state: dict[str, Any]) -> bool:
    if not state.get("last_procurements"):
        return False
    normalized = normalize_command(command)
    affirmative = normalized in {"sim", "pode", "pode sim", "quero", "mande", "envie"}
    explicit = "ata" in normalized and any(
        verb in normalized for verb in ("baix", "mand", "envi", "quero", "peg")
    )
    return affirmative or explicit


def _crm_command(command: str) -> bool:
    normalized = normalize_command(command)
    return "twenty" in normalized or "crm" in normalized


def _history_command(command: str) -> bool:
    normalized = normalize_command(command)
    procurement_terms = ("licitacao", "pregao", "dispensa", "concorrencia", "pncp", "uasg")
    history_terms = ("historico de trabalho", "trabalhos anteriores", "acervo", "memoria interna")
    return any(term in normalized for term in history_terms) and not any(
        term in normalized for term in procurement_terms
    )


async def _procurement_files_turn(
    request: NaturalLanguageRequest,
    references: list[dict[str, Any]],
) -> ConversationTurn:
    attachments: list[RemoteAttachment] = []
    warnings: list[str] = []
    bundles: list[dict[str, Any]] = []
    for reference in references[:5]:
        bundle = await procurement_bundle(
            reference["cnpj"], reference["year"], reference["sequence"]
        )
        bundles.append(bundle.model_dump(mode="json"))
        candidates = [
            RemoteAttachment(item.title, item.url, item.media_type)
            for record in bundle.price_records
            for item in record.attachments
        ]
        candidates.extend(
            RemoteAttachment(item.title, item.url, item.media_type)
            for item in bundle.documents
            if "ata" in normalize_command(item.title)
        )
        attachments.extend(candidates)
        warnings.extend(bundle.warnings)
    unique = list({item.url: item for item in attachments if item.url.startswith("https://")}.values())
    if unique:
        answer = f"Localizei {len(unique)} arquivo(s) de ata no PNCP e preparei o envio."
    else:
        answer = "Consultei os detalhes no PNCP, mas não encontrei ata publicada nesses processos."
    return ConversationTurn(
        response=NaturalLanguageResponse(
            intent="procurement_attachments",
            actor_mode=request.actor_mode,
            understood_as="Baixar e enviar atas das licitações encontradas na conversa.",
            answer=answer,
            data={"bundles": bundles, "attachments": [item.__dict__ for item in unique]},
            sources=[item.url for item in unique],
            warnings=list(dict.fromkeys(warnings)),
        ),
        attachments=unique[:12],
    )


async def answer_contextual_command(
    db: Session,
    request: NaturalLanguageRequest,
) -> ConversationTurn:
    from app.models import PlanningSession

    conversation = _conversation(db, request)
    state = dict(conversation.state_json or {})
    normalized = normalize_command(request.message)

    if state.get("active_kind") == "planning":
        if normalized in {"cancelar", "cancela", "cancelar documento", "parar"}:
            conversation.state_json = {}
            db.commit()
            return ConversationTurn(
                NaturalLanguageResponse(
                    intent="planning_cancelled",
                    actor_mode=request.actor_mode,
                    understood_as="Cancelar documento em elaboração.",
                    answer="Documento cancelado. O histórico anterior foi preservado no banco.",
                )
            )
        session = db.get(PlanningSession, UUID(str(state["planning_session_id"])))
        if session is not None:
            current = wizard_state(session)
            if current.next_field:
                answer = request.message.strip()
                current_field = next(
                    field
                    for field in planning_schema(session.document_type).fields
                    if field.key == current.next_field
                )
                if normalize_command(answer) in {"pular", "nao sei", "depois"}:
                    if current_field.required:
                        return ConversationTurn(
                            NaturalLanguageResponse(
                                intent="planning_wizard",
                                actor_mode=request.actor_mode,
                                understood_as="Completar informação obrigatória do documento.",
                                answer=(
                                    "Essa informação é obrigatória para um documento utilizável. "
                                    f"{current.next_question}"
                                ),
                                data=current.model_dump(mode="json"),
                            )
                        )
                    answer = "Não se aplica, conforme informado pelo demandante."
                answers = dict(session.answers_json or {})
                answers[current.next_field] = answer
                session.answers_json = answers
            updated = wizard_state(session)
            if updated.is_complete:
                artifact = finalize_planning_artifact(db, session, ["md", "docx", "pdf"])
                warnings: list[str] = []
                if get_settings().twenty_write_enabled:
                    try:
                        from app.connectors.twenty import TwentyClient

                        await TwentyClient().register_document(
                            name=session.title,
                            document_type=session.document_type,
                            artifact_id=str(artifact.id),
                            account_reference=request.sender_id,
                        )
                    except Exception as exc:
                        warnings.append(
                            "Documento gerado, mas o registro no Twenty falhou: "
                            f"{type(exc).__name__}."
                        )
                conversation.state_json = {
                    "last_artifact_id": str(artifact.id),
                    "last_intent": "planning_complete",
                }
                db.commit()
                return ConversationTurn(
                    response=NaturalLanguageResponse(
                        intent="planning_complete",
                        actor_mode=request.actor_mode,
                        understood_as=f"Concluir {session.document_type.upper()} guiado.",
                        answer=(
                            f"{session.document_type.upper()} concluído em {len(updated.answers)} seções. "
                            "Gerei Markdown, Word e PDF para revisão humana."
                        ),
                        data={
                            "artifact_id": str(artifact.id),
                            "files": artifact.output_keys,
                            "status": artifact.status.value,
                        },
                        suggested_actions=["Revisar o Word", "Aprovar e assinar o documento"],
                        warnings=warnings,
                    ),
                    artifact=artifact,
                )
            db.commit()
            return ConversationTurn(_planning_response(request, session, started=False))
        conversation.state_json = {}

    document_type = _planning_type(request.message)
    if document_type:
        session = PlanningSession(
            tenant_id=get_settings().default_tenant_id,
            document_type=document_type,
            actor_mode="orgao_publico",
            title=_planning_title(request.message, document_type),
            answers_json={},
        )
        db.add(session)
        db.flush()
        conversation.state_json = {
            "active_kind": "planning",
            "planning_session_id": str(session.id),
        }
        db.commit()
        return ConversationTurn(_planning_response(request, session, started=True))

    if _wants_procurement_files(request.message, state):
        turn = await _procurement_files_turn(request, list(state["last_procurements"]))
        conversation.state_json = {
            **state,
            "last_intent": turn.response.intent,
        }
        db.commit()
        return turn

    if _crm_command(request.message):
        from app.connectors.twenty import TwentyClient

        records = await TwentyClient().search(request.message)
        labels: list[str] = []
        for item in records[:10]:
            record = item["record"]
            name = record.get("name") or record.get("title") or record.get("id")
            if isinstance(name, dict):
                name = " ".join(
                    str(name.get(key) or "") for key in ("firstName", "lastName")
                ).strip()
            labels.append(f"{item['object']}: {name}")
        answer = (
            "Encontrei no Twenty:\n- " + "\n- ".join(labels)
            if labels
            else "Não encontrei registro correspondente no Twenty."
        )
        response = NaturalLanguageResponse(
            intent="crm_search",
            actor_mode=request.actor_mode,
            understood_as="Consultar empresas, contatos, oportunidades e documentos no Twenty.",
            answer=answer,
            data={"results": records, "total": len(records)},
            suggested_actions=["Abrir o cadastro no CRM", "Buscar trabalhos no acervo RAG"],
        )
        conversation.state_json = {"last_intent": response.intent}
        db.commit()
        return ConversationTurn(response)

    if _history_command(request.message):
        from app.services.rag import hybrid_search

        hits = hybrid_search(db, request.message, top_k=10)
        answer = (
            f"Encontrei {len(hits)} trecho(s) no acervo de trabalhos anteriores."
            if hits
            else "Não encontrei conteúdo correspondente no acervo indexado."
        )
        response = NaturalLanguageResponse(
            intent="history_search",
            actor_mode=request.actor_mode,
            understood_as="Pesquisar trabalhos anteriores no RAG privado.",
            answer=answer,
            data={"results": [item.model_dump(mode="json") for item in hits]},
            suggested_actions=["Resumir os trechos", "Usar como referência em novo documento"],
        )
        conversation.state_json = {"last_intent": response.intent}
        db.commit()
        return ConversationTurn(response)

    response = await answer_natural_language(request)
    references = _procurement_references(response)
    conversation.state_json = {
        "last_intent": response.intent,
        "last_procurements": references,
        "last_suggested_actions": response.suggested_actions,
    }
    db.commit()
    return ConversationTurn(response)
