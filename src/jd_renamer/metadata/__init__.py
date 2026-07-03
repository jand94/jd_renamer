"""Metadaten-Extraktion für Datum- und Metadaten-Regeln."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from jd_renamer.models.rule import MetadataSource


def get_filesystem_date(path: Path) -> datetime | None:
    try:
        return datetime.fromtimestamp(path.stat().st_mtime)
    except OSError:
        return None


def get_exif_date(path: Path) -> datetime | None:
    try:
        from PIL import Image
        from PIL.ExifTags import TAGS

        with Image.open(path) as img:
            exif = img.getexif()
            if not exif:
                return None
            for tag_id, value in exif.items():
                tag = TAGS.get(tag_id, tag_id)
                if tag in ("DateTimeOriginal", "DateTime", "DateTimeDigitized") and value:
                    return datetime.strptime(str(value), "%Y:%m:%d %H:%M:%S")
    except Exception:
        pass
    return get_filesystem_date(path)


def get_metadata_value(path: Path, source: MetadataSource, field_name: str) -> str:
    ext = path.suffix.lower()
    try:
        if source == MetadataSource.JPEG and ext in (".jpg", ".jpeg"):
            return _jpeg_metadata(path, field_name)
        if source == MetadataSource.PNG and ext == ".png":
            return _png_metadata(path, field_name)
        if source == MetadataSource.MP3 and ext == ".mp3":
            return _mp3_metadata(path, field_name)
        if source == MetadataSource.PDF and ext == ".pdf":
            return _pdf_metadata(path, field_name)
        if source == MetadataSource.WORD and ext in (".docx",):
            return _word_metadata(path, field_name)
        if source == MetadataSource.EXCEL and ext in (".xlsx",):
            return _excel_metadata(path, field_name)
        if source == MetadataSource.VIDEO and ext in (".mp4", ".avi", ".mkv", ".mov", ".wmv"):
            return _video_metadata(path, field_name)
    except Exception:
        pass
    return ""


def _jpeg_metadata(path: Path, field_name: str) -> str:
    from PIL import Image

    with Image.open(path) as img:
        if field_name == "date":
            dt = get_exif_date(path)
            return dt.strftime("%Y-%m-%d") if dt else ""
        exif = img.getexif()
        if exif and field_name in ("make", "model"):
            from PIL.ExifTags import TAGS

            for tag_id, value in exif.items():
                if TAGS.get(tag_id, "").lower() == field_name:
                    return str(value)
    return path.stem


def _png_metadata(path: Path, field_name: str) -> str:
    from PIL import Image

    with Image.open(path) as img:
        if field_name == "title" and "Title" in img.info:
            return str(img.info["Title"])
    return path.stem


def _mp3_metadata(path: Path, field_name: str) -> str:
    from mutagen.easyid3 import EasyID3
    from mutagen.id3 import ID3NoHeaderError

    try:
        tags = EasyID3(path)
        key_map = {"title": "title", "artist": "artist", "album": "album"}
        key = key_map.get(field_name, field_name)
        if key in tags:
            return tags[key][0]
    except ID3NoHeaderError:
        pass
    return path.stem


def _pdf_metadata(path: Path, field_name: str) -> str:
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    meta = reader.metadata
    if meta:
        attr_map = {
            "title": "/Title",
            "author": "/Author",
            "subject": "/Subject",
        }
        attr = attr_map.get(field_name, f"/{field_name.capitalize()}")
        val = meta.get(attr) if hasattr(meta, "get") else getattr(meta, field_name, None)
        if val:
            return str(val)
    return path.stem


def _word_metadata(path: Path, field_name: str) -> str:
    from docx import Document

    doc = Document(str(path))
    props = doc.core_properties
    val = getattr(props, field_name, None)
    return str(val) if val else path.stem


def _excel_metadata(path: Path, field_name: str) -> str:
    from openpyxl import load_workbook

    wb = load_workbook(str(path), read_only=True)
    props = wb.properties
    val = getattr(props, field_name, None)
    wb.close()
    return str(val) if val else path.stem


def _video_metadata(path: Path, field_name: str) -> str:
    try:
        from pymediainfo import MediaInfo

        info = MediaInfo.parse(str(path))
        for track in info.tracks:
            if track.track_type == "General":
                val = getattr(track, field_name, None) or getattr(track, f"{field_name}_string", None)
                if val:
                    return str(val)
    except Exception:
        pass
    return path.stem
