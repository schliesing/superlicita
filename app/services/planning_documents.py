from uuid import uuid4
from typing import TYPE_CHECKING, Any

from app.schemas import PlanningField, PlanningSchema, PlanningWizardState

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

    from app.models import Artifact, PlanningSession


DFD_FIELDS = [
    PlanningField(
        key="justificativa_necessidade",
        title="Justificativa da necessidade",
        question="Qual problema público ou necessidade concreta precisa ser atendido e por quê?",
        required=True,
        legal_reference="Decreto 10.947/2022, art. 8º, I",
    ),
    PlanningField(
        key="descricao_objeto",
        title="Descrição sucinta do objeto",
        question="Descreva de forma sucinta o objeto pretendido, sem indicar marca indevidamente.",
        required=True,
        legal_reference="Decreto 10.947/2022, art. 8º, II",
    ),
    PlanningField(
        key="quant_estimada",
        title="Quantidade estimada",
        question="Qual é a quantidade estimada, a unidade de medida e a memória de cálculo disponível?",
        required=True,
        legal_reference="Decreto 10.947/2022, art. 8º, III",
    ),
    PlanningField(
        key="estimativa_valor",
        title="Estimativa preliminar do valor",
        question="Qual é o estimativa preliminar do valor e a fonte usada para calculá-la.",
        required=True,
        legal_reference="Decreto 10.947/2022, art. 8º, IV",
    ),
    PlanningField(
        key="data_conclusao",
        title="Data pretendida para conclusão",
        question="Até qual data a contratação precisa estar concluída e por qual razão?",
        required=True,
        legal_reference="Decreto 10.947/2022, art. 8º, V",
    ),
    PlanningField(
        key="prioridade",
        title="Grau de prioridade",
        question="A prioridade é baixa, média ou alta? Explique o critério utilizado.",
        required=True,
        legal_reference="Decreto 10.947/2022, art. 8º, VI",
    ),
    PlanningField(
        key="vinculacoes",
        title="Vinculação ou dependência",
        question="Há vínculo ou dependência com outra contratação? Identifique ou informe que não há.",
        required=True,
        legal_reference="Decreto 10.947/2022, art. 8º, VII",
    ),
    PlanningField(
        key="responsaveis",
        title="Área e responsáveis",
        question="Informe área requisitante, área técnica e responsáveis pela demanda.",
        required=True,
        legal_reference="Decreto 10.947/2022, art. 8º, VIII",
    ),
]


ETP_FIELDS = [
    PlanningField(
        key="necessidade",
        title="Descrição da necessidade",
        question="Qual problema público precisa ser resolvido, sob a perspectiva do interesse público?",
        required=True,
        legal_reference="IN SEGES 58/2022, art. 9º, I",
    ),
    PlanningField(
        key="requisitos",
        title="Requisitos da contratação",
        question="Quais requisitos funcionais, técnicos, sustentáveis e de desempenho são indispensáveis?",
        required=False,
        legal_reference="IN SEGES 58/2022, art. 9º, II",
    ),
    PlanningField(
        key="levantamento_mercado",
        title="Levantamento de mercado",
        question="Quais soluções de mercado foram comparadas e por que a alternativa escolhida é adequada?",
        required=False,
        legal_reference="IN SEGES 58/2022, art. 9º, III",
    ),
    PlanningField(
        key="descricao_solucao",
        title="Descrição da solução",
        question="Descreva a solução completa, inclusive manutenção, assistência e ciclo de vida quando cabíveis.",
        required=False,
        legal_reference="IN SEGES 58/2022, art. 9º, IV",
    ),
    PlanningField(
        key="estimativa_quantidades",
        title="Estimativas das quantidades",
        question="Quais quantidades são necessárias e qual memória de cálculo ou documento as sustenta?",
        required=True,
        legal_reference="IN SEGES 58/2022, art. 9º, V",
    ),
    PlanningField(
        key="estimativa_valor",
        title="Estimativa do valor",
        question="Qual valor estimado, memória de cálculo, preços unitários e fonte da pesquisa de preços?",
        required=True,
        legal_reference="IN SEGES 58/2022, art. 9º, VI",
    ),
    PlanningField(
        key="parcelamento",
        title="Justificativa do parcelamento",
        question="O objeto será parcelado? Fundamente a decisão e os impactos sobre competição e economia.",
        required=True,
        legal_reference="IN SEGES 58/2022, art. 9º, VII",
    ),
    PlanningField(
        key="contratacoes_correlatas",
        title="Contratações correlatas ou interdependentes",
        question="Existem contratações correlatas ou interdependentes? Identifique ou justifique que não há.",
        required=False,
        legal_reference="IN SEGES 58/2022, art. 9º, VIII",
    ),
    PlanningField(
        key="previsao_pca",
        title="Previsão no plano de contratações anual",
        question="A contratação consta no PCA? Informe item, ano e alinhamento, ou justifique a ausência.",
        required=False,
        legal_reference="IN SEGES 58/2022, art. 9º, IX",
    ),
    PlanningField(
        key="resultados_pretendidos",
        title="Resultados pretendidos",
        question="Quais benefícios, economicidade e melhor uso de recursos são esperados?",
        required=False,
        legal_reference="IN SEGES 58/2022, art. 9º, X",
    ),
    PlanningField(
        key="providencias_previas",
        title="Providências prévias",
        question="Que providências a Administração precisa adotar antes do contrato, inclusive capacitação?",
        required=False,
        legal_reference="IN SEGES 58/2022, art. 9º, XI",
    ),
    PlanningField(
        key="impactos_ambientais",
        title="Impactos ambientais",
        question="Quais impactos ambientais e medidas mitigadoras, de logística reversa e consumo eficiente se aplicam?",
        required=False,
        legal_reference="IN SEGES 58/2022, art. 9º, XII",
    ),
    PlanningField(
        key="conclusao_viabilidade",
        title="Conclusão sobre a viabilidade",
        question="A contratação é adequada e viável? Apresente conclusão motivada com base nas respostas anteriores.",
        required=True,
        legal_reference="IN SEGES 58/2022, art. 9º, XIII",
    ),
]


