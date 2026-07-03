"""Einstellungs-Dialog."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QLineEdit,
    QSpinBox,
    QVBoxLayout,
)

from jd_renamer.services.settings import AppSettings


class SettingsDialog(QDialog):
    def __init__(self, settings: AppSettings, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Einstellungen")
        self._settings = settings
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        form = QFormLayout()

        self._dark = QCheckBox()
        self._dark.setChecked(self._settings.dark_mode)
        form.addRow("Dark Mode:", self._dark)

        self._lang = QComboBox()
        self._lang.addItems(["de", "en"])
        self._lang.setCurrentText(self._settings.language)
        form.addRow("Sprache:", self._lang)

        self._font_size = QSpinBox()
        self._font_size.setRange(8, 24)
        self._font_size.setValue(self._settings.font_size)
        form.addRow("Schriftgröße:", self._font_size)

        self._backup = QCheckBox()
        self._backup.setChecked(self._settings.create_backup)
        form.addRow("Backup vor Umbenennen:", self._backup)

        self._dry_run = QCheckBox()
        self._dry_run.setChecked(self._settings.dry_run_default)
        form.addRow("Dry-Run standardmäßig:", self._dry_run)

        self._recursive = QCheckBox()
        self._recursive.setChecked(self._settings.recursive_scan)
        form.addRow("Rekursiver Scan:", self._recursive)

        self._auto_update = QCheckBox()
        self._auto_update.setChecked(self._settings.auto_update_check)
        form.addRow("Automatische Updates prüfen:", self._auto_update)

        folder_row = QLineEdit(self._settings.default_folder)
        browse_btn = QDialogButtonBox()
        folder_row.setReadOnly(True)
        form.addRow("Standardordner:", folder_row)
        self._folder_edit = folder_row

        btn_browse = QDialogButtonBox()
        from PySide6.QtWidgets import QPushButton

        browse = QPushButton("Durchsuchen…")
        browse.clicked.connect(lambda: self._browse_folder())
        form.addRow("", browse)

        layout.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _browse_folder(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Standardordner")
        if path:
            self._folder_edit.setText(path)

    def get_settings(self) -> AppSettings:
        self._settings.dark_mode = self._dark.isChecked()
        self._settings.language = self._lang.currentText()
        self._settings.font_size = self._font_size.value()
        self._settings.create_backup = self._backup.isChecked()
        self._settings.dry_run_default = self._dry_run.isChecked()
        self._settings.recursive_scan = self._recursive.isChecked()
        self._settings.auto_update_check = self._auto_update.isChecked()
        self._settings.default_folder = self._folder_edit.text()
        return self._settings
