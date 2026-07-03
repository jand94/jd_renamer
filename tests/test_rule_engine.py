"""Tests für die Regel-Engine."""

from pathlib import Path

from jd_renamer.core.rule_engine import RuleEngine
from jd_renamer.models.file_entry import FileEntry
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
    VariablesRule,
)


def _entry(name: str, idx: int = 0) -> FileEntry:
    p = Path(f"/tmp/{name}.txt")
    e = FileEntry(path=p, original_name=name, new_name=name, extension="txt")
    return e


def test_search_replace() -> None:
    engine = RuleEngine([SearchReplaceRule(search="foo", replace="bar")])
    assert engine.apply_to_entry(_entry("foo_file"), 0) == "bar_file"


def test_prefix_suffix() -> None:
    engine = RuleEngine([PrefixRule(text="Pre_"), SuffixRule(text="_Suf")])
    assert engine.apply_to_entry(_entry("name"), 0) == "Pre_name_Suf"


def test_case_rule() -> None:
    engine = RuleEngine([CaseRule(mode=CaseMode.UPPER)])
    assert engine.apply_to_entry(_entry("hello"), 0) == "HELLO"


def test_numbering() -> None:
    engine = RuleEngine(
        [NumberingRule(start=1, padding=3, position=NumberPosition.PREFIX, separator="_")]
    )
    assert engine.apply_to_entry(_entry("photo"), 0) == "001_photo"
    assert engine.apply_to_entry(_entry("photo"), 2) == "003_photo"


def test_cleanup_invalid_windows() -> None:
    engine = RuleEngine([CleanupRule(modes=[CleanupMode.INVALID_WINDOWS])])
    assert engine.apply_to_entry(_entry('bad:name'), 0) == "bad_name"


def test_variables() -> None:
    engine = RuleEngine([VariablesRule(template="{name}_{index}")])
    assert engine.apply_to_entry(_entry("file"), 0) == "file_1"


def test_rule_chain() -> None:
    engine = RuleEngine(
        [
            SearchReplaceRule(search=" ", replace="_"),
            PrefixRule(text="Img_"),
            NumberingRule(start=10, padding=2, position=NumberPosition.SUFFIX, separator="_"),
            CaseRule(mode=CaseMode.LOWER),
        ]
    )
    result = engine.apply_to_entry(_entry("My Photo"), 0)
    assert result == "img_my_photo_10"
