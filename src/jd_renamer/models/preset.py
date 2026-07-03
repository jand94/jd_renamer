"""Preset-Modell für gespeicherte Regelketten."""

from __future__ import annotations

from pydantic import BaseModel, Field

from jd_renamer.models.rule import Rule


class Preset(BaseModel):
    name: str
    description: str = ""
    rules: list[Rule] = Field(default_factory=list)
    context_menu: bool = False
    recursive_scan: bool = False
    create_backup: bool = False
