import pytest
from datetime import datetime, timezone

from app.schemas import IntegrationProbe, SuperIagoRouteRequest
from app.services.super_iago import route_super_iago_request, super_iago_profile


def ready_integrations():
    checked_at = datetime.now(timezone.utc)
    return {
        name: IntegrationProbe(status="ready", detail="ok", checked_at=checked_at)
        for name in (
            "pncp",
            "driago",
            "escriba",
            "twenty",
            "whatsapp",
            "research",
            "scrapecreators",
            "speech",
        )
    }


def test_super_iago_is_gate_for_both_actor_modes():
    profile = super_iago_profile(ready_integrations())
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
    capabilities = {
        item.id: item for item in super_iago_profile(ready_integrations()).capabilities
    }
    assert capabilities["pesquisar_licitacoes"].status == "ready"
    assert capabilities["produzir_documentos"].provider == "superlicita"
    assert capabilities["produzir_documentos"].status == "ready"
    assert capabilities["pesquisar_legislacao"].status == "ready"
    assert capabilities["dossie_empresa"].status == "ready"
    assert capabilities["pesquisar_pessoa"].status == "ready"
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


def test_profile_teaches_source_roles_without_exposing_secret_values():
    profile = super_iago_profile(ready_integrations())
    providers = {item.id: item for item in profile.research_providers}
    assert providers["portal-transparencia"].execution == "integrated"
    assert providers["portal-transparencia"].evidence_role == "primary"
    assert "apify" not in providers
    assert "virustotal" not in providers
    assert "browser-use-cloud" not in providers
    assert providers["scrapecreators"].execution == "integrated"
    assert providers["scrapecreators"].never_use_as == [
        "identificação civil",
        "sanção",
        "vínculo societário",
    ]
    assert any("API oficial" in rule for rule in profile.research_rules)
    serialized = profile.model_dump_json()
    assert "cofrekey" not in serialized
    assert "PORTAL_TRANSPARENCIA_KEY" in serialized


def test_whatsapp_request_routes_only_ready_capability():
    decision = route_super_iago_request(
        SuperIagoRouteRequest(
            actor_mode="empresa",
            channel="whatsapp",
            capability_id="pesquisar_licitacoes",
            operation="buscar",
        ),
        ready_integrations(),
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
        ),
        ready_integrations(),
    )
    browser = route_super_iago_request(
        SuperIagoRouteRequest(
            actor_mode="empresa",
            channel="web",
            capability_id="navegar_portais",
            operation="agent_browser",
        ),
        ready_integrations(),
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
            ),
            ready_integrations(),
        )


def test_existing_connectors_fail_closed_as_unavailable_without_runtime_probes():
    profile = super_iago_profile()
    capabilities = {item.id: item for item in profile.capabilities}
    assert capabilities["pesquisar_licitacoes"].status == "unavailable"
    assert capabilities["ferramentas_pdf"].status == "unavailable"
    assert capabilities["crm_twenty"].status == "unavailable"
    assert capabilities["navegar_portais"].status == "unavailable"


def test_capabilities_use_their_actual_runtime_dependency():
    integrations = ready_integrations()
    integrations["driago"] = IntegrationProbe(
        status="unavailable", detail="ConnectError", checked_at=datetime.now(timezone.utc)
    )
    capabilities = {item.id: item for item in super_iago_profile(integrations).capabilities}
    assert capabilities["crm_twenty"].status == "ready"
    assert capabilities["memoria_rag"].status == "ready"
    assert capabilities["navegar_portais"].status == "unavailable"

    integrations = ready_integrations()
    integrations["twenty"] = IntegrationProbe(
        status="unavailable", detail="ConnectError", checked_at=datetime.now(timezone.utc)
    )
    capabilities = {item.id: item for item in super_iago_profile(integrations).capabilities}
    assert capabilities["crm_twenty"].status == "unavailable"
    assert capabilities["navegar_portais"].status == "ready"


def test_unavailable_integration_blocks_route():
    integrations = ready_integrations()
    integrations["escriba"] = IntegrationProbe(
        status="unavailable", detail="ConnectError", checked_at=datetime.now(timezone.utc)
    )
    decision = route_super_iago_request(
        SuperIagoRouteRequest(
            actor_mode="empresa",
            channel="web",
            capability_id="ferramentas_pdf",
            operation="ocr",
        ),
        integrations,
    )
    assert decision.can_execute is False
    assert decision.state == "unavailable"
