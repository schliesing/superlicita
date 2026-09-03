from uuid import uuid4

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Artifact, ArtifactStatus
from app.schemas import ArtifactRequest
from app.services.codex_provider import run_codex
from app.services.prompts import build_artifact_prompt
from app.services.rag import hybrid_search
from app.services.rendering import render_artifact
from app.storage import get_storage


async def generate_artifact(db: Session, request: ArtifactRequest) -> Artifact:
    query = request.research_query or f"{request.artifact_type} {request.title} {request.instructions[:1000]}"
    hits = hybrid_search(db, query, top_k=12, document_ids=request.document_ids)
    result = await run_codex(build_artifact_prompt(request, hits))
    content = result.content
    markdown = content.get("conteudo_markdown", "")
    if not markdown:
        raise ValueError("O modelo não produziu o conteúdo estruturado esperado.")

    artifact = Artifact(
        id=uuid4(),
        tenant_id=get_settings().default_tenant_id,
        artifact_type=request.artifact_type,
        title=content.get("titulo") or request.title,
        status=ArtifactStatus.needs_review,
        request_json=request.model_dump(mode="json"),
        evidence_json=[hit.model_dump(mode="json") for hit in hits],
        content_markdown=markdown,
        output_keys={},
        codex_thread_id=result.thread_id,
    )
    db.add(artifact)
    db.flush()
    outputs = render_artifact(artifact.id, artifact.title, markdown, request.output_formats)
    storage = get_storage()
    keys = {}
    media_types = {"md": "text/markdown", "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "pdf": "application/pdf"}
    for format_name, path in outputs.items():
        key = f"tenants/{artifact.tenant_id}/artifacts/{artifact.id}/{path.name}"
        storage.upload_file(key, str(path), media_types[format_name])
        keys[format_name] = key
    artifact.output_keys = keys
    db.commit()
    db.refresh(artifact)
    return artifact

