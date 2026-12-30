import json, os
from pathlib import Path
import pytest
from click.testing import CliRunner
from tidydown.cli import main
from tidydown.planner import plan_moves

@pytest.fixture(autouse=True)
def _home(tmp_path, monkeypatch):
    monkeypatch.setenv("TIDYDOWN_HOME", str(tmp_path / "home"))
    return tmp_path

def _run(tmp_path, *args):
    r = CliRunner().invoke(main, list(args))
    assert r.exit_code == 0, r.output
    return r

def test_scan_changes_nothing_and_matches_run(tmp_path):
    (tmp_path / "a.png").write_bytes(b"img"); (tmp_path / "b.pdf").write_bytes(b"doc")
    planned = plan_moves(tmp_path)
    out = _run(tmp_path, "scan", str(tmp_path)).output
    assert "images" in out and "docs" in out
    assert (tmp_path / "a.png").exists() and not (tmp_path / "images").exists()
    _run(tmp_path, "run", str(tmp_path), "--yes")
    for m in planned: assert m.dst.exists() and not m.src.exists()

def test_run_requires_yes(tmp_path):
    (tmp_path / "a.png").write_bytes(b"x")
    r = CliRunner().invoke(main, ["run", str(tmp_path)])
    assert r.exit_code == 2 and (tmp_path / "a.png").exists()

def test_run_then_undo_restores_byte_for_byte(tmp_path):
    (tmp_path / "a.png").write_bytes(b"\x00\xffimg"); (tmp_path / "b.txt").write_bytes(b"hello")
    _run(tmp_path, "run", str(tmp_path), "--yes")
    assert (tmp_path / "images" / "a.png").exists()
    _run(tmp_path, "undo")
    assert (tmp_path / "a.png").read_bytes() == b"\x00\xffimg" and (tmp_path / "b.txt").read_bytes() == b"hello"
    assert not (tmp_path / "images" / "a.png").exists()

def test_undo_by_batch_id(tmp_path):
    (tmp_path / "a.png").write_bytes(b"x")
    _run(tmp_path, "run", str(tmp_path), "--yes")
    batch = next((tmp_path / "home" / "batches").glob("*.jsonl"))
    _run(tmp_path, "undo", "--batch", batch.stem)
    assert (tmp_path / "a.png").exists() and not batch.exists()

def test_undo_no_batch_exits_1(tmp_path):
    assert CliRunner().invoke(main, ["undo"]).exit_code == 1

def test_by_date_cli(tmp_path):
    import datetime
    p = tmp_path / "a.txt"; p.write_bytes(b"x")
    os.utime(p, (datetime.datetime(2026, 12, 5, tzinfo=datetime.timezone.utc).timestamp(),) * 2)
    _run(tmp_path, "run", str(tmp_path), "--by-date", "2026-12", "--yes")
    assert (tmp_path / "2026-12" / "a.txt").exists()
