"""Tests für Undo und Executor."""

from pathlib import Path

from jd_renamer.core.executor import RenameExecutor
from jd_renamer.core.undo import UndoManager
from jd_renamer.models.file_entry import FileEntry


def test_dry_run(tmp_path: Path) -> None:
    f = tmp_path / "old.txt"
    f.write_text("data")
    entry = FileEntry.from_path(f)
    entry.new_name = "new"
    batch = RenameExecutor(dry_run=True).execute([entry])
    assert batch.dry_run
    assert batch.succeeded == 1
    assert f.exists()
    assert not (tmp_path / "new.txt").exists()


def test_rename_and_undo(tmp_path: Path) -> None:
    f = tmp_path / "old.txt"
    f.write_text("data")
    entry = FileEntry.from_path(f)
    entry.new_name = "new"
    batch = RenameExecutor(dry_run=False).execute([entry])
    assert batch.succeeded == 1
    assert (tmp_path / "new.txt").exists()

    undo = UndoManager(base_dir=tmp_path / "undo")
    undo.create_batch([(tmp_path / "old.txt", tmp_path / "new.txt")])
    ok, fail = undo.undo_last()
    assert ok == 1
    assert (tmp_path / "old.txt").exists()


def test_rename_folder_contents(tmp_path: Path) -> None:
    (tmp_path / "a.txt").write_text("a")
    (tmp_path / "b.txt").write_text("b")
    from jd_renamer.core.preview import PreviewGenerator
    from jd_renamer.core.scanner import Scanner
    from jd_renamer.core.validator import Validator
    from jd_renamer.models.rule import PrefixRule

    entries = Scanner().scan_paths([tmp_path])
    assert all(not e.is_directory or e.path != tmp_path.resolve() for e in entries)
    assert len(entries) == 2

    preview = PreviewGenerator()
    preview.update_rules([PrefixRule(text="X_")])
    preview.generate(entries)
    Validator().validate(entries)

    batch = RenameExecutor(dry_run=False).execute(entries)
    assert batch.failed == 0
    assert batch.succeeded == 2
    assert (tmp_path / "X_a.txt").exists()
    assert (tmp_path / "X_b.txt").exists()
