import os
from click.testing import CliRunner
from tidydown.cli import main

def test_500_file_round_trip(tmp_path, monkeypatch):
    monkeypatch.setenv("TIDYDOWN_HOME", str(tmp_path / "home"))
    exts = [".png", ".pdf", ".mp4", ".mp3", ".zip", ".py", ".xyz"]
    original = {}
    for i in range(500):
        name = f"file_{i:03d}{exts[i % len(exts)]}"
        data = bytes([i % 256]) * (i % 17)
        (tmp_path / name).write_bytes(data); original[name] = data
    r = CliRunner().invoke(main, ["run", str(tmp_path), "--yes"]); assert r.exit_code == 0, r.output
    assert len([p for p in tmp_path.glob("*/*") if p.is_file() and p.parent.name != "batches"]) == 500
    r = CliRunner().invoke(main, ["undo"]); assert r.exit_code == 0, r.output
    assert {p.name: p.read_bytes() for p in tmp_path.iterdir() if p.is_file()} == original
