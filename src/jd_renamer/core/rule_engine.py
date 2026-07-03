"""Regel-Engine: wendet Regeln sequentiell auf Dateinamen an."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from typing import TYPE_CHECKING

from jd_renamer.core.rules.context import RuleContext
from jd_renamer.core.rules.handlers import (
    apply_case,
    apply_char_replace,
    apply_cleanup,
    apply_date,
    apply_metadata,
    apply_numbering,
    apply_prefix,
    apply_remove,
    apply_search_replace,
    apply_suffix,
    apply_variables,
)
from jd_renamer.models.file_entry import FileEntry
from jd_renamer.models.rule import (
    CaseRule,
    CharReplaceRule,
    CleanupRule,
    DateRule,
    MetadataRule,
    NumberingRule,
    PrefixRule,
    RemoveRule,
    Rule,
    SearchReplaceRule,
    SuffixRule,
    VariablesRule,
)

if TYPE_CHECKING:
    pass


class RuleEngine:
    def __init__(self, rules: list[Rule] | None = None) -> None:
        self.rules: list[Rule] = list(rules or [])

    def set_rules(self, rules: list[Rule]) -> None:
        self.rules = list(rules)

    def apply_to_entry(self, entry: FileEntry, index: int) -> str:
        ctx = RuleContext(
            index=index,
            file_path=entry.path,
            extension=entry.extension,
            original_name=entry.original_name,
            mtime=entry.mtime,
            is_directory=entry.is_directory,
        )
        name = entry.original_name
        for rule in self.rules:
            name = self._apply_rule(name, rule, ctx)
        return name

    def apply_all(self, entries: list[FileEntry]) -> None:
        for i, entry in enumerate(entries):
            entry.reset_preview()
            entry.new_name = self.apply_to_entry(entry, i)

    def apply_all_parallel(self, entries: list[FileEntry], max_workers: int = 4) -> None:
        if len(entries) < 500:
            self.apply_all(entries)
            return
        for entry in entries:
            entry.reset_preview()

        def process(idx_entry: tuple[int, FileEntry]) -> tuple[int, str]:
            idx, entry = idx_entry
            return idx, self.apply_to_entry(entry, idx)

        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            results = pool.map(process, enumerate(entries))
            for idx, new_name in results:
                entries[idx].new_name = new_name

    def _apply_rule(self, name: str, rule: Rule, ctx: RuleContext) -> str:
        if isinstance(rule, SearchReplaceRule):
            return apply_search_replace(name, rule)
        if isinstance(rule, CaseRule):
            return apply_case(name, rule)
        if isinstance(rule, RemoveRule):
            return apply_remove(name, rule)
        if isinstance(rule, CharReplaceRule):
            return apply_char_replace(name, rule)
        if isinstance(rule, PrefixRule):
            return apply_prefix(name, rule)
        if isinstance(rule, SuffixRule):
            return apply_suffix(name, rule)
        if isinstance(rule, NumberingRule):
            return apply_numbering(name, rule, ctx)
        if isinstance(rule, DateRule):
            return apply_date(name, rule, ctx)
        if isinstance(rule, MetadataRule):
            return apply_metadata(name, rule, ctx)
        if isinstance(rule, CleanupRule):
            return apply_cleanup(name, rule)
        if isinstance(rule, VariablesRule):
            return apply_variables(name, rule, ctx)
        return name
