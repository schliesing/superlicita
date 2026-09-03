from __future__ import annotations

import re
import subprocess
from pathlib import Path
from uuid import UUID

from docx import Document
from docx.shared import Cm, Pt
from pypdf import PdfReader
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from app.config import get_settings


def _plain(text: str) -> str:
    return re.sub(r"[*_`#]", "", text).strip()


def render_markdown_to_docx(title: str, markdown: str, path: Path) -> None:
    document = Document()
    section = document.sections[0]
    section.top_margin = section.bottom_margin = Cm(2.3)
    section.left_margin = section.right_margin = Cm(2.5)
    normal = document.styles["Normal"]
    normal.font.name = "Arial"
    normal.font.size = Pt(11)
    document.add_heading(title, 0)
    warning = document.add_paragraph()
    warning_run = warning.add_run("MINUTA - REVISÃO HUMANA OBRIGATÓRIA")
    warning_run.bold = True
    for block in markdown.split("\n\n"):
        block = block.strip()
        if not block:
            continue
        if block.startswith("### "):
            document.add_heading(_plain(block), level=3)
        elif block.startswith("## "):
            document.add_heading(_plain(block), level=2)
        elif block.startswith("# "):
            document.add_heading(_plain(block), level=1)
        elif all(line.lstrip().startswith(("- ", "* ")) for line in block.splitlines()):
            for line in block.splitlines():
                document.add_paragraph(_plain(line[2:]), style="List Bullet")
        else:
            document.add_paragraph(_plain(block))
    document.save(path)


def render_markdown_to_pdf(title: str, markdown: str, path: Path) -> None:
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="BodyPT", parent=styles["BodyText"], fontName="Helvetica", fontSize=10, leading=15, alignment=TA_JUSTIFY, spaceAfter=8))
    styles.add(ParagraphStyle(name="TitlePT", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=18, leading=23, alignment=TA_CENTER, spaceAfter=20))
    styles.add(ParagraphStyle(name="H2PT", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=13, leading=17, spaceBefore=12, spaceAfter=7))
    story = [
        Paragraph(_plain(title), styles["TitlePT"]),
        Paragraph("MINUTA - REVISÃO HUMANA OBRIGATÓRIA", styles["H2PT"]),
        Spacer(1, 0.3 * cm),
    ]
    for block in markdown.split("\n\n"):
        block = block.strip()
        if not block:
            continue
        style = styles["H2PT"] if block.startswith("#") else styles["BodyPT"]
        safe = _plain(block).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        story.append(Paragraph(safe.replace("\n", "<br/>"), style))
    doc = SimpleDocTemplate(str(path), pagesize=A4, rightMargin=2.3 * cm, leftMargin=2.3 * cm, topMargin=2.2 * cm, bottomMargin=2.2 * cm, title=title)
    doc.build(story)
    reader = PdfReader(path)
    if not reader.pages:
        raise ValueError("PDF gerado sem páginas.")
    check_dir = path.parent / f".{path.stem}-render"
    check_dir.mkdir(exist_ok=True)
    process = subprocess.run(["pdftoppm", "-png", "-r", "110", str(path), str(check_dir / "page")], capture_output=True, timeout=180, check=False)
    if process.returncode != 0 or not list(check_dir.glob("page-*.png")):
        raise ValueError("Falha na validação visual automatizada do PDF.")


def render_artifact(artifact_id: UUID, title: str, markdown: str, formats: list[str]) -> dict[str, Path]:
    target = get_settings().output_dir / str(artifact_id)
    target.mkdir(parents=True, exist_ok=True)
    outputs: dict[str, Path] = {}
    if "md" in formats:
        path = target / "documento.md"
        path.write_text(f"# {title}\n\n{markdown}\n", encoding="utf-8")
        outputs["md"] = path
    if "docx" in formats:
        path = target / "documento.docx"
        render_markdown_to_docx(title, markdown, path)
        outputs["docx"] = path
    if "pdf" in formats:
        path = target / "documento.pdf"
        render_markdown_to_pdf(title, markdown, path)
        outputs["pdf"] = path
    return outputs
