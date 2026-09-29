from app.schemas import ResearchProvider


RESEARCH_RULES = [
    "Começar pela API oficial especializada e registrar URL, parâmetros e horário da consulta.",
    "Usar PNCP para oportunidades e contratos; Portal da Transparência para sanções, contratos e despesas.",
    "Em dossiê empresarial, cruzar cadastro e quadro societário antes de consultar sanções pelo CNPJ.",
    "Usar busca web apenas para descobrir pistas; confirmar fatos relevantes em fonte oficial primária.",
    "Tratar ScrapeCreators como enriquecimento público complementar, nunca como prova jurídica ou cadastral.",
    "Abrir navegador apenas quando a API não cobrir a consulta ou falhar de forma comprovada.",
    "Não inferir CPF, identidade, sanção ou vínculo societário a partir de nome, rede social ou coincidência textual.",
    "Preservar economia: API gratuita e SearXNG primeiro; consumo medido somente quando trouxer ganho necessário.",
]


def research_provider_catalog() -> list[ResearchProvider]:
    return [
        ResearchProvider(
            id="pncp-api",
            name="PNCP API de Consulta",
            endpoint="https://pncp.gov.br/api/consulta",
            execution="integrated",
            evidence_role="primary",
            cost_policy="gratuito_sem_chave",
            use_for=["licitações", "contratos", "atas", "itens", "documentos"],
        ),
        ResearchProvider(
            id="portal-transparencia",
            name="Portal da Transparência API de Dados",
            endpoint="https://api.portaldatransparencia.gov.br/api-de-dados",
            credential_envs=["PORTAL_TRANSPARENCIA_KEY", "PORTAL_TRANSPARENCIA_TOKEN"],
            execution="integrated",
            evidence_role="primary",
            cost_policy="gratuito_com_chave",
            use_for=["CEIS", "CNEP", "CEPIM", "acordos de leniência", "contratos", "despesas"],
        ),
        ResearchProvider(
            id="searxng",
            name="SearXNG local",
            endpoint="http://host.docker.internal:8888/search",
            execution="integrated",
            evidence_role="discovery",
            cost_policy="local_sem_credito",
            use_for=["descoberta de páginas", "busca ampla na web"],
            never_use_as=["prova jurídica", "prova cadastral"],
        ),
        ResearchProvider(
            id="minimax-search",
            name="MiniMax Search",
            endpoint="https://api.minimax.io/v1/coding_plan/search",
            credential_envs=["MINIMAX_API_KEY"],
            execution="integrated",
            evidence_role="discovery",
            cost_policy="plano_assinado_fallback_do_searxng",
            use_for=["busca web quando o SearXNG não retornar resultados"],
            never_use_as=["prova jurídica sem confirmação oficial"],
        ),
        ResearchProvider(
            id="scrapecreators",
            name="ScrapeCreators",
            endpoint="https://api.scrapecreators.com/v1",
            credential_envs=["SCRAPECREATORS_API_KEY"],
            execution="integrated",
            evidence_role="corroboration",
            cost_policy="creditos_nao_consultar_sem_orcamento",
            use_for=["presença digital", "perfis sociais públicos", "bibliotecas de anúncios"],
            never_use_as=["identificação civil", "sanção", "vínculo societário"],
        ),
    ]


def research_instructions() -> str:
    providers = research_provider_catalog()
    provider_lines = [
        f"- {item.name}: {item.evidence_role}; usar para {', '.join(item.use_for)}."
        for item in providers
        if item.execution == "integrated"
    ]
    return "\n".join(
        ["POLÍTICA OPERACIONAL DE PESQUISA:"]
        + [f"- {rule}" for rule in RESEARCH_RULES]
        + ["PROVEDORES JÁ INTEGRADOS:"]
        + provider_lines
    )
