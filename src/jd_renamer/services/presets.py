"""Preset-Verwaltung."""

from __future__ import annotations

import json
import re
from pathlib import Path

from jd_renamer.models.preset import Preset
from jd_renamer.models.rule import (
    CaseMode,
    CaseRule,
    CleanupMode,
    CleanupRule,
    NumberPosition,
    NumberingRule,
    PrefixRule,
    SearchReplaceRule,
    SuffixRule,
)


class PresetService:
    def __init__(self, presets_dir: Path | None = None) -> None:
        if presets_dir is None:
            import os

            appdata = os.environ.get("APPDATA", str(Path.home()))
            presets_dir = Path(appdata) / "JD Renamer" / "presets"
        self.presets_dir = presets_dir
        self.presets_dir.mkdir(parents=True, exist_ok=True)
        self._ensure_defaults()

    def _ensure_defaults(self) -> None:
        defaults = [
            Preset(
                name="Fotos Urlaub",
                description="Präfix, Datum und Nummerierung für Urlaubsfotos",
                rules=[
                    PrefixRule(text="Urlaub_"),
                    NumberingRule(start=1, step=1, padding=3, position=NumberPosition.SUFFIX),
                    CleanupRule(modes=[CleanupMode.INVALID_WINDOWS, CleanupMode.MULTIPLE_SPACES]),
                ],
            ),
            Preset(
                name="Musik",
                description="Künstler-Titel Format für MP3",
                rules=[
                    CaseRule(mode=CaseMode.TITLE),
                    CleanupRule(modes=[CleanupMode.INVALID_WINDOWS, CleanupMode.UMLAUTS]),
                ],
            ),
            Preset(
                name="PDF Archiv",
                description="Datum-Präfix für PDF-Dateien",
                rules=[
                    PrefixRule(text="Archiv_"),
                    SuffixRule(text="_Final"),
                    CleanupRule(modes=[CleanupMode.INVALID_WINDOWS]),
                ],
            ),
        ]
        for preset in defaults:
            path = self.presets_dir / f"{preset.name}.json"
            if not path.exists():
                self.save(preset)

    def list_presets(self) -> list[Preset]:
        result: list[Preset] = []
        for path in sorted(self.presets_dir.glob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                result.append(Preset.model_validate(data))
            except (json.JSONDecodeError, ValueError):
                continue
        return result

    def list_context_menu_presets(self) -> list[Preset]:
        return [preset for preset in self.list_presets() if preset.context_menu]

    def save(self, preset: Preset) -> Path:
        path = self.presets_dir / f"{preset.name}.json"
        path.write_text(preset.model_dump_json(indent=2), encoding="utf-8")
        return path

    def load(self, name: str) -> Preset | None:
        path = self.presets_dir / f"{name}.json"
        if not path.exists():
            return None
        return Preset.model_validate_json(path.read_text(encoding="utf-8"))

    def delete(self, name: str) -> bool:
        path = self.presets_dir / f"{name}.json"
        if path.exists():
            path.unlink()
            return True
        return False

    def export_preset(self, preset: Preset, path: Path) -> None:
        path.write_text(preset.model_dump_json(indent=2), encoding="utf-8")

    def import_preset(self, path: Path) -> Preset:
        preset = Preset.model_validate_json(path.read_text(encoding="utf-8"))
        self.save(preset)
        return preset


def preset_menu_key(name: str) -> str:
    slug = re.sub(r"[^\w\-]", "_", name.strip(), flags=re.UNICODE)
    slug = re.sub(r"_+", "_", slug).strip("_")
    return f"p_{slug}" if slug else "p_unnamed"
