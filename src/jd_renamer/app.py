"""Anwendungseinstieg."""

from __future__ import annotations

import argparse
import os
import sys
import time
import traceback
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QMessageBox

from jd_renamer.gui.main_window import MainWindow
from jd_renamer.resources.branding import app_icon
from jd_renamer.resources.styles import DARK_STYLE, LIGHT_STYLE
from jd_renamer.services.explorer import ExplorerIntegration
from jd_renamer.services.instance_guard import (
    claim_primary,
    drain_pending_launch,
    drain_pending_paths,
    handle_secondary_launch,
    release_primary,
)
from jd_renamer.services.preset_runner import PresetRunner
from jd_renamer.services.presets import PresetService
from jd_renamer.services.settings import SettingsService
from jd_renamer.services.single_instance import SingleInstanceServer, try_forward_paths


def _log_crash(text: str) -> None:
    try:
        appdata = os.environ.get("APPDATA", str(Path.home()))
        log_path = Path(appdata) / "JD Renamer" / "crash.log"
        log_path.parent.mkdir(parents=True, exist_ok=True)
        log_path.write_text(text, encoding="utf-8")
    except OSError:
        pass


def _install_exception_hook() -> None:
    def hook(exc_type, exc_value, exc_tb) -> None:
        text = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
        _log_crash(text)
        app = QApplication.instance()
        if app is not None:
            QMessageBox.critical(
                None,
                "JD Renamer – Fehler",
                f"Ein unerwarteter Fehler ist aufgetreten.\n\n{text[:1500]}",
            )
        sys.__excepthook__(exc_type, exc_value, exc_tb)

    sys.excepthook = hook


def apply_theme(dark_mode: bool, font_size: int = 10) -> None:
    app = QApplication.instance()
    if app is None:
        return
    style = DARK_STYLE if dark_mode else LIGHT_STYLE
    app.setStyleSheet(style.replace("{font_size}", str(font_size)))


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="JD Renamer")
    parser.add_argument("--paths", nargs="*", default=[], help="Dateien/Ordner zum Laden")
    parser.add_argument("--apply-preset", metavar="NAME", help="Preset direkt auf Pfade anwenden")
    parser.add_argument("--dry-run", action="store_true", help="Nur simulieren (mit --apply-preset)")
    parser.add_argument("--register-shell", action="store_true", help="Explorer-Kontextmenü registrieren")
    parser.add_argument("--unregister-shell", action="store_true", help="Explorer-Kontextmenü entfernen")
    return parser.parse_args(argv)


def _merge_paths(*groups: list[str]) -> list[str]:
    seen: set[str] = set()
    merged: list[str] = []
    for group in groups:
        for path in group:
            if path and path not in seen:
                seen.add(path)
                merged.append(path)
    return merged


def _collect_preset_paths(initial_paths: list[str]) -> list[str]:
    for _ in range(8):
        time.sleep(0.35)
    pending = drain_pending_launch()
    return _merge_paths(initial_paths, pending.paths)


def _run_apply_preset(preset_name: str, initial_paths: list[str], *, dry_run: bool) -> int:
    if not claim_primary():
        handle_secondary_launch(initial_paths, preset=preset_name)
        return 0

    try:
        all_paths = _collect_preset_paths(initial_paths)
        if not all_paths:
            app = QApplication(sys.argv)
            QMessageBox.warning(None, "JD Renamer", "Keine Dateien zum Umbenennen ausgewählt.")
            return 1

        preset = PresetService().load(preset_name)
        if preset is None:
            app = QApplication(sys.argv)
            QMessageBox.warning(None, "JD Renamer", f"Preset '{preset_name}' wurde nicht gefunden.")
            return 1

        batch = PresetRunner().run(preset, all_paths, dry_run=dry_run)
        app = QApplication.instance() or QApplication(sys.argv)
        app.setWindowIcon(app_icon())
        title = "JD Renamer – Ergebnis"
        if dry_run:
            QMessageBox.information(
                None,
                title,
                f"Preset: {preset.name}\n"
                f"Dateien: {len(all_paths)}\n"
                f"Würde umbenennen: {batch.succeeded}\n"
                f"Fehlgeschlagen: {batch.failed}\n\n(Dry-Run)",
            )
        else:
            QMessageBox.information(
                None,
                title,
                f"Preset: {preset.name}\n"
                f"Erfolgreich: {batch.succeeded}\n"
                f"Fehlgeschlagen: {batch.failed}",
            )
        return 0 if batch.failed == 0 else 1
    finally:
        release_primary()


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    if args.register_shell:
        ExplorerIntegration().register()
        print("Explorer-Kontextmenü registriert.")
        return 0
    if args.unregister_shell:
        ExplorerIntegration().unregister()
        print("Explorer-Kontextmenü entfernt.")
        return 0

    if args.apply_preset:
        initial_paths = ExplorerIntegration.collect_launch_paths(sys.argv[1:])
        return _run_apply_preset(args.apply_preset, initial_paths, dry_run=args.dry_run)

    initial_paths = ExplorerIntegration.collect_launch_paths(sys.argv[1:])

    if not claim_primary():
        handle_secondary_launch(initial_paths)
        return 0

    pending = drain_pending_paths()
    all_paths = _merge_paths(initial_paths, pending)

    app = QApplication(sys.argv if argv is None else argv)
    app.aboutToQuit.connect(release_primary)
    app.setApplicationName("JD Renamer")
    app.setOrganizationName("JD")
    app.setWindowIcon(app_icon())
    _install_exception_hook()

    try:
        settings_service = SettingsService()
        apply_theme(settings_service.settings.dark_mode, settings_service.settings.font_size)

        if all_paths and try_forward_paths(all_paths):
            return 0

        window = MainWindow(
            settings_service,
            initial_paths=all_paths or None,
            select_loaded_paths=bool(all_paths),
        )
        try:
            window._instance_server = SingleInstanceServer(
                lambda paths: window.enqueue_paths(paths, select=True)
            )
        except RuntimeError:
            if try_forward_paths(initial_paths, retries=30):
                return 0
            if not initial_paths:
                return 0
            raise

        def _collect_late_paths() -> None:
            extra = drain_pending_paths()
            if extra:
                window.enqueue_paths(extra, select=True)

        for delay in (400, 800, 1200, 2000, 3000):
            QTimer.singleShot(delay, _collect_late_paths)

        window.show()
        return app.exec()
    except Exception:
        text = traceback.format_exc()
        _log_crash(text)
        QMessageBox.critical(None, "JD Renamer – Fehler", text[:1500])
        return 1


if __name__ == "__main__":
    sys.exit(main())
