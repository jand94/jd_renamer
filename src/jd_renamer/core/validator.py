"""Validierung von Umbenennungs-Vorschauen."""

from __future__ import annotations

import os
import re
from collections import Counter
from pathlib import Path

from jd_renamer.models.file_entry import EntryStatus, FileEntry

RESERVED_NAMES = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    "COM1",
    "COM2",
    "COM3",
    "COM4",
    "COM5",
    "COM6",
    "COM7",
    "COM8",
    "COM9",
    "LPT1",
    "LPT2",
    "LPT3",
    "LPT4",
    "LPT5",
    "LPT6",
    "LPT7",
    "LPT8",
    "LPT9",
}

INVALID_CHARS = re.compile(r'[\\/:*?"<>|]')


class Validator:
    MAX_PATH_WARN = 260

    def validate(self, entries: list[FileEntry]) -> None:
        for entry in entries:
            entry.status = EntryStatus.OK
            entry.conflict = False
            entry.messages.clear()

        target_keys: list[tuple[Path, str]] = []
        for entry in entries:
            key = (entry.directory, entry.new_name.lower())
            target_keys.append(key)

        counts = Counter(target_keys)
        duplicates = {k for k, c in counts.items() if c > 1}

        for entry in entries:
            self._validate_entry(entry, duplicates)

    def _validate_entry(self, entry: FileEntry, duplicates: set[tuple[Path, str]]) -> None:
        msgs: list[str] = []

        if not entry.new_name.strip():
            msgs.append("Name ist leer")
            entry.status = EntryStatus.ERROR

        if INVALID_CHARS.search(entry.new_name):
            msgs.append("Ungültige Zeichen im Namen")
            entry.status = EntryStatus.ERROR

        upper = entry.new_name.upper().split(".")[0]
        if upper in RESERVED_NAMES:
            msgs.append(f"Reservierter Windows-Name: {upper}")
            entry.status = EntryStatus.ERROR

        new_path = entry.full_new_path
        full_len = len(str(new_path))
        if full_len > self.MAX_PATH_WARN:
            msgs.append(f"Pfadlänge ({full_len}) überschreitet {self.MAX_PATH_WARN}")
            if entry.status != EntryStatus.ERROR:
                entry.status = EntryStatus.WARNING

        key = (entry.directory, entry.new_name.lower())
        if key in duplicates:
            msgs.append("Doppelter Zielname im Batch")
            entry.conflict = True
            entry.status = EntryStatus.ERROR

        if entry.will_change and new_path.exists() and new_path.resolve() != entry.path.resolve():
            msgs.append("Zieldatei existiert bereits")
            entry.conflict = True
            entry.status = EntryStatus.ERROR

        if entry.will_change:
            try:
                if not os.access(entry.path.parent, os.W_OK):
                    msgs.append("Keine Schreibrechte im Ordner")
                    entry.status = EntryStatus.ERROR
                if entry.path.exists() and not os.access(entry.path, os.W_OK):
                    msgs.append("Datei ist schreibgeschützt")
                    if entry.status != EntryStatus.ERROR:
                        entry.status = EntryStatus.WARNING
            except OSError:
                msgs.append("Zugriff auf Datei nicht möglich")
                entry.status = EntryStatus.ERROR

        entry.messages = msgs

    def summary(self, entries: list[FileEntry]) -> dict[str, int]:
        total = len(entries)
        conflicts = sum(1 for e in entries if e.conflict)
        changes = sum(1 for e in entries if e.will_change and e.status != EntryStatus.ERROR)
        errors = sum(1 for e in entries if e.status == EntryStatus.ERROR)
        warnings = sum(1 for e in entries if e.status == EntryStatus.WARNING)
        return {
            "total": total,
            "conflicts": conflicts,
            "changes": changes,
            "errors": errors,
            "warnings": warnings,
        }
