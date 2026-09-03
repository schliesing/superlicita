from __future__ import annotations

import re
import subprocess
import tempfile
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

from docx import Document as DocxDocument
from openpyxl import load_workbook
from pypdf import PdfReader

from app.config import get_settings


@dataclass(frozen=True)
class ExtractedPage:
    number: int
    text: str


@dataclass(frozen=True)
class ExtractedDocument:
    pages: list[ExtractedPage]
    metadata: dict


class ExtractionError(ValueError):
    pass


def _clean(text: str) -> str:
    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_pdf(data: bytes) -> ExtractedDocument:
    settings = get_settings()
    try:
        reader = PdfReader(BytesIO(data), strict=False)
    except Exception as exc:
        raise ExtractionError(f"PDF inválido ou corrompido: {exc}") from exc
    if reader.is_encrypted:
        raise ExtractionError("PDF protegido por senha; forneça uma cópia desbloqueada.")
    if len(reader.pages) > settings.max_pdf_pages:
        raise ExtractionError(f"PDF excede o limite de {settings.max_pdf_pages} páginas.")

    pages = [ExtractedPage(index + 1, _clean(page.extract_text() or "")) for index, page in enumerate(reader.pages)]
    sparse = len(pages) > 0 and sum(len(page.text) for page in pages) / len(pages) < 80
    if sparse:
        pages = _ocr_pdf(data)
    metadata = dict(reader.metadata or {})
    metadata["ocr_used"] = sparse
    return ExtractedDocument(pages=pages, metadata=metadata)


def _ocr_pdf(data: bytes) -> list[ExtractedPage]:
    with tempfile.TemporaryDirectory(prefix="licitacore-ocr-") as tmp:
        input_path = Path(tmp) / "input.pdf"
        output_path = Path(tmp) / "output.pdf"
        input_path.write_bytes(data)
        process = subprocess.run(
            ["ocrmypdf", "--skip-text", "--language", "por", str(input_path), str(output_path)],
            capture_output=True,
            text=True,
            timeout=900,
            check=False,
        )
        if process.returncode != 0:
            raise ExtractionError(
                "O PDF parece ser digitalizado e o OCR não conseguiu processá-lo. "
                "Verifique a qualidade ou instale o pacote ocrmypdf."
            )
        reader = PdfReader(output_path)
        return [
            ExtractedPage(index + 1, _clean(page.extract_text() or ""))
            for index, page in enumerate(reader.pages)
        ]


def extract_docx(data: bytes) -> ExtractedDocument:
    document = DocxDocument(BytesIO(data))
    paragraphs = [_clean(paragraph.text) for paragraph in document.paragraphs if paragraph.text.strip()]
    for table in document.tables:
        for row in table.rows:
            paragraphs.append(" | ".join(_clean(cell.text) for cell in row.cells))
    return ExtractedDocument([ExtractedPage(1, "\n\n".join(paragraphs))], {})


def extract_xlsx(data: bytes) -> ExtractedDocument:
    workbook = load_workbook(BytesIO(data), read_only=True, data_only=False)
    pages: list[ExtractedPage] = []
    for index, sheet in enumerate(workbook.worksheets, start=1):
        lines = [f"PLANILHA: {sheet.title}"]
        for row in sheet.iter_rows(values_only=True):
            if any(value is not None for value in row):
                lines.append(" | ".join("" if value is None else str(value) for value in row))
        pages.append(ExtractedPage(index, _clean("\n".join(lines))))
    return ExtractedDocument(pages, {"sheet_count": len(pages)})


def extract_text(data: bytes, media_type: str) -> ExtractedDocument:
    text = data.decode("utf-8", errors="replace")
    if media_type == "text/html":
        from bs4 import BeautifulSoup

        text = BeautifulSoup(text, "html.parser").get_text("\n")
    return ExtractedDocument([ExtractedPage(1, _clean(text))], {})


def extract_document(data: bytes, media_type: str) -> ExtractedDocument:
    if media_type == "application/pdf":
        return extract_pdf(data)
    if media_type.endswith("wordprocessingml.document"):
        return extract_docx(data)
    if media_type.endswith("spreadsheetml.sheet"):
        return extract_xlsx(data)
    if media_type in {"text/plain", "text/markdown", "text/html"}:
        return extract_text(data, media_type)
    raise ExtractionError(f"Formato não suportado: {media_type}")
