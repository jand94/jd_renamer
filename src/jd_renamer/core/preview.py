"""Live-Vorschau-Generator."""

from __future__ import annotations

from jd_renamer.core.rule_engine import RuleEngine
from jd_renamer.core.validator import Validator
from jd_renamer.models.file_entry import FileEntry
from jd_renamer.models.rule import Rule


class PreviewGenerator:
    def __init__(self, engine: RuleEngine | None = None) -> None:
        self.engine = engine or RuleEngine()
        self.validator = Validator()

    def update_rules(self, rules: list[Rule]) -> None:
        self.engine.set_rules(rules)

    def generate(self, entries: list[FileEntry], *, parallel: bool = False) -> None:
        if parallel and len(entries) >= 500:
            self.engine.apply_all_parallel(entries)
        else:
            self.engine.apply_all(entries)
        self.validator.validate(entries)
