import base64
from collections.abc import Awaitable, Callable

from app.connectors.speech import LocalSpeechClient
from app.schemas import (
    AudioConversationResponse,
    NaturalLanguageRequest,
    NaturalLanguageResponse,
)
from app.services.natural_language import answer_natural_language


Answerer = Callable[[NaturalLanguageRequest], Awaitable[NaturalLanguageResponse]]


async def handle_audio_message(
    audio: bytes,
    *,
    media_type: str,
    actor_mode: str,
    sender_id: str,
    channel: str = "whatsapp",
    speech_client: LocalSpeechClient | None = None,
    answerer: Answerer = answer_natural_language,
) -> AudioConversationResponse:
    if not audio:
        raise ValueError("Áudio vazio.")
    speech = speech_client or LocalSpeechClient()
    transcription = await speech.transcribe(audio, media_type)
    transcript = str(transcription.get("text") or "").strip()
    if not transcript:
        raise RuntimeError("Whisper local não reconheceu fala no áudio.")
    answer = await answerer(
        NaturalLanguageRequest(
            message=transcript,
            actor_mode=actor_mode,
            channel=channel,
            sender_id=sender_id,
        )
    )
    synthesized = await speech.synthesize(answer.answer, output_format="ogg")
    return AudioConversationResponse(
        transcript=transcript,
        transcription_engine=str(transcription.get("engine") or "openai-whisper-local"),
        answer=answer,
        audio_base64=base64.b64encode(synthesized.content).decode("ascii"),
        audio_media_type=synthesized.media_type,
        synthesis_engine=synthesized.engine,
    )
