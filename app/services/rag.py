from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.schemas import SearchHit
from app.services.embeddings import get_embeddings


def hybrid_search(
    db: Session,
    query: str,
    top_k: int = 10,
    document_ids: list[UUID] | None = None,
) -> list[SearchHit]:
    settings = get_settings()
    embedding = get_embeddings().embed_query(query)
    document_filter = ""
    params: dict = {
        "tenant_id": str(settings.default_tenant_id),
        "query": query,
        "embedding": str(embedding),
        "top_k": top_k,
    }
    if document_ids:
        document_filter = "AND c.document_id = ANY(CAST(:document_ids AS uuid[]))"
        params["document_ids"] = [str(item) for item in document_ids]

    statement = text(
        f"""
        WITH scored AS (
            SELECT
                c.id AS chunk_id,
                c.document_id,
                d.filename,
                c.content,
                c.page_start,
                c.page_end,
                1 - (c.embedding <=> CAST(:embedding AS vector)) AS vector_score,
                ts_rank_cd(
                    to_tsvector('portuguese', c.content),
                    websearch_to_tsquery('portuguese', :query)
                ) AS lexical_score
            FROM chunks c
            JOIN documents d ON d.id = c.document_id
            WHERE c.tenant_id = CAST(:tenant_id AS uuid)
              {document_filter}
        )
        SELECT *, (0.72 * vector_score + 0.28 * LEAST(lexical_score, 1.0)) AS score
        FROM scored
        ORDER BY score DESC
        LIMIT :top_k
        """
    )
    rows = db.execute(statement, params).mappings().all()
    return [SearchHit.model_validate(dict(row)) for row in rows]