SCHEMAS = {
    "dfd": PlanningSchema(
        document_type="dfd",
        name="Documento de Formalização da Demanda",
        legal_basis=[
            "Lei 14.133/2021",
            "Decreto 10.947/2022, art. 8º",
        ],
        fields=DFD_FIELDS,
    ),
    "etp": PlanningSchema(
        document_type="etp",
        name="Estudo Técnico Preliminar",
        legal_basis=[
            "Lei 14.133/2021, art. 18, § 1º e § 2º",
            "IN SEGES 58/2022, art. 9º",
        ],
        fields=ETP_FIELDS,
    ),
}


def planning_schema(document_type: str) -> PlanningSchema:
    try:
        return SCHEMAS[document_type]
    except KeyError as exc:
        raise ValueError("Tipo documental deve ser dfd ou etp.") from exc


def clean_answers(document_type: str, answers: dict[str, str]) -> dict[str, str]:
    allowed = {field.key for field in planning_schema(document_type).fields}
    return {
        key: str(value).strip()
        for key, value in answers.items()
        if key in allowed and str(value).strip()
    }


def wizard_state(session: Any) -> PlanningWizardState:
    schema = planning_schema(session.document_type)
    answers = clean_answers(session.document_type, session.answers_json or {})
    missing_required = [
        field.key for field in schema.fields if field.required and field.key not in answers
    ]
    missing_optional = [
        field.key for field in schema.fields if not field.required and field.key not in answers
    ]
    next_field = next((field for field in schema.fields if field.key not in answers), None)
    session.is_complete = next_field is None
    return PlanningWizardState(
        id=session.id,
        document_type=session.document_type,
        title=session.title,
        actor_mode=session.actor_mode,
        answers=answers,
        is_complete=session.is_complete,
        next_field=next_field.key if next_field else None,
        next_question=next_field.question if next_field else None,
        missing_required=missing_required,
        missing_optional=missing_optional,
        progress_percent=round(100 * len(answers) / len(schema.fields)),
        created_at=session.created_at,
        updated_at=session.updated_at,
    )


def planning_markdown(session: Any) -> str:
    state = wizard_state(session)
    if not state.is_complete:
        raise ValueError("O wizard ainda possui campos sem resposta.")
    schema = planning_schema(session.document_type)
    parts = [
        f"# {schema.name}",
        "MINUTA - REVISÃO HUMANA OBRIGATÓRIA",
        "## Base normativa",
        "\n".join(f"- {item}" for item in schema.legal_basis),
    ]
    for index, field in enumerate(schema.fields, start=1):
        parts.extend(
            [
                f"## {index}. {field.title}",
                state.answers[field.key],
                f"Referência: {field.legal_reference}.",
            ]
        )
    parts.extend(
        [
            "## Controle de revisão",
            "Documento preparado pelo Super-Iago a partir de dados declarados. "
            "Requer conferência, assinatura e aprovação do agente competente.",
        ]
    )
    return "\n\n".join(parts)


def finalize_planning_artifact(
    db: "Session", session: "PlanningSession", output_formats: list[str]
) -> "Artifact":
    from app.config import get_settings
    from app.models import Artifact, ArtifactStatus
    from app.services.rendering import render_artifact
    from app.storage import get_storage

    markdown = planning_markdown(session)
    artifact = Artifact(
        id=uuid4(),
        tenant_id=get_settings().default_tenant_id,
        artifact_type=session.document_type,
        title=session.title,
        status=ArtifactStatus.needs_review,
        request_json={"planning_session_id": str(session.id), "answers": session.answers_json},
        evidence_json=[
            {"url": "https://www.planalto.gov.br/ccivil_03/_ato2019-2022/2021/lei/l14133.htm"},
            {"url": "https://www.planalto.gov.br/ccivil_03/_ato2019-2022/2022/decreto/d10947.htm"},
            {
                "url": "https://www.gov.br/compras/pt-br/acesso-a-informacao/legislacao/"
                "instrucoes-normativas/instrucao-normativa-seges-no-58-de-8-de-agosto-de-2022"
            },
        ],
        content_markdown=markdown,
        output_keys={},
    )
    db.add(artifact)
    db.flush()
    outputs = render_artifact(artifact.id, artifact.title, markdown, output_formats)
    storage = get_storage()
    media_types = {
        "md": "text/markdown",
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "pdf": "application/pdf",
    }
    keys: dict[str, str] = {}
    for format_name, path in outputs.items():
        key = f"tenants/{artifact.tenant_id}/artifacts/{artifact.id}/{path.name}"
        storage.upload_file(key, str(path), media_types[format_name])
        keys[format_name] = key
    artifact.output_keys = keys
    db.commit()
    db.refresh(artifact)
    return artifact
