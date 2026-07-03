"""Single-Instance über Windows-Mutex und Pending-Datei (Explorer-Mehrfachstart)."""

from __future__ import annotations

import ctypes
import json
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

MUTEX_NAME = "Global\\JDRenamerMutex"
ERROR_ALREADY_EXISTS = 183

kernel32 = ctypes.windll.kernel32

PENDING_FILE = Path(tempfile.gettempdir()) / "jd_renamer_pending_paths.json"

_primary_mutex_handle: int | None = None


@dataclass
class PendingLaunch:
    paths: list[str]
    preset: str | None = None


def _acquire_mutex() -> int:
    handle = kernel32.CreateMutexW(None, False, MUTEX_NAME)
    if not handle:
        raise OSError("Mutex konnte nicht erstellt werden.")
    kernel32.WaitForSingleObject(handle, 0xFFFFFFFF)
    return handle


def _release_mutex(handle: int) -> None:
    kernel32.ReleaseMutex(handle)
    kernel32.CloseHandle(handle)


def _read_pending_locked() -> PendingLaunch:
    if not PENDING_FILE.exists():
        return PendingLaunch(paths=[])
    try:
        data = json.loads(PENDING_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return PendingLaunch(paths=[])
    if isinstance(data, list):
        return PendingLaunch(paths=[str(p) for p in data if p])
    if isinstance(data, dict):
        paths = data.get("paths", [])
        preset = data.get("preset")
        return PendingLaunch(
            paths=[str(p) for p in paths if p],
            preset=str(preset) if preset else None,
        )
    return PendingLaunch(paths=[])


def _write_pending_locked(launch: PendingLaunch) -> None:
    payload = {"paths": launch.paths}
    if launch.preset:
        payload["preset"] = launch.preset
    PENDING_FILE.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def append_pending_paths(paths: list[str], *, preset: str | None = None) -> None:
    if not paths and not preset:
        return
    handle = _acquire_mutex()
    try:
        pending = _read_pending_locked()
        if preset and pending.preset and pending.preset != preset:
            pending = PendingLaunch(paths=[], preset=preset)
        elif preset and not pending.preset:
            pending.preset = preset
        for path in paths:
            if path not in pending.paths:
                pending.paths.append(path)
        _write_pending_locked(pending)
    finally:
        _release_mutex(handle)


def drain_pending_paths() -> list[str]:
    return drain_pending_launch().paths


def drain_pending_launch() -> PendingLaunch:
    handle = _acquire_mutex()
    try:
        pending = _read_pending_locked()
        if PENDING_FILE.exists():
            try:
                PENDING_FILE.unlink()
            except OSError:
                pass
        return pending
    finally:
        _release_mutex(handle)


def claim_primary() -> bool:
    """True = Hauptinstanz. Mutex bleibt bis release_primary() gehalten."""
    global _primary_mutex_handle
    handle = kernel32.CreateMutexW(None, False, MUTEX_NAME)
    if not handle:
        return False
    if kernel32.GetLastError() == ERROR_ALREADY_EXISTS:
        kernel32.CloseHandle(handle)
        return False
    _primary_mutex_handle = handle
    return True


def release_primary() -> None:
    global _primary_mutex_handle
    if _primary_mutex_handle:
        kernel32.CloseHandle(_primary_mutex_handle)
        _primary_mutex_handle = None


def handle_secondary_launch(paths: list[str], *, preset: str | None = None) -> None:
    append_pending_paths(paths, preset=preset)
    if preset or not paths:
        return
    try:
        from PySide6.QtCore import QCoreApplication, QThread
        from PySide6.QtNetwork import QLocalSocket

        if QCoreApplication.instance() is None:
            QCoreApplication(sys.argv)

        payload = json.dumps(paths).encode("utf-8")
        for _ in range(60):
            socket = QLocalSocket()
            socket.connectToServer("JDRenamerSingleInstance")
            if socket.waitForConnected(200):
                socket.write(payload)
                socket.waitForBytesWritten(1500)
                socket.disconnectFromServer()
                return
            QThread.msleep(100)
    except Exception:
        pass
