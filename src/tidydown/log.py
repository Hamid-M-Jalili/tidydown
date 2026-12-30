"""Undo log: one JSONL file per batch under ~/.tidydown/batches/ (or $TIDYDOWN_HOME)."""
from __future__ import annotations

import json
import os
from pathlib import Path


def batches_dir() -> Path:
    home = os.environ.get("TIDYDOWN_HOME")
    base = Path(home) if home else Path.home() / ".tidydown"
    return base / "batches"


def batch_path(batch_id: str) -> Path:
    return batches_dir() / f"{batch_id}.jsonl"


def latest_batch() -> Path | None:
    d = batches_dir()
    if not d.is_dir():
        return None
    files = [p for p in d.glob("*.jsonl") if p.is_file()]
    return max(files, key=lambda p: p.stat().st_mtime) if files else None


def read_batch(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
