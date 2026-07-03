"""Preset direkt auf Dateipfaden ausführen (ohne Hauptfenster)."""

from __future__ import annotations

from jd_renamer.core.executor import BatchResult, RenameExecutor
from jd_renamer.core.logging_service import LoggingService
from jd_renamer.core.preview import PreviewGenerator
from jd_renamer.core.scanner import Scanner
from jd_renamer.models.preset import Preset


class PresetRunner:
    def run(
        self,
        preset: Preset,
        paths: list[str],
        *,
        dry_run: bool = False,
        logger: LoggingService | None = None,
    ) -> BatchResult:
        if not paths:
            return BatchResult(results=[], dry_run=dry_run)

        scanner = Scanner(recursive=preset.recursive_scan)
        entries = scanner.scan_paths(paths)
        for entry in entries:
            entry.selected = True

        preview = PreviewGenerator()
        preview.update_rules(preset.rules)
        preview.generate(entries, parallel=len(entries) >= 500)

        executor = RenameExecutor(
            dry_run=dry_run,
            create_backup=preset.create_backup,
        )
        batch = executor.execute(entries)
        (logger or LoggingService()).log_batch(batch)
        return batch
