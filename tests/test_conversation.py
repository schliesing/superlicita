from app.services.conversation import (
    RemoteAttachment,
    _planning_title,
    _planning_type,
    _wants_procurement_files,
)
from app.services.whatsapp_handler import _attachment_filename


def test_recognizes_dfd_and_etp_creation_commands() -> None:
    assert _planning_type("Iago, elabore um DFD para material de limpeza") == "dfd"
    assert _planning_type("Preciso de um ETP de compra de carvão vegetal") == "etp"
    assert _planning_type("O que é um ETP?") is None


def test_planning_title_keeps_subject() -> None:
    assert _planning_title("Elabore um ETP para compra de carvão vegetal", "etp") == (
        "ETP: compra de carvão vegetal"
    )


def test_affirmative_follow_up_uses_last_procurement() -> None:
    state = {"last_procurements": [{"cnpj": "00394502000144", "year": 2025, "sequence": 7}]}
    assert _wants_procurement_files("Sim", state) is True
    assert _wants_procurement_files("Baixe as atas", state) is True
    assert _wants_procurement_files("Sim", {}) is False


def test_attachment_filename_is_safe_and_typed() -> None:
    attachment = RemoteAttachment(
        title="Ata de Registro: item 1",
        url="https://pncp.gov.br/arquivo/123",
        media_type="application/pdf",
    )
    assert _attachment_filename(attachment, "application/pdf") == (
        "Ata de Registro_ item 1.pdf"
    )
