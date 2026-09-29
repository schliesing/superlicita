import httpx

from app.config import get_settings


class WhatsAppGatewayClient:
    def __init__(
        self,
        base_url: str | None = None,
        secret: str | None = None,
        timeout: float = 60.0,
    ) -> None:
        settings = get_settings()
        self.base_url = (base_url or settings.wa_gateway_url).rstrip("/")
        self.secret = secret or settings.internal_service_token
        self.timeout = timeout
        if not self.secret:
            raise RuntimeError("INTERNAL_SERVICE_TOKEN não configurado para o WhatsApp.")

    @property
    def headers(self) -> dict[str, str]:
        return {"X-Hub-Agent-Secret": self.secret or ""}

    async def health(self) -> dict:
        async with httpx.AsyncClient(timeout=min(self.timeout, 10.0)) as client:
            response = await client.get(f"{self.base_url}/health")
            response.raise_for_status()
            return response.json()

    async def download_media(self, media_id: str) -> tuple[bytes, str]:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.get(
                f"{self.base_url}/media/{media_id}", headers=self.headers
            )
            response.raise_for_status()
            return response.content, response.headers.get(
                "content-type", "application/octet-stream"
            )

    async def send_text(
        self,
        *,
        agent: str,
        to: str,
        text: str,
        reply_to_id: str | None = None,
    ) -> dict:
        payload = {"agent": agent, "to": to, "text": text}
        if reply_to_id:
            payload["replyToId"] = reply_to_id
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/send", json=payload, headers=self.headers
            )
            response.raise_for_status()
            return response.json()

    async def send_media(
        self,
        *,
        agent: str,
        to: str,
        content: bytes,
        media_type: str,
        kind: str,
        filename: str,
        caption: str | None = None,
        reply_to_id: str | None = None,
    ) -> dict:
        headers = {
            **self.headers,
            "X-Agent": agent,
            "X-To": to,
            "X-Media-Kind": kind,
            "X-Filename": filename,
            "Content-Type": media_type,
        }
        if caption:
            headers["X-Caption"] = caption
        if reply_to_id:
            headers["X-Reply-To-Id"] = reply_to_id
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/send/media", content=content, headers=headers
            )
            response.raise_for_status()
            return response.json()
