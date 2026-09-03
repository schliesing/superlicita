import asyncio
import json
import os
from dataclasses import dataclass

from openai_codex import Codex, Sandbox

from app.config import get_settings


@dataclass(frozen=True)
class CodexResult:
    content: dict
    thread_id: str | None


class CodexUnavailable(RuntimeError):
    pass


def _extract_json(text: str) -> dict:
    stripped = text.strip()
    if stripped.startswith("```"):
        stripped = stripped.split("\n", 1)[1].rsplit("```", 1)[0]
    start = stripped.find("{")
    end = stripped.rfind("}")
    if start < 0 or end < start:
        raise ValueError("O Codex não retornou JSON estruturado.")
    return json.loads(stripped[start : end + 1])


def _run_sync(prompt: str) -> CodexResult:
    settings = get_settings()
    os.environ["CODEX_HOME"] = str(settings.codex_home)
    try:
        with Codex() as codex:
            thread = codex.thread_start(model=settings.codex_model, sandbox=Sandbox.read_only)
            result = thread.run(prompt)
            thread_id = getattr(thread, "id", None) or getattr(result, "thread_id", None)
            return CodexResult(content=_extract_json(result.final_response), thread_id=thread_id)
    except Exception as exc:
        raise CodexUnavailable(
            "Falha ao executar o Codex. Confirme o login OAuth com `make codex-status`."
        ) from exc


async def run_codex(prompt: str) -> CodexResult:
    timeout = get_settings().codex_timeout_seconds
    return await asyncio.wait_for(asyncio.to_thread(_run_sync, prompt), timeout=timeout)

