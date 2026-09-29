from typing import Any

import httpx

from app.config import get_settings
from app.schemas import DriagoMessageRequest


class DriagoCompatibilityClient:
    def __init__(self, timeout: float = 180.0) -> None:
        self.base_url = get_settings().driago_url.rstrip("/")
        self.timeout = timeout

    async def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(f"{self.base_url}{path}", json=payload)
            response.raise_for_status()
            return response.json()

    async def person_dossier(self, name: str) -> dict[str, Any]:
        return await self._post("/agent/person-dossier", {"name": name})

    async def message(self, request: DriagoMessageRequest) -> dict[str, Any]:
        return await self._post("/agent/message", request.model_dump())

    async def health(self) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(f"{self.base_url}/health")
            response.raise_for_status()
            return response.json()
