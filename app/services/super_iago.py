from app.schemas import (
    SuperIagoCapability,
    SuperIagoProfile,
    SuperIagoRouteDecision,
    SuperIagoRouteRequest,
)


def capability_catalog() -> list[SuperIagoCapability]:
    return [
        SuperIagoCapability(
            id="pesquisar_licitacoes",
            name="Pesquisar licitações",
            provider="superlicita",
            actor_modes=["empresa", "orgao_publico"],
            status="ready",
            human_approval_required=False,
            description="Pesquisa PNCP com filtros, ranking, origem e estado temporal.",
            operations=["buscar", "filtrar", "ordenar", "explicar_ranking"],
        ),
        SuperIagoCapability(
            id="monitorar_licitacoes",
            name="Monitorar licitações",
            provider="superlicita",
            actor_modes=["empresa", "orgao_publico"],
            status="ready",
            human_approval_required=False,
            description="Cria e executa monitores de oportunidades com histórico.",
            operations=["criar_monitor", "ligar", "desligar", "executar", "listar_resultados"],
        ),
        SuperIagoCapability(
            id="pesquisar_legislacao",
            name="Pesquisar legislação",
            provider="superlicita-governo",
            actor_modes=["empresa", "orgao_publico"],
            status="ready",
            human_approval_required=False,
            description="Consulta fontes oficiais e preserva vigência, versão e localização.",
            operations=["buscar_norma", "verificar_vigencia", "buscar_jurisprudencia"],
        ),
        SuperIagoCapability(
            id="produzir_documentos",
            name="Produzir documentos",
            provider="escriba",
            actor_modes=["empresa", "orgao_publico"],
            status="ready",
            human_approval_required=False,
            description="Gera minutas revisáveis pelo motor documental canônico do Escriba.",
            operations=["listar_tipos", "analisar_molde", "gerar", "acompanhar", "baixar"],
        ),
        SuperIagoCapability(
            id="ferramentas_pdf",
            name="Executar ferramentas PDF e Word",
            provider="escriba",
            actor_modes=["empresa", "orgao_publico"],
            status="ready",
            human_approval_required=False,
            description="Usa o catálogo do Escriba para converter, organizar, extrair e aplicar OCR.",
            operations=[
                "pdf_para_word",
                "word_para_pdf",
                "ocr",
                "unir",
                "dividir",
                "organizar",
                "comprimir",
            ],
        ),
        SuperIagoCapability(
            id="memoria_rag",
            name="Consultar acervo e histórico",
            provider="superlicita-rag",
            actor_modes=["empresa", "orgao_publico"],
            status="ready",
            human_approval_required=False,
            description="Indexa e recupera processos, documentos e trabalhos anteriores.",
            operations=["registrar_trabalho", "buscar_historico"],
        ),
        SuperIagoCapability(
            id="crm_twenty",
            name="Consultar CRM Twenty",
            provider="twenty",
            actor_modes=["empresa", "orgao_publico"],
            status="ready",
            human_approval_required=False,
            description="Sincroniza organizações, contatos e atividades quando o Twenty estiver ligado.",
            operations=["consultar_crm", "sincronizar_crm"],
        ),
        SuperIagoCapability(
            id="navegar_portais",
            name="Navegar portais governamentais",
            provider="browser-stack",
            actor_modes=["empresa", "orgao_publico"],
            status="ready",
            human_approval_required=False,
            description="Navega portais sem API suficiente com fallbacks controlados.",
            operations=[
                "agent_reach",
                "browser_use",
                "cloakbrowser",
                "browser_harness",
                "playwright",
                "agent_browser",
            ],
        ),
    ]


def super_iago_profile() -> SuperIagoProfile:
    return SuperIagoProfile(
        name="Super-Iago",
        role="Gate de execução auditável do Superlicita",
        primary_channel="WhatsApp via wa-gateway",
        web_channel="Painel Superlicita",
        actor_modes=["empresa", "orgao_publico"],
        browser_order=[
            "agent-reach",
            "browser-use",
            "cloakbrowser",
            "browser-harness",
            "playwright",
        ],
        capabilities=capability_catalog(),
    )


def route_super_iago_request(request: SuperIagoRouteRequest) -> SuperIagoRouteDecision:
    capability = next(
        (item for item in capability_catalog() if item.id == request.capability_id),
        None,
    )
    if capability is None:
        raise ValueError("Capacidade desconhecida.")
    if request.actor_mode not in capability.actor_modes:
        raise ValueError("Capacidade indisponível para o modo informado.")
    if request.operation not in capability.operations:
        raise ValueError("Operação desconhecida para a capacidade informada.")

    state = capability.status
    if capability.id == "navegar_portais" and request.operation == "agent_browser":
        state = "quarantine"
    if state == "ready" and capability.human_approval_required and not request.approval_ref:
        state = "approval_required"

    return SuperIagoRouteDecision(
        capability_id=capability.id,
        operation=request.operation,
        provider=capability.provider,
        actor_mode=request.actor_mode,
        channel=request.channel,
        state=state,
        can_execute=state == "ready",
        approval_ref=request.approval_ref,
    )
