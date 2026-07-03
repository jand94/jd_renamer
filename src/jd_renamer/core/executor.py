"""Rename-Executor mit Dry-Run und Zwei-Pass-Strategie."""

from __future__ import annotations

import os
import shutil
import uuid
from dataclasses import dataclass
from pathlib import Path

from jd_renamer.models.file_entry import EntryStatus, FileEntry


@dataclass
class RenameResult:
    success: bool
    entry: FileEntry
    message: str = ""
    old_path: Path | None = None
    new_path: Path | None = None


@dataclass
class BatchResult:
    results: list[RenameResult]
    dry_run: bool

    @property
    def succeeded(self) -> int:
        return sum(1 for r in self.results if r.success)

    @property
    def failed(self) -> int:
        return sum(1 for r in self.results if not r.success)


class RenameExecutor:
    def __init__(self, *, dry_run: bool = True, create_backup: bool = False) -> None:
        self.dry_run = dry_run
        self.create_backup = create_backup

    def execute(self, entries: list[FileEntry]) -> BatchResult:
        to_rename = [
            e
            for e in entries
            if e.will_change and e.status != EntryStatus.ERROR and not e.conflict
        ]
        to_rename = self._sort_for_rename(to_rename)
        results: list[RenameResult] = []

        if self.dry_run:
            for entry in to_rename:
                results.append(RenameResult(True, entry, "Dry-Run"))
            for entry in entries:
                if entry not in to_rename:
                    results.append(RenameResult(False, entry, "Übersprungen"))
            return BatchResult(results, dry_run=True)

        temp_map: dict[Path, Path] = {}
        for entry in to_rename:
            temp = entry.directory / f".jd_renamer_{uuid.uuid4().hex}"
            temp_map[entry.path] = temp

        for entry in to_rename:
            try:
                if self.create_backup:
                    backup = entry.path.with_suffix(entry.path.suffix + ".bak")
                    shutil.copy2(entry.path, backup)
                os.rename(entry.path, temp_map[entry.path])
            except OSError as exc:
                results.append(RenameResult(False, entry, str(exc)))
                for done in list(temp_map.keys()):
                    if done != entry.path and done in temp_map:
                        try:
                            os.rename(temp_map[done], done)
                        except OSError:
                            pass
                return BatchResult(results, dry_run=False)

        for entry in to_rename:
            temp = temp_map.get(entry.path)
            if temp is None:
                continue
            target = entry.full_new_path
            old_path = entry.path
            try:
                os.rename(temp, target)
                if entry.is_directory:
                    self._update_paths_after_dir_rename(to_rename, old_path, target)
                entry.path = target
                entry.original_name = entry.new_name
                results.append(
                    RenameResult(True, entry, "OK", old_path=old_path, new_path=target)
                )
            except OSError as exc:
                try:
                    os.rename(temp, old_path)
                except OSError:
                    pass
                results.append(RenameResult(False, entry, str(exc)))

        for entry in entries:
            if entry not in to_rename:
                results.append(RenameResult(False, entry, "Übersprungen"))

        return BatchResult(results, dry_run=False)

    @staticmethod
    def _sort_for_rename(entries: list[FileEntry]) -> list[FileEntry]:
        files = [e for e in entries if not e.is_directory]
        dirs = [e for e in entries if e.is_directory]
        dirs.sort(key=lambda e: len(str(e.path)), reverse=True)
        return files + dirs

    @staticmethod
    def _update_paths_after_dir_rename(
        entries: list[FileEntry], old_dir: Path, new_dir: Path
    ) -> None:
        old = str(old_dir)
        new = str(new_dir)
        prefix = old + os.sep
        for entry in entries:
            entry_str = str(entry.path)
            if entry_str.startswith(prefix):
                entry.path = Path(new + entry_str[len(old) :])
