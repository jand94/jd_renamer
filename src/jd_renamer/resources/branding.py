"""Pfade zu Icon und Logo (Entwicklung und PyInstaller)."""

from __future__ import annotations

import sys
from functools import lru_cache
from pathlib import Path

from PySide6.QtGui import QIcon, QPixmap

_PKG_RESOURCES = Path(__file__).resolve().parent


def resources_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS) / "jd_renamer" / "resources"
    return _PKG_RESOURCES


@lru_cache(maxsize=1)
def icon_file() -> Path | None:
    for name in ("icon.png", "icon.ico"):
        path = resources_dir() / name
        if path.exists():
            return path
    return None


@lru_cache(maxsize=1)
def logo_file() -> Path | None:
    path = resources_dir() / "logo.png"
    return path if path.exists() else None


def app_icon() -> QIcon:
    path = icon_file()
    if path is not None:
        return QIcon(str(path))
    return QIcon()


def logo_pixmap(max_height: int = 36) -> QPixmap | None:
    path = logo_file()
    if path is None:
        return None
    pixmap = QPixmap(str(path))
    if pixmap.isNull():
        return None
    return pixmap.scaledToHeight(max_height)
