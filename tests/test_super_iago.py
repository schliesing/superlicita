import pytest

from app.schemas import SuperIagoRouteRequest
from app.services.super_iago import route_super_iago_request, super_iago_profile


def test_super_iago_is_gate_for_both_actor_modes():
    profile = super_iago_profile()
    assert profile.name == "Super-Iago"
    assert profile.actor_modes == ["empresa", "orgao_publico"]
    assert profile.primary_channel == "WhatsApp via wa-gateway"
    assert profile.browser_order == [
        "agent-reach",
        "browser-use",
        "cloakbrowser",
        "browser-harness",
        "playwright",
    ]


def test_capabilities_are_truthful_about_integration_state():
    capabilities = {item.id: item for item in super_iago_profile().capabilities}
    assert capabilities["pesquisar_licitacoes"].status == "ready"
    assert capabilities["produzir_documentos"].provider == "escriba"
    assert capabilities["produzir_documentos"].status == "ready"
    assert capabilities["pesquisar_legislacao"].status == "ready"
    assert capabilities["memoria_rag"].status == "ready"
    assert capabilities["crm_twenty"].status == "ready"
    assert capabilities["ferramentas_pdf"].operations[:2] == [
        "pdf_para_word",
        "word_para_pdf",
    ]
    assert capabilities["navegar_portais"].status == "ready"
    assert capabilities["navegar_portais"].operations == [
        "agent_reach",
        "browser_use",
        "cloakbrowser",
        "browser_harness",
        "playwright",
        "agent_browser",
    ]


def test_whatsapp_request_routes_only_ready_capability():
    decision = route_super_iago_request(
        SuperIagoRouteRequest(
            actor_mode="empresa",
            channel="whatsapp",
            capability_id="pesquisar_licitacoes",
            operation="buscar",
        )
    )
    assert decision.can_execute is True
    assert decision.provider == "superlicita"
    assert decision.state == "ready"


def test_ready_document_route_and_quarantined_agent_browser():
    document = route_super_iago_request(
        SuperIagoRouteRequest(
            actor_mode="orgao_publico",
            channel="whatsapp",
            capability_id="produzir_documentos",
            operation="gerar",
        )
    )
    browser = route_super_iago_request(
        SuperIagoRouteRequest(
            actor_mode="empresa",
            channel="web",
            capability_id="navegar_portais",
            operation="agent_browser",
        )
    )
    assert document.can_execute is True
    assert document.state == "ready"
    assert browser.can_execute is False
    assert browser.state == "quarantine"


def test_unknown_operation_is_rejected():
    with pytest.raises(ValueError, match="Operação desconhecida"):
        route_super_iago_request(
            SuperIagoRouteRequest(
                actor_mode="empresa",
                channel="internal_api",
                capability_id="pesquisar_licitacoes",
                operation="assinar",
            )
        )
