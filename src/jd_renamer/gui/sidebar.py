"""Sidebar mit Ordnerbaum, Favoriten und Laufwerken."""

from __future__ import annotations

import json
import string
from pathlib import Path

from PySide6.QtCore import QDir, Qt, Signal
from PySide6.QtWidgets import (
    QFileSystemModel,
    QHBoxLayout,
    QListWidget,
    QPushButton,
    QTabWidget,
    QTreeView,
    QVBoxLayout,
    QWidget,
)


class Sidebar(QWidget):
    folder_selected = Signal(str)
    favorite_selected = Signal(str)
    drive_selected = Signal(str)

    def __init__(self, favorites: list[str] | None = None, parent=None) -> None:
        super().__init__(parent)
        self._favorites = list(favorites or [])
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        tabs = QTabWidget()
        tabs.addTab(self._build_folder_tab(), "Ordner")
        tabs.addTab(self._build_favorites_tab(), "Favoriten")
        tabs.addTab(self._build_drives_tab(), "Laufwerke")
        layout.addWidget(tabs)

    def _build_folder_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        self._fs_model = QFileSystemModel()
        self._fs_model.setRootPath("")
        self._fs_model.setFilter(QDir.AllDirs | QDir.NoDotAndDotDot)
        self._tree = QTreeView()
        self._tree.setModel(self._fs_model)
        for col in range(1, self._fs_model.columnCount()):
            self._tree.hideColumn(col)
        self._tree.setRootIndex(self._fs_model.index(str(Path.home())))
        self._tree.doubleClicked.connect(self._on_folder_clicked)
        layout.addWidget(self._tree)
        return widget

    def _build_favorites_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        self._fav_list = QListWidget()
        self._refresh_favorites()
        self._fav_list.itemDoubleClicked.connect(
            lambda item: self.favorite_selected.emit(item.text())
        )
        btn_row = QHBoxLayout()
        add_btn = QPushButton("+")
        add_btn.setFixedWidth(32)
        add_btn.clicked.connect(self._add_favorite_prompt)
        rem_btn = QPushButton("-")
        rem_btn.setFixedWidth(32)
        rem_btn.clicked.connect(self._remove_favorite)
        btn_row.addWidget(add_btn)
        btn_row.addWidget(rem_btn)
        btn_row.addStretch()
        layout.addWidget(self._fav_list)
        layout.addLayout(btn_row)
        return widget

    def _build_drives_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        self._drive_list = QListWidget()
        self._refresh_drives()
        self._drive_list.itemDoubleClicked.connect(
            lambda item: self.drive_selected.emit(item.text())
        )
        layout.addWidget(self._drive_list)
        return widget

    def _on_folder_clicked(self, index) -> None:
        path = self._fs_model.filePath(index)
        self.folder_selected.emit(path)

    def _refresh_favorites(self) -> None:
        self._fav_list.clear()
        for fav in self._favorites:
            self._fav_list.addItem(fav)

    def _refresh_drives(self) -> None:
        self._drive_list.clear()
        for letter in string.ascii_uppercase:
            drive = f"{letter}:\\"
            if Path(drive).exists():
                self._drive_list.addItem(drive)

    def add_favorite(self, path: str) -> None:
        if path not in self._favorites:
            self._favorites.append(path)
            self._refresh_favorites()

    def _add_favorite_prompt(self) -> None:
        idx = self._tree.currentIndex()
        if idx.isValid():
            path = self._fs_model.filePath(idx)
            self.add_favorite(path)

    def _remove_favorite(self) -> None:
        row = self._fav_list.currentRow()
        if row >= 0:
            self._favorites.pop(row)
            self._refresh_favorites()

    def favorites(self) -> list[str]:
        return list(self._favorites)

    def set_root(self, path: str) -> None:
        self._tree.setRootIndex(self._fs_model.index(path))
