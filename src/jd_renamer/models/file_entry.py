"""Domain-Modell für eine zu benennende Datei oder einen Ordner."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path


class EntryStatus(str, Enum):
    OK = "ok"
    WARNING = "warning"
    ERROR = "error"


@dataclass
class FileEntry:
    path: Path
    original_name: str = ""
    new_name: str = ""
    extension: str = ""
    size: int = 0
    mtime: datetime | None = None
    status: EntryStatus = EntryStatus.OK
    conflict: bool = False
    selected: bool = False
    is_directory: bool = False
    messages: list[str] = field(default_factory=list)

    @classmethod
    def from_path(cls, path: Path, *, is_directory: bool | None = None) -> FileEntry:
        path = path.resolve()
        is_dir = path.is_dir() if is_directory is None else is_directory
        if is_dir:
            name = path.name
            ext = ""
            size = 0
        else:
            name = path.stem
            ext = path.suffix.lstrip(".").lower()
            try:
                size = path.stat().st_size
            except OSError:
                size = 0
        try:
            mtime = datetime.fromtimestamp(path.stat().st_mtime)
        except OSError:
            mtime = None
        return cls(
            path=path,
            original_name=name,
            new_name=name,
            extension=ext,
            size=size,
            mtime=mtime,
            is_directory=is_dir,
        )

    @property
    def directory(self) -> Path:
        return self.path.parent

    @property
    def full_new_path(self) -> Path:
        if self.is_directory:
            return self.directory / self.new_name
        if self.extension:
            return self.directory / f"{self.new_name}.{self.extension}"
        return self.directory / self.new_name

    @property
    def will_change(self) -> bool:
        return self.new_name != self.original_name

    def reset_preview(self) -> None:
        self.new_name = self.original_name
        self.status = EntryStatus.OK
        self.conflict = False
        self.messages.clear()
