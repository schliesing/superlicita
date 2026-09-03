from functools import lru_cache

from fastembed import TextEmbedding

from app.config import get_settings


class LocalEmbeddings:
    def __init__(self) -> None:
        self.model = TextEmbedding(model_name=get_settings().embedding_model)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [vector.tolist() for vector in self.model.embed(texts)]

    def embed_query(self, text: str) -> list[float]:
        return next(self.model.query_embed(text)).tolist()


@lru_cache
def get_embeddings() -> LocalEmbeddings:
    return LocalEmbeddings()

