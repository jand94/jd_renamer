"""Logging-Service für Rename-Vorgänge."""

from __future__ import annotations

import csv
import json
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

from jd_renamer.core.executor import BatchResult


@dataclass
class LogEntry:
    timestamp: str
    old_path: str
    new_path: str
    success: bool
    message: str
    dry_run: bool


class LoggingService:
    def __init__(self, base_dir: Path | None = None) -> None:
        if base_dir is None:
            import os

            appdata = os.environ.get("APPDATA", str(Path.home()))
            base_dir = Path(appdata) / "JD Renamer" / "logs"
        self.base_dir = base_dir
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self._entries: list[LogEntry] = []

    def log_batch(self, batch: BatchResult) -> None:
        now = datetime.now().isoformat()
        for result in batch.results:
            entry = LogEntry(
                timestamp=now,
                old_path=str(result.entry.path),
                new_path=str(result.entry.full_new_path),
                success=result.success,
                message=result.message,
                dry_run=batch.dry_run,
            )
            self._entries.append(entry)

    def export_json(self, path: Path) -> None:
        data = [asdict(e) for e in self._entries]
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    def export_csv(self, path: Path) -> None:
        if not self._entries:
            return
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(asdict(self._entries[0]).keys()))
            writer.writeheader()
            for entry in self._entries:
                writer.writerow(asdict(entry))

    def export_error_log(self) -> Path:
        path = self.base_dir / f"errors_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        lines = [
            f"[{e.timestamp}] {e.old_path} -> {e.new_path}: {e.message}"
            for e in self._entries
            if not e.success
        ]
        path.write_text("\n".join(lines), encoding="utf-8")
        return path

    def clear(self) -> None:
        self._entries.clear()
