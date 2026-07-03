"""Hauptfenster der Anwendung."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QThread, QTimer, Signal
from PySide6.QtGui import QAction, QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QProgressDialog,
    QSplitter,
    QStatusBar,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from jd_renamer.core.executor import RenameExecutor
from jd_renamer.core.logging_service import LoggingService
from jd_renamer.core.preview import PreviewGenerator
from jd_renamer.core.scanner import Scanner
from jd_renamer.core.undo import UndoManager
from jd_renamer.core.validator import Validator
from jd_renamer.gui.action_panel import ActionPanel
from jd_renamer.gui.conflict_panel import ConflictPanel
from jd_renamer.gui.preset_dialog import PresetManagerDialog
from jd_renamer.gui.preview_table import PreviewTable
from jd_renamer.gui.rule_editor import RuleEditor
from jd_renamer.gui.settings_dialog import SettingsDialog
from jd_renamer.gui.sidebar import Sidebar
from jd_renamer.models.file_entry import FileEntry
from jd_renamer.resources.branding import app_icon, logo_pixmap
from jd_renamer.services.presets import PresetService
from jd_renamer.services.settings import SettingsService


class ScanWorker(QThread):
    finished_scan = Signal(list)

    def __init__(self, paths: list[str], recursive: bool) -> None:
        super().__init__()
        self._paths = paths
        self._recursive = recursive

    def run(self) -> None:
        scanner = Scanner(recursive=self._recursive)
        entries = scanner.scan_paths(self._paths)
        if self.isInterruptionRequested():
            return
        self.finished_scan.emit(entries)


class MainWindow(QMainWindow):
    def __init__(
        self,
        settings_service: SettingsService,
        initial_paths: list[str] | None = None,
        *,
        select_loaded_paths: bool = False,
    ) -> None:
        super().__init__()
        self._settings_service = settings_service
        self._settings = settings_service.settings
        self._preset_service = PresetService()
        self._preview_gen = PreviewGenerator()
        self._validator = Validator()
        self._undo = UndoManager()
        self._logger = LoggingService()
        self._entries: list[FileEntry] = []
        self._scan_worker: ScanWorker | None = None
        self._scan_generation = 0
        self._progress: QProgressDialog | None = None
        self._path_queue: list[str] = []
        self._source_paths: list[str] = []
        self._select_loaded_paths = select_loaded_paths
        self._path_debounce = QTimer(self)
        self._path_debounce.setSingleShot(True)
        self._path_debounce.setInterval(400)
        self._path_debounce.timeout.connect(self._flush_path_queue)

        self.setWindowTitle("JD Renamer")
        self.setWindowIcon(app_icon())
        self.setMinimumSize(1100, 700)
        self.setAcceptDrops(True)

        self._build_toolbar()
        self._build_ui()
        self._build_statusbar()
        self._connect_signals()

        if initial_paths:
            self.enqueue_paths(initial_paths, select=self._select_loaded_paths)

    def enqueue_paths(self, paths: list[str] | str, *, select: bool = False) -> None:
        if isinstance(paths, str):
            paths = [paths]
        if select:
            self._select_loaded_paths = True
        for path in paths:
            if path and path not in self._path_queue:
                self._path_queue.append(path)
        if self._path_queue:
            self._path_debounce.start()

    def _flush_path_queue(self) -> None:
        if not self._path_queue:
            return
        for path in self._path_queue:
            if path not in self._source_paths:
                self._source_paths.append(path)
        self._path_queue.clear()
        self._load_paths(self._source_paths)
        self.raise_()
        self.activateWindow()

    def _build_toolbar(self) -> None:
        toolbar = QToolBar("Haupt")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        logo = logo_pixmap(max_height=32)
        if logo is not None:
            logo_label = QLabel()
            logo_label.setPixmap(logo)
            logo_label.setContentsMargins(4, 0, 12, 0)
            toolbar.addWidget(logo_label)

        open_action = QAction("Ordner öffnen", self)
        open_action.triggered.connect(self._open_folder)
        toolbar.addAction(open_action)

        open_files = QAction("Dateien öffnen", self)
        open_files.triggered.connect(self._open_files)
        toolbar.addAction(open_files)

        undo_action = QAction("Rückgängig", self)
        undo_action.triggered.connect(self._undo_last)
        toolbar.addAction(undo_action)

        preset_action = QAction("Presets", self)
        preset_action.triggered.connect(self._show_presets)
        toolbar.addAction(preset_action)

        settings_action = QAction("Einstellungen", self)
        settings_action.triggered.connect(self._show_settings)
        toolbar.addAction(settings_action)

        export_action = QAction("Log exportieren", self)
        export_action.triggered.connect(self._export_log)
        toolbar.addAction(export_action)

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)

        top_splitter = QSplitter(Qt.Horizontal)
        self._sidebar = Sidebar(favorites=self._settings.favorites)
        top_splitter.addWidget(self._sidebar)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)

        filter_row = QHBoxLayout()
        filter_row.addWidget(__import__("PySide6.QtWidgets", fromlist=["QLabel"]).QLabel("Filter:"))
        self._filter_combo = QComboBox()
        self._filter_combo.addItems(
            ["Alle", "Nur Bilder", "Nur Videos", "Nur PDF", "Nur Konflikte", "Nur markierte"]
        )
        self._filter_combo.currentIndexChanged.connect(self._on_filter_changed)
        filter_row.addWidget(self._filter_combo)
        filter_row.addStretch()
        right_layout.addLayout(filter_row)

        self._preview = PreviewTable(dark_mode=self._settings.dark_mode)
        right_layout.addWidget(self._preview)
        top_splitter.addWidget(right)
        top_splitter.setSizes([250, 850])

        bottom_splitter = QSplitter(Qt.Horizontal)
        self._rule_editor = RuleEditor()
        self._conflict_panel = ConflictPanel()
        self._action_panel = ActionPanel(dry_run_default=self._settings.dry_run_default)
        bottom_splitter.addWidget(self._rule_editor)
        bottom_splitter.addWidget(self._conflict_panel)
        bottom_splitter.addWidget(self._action_panel)
        bottom_splitter.setSizes([400, 300, 200])

        main_layout.addWidget(top_splitter, stretch=3)
        main_layout.addWidget(bottom_splitter, stretch=2)

    def _build_statusbar(self) -> None:
        self._status = QStatusBar()
        self.setStatusBar(self._status)
        self._update_status()

    def _connect_signals(self) -> None:
        self._sidebar.folder_selected.connect(self._load_paths)
        self._sidebar.favorite_selected.connect(self._load_paths)
        self._sidebar.drive_selected.connect(self._load_paths)
        self._rule_editor.rules_changed.connect(self._on_rules_changed)
        self._action_panel.rename_requested.connect(self._on_rename)
        self._preview.selection_changed.connect(self._update_status)

    def _on_filter_changed(self, index: int) -> None:
        filters = ["all", "images", "videos", "pdf", "conflicts", "selected"]
        self._preview.set_filter(filters[index])

    def _open_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(
            self, "Ordner wählen", str(self._settings_service.default_folder_path())
        )
        if folder:
            self._source_paths = [folder]
            self._select_loaded_paths = False
            self._load_paths(self._source_paths)

    def _open_files(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(
            self, "Dateien wählen", str(self._settings_service.default_folder_path())
        )
        if files:
            self._source_paths = list(files)
            self._select_loaded_paths = True
            self._load_paths(self._source_paths)

    def _load_paths(self, paths: list[str] | str) -> None:
        if isinstance(paths, str):
            paths = [paths]

        if self._scan_worker and self._scan_worker.isRunning():
            self._scan_worker.requestInterruption()
            self._scan_worker.wait(2000)

        if self._progress is not None:
            self._progress.close()
            self._progress = None

        self._scan_generation += 1
        generation = self._scan_generation

        self._scan_worker = ScanWorker(paths, self._settings.recursive_scan)
        self._progress = QProgressDialog("Scanne Dateien…", "Abbrechen", 0, 0, self)
        self._progress.setWindowModality(Qt.WindowModal)
        self._progress.canceled.connect(self._cancel_scan)
        self._progress.show()

        def on_done(entries: list[FileEntry]) -> None:
            if generation != self._scan_generation:
                return
            if self._progress is not None:
                self._progress.close()
                self._progress = None
            if self._select_loaded_paths:
                launch_files = {
                    str(Path(p).resolve())
                    for p in self._source_paths
                    if Path(p).is_file()
                }
                for entry in entries:
                    if str(entry.path.resolve()) in launch_files or not launch_files:
                        entry.selected = True
            if self._source_paths:
                first = Path(self._source_paths[0])
                root = first if first.is_dir() else first.parent
                if root.exists():
                    self._sidebar.set_root(str(root))
            self._entries = entries
            self._refresh_preview()
            self._update_status()

        self._scan_worker.finished_scan.connect(on_done)
        self._scan_worker.start()

    def _cancel_scan(self) -> None:
        self._scan_generation += 1
        if self._scan_worker and self._scan_worker.isRunning():
            self._scan_worker.requestInterruption()

    def _on_rules_changed(self, rules: list) -> None:
        self._preview_gen.update_rules(rules)
        parallel = len(self._entries) >= 500
        self._preview_gen.generate(self._entries, parallel=parallel)
        self._update_panels()

    def _refresh_preview(self) -> None:
        self._preview.set_entries(self._entries)
        self._on_rules_changed(self._rule_editor.rules())

    def _update_panels(self) -> None:
        summary = self._validator.summary(self._entries)
        self._conflict_panel.update_conflicts(self._entries)
        self._action_panel.update_summary(self._entries, summary)
        self._preview.refresh()
        self._update_status()

    def _update_status(self) -> None:
        self._status.showMessage(f"{len(self._entries)} Dateien")

    def _on_rename(self, dry_run: bool) -> None:
        summary = self._validator.summary(self._entries)
        msg = (
            f"{summary['total']} Dateien\n"
            f"{summary['conflicts']} Konflikte\n"
            f"{summary['changes']} werden geändert"
        )
        if not dry_run:
            reply = QMessageBox.question(
                self,
                "Umbenennen bestätigen",
                msg + "\n\nFortfahren?",
                QMessageBox.Yes | QMessageBox.No,
            )
            if reply != QMessageBox.Yes:
                return

        executor = RenameExecutor(
            dry_run=dry_run,
            create_backup=self._settings.create_backup,
        )
        batch = executor.execute(self._entries)
        self._logger.log_batch(batch)

        if not dry_run and batch.succeeded:
            records = [
                (r.old_path, r.new_path)
                for r in batch.results
                if r.success and r.old_path and r.new_path
            ]
            if records:
                self._undo.create_batch(records)

        QMessageBox.information(
            self,
            "Ergebnis",
            f"Erfolgreich: {batch.succeeded}\nFehlgeschlagen: {batch.failed}"
            + (" (Dry-Run)" if dry_run else ""),
        )
        if not dry_run:
            paths = [str(e.path.parent) for e in self._entries[:1]]
            if self._entries:
                self._load_paths([str(self._entries[0].path.parent)])

    def _undo_last(self) -> None:
        ok, fail = self._undo.undo_last()
        QMessageBox.information(self, "Rückgängig", f"Wiederhergestellt: {ok}, Fehler: {fail}")
        if self._entries:
            self._load_paths([str(self._entries[0].path.parent)])

    def _show_presets(self) -> None:
        dlg = PresetManagerDialog(
            self._preset_service,
            self,
            current_rules=self._rule_editor.rules(),
            recursive_scan=self._settings.recursive_scan,
            create_backup=self._settings.create_backup,
        )
        dlg.preset_selected.connect(lambda p: self._rule_editor.set_rules(p.rules))
        dlg.preset_selected.connect(lambda _: self._on_rules_changed(self._rule_editor.rules()))
        dlg.exec()

    def _show_settings(self) -> None:
        dlg = SettingsDialog(self._settings, self)
        if dlg.exec():
            self._settings = dlg.get_settings()
            self._settings_service.settings = self._settings
            self._settings_service.save()
            self._action_panel.set_dry_run(self._settings.dry_run_default)
            self._preview.set_dark_mode(self._settings.dark_mode)
            from jd_renamer.app import apply_theme

            apply_theme(self._settings.dark_mode, self._settings.font_size)

    def _export_log(self) -> None:
        path, selected_filter = QFileDialog.getSaveFileName(
            self, "Log exportieren", "rename_log.json", "JSON (*.json);;CSV (*.csv)"
        )
        if path:
            p = Path(path)
            if p.suffix.lower() == ".csv":
                self._logger.export_csv(p)
            else:
                self._logger.export_json(p)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent) -> None:
        urls = event.mimeData().urls()
        paths = Scanner.extract_paths_from_urls([u.toString() for u in urls])
        if paths:
            self._load_paths([str(p) for p in paths])
        event.acceptProposedAction()

    def closeEvent(self, event) -> None:
        self._settings.favorites = self._sidebar.favorites()
        self._settings_service.save()
        super().closeEvent(event)
