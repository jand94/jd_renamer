"""Serialisierbare Regel-Definitionen für die Regel-Engine."""

from __future__ import annotations

from enum import Enum
from typing import Annotated, Literal, Union

from pydantic import BaseModel, Field


class CaseMode(str, Enum):
    UPPER = "upper"
    LOWER = "lower"
    TITLE = "title"
    CAPITALIZE = "capitalize"


class NumberPosition(str, Enum):
    PREFIX = "prefix"
    SUFFIX = "suffix"
    SEPARATOR = "separator"


class DateSource(str, Enum):
    FILESYSTEM = "filesystem"
    EXIF = "exif"
    TODAY = "today"
    CUSTOM = "custom"


class MetadataSource(str, Enum):
    JPEG = "jpeg"
    PNG = "png"
    MP3 = "mp3"
    PDF = "pdf"
    WORD = "word"
    EXCEL = "excel"
    VIDEO = "video"


class CleanupMode(str, Enum):
    TRIM_SPACES = "trim_spaces"
    UMLAUTS = "umlauts"
    SPECIAL_CHARS = "special_chars"
    INVALID_WINDOWS = "invalid_windows"
    MULTIPLE_SPACES = "multiple_spaces"
    UNICODE_NFKC = "unicode_nfkc"


class SearchReplaceRule(BaseModel):
    type: Literal["search_replace"] = "search_replace"
    search: str = ""
    replace: str = ""
    use_regex: bool = False
    case_sensitive: bool = True


class CaseRule(BaseModel):
    type: Literal["case"] = "case"
    mode: CaseMode = CaseMode.LOWER


class RemoveRule(BaseModel):
    type: Literal["remove"] = "remove"
    text: str = ""
    use_regex: bool = False


class CharReplaceRule(BaseModel):
    type: Literal["char_replace"] = "char_replace"
    old_char: str = ""
    new_char: str = ""


class PrefixRule(BaseModel):
    type: Literal["prefix"] = "prefix"
    text: str = ""


class SuffixRule(BaseModel):
    type: Literal["suffix"] = "suffix"
    text: str = ""


class NumberingRule(BaseModel):
    type: Literal["numbering"] = "numbering"
    start: int = 1
    step: int = 1
    padding: int = 3
    position: NumberPosition = NumberPosition.SUFFIX
    separator: str = "_"


class DateRule(BaseModel):
    type: Literal["date"] = "date"
    source: DateSource = DateSource.FILESYSTEM
    format: str = "yyyy-MM-dd"


class MetadataRule(BaseModel):
    type: Literal["metadata"] = "metadata"
    source: MetadataSource = MetadataSource.JPEG
    field_name: str = "title"
    fallback: str = ""


class CleanupRule(BaseModel):
    type: Literal["cleanup"] = "cleanup"
    modes: list[CleanupMode] = Field(default_factory=lambda: [CleanupMode.INVALID_WINDOWS])


class VariablesRule(BaseModel):
    type: Literal["variables"] = "variables"
    template: str = "{name}"


Rule = Annotated[
    Union[
        SearchReplaceRule,
        CaseRule,
        RemoveRule,
        CharReplaceRule,
        PrefixRule,
        SuffixRule,
        NumberingRule,
        DateRule,
        MetadataRule,
        CleanupRule,
        VariablesRule,
    ],
    Field(discriminator="type"),
]
