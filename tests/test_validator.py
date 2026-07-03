"""Tests für den Validator."""

from pathlib import Path

from jd_renamer.core.validator import Validator
from jd_renamer.models.file_entry import EntryStatus, FileEntry


def test_duplicate_names() -> None:
    d = Path("/tmp/testdir")
    e1 = FileEntry(path=d / "a.txt", original_name="a", new_name="same", extension="txt")
    e2 = FileEntry(path=d / "b.txt", original_name="b", new_name="same", extension="txt")
    Validator().validate([e1, e2])
    assert e1.conflict
    assert e2.conflict
    assert e1.status == EntryStatus.ERROR


def test_invalid_characters() -> None:
    e = FileEntry(path=Path("/tmp/x.txt"), original_name="x", new_name="bad:name", extension="txt")
    Validator().validate([e])
    assert e.status == EntryStatus.ERROR


def test_reserved_name() -> None:
    e = FileEntry(path=Path("/tmp/x.txt"), original_name="x", new_name="CON", extension="txt")
    Validator().validate([e])
    assert e.status == EntryStatus.ERROR


def test_summary(tmp_path: Path) -> None:
    e1 = FileEntry.from_path(tmp_path / "a.txt")
    (tmp_path / "a.txt").write_text("a")
    e1.new_name = "b"
    e2 = FileEntry.from_path(tmp_path / "c.txt")
    (tmp_path / "c.txt").write_text("c")
    Validator().validate([e1, e2])
    s = Validator().summary([e1, e2])
    assert s["total"] == 2
    assert s["changes"] == 1
