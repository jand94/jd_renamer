"""Aktionen-Panel mit Zusammenfassung und Start-Button."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QCheckBox, QLabel, QPushButton, QVBoxLayout, QWidget

from jd_renamer.models.file_entry import FileEntry


class ActionPanel(QWidget):
    rename_requested = Signal(bool)

    def __init__(self, dry_run_default: bool = True, parent=None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Aktionen"))
        self._summary = QLabel("0 Dateien")
        self._summary.setWordWrap(True)
        layout.addWidget(self._summary)
        self._dry_run = QCheckBox("Dry-Run (keine Änderungen)")
        self._dry_run.setChecked(dry_run_default)
        layout.addWidget(self._dry_run)
        self._start_btn = QPushButton("Umbenennen starten")
        self._start_btn.clicked.connect(self._on_start)
        layout.addWidget(self._start_btn)
        layout.addStretch()

    def _on_start(self) -> None:
        self.rename_requested.emit(self._dry_run.isChecked())

    def update_summary(self, entries: list[FileEntry], summary: dict[str, int]) -> None:
        text = (
            f"{summary['total']} Dateien\n"
            f"{summary['conflicts']} Konflikte\n"
            f"{summary['changes']} werden geändert"
        )
        if summary["errors"]:
            text += f"\n{summary['errors']} Fehler"
        if summary["warnings"]:
            text += f"\n{summary['warnings']} Warnungen"
        self._summary.setText(text)
        self._start_btn.setEnabled(summary["changes"] > 0 and summary["errors"] == 0)

    def is_dry_run(self) -> bool:
        return self._dry_run.isChecked()

    def set_dry_run(self, value: bool) -> None:
        self._dry_run.setChecked(value)
