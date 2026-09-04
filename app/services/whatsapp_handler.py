from __future__ import annotations

import base64
import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any
from urllib.parse import unquote, urlparse

import httpx

from app.connectors.escriba import EscribaClient
from app.connectors.whatsapp import WhatsAppGatewayClient
from app.schemas import NaturalLanguageRequest, NaturalLanguageResponse, WhatsAppInbound
from app.services.audio_conversation import handle_audio_message
from app.services.natural_language import answer_natural_language, normalize_command
from app.storage import get_storage

if TYPE_CHECKING:
    from app.services.conversation import ConversationTurn, RemoteAttachment


Answerer = Callable[[NaturalLanguageRequest], Awaitable[NaturalLanguageResponse]]


@dataclass(frozen=True)
class DocumentToolPlan:
    tool_id: str
    params: dict[str, str]
    description: str


def infer_document_tool(command: str, filename: str) -> DocumentToolPlan:
    text = normalize_command(command)
    extension = Path(filename).suffix.lower()
    if "ocr" in text or "pesquisavel" in text:
        return DocumentToolPlan("misc/ocr-pdf", {}, "aplicar OCR ao PDF")
    if "comprim" in text or "reduz" in text:
        return DocumentToolPlan("misc/compress-pdf", {}, "comprimir o PDF")
    if "girar" in text or "rotacion" in text:
        angle_match = re.search(r"\b(90|180|270)\b", text)
        return DocumentToolPlan(
            "general/rotate-pdf",
            {"rotation": angle_match.group(1) if angle_match else "90"},
            "girar o PDF",
        )
    if "numer" in text and "pagina" in text:
        return DocumentToolPlan("misc/add-page-numbers", {}, "numerar as páginas")
    if "word" in text or "docx" in text or (extension == ".pdf" and "pdf" not in text):
        return DocumentToolPlan("convert/pdf/word", {}, "converter o PDF para Word editável")
    if "imagem" in text or "png" in text or "jpg" in text:
        return DocumentToolPlan("convert/pdf/img", {}, "converter o PDF para imagem")
    return DocumentToolPlan("convert/file/pdf", {}, "converter o arquivo para PDF")


def _currency(value: Any) -> str:
    if value is None:
        return "não informado"
    number = float(value)
    formatted = f"{number:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
    return f"R$ {formatted}"


def _date_time(value: Any) -> str:
    if not value:
        return "não informada"
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return parsed.strftime("%d/%m/%Y %H:%M")
    except ValueError:
        return str(value)


def _chunks(blocks: list[str], limit: int = 4000) -> list[str]:
    messages: list[str] = []
    current = ""
    for block in blocks:
        candidate = f"{current}\n\n{block}".strip()
        if current and len(candidate) > limit:
            messages.append(current)
            current = block
        else:
            current = candidate
        while len(current) > limit:
            messages.append(current[:limit])
            current = current[limit:]
    if current:
        messages.append(current)
    return messages


def format_whatsapp_response(response: NaturalLanguageResponse) -> list[str]:
    blocks = [response.answer]
    if response.intent == "search_procurements":
        for index, item in enumerate(response.data.get("results", []), start=1):
            blocks.append(
                "\n".join(
                    [
                        f"{index}. {item.get('objeto') or 'Objeto não informado'}",
                        f"Órgão: {item.get('orgao') or 'não informado'}",
                        f"UASG: {item.get('uasg') or 'não informada'}",
                        f"Modalidade: {item.get('modalidade') or 'não informada'}",
                        f"Valor estimado: {_currency(item.get('valor_estimado'))}",
                        f"Sessão/encerramento: {_date_time(item.get('data_encerramento'))}",
                        f"PNCP: {item.get('link_pncp') or 'link não informado'}",
                    ]
                )
            )
    elif response.sources:
        blocks.append("Fontes:\n" + "\n".join(response.sources))
    if response.suggested_actions:
        blocks.append("Posso também:\n- " + "\n- ".join(response.suggested_actions))
    if response.warnings:
        blocks.append("Avisos:\n- " + "\n- ".join(response.warnings))
    return _chunks(blocks)


def _attachment_filename(attachment: RemoteAttachment, media_type: str) -> str:
    path_suffix = Path(unquote(urlparse(attachment.url).path)).suffix.lower()
    suffix = path_suffix if 1 < len(path_suffix) <= 8 else ""
    if not suffix:
        suffix = {
            "application/pdf": ".pdf",
            "application/zip": ".zip",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
        }.get(media_type.split(";", 1)[0].lower(), ".bin")
    stem = re.sub(r"[^0-9A-Za-zÀ-ÿ._ -]+", "_", attachment.title).strip(" ._")
    if not stem:
        stem = "arquivo-pncp"
    if Path(stem).suffix.lower() == suffix:
        return stem[:240]
    return f"{stem[: 240 - len(suffix)]}{suffix}"


