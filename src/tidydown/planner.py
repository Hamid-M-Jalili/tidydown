"""Pure planning: classify files and compute destinations. No mutation."""
from __future__ import annotations

import os
import re
import time
from dataclasses import dataclass
from pathlib import Path

EXTENSIONS: dict[str, set[str]] = {
    "images": {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".bmp", ".ico",
              ".tiff", ".tif", ".heic", ".heif", ".avif"},
    "docs": {".pdf", ".doc", ".docx", ".odt", ".rtf", ".txt", ".md", ".csv",
             ".tsv", ".xls", ".xlsx", ".ods", ".ppt", ".pptx", ".odp", ".epub",
             ".mobi", ".tex"},
    "video": {".mp4", ".mkv", ".mov", ".avi", ".webm", ".m4v", ".mpg", ".mpeg",
              ".wmv", ".flv", ".3gp"},
    "audio": {".mp3", ".wav", ".flac", ".ogg", ".m4a", ".aac", ".opus", ".wma",
              ".aif", ".aiff"},
    "archives": {".zip", ".tar", ".gz", ".tgz", ".bz2", ".xz", ".7z", ".rar",
                 ".zst", ".lz4", ".jar", ".war"},
    "code": {".py", ".js", ".ts", ".tsx", ".jsx", ".java", ".c", ".h", ".cpp",
             ".hpp", ".cs", ".go", ".rs", ".rb", ".php", ".html", ".css",
             ".scss", ".json", ".yaml", ".yml", ".toml", ".xml", ".sh", ".ps1",
             ".bat", ".sql", ".lua", ".swift", ".kt", ".scala", ".pl", ".r",
             ".ipynb"},
}
_BY_EXT: dict[str, str] = {ext: group for group, exts in EXTENSIONS.items() for ext in exts}
_BY_DATE_RE = re.compile(r"^(\d{4})-(\d{2})$")


@dataclass(frozen=True)
class Move:
    src: Path
    dst: Path


def classify(name: str) -> str:
    """Hidden (dot) files and unknown/no extensions go to 'other'."""
    if name.startswith("."):
        return "other"
    return _BY_EXT.get(Path(name).suffix.lower(), "other")


def validate_by_date(value: str) -> str:
    m = _BY_DATE_RE.match(value)
    if not m or not 1 <= int(m.group(2)) <= 12:
        raise ValueError(f"--by-date must be YYYY-MM with month 01-12, got {value!r}")
    return value


def unique_path(candidate: Path, reserved: set[Path] | None = None) -> Path:
    """Return candidate, or 'stem (n).suffix' for the first free n >= 1."""
    reserved = reserved if reserved is not None else set()
    if candidate not in reserved and not candidate.exists():
        return candidate
    stem, suffix = candidate.stem, candidate.suffix
    n = 1
    while True:
        alt = candidate.with_name(f"{stem} ({n}){suffix}")
        if alt not in reserved and not alt.exists():
            return alt
        n += 1


def plan_moves(source_dir: Path, by_date: str | None = None) -> list[Move]:
    """Top-level regular files only; symlinks and subdirectories are skipped.

    With by_date, only files whose local mtime falls in that YYYY-MM month
    are planned, into a YYYY-MM/ subfolder. Otherwise files go by type.
    """
    source_dir = Path(source_dir).expanduser()
    if not source_dir.is_dir():
        raise NotADirectoryError(f"not a directory: {source_dir}")
    if by_date is not None:
        validate_by_date(by_date)
    reserved: set[Path] = set()
    moves: list[Move] = []
    for entry in sorted(os.scandir(source_dir), key=lambda e: e.name):
        if entry.is_symlink() or not entry.is_file(follow_symlinks=False):
            continue
        src = Path(entry.path)
        if by_date is not None:
            lt = time.localtime(entry.stat(follow_symlinks=False).st_mtime)
            if f"{lt.tm_year:04d}-{lt.tm_mon:02d}" != by_date:
                continue
            subdir = by_date
        else:
            subdir = classify(entry.name)
        dst = unique_path(source_dir / subdir / entry.name, reserved)
        reserved.add(dst)
        moves.append(Move(src=src, dst=dst))
    return moves
