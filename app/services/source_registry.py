from functools import lru_cache

import yaml

from app.config import get_settings
from app.schemas import SourceItem


@lru_cache
def load_sources() -> list[SourceItem]:
    path = get_settings().source_registry_path
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or not isinstance(payload.get("sources"), list):
        raise ValueError("O registro de fontes precisa conter uma lista sources.")
    sources = [SourceItem.model_validate(item) for item in payload["sources"]]
    source_ids = [source.id for source in sources]
    if len(source_ids) != len(set(source_ids)):
        raise ValueError("O registro de fontes contém IDs duplicados.")
    return sources


def get_source(source_id: str) -> SourceItem | None:
    return next((source for source in load_sources() if source.id == source_id), None)
