"""Benchmark für Scan-Performance."""

from __future__ import annotations

import tempfile
import time
from pathlib import Path

from jd_renamer.core.preview import PreviewGenerator
from jd_renamer.core.scanner import Scanner
from jd_renamer.models.rule import PrefixRule


def run_benchmark(count: int = 1000) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for i in range(count):
            (root / f"file_{i:06d}.txt").write_text("x")
        start = time.perf_counter()
        entries = Scanner(recursive=False).scan_paths([root])
        scan_time = time.perf_counter() - start
        start = time.perf_counter()
        PreviewGenerator().generate(entries)
        preview_time = time.perf_counter() - start
        print(f"Dateien: {count}")
        print(f"Scan: {scan_time:.3f}s")
        print(f"Preview: {preview_time:.3f}s")
        print(f"Gesamt: {scan_time + preview_time:.3f}s")


if __name__ == "__main__":
    run_benchmark(1000)
