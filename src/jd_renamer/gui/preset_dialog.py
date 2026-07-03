"""Preset-Manager-Dialog."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
)

from jd_renamer.models.preset import Preset
from jd_renamer.services.explorer import ExplorerIntegration
from jd_renamer.services.presets import PresetService


class PresetSaveDialog(QDialog):
    def __init__(
        self,
        *,
        name: str = "",
        description: str = "",
        context_menu: bool = False,
        recursive_scan: bool = False,
        create_backup: bool = False,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Preset speichern")
        layout = QFormLayout(self)

        self._name = QLineEdit(name)
        layout.addRow("Name:", self._name)

        self._description = QTextEdit(description)
        self._description.setMaximumHeight(80)
        layout.addRow("Beschreibung:", self._description)

        self._context_menu = QCheckBox("Im Explorer-Kontextmenü anzeigen")
        self._context_menu.setChecked(context_menu)
        layout.addRow(self._context_menu)

        self._recursive = QCheckBox("Unterordner einbeziehen (rekursiv)")
        self._recursive.setChecked(recursive_scan)
        layout.addRow(self._recursive)

        self._backup = QCheckBox("Backup vor Umbenennung erstellen")
        self._backup.setChecked(create_backup)
        layout.addRow(self._backup)

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def preset_data(self) -> dict:
        return {
            "name": self._name.text().strip(),
            "description": self._description.toPlainText().strip(),
            "context_menu": self._context_menu.isChecked(),
            "recursive_scan": self._recursive.isChecked(),
            "create_backup": self._backup.isChecked(),
        }


class PresetManagerDialog(QDialog):
    preset_selected = Signal(object)
    presets_changed = Signal()

    def __init__(
        self,
        service: PresetService,
        parent=None,
        current_rules=None,
        *,
        recursive_scan: bool = False,
        create_backup: bool = False,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Presets")
        self._service = service
        self._current_rules = current_rules or []
        self._default_recursive = recursive_scan
        self._default_backup = create_backup
        self._selected: Preset | None = None
        self._build_ui()
        self._refresh()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Gespeicherte Presets (Regeln + Ausführungsoptionen):"))
        self._list = QListWidget()
        self._list.itemDoubleClicked.connect(self._apply_preset)
        self._list.currentItemChanged.connect(self._update_details)
        layout.addWidget(self._list)

        self._details = QLabel("")
        self._details.setWordWrap(True)
        layout.addWidget(self._details)

        btn_row = QHBoxLayout()
        save_btn = QPushButton("Aktuelles speichern…")
        save_btn.clicked.connect(self._save_current)
        btn_row.addWidget(save_btn)
        edit_btn = QPushButton("Bearbeiten…")
        edit_btn.clicked.connect(self._edit_selected)
        btn_row.addWidget(edit_btn)
        apply_btn = QPushButton("Anwenden")
        apply_btn.clicked.connect(self._apply_preset)
        export_btn = QPushButton("Export…")
        export_btn.clicked.connect(self._export)
        import_btn = QPushButton("Import…")
        import_btn.clicked.connect(self._import)
        delete_btn = QPushButton("Löschen")
        delete_btn.clicked.connect(self._delete)
        btn_row.addWidget(apply_btn)
        btn_row.addWidget(export_btn)
        btn_row.addWidget(import_btn)
        btn_row.addWidget(delete_btn)
        layout.addLayout(btn_row)

        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _refresh(self) -> None:
        current = self._current_name()
        self._list.clear()
        for preset in self._service.list_presets():
            label = preset.name
            if preset.context_menu:
                label += "  [Kontextmenü]"
            self._list.addItem(label)
        if current:
            for i in range(self._list.count()):
                if self._list.item(i).text().startswith(current):
                    self._list.setCurrentRow(i)
                    break
        self._update_details()

    def _current_name(self) -> str | None:
        item = self._list.currentItem()
        if not item:
            return None
        return item.text().split("  [")[0]

    def _update_details(self) -> None:
        name = self._current_name()
        if not name:
            self._details.setText("")
            return
        preset = self._service.load(name)
        if not preset:
            self._details.setText("")
            return
        flags = []
        if preset.context_menu:
            flags.append("Kontextmenü")
        if preset.recursive_scan:
            flags.append("Rekursiv")
        if preset.create_backup:
            flags.append("Backup")
        flag_text = ", ".join(flags) if flags else "Keine Sonderoptionen"
        desc = preset.description or "Keine Beschreibung"
        self._details.setText(
            f"{desc}\n{len(preset.rules)} Regel(n) · {flag_text}"
        )

    def _apply_preset(self) -> None:
        name = self._current_name()
        if name:
            preset = self._service.load(name)
            if preset:
                self._selected = preset
                self.preset_selected.emit(preset)
                self.accept()

    def _save_current(self) -> None:
        if not self._current_rules:
            QMessageBox.warning(self, "Presets", "Keine Regeln zum Speichern.")
            return
        dlg = PresetSaveDialog(
            recursive_scan=self._default_recursive,
            create_backup=self._default_backup,
            parent=self,
        )
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        data = dlg.preset_data()
        if not data["name"]:
            QMessageBox.warning(self, "Presets", "Bitte einen Namen eingeben.")
            return
        preset = Preset(name=data["name"], rules=list(self._current_rules), **{
            k: data[k] for k in ("description", "context_menu", "recursive_scan", "create_backup")
        })
        self._persist_preset(preset)

    def _edit_selected(self) -> None:
        name = self._current_name()
        if not name:
            return
        preset = self._service.load(name)
        if not preset:
            return
        dlg = PresetSaveDialog(
            name=preset.name,
            description=preset.description,
            context_menu=preset.context_menu,
            recursive_scan=preset.recursive_scan,
            create_backup=preset.create_backup,
            parent=self,
        )
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        data = dlg.preset_data()
        if not data["name"]:
            QMessageBox.warning(self, "Presets", "Bitte einen Namen eingeben.")
            return
        if data["name"] != preset.name:
            self._service.delete(preset.name)
        updated = preset.model_copy(update={
            "name": data["name"],
            "description": data["description"],
            "context_menu": data["context_menu"],
            "recursive_scan": data["recursive_scan"],
            "create_backup": data["create_backup"],
        })
        self._persist_preset(updated)

    def _persist_preset(self, preset: Preset) -> None:
        self._service.save(preset)
        self._refresh()
        self.presets_changed.emit()
        ExplorerIntegration.refresh_context_menu()
        if preset.context_menu:
            QMessageBox.information(
                self,
                "Kontextmenü",
                "Das Preset erscheint im Explorer als eigener Eintrag "
                "„JD Renamer: <Name>“, "
                "sofern die Shell-Registrierung aktiv ist.\n\n"
                "Falls nötig: JD_Renamer.exe --register-shell (als Administrator).",
            )

    def _export(self) -> None:
        name = self._current_name()
        if not name:
            return
        preset = self._service.load(name)
        if not preset:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Preset exportieren", f"{name}.json", "JSON (*.json)"
        )
        if path:
            self._service.export_preset(preset, __import__("pathlib").Path(path))

    def _import(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Preset importieren", "", "JSON (*.json)")
        if path:
            preset = self._service.import_preset(__import__("pathlib").Path(path))
            self._refresh()
            self.presets_changed.emit()
            ExplorerIntegration.refresh_context_menu()

    def _delete(self) -> None:
        name = self._current_name()
        if name and QMessageBox.question(
            self, "Löschen", f"Preset '{name}' löschen?"
        ) == QMessageBox.Yes:
            preset = self._service.load(name)
            self._service.delete(name)
            self._refresh()
            self.presets_changed.emit()
            ExplorerIntegration.refresh_context_menu()

    def selected_preset(self) -> Preset | None:
        return self._selected
