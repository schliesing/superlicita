import asyncio

from app.connectors.speech import SynthesizedAudio
from app.schemas import NaturalLanguageResponse
from app.services.audio_conversation import handle_audio_message


class FakeSpeechClient:
    async def transcribe(self, audio: bytes, media_type: str) -> dict:
        assert audio == b"audio-real"
        assert media_type == "audio/ogg"
        return {
            "text": "Busque pregão de limpeza",
            "language": "pt",
            "engine": "openai-whisper-local",
        }

    async def synthesize(self, text: str, **kwargs) -> SynthesizedAudio:
        assert text == "Resultado pronto."
        assert kwargs["output_format"] == "ogg"
        return SynthesizedAudio(b"resposta-em-ogg", "audio/ogg", "piper-razo")


async def fake_answerer(request):
    assert request.message == "Busque pregão de limpeza"
    assert request.actor_mode == "empresa"
    assert request.channel == "whatsapp"
    return NaturalLanguageResponse(
        intent="search_procurements",
        actor_mode="empresa",
        understood_as="Buscar pregão de limpeza.",
        answer="Resultado pronto.",
    )


def test_audio_message_transcribes_executes_and_replies_with_audio() -> None:
    result = asyncio.run(
        handle_audio_message(
            b"audio-real",
            media_type="audio/ogg",
            actor_mode="empresa",
            sender_id="5511999999999",
            speech_client=FakeSpeechClient(),
            answerer=fake_answerer,
        )
    )
    assert result.transcript == "Busque pregão de limpeza"
    assert result.answer.intent == "search_procurements"
    assert result.audio_media_type == "audio/ogg"
    assert result.synthesis_engine == "piper-razo"
