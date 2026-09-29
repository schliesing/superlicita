import re
from dataclasses import dataclass
from pathlib import Path

import httpx

from app.config import get_settings


@dataclass(frozen=True)
class EscribaToolResult:
    content: bytes
    media_type: str
    filename: str


class EscribaClient:
    def __init__(
        self,
        base_url: str | None = None,
        token: str | None = None,
        timeout: float = 180.0,
    ) -> None:
        settings = get_settings()
        self.base_url = (base_url or settings.escriba_url).rstrip("/")
        self.token = token or settings.escriba_service_token
        self.timeout = timeout
        if not self.token:
            raise RuntimeError("ESCRIBA_SERVICE_TOKEN não configurado.")

    @property
    def headers(self) -> dict[str, str]:
        return {"X-Super-Iago-Token": self.token or ""}

    async def catalog(self) -> dict:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(
                f"{self.base_url}/internal/super-iago/pdf-tools",
                headers=self.headers,
            )
            response.raise_for_status()
            return response.json()

    async def execute(
        self,
        tool_id: str,
        files: list[tuple[str, str, bytes, str]],
        params: dict[str, str] | None = None,
    ) -> EscribaToolResult:
        if not re.fullmatch(r"[a-z0-9_-]+(?:/[a-z0-9_-]+)+", tool_id):
            raise ValueError("Identificador de ferramenta do Escriba inválido.")
        multipart = [
            (field, (Path(filename).name, content, media_type))
            for field, filename, content, media_type in files
        ]
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.base_url}/internal/super-iago/pdf-tools/{tool_id}",
                files=multipart,
                data=params or {},
                headers=self.headers,
            )
            response.raise_for_status()
            disposition = response.headers.get("content-disposition", "")
            match = re.search(r'filename="?([^";]+)', disposition)
            filename = Path(match.group(1)).name if match else "resultado.bin"
            return EscribaToolResult(
                content=response.content,
                media_type=response.headers.get(
                    "content-type", "application/octet-stream"
                ),
                filename=filename,
            )
