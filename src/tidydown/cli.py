"""CLI: scan (dry-run), run (--yes), undo."""
from __future__ import annotations

import json
import shutil
import sys
import uuid
from collections import Counter
from pathlib import Path

import click
from rich.console import Console
from rich.table import Table

from tidydown.log import batch_path, latest_batch, read_batch
from tidydown.planner import Move, plan_moves, unique_path, validate_by_date

console = Console()


def _plan(dir_path: str, by_date: str | None) -> list[Move]:
    if by_date is not None:
        validate_by_date(by_date)
    return plan_moves(Path(dir_path), by_date=by_date)


@click.group()
def main() -> None:
    """Sort messy folders by type or date, safely."""


@main.command()
@click.argument("dir", type=click.Path(exists=True, file_okay=False, resolve_path=True))
@click.option("--by-date", "by_date", default=None, help="Only files whose mtime is in YYYY-MM, into YYYY-MM/.")
def scan(dir: str, by_date: str | None) -> None:
    """Preview the proposed tree. Changes nothing."""
    try:
        moves = _plan(dir, by_date)
    except ValueError as exc:
        raise click.UsageError(str(exc)) from exc
    if not moves:
        console.print("Nothing to do.")
        return
    table = Table(title=f"tidydown scan: {dir}", show_lines=False)
    table.add_column("Source")
    table.add_column("Destination")
    for m in moves:
        table.add_row(m.src.name, str(m.dst.relative_to(dir)))
    console.print(table)
    counts = Counter(m.dst.parent.name for m in moves)
    console.print(f"{len(moves)} file(s) -> " + ", ".join(f"{k}: {v}" for k, v in sorted(counts.items())))


@main.command()
@click.argument("dir", type=click.Path(exists=True, file_okay=False, resolve_path=True))
@click.option("--by-date", "by_date", default=None, help="Only files whose mtime is in YYYY-MM, into YYYY-MM/.")
@click.option("--yes", is_flag=True, help="Required: confirm the moves.")
def run(dir: str, by_date: str | None, yes: bool) -> None:
    """Execute moves. Requires --yes; nothing moves without it."""
    if not yes:
        console.print("Refusing to move anything without --yes.", style="bold red")
        sys.exit(2)
    try:
        moves = _plan(dir, by_date)
    except ValueError as exc:
        raise click.UsageError(str(exc)) from exc
    if not moves:
        console.print("Nothing to do.")
        return
    batch_id = uuid.uuid4().hex
    log_path = batch_path(batch_id)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("w", encoding="utf-8") as fh:
        for m in moves:
            stat = m.src.stat()
            m.dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(m.src), str(m.dst))  # os.rename fast path; copy fallback cross-device
            fh.write(json.dumps({"batch_id": batch_id, "src": str(m.src), "dst": str(m.dst),
                                 "size": stat.st_size, "mtime": stat.st_mtime}, ensure_ascii=False) + "\n")
            fh.flush()
    console.print(f"Moved {len(moves)} file(s). Batch {batch_id} (undo log: {log_path})")


@main.command()
@click.option("--batch", "batch_id", default=None, help="Undo this batch id (default: most recent).")
def undo(batch_id: str | None) -> None:
    """Reverse moves from the JSONL undo log, in reverse order."""
    path = batch_path(batch_id) if batch_id else latest_batch()
    if path is None or not path.is_file():
        console.print("No undo batch found.", style="bold red")
        sys.exit(1)
    restored = 0
    for record in reversed(read_batch(path)):
        dst, src = Path(record["dst"]), Path(record["src"])
        if not dst.exists() or dst.is_symlink():
            continue
        target = unique_path(src)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(dst), str(target))
        restored += 1
    path.unlink()
    console.print(f"Restored {restored} file(s) from batch {path.stem}.")
