"""Konflikt-Panel."""

from __future__ import annotations

from PySide6.QtWidgets import QLabel, QListWidget, QVBoxLayout, QWidget

from jd_renamer.models.file_entry import FileEntry


class ConflictPanel(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Konflikte"))
        self._list = QListWidget()
        layout.addWidget(self._list)

    def update_conflicts(self, entries: list[FileEntry]) -> None:
        self._list.clear()
        for entry in entries:
            if entry.conflict or entry.messages:
                text = f"{entry.original_name} → {entry.new_name}"
                if entry.messages:
                    text += f" ({'; '.join(entry.messages)})"
                self._list.addItem(text)
