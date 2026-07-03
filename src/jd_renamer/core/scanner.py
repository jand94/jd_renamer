"""Datei- und Ordner-Scanner."""

from __future__ import annotations

import os
from collections.abc import Generator, Iterable
from pathlib import Path

from jd_renamer.models.file_entry import FileEntry


class Scanner:
    """Scannt Pfade und liefert FileEntry-Objekte."""

    def __init__(self, *, recursive: bool = False, include_directories: bool = True) -> None:
        self.recursive = recursive
        self.include_directories = include_directories

    def scan_paths(self, paths: Iterable[str | Path]) -> list[FileEntry]:
        entries: list[FileEntry] = []
        seen: set[Path] = set()
        for raw in paths:
            path = Path(raw)
            if not path.exists():
                continue
            for entry in self._scan_single(path):
                key = entry.path.resolve()
                if key not in seen:
                    seen.add(key)
                    entries.append(entry)
        return entries

    def _scan_single(self, path: Path) -> Generator[FileEntry, None, None]:
        path = path.resolve()
        if path.is_file():
            yield FileEntry.from_path(path, is_directory=False)
            return
        if path.is_dir():
            # Geöffneten Ordner nicht als Eintrag – sonst bricht das Umbenennen
            # der Kinder, weil der Elternordner zuerst verschoben wird.
            if self.recursive:
                yield from self._scan_directory_recursive(path)
            else:
                yield from self._scan_directory_flat(path)

    def _scan_directory_flat(self, directory: Path) -> Generator[FileEntry, None, None]:
        try:
            with os.scandir(directory) as it:
                for item in it:
                    if item.is_file(follow_symlinks=False):
                        yield FileEntry.from_path(Path(item.path), is_directory=False)
                    elif item.is_dir(follow_symlinks=False) and self.include_directories:
                        yield FileEntry.from_path(Path(item.path), is_directory=True)
        except OSError:
            return

    def _scan_directory_recursive(self, directory: Path) -> Generator[FileEntry, None, None]:
        try:
            with os.scandir(directory) as it:
                for item in it:
                    if item.is_file(follow_symlinks=False):
                        yield FileEntry.from_path(Path(item.path), is_directory=False)
                    elif item.is_dir(follow_symlinks=False):
                        if self.include_directories:
                            yield FileEntry.from_path(Path(item.path), is_directory=True)
                        yield from self._scan_directory_recursive(Path(item.path))
        except OSError:
            return

    @staticmethod
    def extract_paths_from_urls(urls: Iterable[str]) -> list[Path]:
        result: list[Path] = []
        for url in urls:
            path = url
            if path.startswith("file:///"):
                path = path[8:]
            elif path.startswith("file://"):
                path = path[7:]
            path = path.replace("/", os.sep)
            if path:
                result.append(Path(path))
        return result
