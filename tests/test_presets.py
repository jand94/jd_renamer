"""Tests für Presets."""

from jd_renamer.models.preset import Preset
from jd_renamer.models.rule import PrefixRule
from jd_renamer.services.presets import PresetService


def test_preset_save_load(tmp_path) -> None:
    service = PresetService(presets_dir=tmp_path)
    preset = Preset(name="Test", rules=[PrefixRule(text="X_")])
    service.save(preset)
    loaded = service.load("Test")
    assert loaded is not None
    assert loaded.name == "Test"
    assert len(loaded.rules) == 1


def test_default_presets(tmp_path) -> None:
    service = PresetService(presets_dir=tmp_path)
    names = [p.name for p in service.list_presets()]
    assert "Fotos Urlaub" in names
    assert "Musik" in names
    assert "PDF Archiv" in names
