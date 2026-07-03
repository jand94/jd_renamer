"""Tests für Preset-Ausführung und Kontextmenü-Slugs."""

from jd_renamer.models.preset import Preset
from jd_renamer.models.rule import PrefixRule
from jd_renamer.services.preset_runner import PresetRunner
from jd_renamer.services.presets import PresetService, preset_menu_key


def test_preset_menu_key_sanitizes_name() -> None:
    assert preset_menu_key("Fotos Urlaub") == "p_Fotos_Urlaub"
    assert preset_menu_key("  Test/Preset  ") == "p_Test_Preset"


def test_preset_shell_key() -> None:
    from jd_renamer.services.explorer import ExplorerIntegration

    assert ExplorerIntegration.preset_shell_key("Fotos Urlaub") == "JDRenamer_p_Fotos_Urlaub"
    assert ExplorerIntegration.preset_shell_label("Musik") == "JD Renamer: Musik"


def test_list_context_menu_presets(tmp_path) -> None:
    service = PresetService(presets_dir=tmp_path)
    service.save(Preset(name="Hidden", rules=[PrefixRule(text="A_")]))
    service.save(
        Preset(
            name="Visible",
            rules=[PrefixRule(text="B_")],
            context_menu=True,
        )
    )
    names = [p.name for p in service.list_context_menu_presets()]
    assert names == ["Visible"]


def test_preset_runner_renames_files(tmp_path) -> None:
    files = []
    for idx in range(2):
        path = tmp_path / f"file{idx}.txt"
        path.write_text("x", encoding="utf-8")
        files.append(str(path))

    preset = Preset(name="Run", rules=[PrefixRule(text="X_")])
    batch = PresetRunner().run(preset, files)

    assert batch.succeeded == 2
    assert (tmp_path / "X_file0.txt").exists()
    assert (tmp_path / "X_file1.txt").exists()


def test_preset_runner_dry_run_leaves_files(tmp_path) -> None:
    path = tmp_path / "note.txt"
    path.write_text("x", encoding="utf-8")
    preset = Preset(name="Dry", rules=[PrefixRule(text="Y_")])

    batch = PresetRunner().run(preset, [str(path)], dry_run=True)

    assert batch.succeeded == 1
    assert path.exists()
    assert not (tmp_path / "Y_note.txt").exists()
