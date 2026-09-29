from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.services.planning_documents import planning_markdown, planning_schema, wizard_state


def make_session(document_type: str, answers: dict[str, str]):
    now = datetime.now(UTC)
    return SimpleNamespace(
        id=uuid4(),
        document_type=document_type,
        title=f"Documento {document_type.upper()}",
        actor_mode="orgao_publico",
        answers_json=answers,
        is_complete=False,
        created_at=now,
        updated_at=now,
    )


def test_dfd_has_eight_required_information_groups() -> None:
    schema = planning_schema("dfd")
    assert len(schema.fields) == 8
    assert all(field.required for field in schema.fields)
    assert schema.fields[-1].key == "responsaveis"


def test_etp_has_thirteen_elements_and_five_minimum_elements() -> None:
    schema = planning_schema("etp")
    required = [field.key for field in schema.fields if field.required]
    assert len(schema.fields) == 13
    assert required == [
        "necessidade",
        "estimativa_quantidades",
        "estimativa_valor",
        "parcelamento",
        "conclusao_viabilidade",
    ]


def test_wizard_asks_every_element_and_never_marks_partial_etp_complete() -> None:
    session = make_session("etp", {"necessidade": "Problema demonstrado."})
    state = wizard_state(session)
    assert state.is_complete is False
    assert state.next_field == "requisitos"
    assert state.progress_percent == 8


def test_complete_etp_renders_all_thirteen_sections() -> None:
    schema = planning_schema("etp")
    answers = {field.key: f"Resposta declarada para {field.title}." for field in schema.fields}
    session = make_session("etp", answers)
    markdown = planning_markdown(session)
    assert wizard_state(session).is_complete is True
    assert "## 13. Conclusão sobre a viabilidade" in markdown
    assert "MINUTA - REVISÃO HUMANA OBRIGATÓRIA" in markdown


def test_incomplete_document_cannot_be_finalized() -> None:
    with pytest.raises(ValueError, match="campos sem resposta"):
        planning_markdown(make_session("dfd", {}))
