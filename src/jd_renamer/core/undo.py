"""Undo-Manager für Rückgängig-Funktion."""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path


@dataclass
class UndoRecord:
    old_name: str
    new_name: str
    timestamp: str
    folder: str
    file_hash: str
    old_path: str
    new_path: str


@dataclass
class UndoBatch:
    batch_id: str
    created: str
    records: list[UndoRecord]


class UndoManager:
    def __init__(self, base_dir: Path | None = None) -> None:
        if base_dir is None:
            appdata = os.environ.get("APPDATA", str(Path.home()))
            base_dir = Path(appdata) / "JD Renamer" / "undo"
        self.base_dir = base_dir
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self._last_batch: UndoBatch | None = None

    def _log_path(self, dt: datetime | None = None) -> Path:
        dt = dt or datetime.now()
        return self.base_dir / f"undo_{dt.strftime('%Y-%m-%d')}.json"

    @staticmethod
    def _file_hash(path: Path) -> str:
        h = hashlib.sha256()
        try:
            with open(path, "rb") as f:
                for chunk in iter(lambda: f.read(65536), b""):
                    h.update(chunk)
        except OSError:
            h.update(str(path).encode())
        return h.hexdigest()

    def create_batch(self, records: list[tuple[Path, Path]]) -> UndoBatch:
        now = datetime.now()
        undo_records: list[UndoRecord] = []
        for old_path, new_path in records:
            undo_records.append(
                UndoRecord(
                    old_name=old_path.name,
                    new_name=new_path.name,
                    timestamp=now.isoformat(),
                    folder=str(old_path.parent),
                    file_hash=self._file_hash(new_path),
                    old_path=str(old_path),
                    new_path=str(new_path),
                )
            )
        batch = UndoBatch(
            batch_id=now.strftime("%Y%m%d_%H%M%S"),
            created=now.isoformat(),
            records=undo_records,
        )
        self._save_batch(batch)
        self._last_batch = batch
        return batch

    def _save_batch(self, batch: UndoBatch) -> None:
        path = self._log_path()
        existing: list[dict] = []
        if path.exists():
            try:
                existing = json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                existing = []
        existing.append(asdict(batch))
        path.write_text(json.dumps(existing, indent=2, ensure_ascii=False), encoding="utf-8")

    def load_last_batch(self) -> UndoBatch | None:
        if self._last_batch:
            return self._last_batch
        files = sorted(self.base_dir.glob("undo_*.json"), reverse=True)
        for fpath in files:
            try:
                data = json.loads(fpath.read_text(encoding="utf-8"))
                if data:
                    last = data[-1]
                    records = [UndoRecord(**r) for r in last["records"]]
                    batch = UndoBatch(
                        batch_id=last["batch_id"],
                        created=last["created"],
                        records=records,
                    )
                    self._last_batch = batch
                    return batch
            except (json.JSONDecodeError, KeyError, TypeError):
                continue
        return None

    def undo_last(self) -> tuple[int, int]:
        batch = self.load_last_batch()
        if not batch:
            return 0, 0
        ok, fail = 0, 0
        for record in reversed(batch.records):
            new_path = Path(record.new_path)
            old_path = Path(record.old_path)
            try:
                if new_path.exists():
                    os.rename(new_path, old_path)
                    ok += 1
                else:
                    fail += 1
            except OSError:
                fail += 1
        self._last_batch = None
        return ok, fail