async def _send_turn_media(
    turn: ConversationTurn,
    *,
    client: WhatsAppGatewayClient,
    inbound: WhatsAppInbound,
) -> list[dict]:
    sent: list[dict] = []
    message = inbound.message
    if turn.artifact is not None:
        storage = get_storage()
        media_types = {
            "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "pdf": "application/pdf",
        }
        for format_name in ("docx", "pdf"):
            key = turn.artifact.output_keys.get(format_name)
            if not key:
                continue
            sent.append(
                await client.send_media(
                    agent=inbound.agent,
                    to=message.from_,
                    content=storage.get_bytes(key),
                    media_type=media_types[format_name],
                    kind="document",
                    filename=Path(key).name,
                    caption=f"{turn.artifact.title}. Minuta para revisão humana.",
                    reply_to_id=message.id,
                )
            )
    if turn.attachments:
        failures = 0
        async with httpx.AsyncClient(timeout=60.0, follow_redirects=True) as remote:
            for attachment in turn.attachments:
                try:
                    response = await remote.get(attachment.url)
                    response.raise_for_status()
                    if len(response.content) > 25 * 1024 * 1024:
                        failures += 1
                        continue
                    media_type = attachment.media_type or response.headers.get(
                        "content-type", "application/octet-stream"
                    )
                    sent.append(
                        await client.send_media(
                            agent=inbound.agent,
                            to=message.from_,
                            content=response.content,
                            media_type=media_type,
                            kind="document",
                            filename=_attachment_filename(attachment, media_type),
                            caption=f"PNCP: {attachment.title}",
                            reply_to_id=message.id,
                        )
                    )
                except httpx.HTTPError:
                    failures += 1
        if failures:
            sent.append(
                await client.send_text(
                    agent=inbound.agent,
                    to=message.from_,
                    text=f"{failures} arquivo(s) do PNCP não puderam ser baixados agora.",
                    reply_to_id=message.id,
                )
            )
    return sent


async def process_whatsapp_inbound(
    inbound: WhatsAppInbound,
    *,
    gateway: WhatsAppGatewayClient | None = None,
    escriba: EscribaClient | None = None,
    answerer: Answerer = answer_natural_language,
) -> dict[str, Any]:
    client = gateway or WhatsAppGatewayClient()
    message = inbound.message
    if message.type == "document" and message.media:
        content, downloaded_type = await client.download_media(message.media.id)
        filename = message.media.filename or "arquivo.pdf"
        plan = infer_document_tool(message.media.caption or "", filename)
        document_client = escriba or EscribaClient()
        result = await document_client.execute(
            plan.tool_id,
            [
                (
                    "fileInput",
                    filename,
                    content,
                    message.media.mime or downloaded_type,
                )
            ],
            plan.params,
        )
        await client.send_media(
            agent=inbound.agent,
            to=message.from_,
            content=result.content,
            media_type=result.media_type,
            kind="document",
            filename=result.filename,
            caption=f"Super-Iago: {plan.description}.",
            reply_to_id=message.id,
        )
        return {"ok": True, "intent": plan.tool_id, "messages_sent": 1}
    turn: ConversationTurn | None = None

    async def route_request(request: NaturalLanguageRequest) -> NaturalLanguageResponse:
        nonlocal turn
        if answerer is not answer_natural_language:
            return await answerer(request)
        from app.db import SessionLocal
        from app.services.conversation import answer_contextual_command

        with SessionLocal() as db:
            turn = await answer_contextual_command(db, request)
            return turn.response

    if message.type == "audio" and message.media:
        audio, media_type = await client.download_media(message.media.id)
        audio_result = await handle_audio_message(
            audio,
            media_type=message.media.mime or media_type,
            actor_mode=inbound.actor_mode,
            sender_id=message.from_,
            speech_client=None,
            answerer=route_request,
        )
        response = audio_result.answer
        audio_reply = base64.b64decode(audio_result.audio_base64)
    else:
        text = (message.text or (message.media.caption if message.media else "") or "").strip()
        if not text:
            raise ValueError("Mensagem sem texto ou áudio reconhecível.")
        response = await route_request(
            NaturalLanguageRequest(
                message=text,
                actor_mode=inbound.actor_mode,
                channel="whatsapp",
                sender_id=message.from_,
            )
        )
        audio_reply = None

    sent = []
    for text_part in format_whatsapp_response(response):
        sent.append(
            await client.send_text(
                agent=inbound.agent,
                to=message.from_,
                text=text_part,
                reply_to_id=message.id,
            )
        )
    if audio_reply is not None:
        sent.append(
            await client.send_media(
                agent=inbound.agent,
                to=message.from_,
                content=audio_reply,
                media_type="audio/ogg",
                kind="audio",
                filename="super-iago-resposta.ogg",
                reply_to_id=message.id,
            )
        )
    if turn is not None:
        sent.extend(await _send_turn_media(turn, client=client, inbound=inbound))
    return {"ok": True, "intent": response.intent, "messages_sent": len(sent)}
