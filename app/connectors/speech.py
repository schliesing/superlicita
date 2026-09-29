from dataclasses import dataclass

import httpx

from app.config import get_settings


@dataclass(frozen=True)
class SynthesizedAudio:
    content: bytes
    media_type: str
    engine: str | None = None


class LocalSpeechClient:
    def __init__(self, base_url: str | None = None, timeout: float = 180.0) -> None:
        self.base_url = (base_url or get_settings().tts_local_url).rstrip("/")
        self.timeout = timeout

    async def health(self) -> dict:
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.get(f"{self.base_url}/health")
            response.raise_for_status()
            return response.json()

    async def transcribe(self, audio: bytes, media_type: str) -> dict:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/transcribe",
                content=audio,
                headers={"Content-Type": media_type, "Accept-Encoding": "identity"},
            )
            response.raise_for_status()
            return response.json()

    async def synthesize(
        self,
        text: str,
        *,
        language: str = "pt-BR",
        gender: str = "m",
        output_format: str = "ogg",
    ) -> SynthesizedAudio:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/synthesize",
                json={
                    "text": text,
                    "lang": language,
                    "gender": gender,
                    "format": output_format,
                },
                headers={"Accept-Encoding": "identity"},
            )
            response.raise_for_status()
            return SynthesizedAudio(
                content=response.content,
                media_type=response.headers.get("content-type", f"audio/{output_format}"),
                engine=response.headers.get("x-tts-engine"),
            )
