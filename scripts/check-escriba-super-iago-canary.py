#!/usr/bin/env python3
"""Valida a ponte Escriba do Super-Iago sem persistir arquivos ou segredos."""

from __future__ import annotations

import argparse
import io
import json
import sys

import fitz
import httpx
from docx import Document


def _pdf(text: str) -> bytes:
    document = fitz.open()
    page = document.new_page(width=595, height=842)
    page.insert_text((72, 100), text, fontsize=18)
    payload = document.tobytes()
    document.close()
    return payload


def _docx(text: str) -> bytes:
    document = Document()
    document.add_paragraph(text)
    stream = io.BytesIO()
    document.save(stream)
    return stream.getvalue()


def _scanned_pdf(text: str) -> bytes:
    source = fitz.open()
    page = source.new_page(width=595, height=842)
    page.insert_text((72, 160), text, fontsize=28)
    pixmap = page.get_pixmap(dpi=160, alpha=False)
    scanned = fitz.open()
    scanned_page = scanned.new_page(width=page.rect.width, height=page.rect.height)
    scanned_page.insert_image(scanned_page.rect, pixmap=pixmap)
    payload = scanned.tobytes()
    scanned.close()
    source.close()
    return payload


def _post_tool(
    client: httpx.Client,
    token: str,
    tool_id: str,
    filename: str,
    payload: bytes,
    content_type: str,
    data: dict[str, str] | None = None,
) -> httpx.Response:
    response = client.post(
        f"/internal/super-iago/pdf-tools/{tool_id}",
        headers={"X-Super-Iago-Token": token},
        files={"fileInput": (filename, payload, content_type)},
        data=data or {},
    )
    response.raise_for_status()
    return response


def verify(base_url: str, token: str, timeout: float = 180.0) -> dict[str, bool]:
    if not token or "\n" in token or "\r" in token:
        raise ValueError("token deve conter exatamente uma linha nao vazia")

    results: dict[str, bool] = {}
    with httpx.Client(base_url=base_url.rstrip("/"), timeout=timeout) as client:
        health = client.get("/health")
        health.raise_for_status()
        results["health"] = True

        rejected = client.get("/internal/super-iago/pdf-tools")
        results["invalid_token_rejected"] = rejected.status_code == 401
        if not results["invalid_token_rejected"]:
            raise RuntimeError("catalogo aceitou chamada sem token")

        catalog = client.get(
            "/internal/super-iago/pdf-tools",
            headers={"X-Super-Iago-Token": token},
        )
        catalog.raise_for_status()
        results["catalog"] = int(catalog.json().get("total", 0)) > 0
        if not results["catalog"]:
            raise RuntimeError("catalogo interno vazio")

        source_pdf = _pdf("CARVAO VEGETAL")
        rotated = _post_tool(
            client,
            token,
            "general/rotate-pdf",
            "entrada.pdf",
            source_pdf,
            "application/pdf",
            {"rotation": "90"},
        )
        rotated_document = fitz.open(stream=rotated.content, filetype="pdf")
        results["rotate_pdf"] = rotated_document[0].rotation == 90
        rotated_document.close()

        converted_pdf = _post_tool(
            client,
            token,
            "convert/file/pdf",
            "material.docx",
            _docx("MATERIAL DE LIMPEZA"),
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
        pdf_document = fitz.open(stream=converted_pdf.content, filetype="pdf")
        pdf_text = "\n".join(page.get_text() for page in pdf_document).upper()
        pdf_document.close()
        results["word_to_pdf"] = "MATERIAL DE LIMPEZA" in pdf_text

        converted_word = _post_tool(
            client,
            token,
            "convert/pdf/word",
            "carvao.pdf",
            source_pdf,
            "application/pdf",
        )
        word_document = Document(io.BytesIO(converted_word.content))
        word_text = "\n".join(paragraph.text for paragraph in word_document.paragraphs).upper()
        results["pdf_to_word"] = "CARVAO VEGETAL" in word_text

        ocr = _post_tool(
            client,
            token,
            "misc/ocr-pdf",
            "scan.pdf",
            _scanned_pdf("OFICIO LOCAL"),
            "application/pdf",
            {"languages": "por"},
        )
        ocr_document = fitz.open(stream=ocr.content, filetype="pdf")
        ocr_text = "\n".join(page.get_text() for page in ocr_document).upper()
        ocr_document.close()
        results["ocr"] = "OFICIO" in ocr_text and "LOCAL" in ocr_text

    failed = sorted(key for key, passed in results.items() if not passed)
    if failed:
        raise RuntimeError(f"checks falharam: {', '.join(failed)}")
    return results


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--timeout", type=float, default=180.0)
    args = parser.parse_args()
    token = sys.stdin.read()
    if token.endswith("\n"):
        token = token[:-1]
    results = verify(args.base_url, token, timeout=args.timeout)
    print(json.dumps(results, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
