"""Runnable demo: messy folder -> scan -> run --yes -> undo -> --by-date.

Usage:  uv run python demo.py
Leaves the demo folder at ./demo-output/ for inspection.
"""
from __future__ import annotations

import datetime
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEMO = ROOT / "demo-output"
MESSY = DEMO / "Downloads"
HOME = DEMO / ".tidydown-home"


def tidydown(*args: str) -> None:
    env = {**os.environ, "TIDYDOWN_HOME": str(HOME), "PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "utf-8"}
    print(f"\n$ tidydown {' '.join(args)}")
    subprocess.run([sys.executable, "-m", "tidydown", *args], check=True, env=env)


def tree(root: Path, label: str) -> None:
    print(f"\n--- {label} ---")
    for p in sorted(root.rglob("*")):
        if p.is_file() and ".tidydown-home" not in p.parts:
            print(f"  {p.relative_to(root)}")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    shutil.rmtree(DEMO, ignore_errors=True)
    MESSY.mkdir(parents=True)
    files = {
        "photo.png": b"\x89PNG fake image",
        "vacation.JPG": b"jpeg bytes",
        "report.pdf": b"%PDF-1.4",
        "song.mp3": b"ID3 audio",
        "movie.mkv": b"EBML video",
        "backup.zip": b"PK zip",
        "script.py": b"print('hi')",
        "notes": b"no extension",
        ".gitignore": b"*.pyc",
        "empty.txt": b"",
        "caf\u00e9 \U0001f600.png": b"unicode name",
    }
    for name, data in files.items():
        (MESSY / name).write_bytes(data)
    # Pre-existing destination -> collision: photo.png must become "photo (1).png"
    (MESSY / "images").mkdir()
    (MESSY / "images" / "photo.png").write_bytes(b"already here")
    # Dated files for the --by-date demo (mtime in 2026-12)
    stamp = datetime.datetime(2026, 12, 5, tzinfo=datetime.timezone.utc).timestamp()
    for name in ("report.pdf", "song.mp3"):
        os.utime(MESSY / name, (stamp, stamp))
    nov = datetime.datetime(2026, 11, 15, tzinfo=datetime.timezone.utc).timestamp()
    for p in MESSY.iterdir():
        if p.is_file() and p.name not in ("report.pdf", "song.mp3"): os.utime(p, (nov, nov))
    original = {p.name: p.read_bytes() for p in MESSY.iterdir() if p.is_file()}

    tree(MESSY, "1. Messy folder (before)")
    tidydown("scan", str(MESSY))                       # dry-run: changes nothing
    print("\n$ tidydown run (no --yes) -> refused, exit 2")
    subprocess.run([sys.executable, "-m", "tidydown", "run", str(MESSY)],
                   env={**os.environ, "TIDYDOWN_HOME": str(HOME), "PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "utf-8"})
    tidydown("run", str(MESSY), "--yes")               # by type
    tree(MESSY, "2. After run --yes (by type)")
    assert (MESSY / "images" / "photo (1).png").exists(), "collision suffix missing"
    tidydown("undo")                                   # reverse the batch
    tree(MESSY, "3. After undo")
    assert {p.name: p.read_bytes() for p in MESSY.iterdir() if p.is_file()} == original
    tidydown("run", str(MESSY), "--by-date", "2026-12", "--yes")  # only Dec-2026 mtimes
    tree(MESSY, "4. After run --by-date 2026-12 --yes")
    assert (MESSY / "2026-12" / "report.pdf").exists()
    tidydown("undo")
    assert {p.name: p.read_bytes() for p in MESSY.iterdir() if p.is_file()} == original
    print("\nDEMO PASSED: undo restored every file byte-for-byte.")


if __name__ == "__main__":
    main()
