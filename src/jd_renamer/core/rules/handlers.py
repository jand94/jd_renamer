"""Einzelne Regelimplementierungen."""

from __future__ import annotations

import re
import unicodedata
from datetime import datetime

from jd_renamer.core.rules.context import RuleContext
from jd_renamer.metadata import get_exif_date, get_filesystem_date, get_metadata_value
from jd_renamer.models.rule import (
    CaseMode,
    CaseRule,
    CharReplaceRule,
    CleanupMode,
    CleanupRule,
    DateRule,
    DateSource,
    MetadataRule,
    NumberPosition,
    NumberingRule,
    PrefixRule,
    RemoveRule,
    SearchReplaceRule,
    SuffixRule,
    VariablesRule,
)

UMLAUT_MAP = str.maketrans(
    {
        "ä": "ae",
        "ö": "oe",
        "ü": "ue",
        "Ä": "Ae",
        "Ö": "Oe",
        "Ü": "Ue",
        "ß": "ss",
    }
)

INVALID_WINDOWS = re.compile(r'[\\/:*?"<>|]')


def apply_search_replace(name: str, rule: SearchReplaceRule) -> str:
    if not rule.search:
        return name
    if rule.use_regex:
        flags = 0 if rule.case_sensitive else re.IGNORECASE
        return re.sub(rule.search, rule.replace, name, flags=flags)
    if rule.case_sensitive:
        return name.replace(rule.search, rule.replace)
    pattern = re.compile(re.escape(rule.search), re.IGNORECASE)
    return pattern.sub(rule.replace, name)


def apply_case(name: str, rule: CaseRule) -> str:
    if rule.mode == CaseMode.UPPER:
        return name.upper()
    if rule.mode == CaseMode.LOWER:
        return name.lower()
    if rule.mode == CaseMode.TITLE:
        return name.title()
    if rule.mode == CaseMode.CAPITALIZE:
        return name.capitalize()
    return name


def apply_remove(name: str, rule: RemoveRule) -> str:
    if not rule.text:
        return name
    if rule.use_regex:
        return re.sub(rule.text, "", name)
    return name.replace(rule.text, "")


def apply_char_replace(name: str, rule: CharReplaceRule) -> str:
    if not rule.old_char:
        return name
    return name.replace(rule.old_char, rule.new_char)


def apply_prefix(name: str, rule: PrefixRule) -> str:
    return f"{rule.text}{name}"


def apply_suffix(name: str, rule: SuffixRule) -> str:
    return f"{name}{rule.text}"


def apply_numbering(name: str, rule: NumberingRule, ctx: RuleContext) -> str:
    num = rule.start + ctx.index * rule.step
    formatted = str(num).zfill(rule.padding)
    if rule.position == NumberPosition.PREFIX:
        return f"{formatted}{rule.separator}{name}" if rule.separator else f"{formatted}{name}"
    if rule.position == NumberPosition.SUFFIX:
        return f"{name}{rule.separator}{formatted}" if rule.separator else f"{name}{formatted}"
    return f"{name}{rule.separator}{formatted}"


def _format_date(dt: datetime, fmt: str) -> str:
    mapping = {
        "yyyy": "%Y",
        "MM": "%m",
        "dd": "%d",
        "HH": "%H",
        "mm": "%M",
        "ss": "%S",
    }
    py_fmt = fmt
    for k, v in mapping.items():
        py_fmt = py_fmt.replace(k, v)
    return dt.strftime(py_fmt)


def apply_date(name: str, rule: DateRule, ctx: RuleContext) -> str:
    dt: datetime | None = None
    if rule.source == DateSource.TODAY:
        dt = datetime.now()
    elif rule.source == DateSource.EXIF:
        dt = get_exif_date(ctx.file_path)
    elif rule.source == DateSource.FILESYSTEM:
        dt = ctx.mtime or get_filesystem_date(ctx.file_path)
    if dt is None:
        return name
    formatted = _format_date(dt, rule.format)
    return f"{formatted}_{name}" if name else formatted


def apply_metadata(name: str, rule: MetadataRule, ctx: RuleContext) -> str:
    cache_key = f"{rule.source}:{rule.field_name}"
    cached = ctx.get_cached_metadata(cache_key)
    if cached is None:
        value = get_metadata_value(ctx.file_path, rule.source, rule.field_name)
        ctx.cache_metadata(cache_key, value)
        cached = value
    return cached or rule.fallback or name


def apply_cleanup(name: str, rule: CleanupRule) -> str:
    result = name
    for mode in rule.modes:
        if mode == CleanupMode.TRIM_SPACES:
            result = result.strip()
        elif mode == CleanupMode.UMLAUTS:
            result = result.translate(UMLAUT_MAP)
        elif mode == CleanupMode.SPECIAL_CHARS:
            result = re.sub(r"[^\w\s\-_.]", "", result, flags=re.UNICODE)
        elif mode == CleanupMode.INVALID_WINDOWS:
            result = INVALID_WINDOWS.sub("_", result)
        elif mode == CleanupMode.MULTIPLE_SPACES:
            result = re.sub(r"\s+", " ", result)
        elif mode == CleanupMode.UNICODE_NFKC:
            result = unicodedata.normalize("NFKC", result)
    return result


def apply_variables(name: str, rule: VariablesRule, ctx: RuleContext) -> str:
    dt = ctx.mtime or datetime.now()
    replacements = {
        "{name}": ctx.original_name,
        "{ext}": ctx.extension,
        "{index}": str(ctx.index + 1),
        "{date}": dt.strftime("%Y-%m-%d"),
        "{current}": name,
    }
    result = rule.template
    for key, val in replacements.items():
        result = result.replace(key, val)
    return result
