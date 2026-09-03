from functools import lru_cache

import yaml

from app.config import get_settings
from app.schemas import SourceItem


@lru_cache
def load_sources() -> list[SourceItem]:
    path = get_settings().source_registry_path
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    return [SourceItem.model_validate(item) for item in payload["sources"]]


def get_source(source_id: str) -> SourceItem | None:
    return next((source for source in load_sources() if source.id == source_id), None)

