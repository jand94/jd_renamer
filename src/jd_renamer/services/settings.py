"""Anwendungseinstellungen."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass
class AppSettings:
    dark_mode: bool = True
    language: str = "de"
    font_size: int = 10
    create_backup: bool = False
    dry_run_default: bool = True
    default_folder: str = ""
    recursive_scan: bool = False
    auto_update_check: bool = False
    favorites: list[str] = field(default_factory=list)


class SettingsService:
    def __init__(self, config_path: Path | None = None) -> None:
        if config_path is None:
            appdata = os.environ.get("APPDATA", str(Path.home()))
            config_path = Path(appdata) / "JD Renamer" / "config.json"
        self.config_path = config_path
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        self.settings = AppSettings()
        self.load()

    def load(self) -> AppSettings:
        if self.config_path.exists():
            try:
                data = json.loads(self.config_path.read_text(encoding="utf-8"))
                for key, val in data.items():
                    if hasattr(self.settings, key):
                        setattr(self.settings, key, val)
            except (json.JSONDecodeError, TypeError):
                pass
        return self.settings

    def save(self) -> None:
        self.config_path.write_text(
            json.dumps(asdict(self.settings), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def default_folder_path(self) -> Path:
        if self.settings.default_folder:
            return Path(self.settings.default_folder)
        return Path.home()
