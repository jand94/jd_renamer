"""Tests für den Scanner."""

from pathlib import Path

from jd_renamer.core.scanner import Scanner


def test_scan_single_file(tmp_path: Path) -> None:
    f = tmp_path / "test.txt"
    f.write_text("hello")
    entries = Scanner().scan_paths([f])
    assert len(entries) == 1
    assert entries[0].original_name == "test"
    assert entries[0].extension == "txt"


def test_scan_directory_flat(tmp_path: Path) -> None:
    (tmp_path / "a.txt").write_text("a")
    (tmp_path / "b.txt").write_text("b")
    sub = tmp_path / "sub"
    sub.mkdir()
    (sub / "c.txt").write_text("c")
    entries = Scanner(recursive=False).scan_paths([tmp_path])
    names = {e.original_name for e in entries}
    assert "a" in names
    assert "b" in names
    assert "c" not in names


def test_scan_directory_recursive(tmp_path: Path) -> None:
    sub = tmp_path / "sub"
    sub.mkdir()
    (sub / "c.txt").write_text("c")
    entries = Scanner(recursive=True).scan_paths([tmp_path])
    names = {e.original_name for e in entries}
    assert "c" in names
