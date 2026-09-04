from __future__ import annotations

import importlib.util
from pathlib import Path

import fitz
from docx import Document


SCRIPT = Path(__file__).parents[1] / "scripts" / "check-escriba-super-iago-canary.py"
RUNNER = Path(__file__).parents[1] / "scripts" / "run-escriba-super-iago-canary.sh"
SPEC = importlib.util.spec_from_file_location("escriba_canary", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def test_canary_fixtures_are_real_documents() -> None:
    pdf = fitz.open(stream=MODULE._pdf("CARVAO VEGETAL"), filetype="pdf")
    assert "CARVAO VEGETAL" in pdf[0].get_text()
    pdf.close()

    word = Document(MODULE.io.BytesIO(MODULE._docx("MATERIAL DE LIMPEZA")))
    assert word.paragraphs[0].text == "MATERIAL DE LIMPEZA"

    scan = fitz.open(stream=MODULE._scanned_pdf("OFICIO LOCAL"), filetype="pdf")
    assert scan.page_count == 1
    scan.close()


def test_canary_refuses_invalid_token_before_network() -> None:
    try:
        MODULE.verify("http://127.0.0.1:1", "")
    except ValueError as error:
        assert "uma linha" in str(error)
    else:
        raise AssertionError("token vazio aceito")


def test_runner_forces_local_engine_only_on_loopback() -> None:
    source = RUNNER.read_text(encoding="utf-8")
    assert "ESCRIBA_PDF_ENGINE=local" in source
    assert '--publish "127.0.0.1:$CANARY_PORT:8090"' in source
