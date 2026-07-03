"""Kontext für Regelanwendung."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path


@dataclass
class RuleContext:
    index: int
    file_path: Path
    extension: str
    original_name: str
    mtime: datetime | None = None
    is_directory: bool = False
    _metadata_cache: dict[str, str] = field(default_factory=dict)

    def cache_metadata(self, key: str, value: str) -> None:
        self._metadata_cache[key] = value

    def get_cached_metadata(self, key: str) -> str | None:
        return self._metadata_cache.get(key)
