"""Vorschau-Tabelle mit Filter, Sortierung und Farbmarkierung."""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import (
    QAbstractTableModel,
    QModelIndex,
    QSortFilterProxyModel,
    Qt,
    Signal,
)
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QStyleOptionViewItem, QStyledItemDelegate, QTableView

from jd_renamer.models.file_entry import EntryStatus, FileEntry
from jd_renamer.resources.styles import STATUS_COLORS, STATUS_COLORS_LIGHT


class FileTableModel(QAbstractTableModel):
    COLUMNS = ["", "Alter Name", "Neuer Name", "Erweiterung", "Größe", "Änderungsdatum", "Status", "Konflikt"]

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._entries: list[FileEntry] = []

    def set_entries(self, entries: list[FileEntry]) -> None:
        self.beginResetModel()
        self._entries = entries
        self.endResetModel()

    def entries(self) -> list[FileEntry]:
        return self._entries

    def entry_at(self, row: int) -> FileEntry | None:
        if 0 <= row < len(self._entries):
            return self._entries[row]
        return None

    def rowCount(self, parent=QModelIndex()) -> int:
        if parent.isValid():
            return 0
        return len(self._entries)

    def columnCount(self, parent=QModelIndex()) -> int:
        if parent.isValid():
            return 0
        return len(self.COLUMNS)

    def headerData(self, section: int, orientation: Qt.Orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return self.COLUMNS[section]
        return None

    def data(self, index: QModelIndex, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        entry = self._entries[index.row()]
        col = index.column()

        if role == Qt.DisplayRole:
            if col == 0:
                return "📁" if entry.is_directory else "📄"
            if col == 1:
                return entry.original_name
            if col == 2:
                return entry.new_name
            if col == 3:
                return entry.extension
            if col == 4:
                return self._format_size(entry.size)
            if col == 5:
                return entry.mtime.strftime("%Y-%m-%d %H:%M") if entry.mtime else ""
            if col == 6:
                return entry.status.value
            if col == 7:
                return "Ja" if entry.conflict else ""

        if role == Qt.UserRole:
            return entry

        if role == Qt.CheckStateRole and col == 0:
            return Qt.Checked if entry.selected else Qt.Unchecked

        return None

    def setData(self, index: QModelIndex, value, role=Qt.EditRole) -> bool:
        if role == Qt.CheckStateRole and index.column() == 0:
            entry = self._entries[index.row()]
            entry.selected = value == Qt.Checked
            self.dataChanged.emit(index, index)
            return True
        return False

    def flags(self, index: QModelIndex) -> Qt.ItemFlags:
        base = super().flags(index)
        if index.column() == 0:
            return base | Qt.ItemIsUserCheckable
        return base

    @staticmethod
    def _format_size(size: int) -> str:
        if size < 1024:
            return f"{size} B"
        if size < 1024 * 1024:
            return f"{size / 1024:.1f} KB"
        if size < 1024 * 1024 * 1024:
            return f"{size / (1024 * 1024):.1f} MB"
        return f"{size / (1024 * 1024 * 1024):.1f} GB"


class StatusDelegate(QStyledItemDelegate):
    def __init__(self, dark_mode: bool = True, parent=None) -> None:
        super().__init__(parent)
        self.dark_mode = dark_mode

    def paint(self, painter, option, index) -> None:
        opt = QStyleOptionViewItem(option)
        entry = index.data(Qt.UserRole)
        if isinstance(entry, FileEntry):
            colors = STATUS_COLORS if self.dark_mode else STATUS_COLORS_LIGHT
            color = QColor(colors.get(entry.status.value, "#cccccc"))
            if entry.will_change and entry.status == EntryStatus.OK:
                color = QColor(colors["ok"])
            opt.backgroundBrush = color
        super().paint(painter, opt, index)


class FileFilterProxy(QSortFilterProxyModel):
    FILTER_ALL = "all"
    FILTER_IMAGES = "images"
    FILTER_VIDEOS = "videos"
    FILTER_PDF = "pdf"
    FILTER_CONFLICTS = "conflicts"
    FILTER_SELECTED = "selected"

    IMAGE_EXTS = {"jpg", "jpeg", "png", "gif", "bmp", "webp", "tiff"}
    VIDEO_EXTS = {"mp4", "avi", "mkv", "mov", "wmv", "flv", "webm"}

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._filter_type = self.FILTER_ALL

    def set_filter_type(self, filter_type: str) -> None:
        self._filter_type = filter_type
        self.invalidateFilter()

    def filterAcceptsRow(self, source_row: int, source_parent: QModelIndex) -> bool:
        model = self.sourceModel()
        if not isinstance(model, FileTableModel):
            return True
        entry = model.entry_at(source_row)
        if entry is None:
            return False
        if self._filter_type == self.FILTER_IMAGES:
            return entry.extension in self.IMAGE_EXTS
        if self._filter_type == self.FILTER_VIDEOS:
            return entry.extension in self.VIDEO_EXTS
        if self._filter_type == self.FILTER_PDF:
            return entry.extension == "pdf"
        if self._filter_type == self.FILTER_CONFLICTS:
            return entry.conflict
        if self._filter_type == self.FILTER_SELECTED:
            return entry.selected
        return True


class PreviewTable(QTableView):
    selection_changed = Signal()

    def __init__(self, dark_mode: bool = True, parent=None) -> None:
        super().__init__(parent)
        self._model = FileTableModel(self)
        self._proxy = FileFilterProxy(self)
        self._proxy.setSourceModel(self._model)
        self.setModel(self._proxy)
        self.setSelectionBehavior(QTableView.SelectRows)
        self.setAlternatingRowColors(True)
        self.setSortingEnabled(True)
        self.setItemDelegate(StatusDelegate(dark_mode, self))
        self.horizontalHeader().setStretchLastSection(True)
        self.setColumnWidth(1, 180)
        self.setColumnWidth(2, 180)
        self.setAcceptDrops(True)

    def set_entries(self, entries: list[FileEntry]) -> None:
        self._model.set_entries(entries)
        self.selection_changed.emit()

    def entries(self) -> list[FileEntry]:
        return self._model.entries()

    def set_dark_mode(self, dark: bool) -> None:
        self.setItemDelegate(StatusDelegate(dark, self))

    def set_filter(self, filter_type: str) -> None:
        self._proxy.set_filter_type(filter_type)

    def refresh(self) -> None:
        rows = self._model.rowCount()
        cols = self._model.columnCount()
        if rows > 0 and cols > 0:
            self._model.dataChanged.emit(
                self._model.index(0, 0),
                self._model.index(rows - 1, cols - 1),
            )
