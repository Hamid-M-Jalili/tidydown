import os
from pathlib import Path
import pytest
from tidydown.planner import classify, plan_moves, unique_path, validate_by_date

def mk(tmp_path, name, data=b"x", mtime=None):
    p = tmp_path / name; p.write_bytes(data)
    if mtime is not None: os.utime(p, (mtime, mtime))
    return p

@pytest.mark.parametrize("name,group", [
    ("a.PNG", "images"), ("a.pdf", "docs"), ("a.mp4", "video"), ("a.mp3", "audio"),
    ("a.zip", "archives"), ("a.py", "code"), ("a.xyz", "other"), ("noext", "other"),
    (".gitignore", "other"), (".hidden.png", "other"), ("photo.JPEG", "images"),
])
def test_classify(name, group): assert classify(name) == group

def test_plan_by_type(tmp_path):
    mk(tmp_path, "a.png"); mk(tmp_path, "b.pdf"); mk(tmp_path, "c")
    moves = plan_moves(tmp_path)
    assert {m.src.name: m.dst.parent.name for m in moves} == {"a.png": "images", "b.pdf": "docs", "c": "other"}

def test_collision_with_existing_dest(tmp_path):
    mk(tmp_path, "a.png"); (tmp_path / "images").mkdir(); mk(tmp_path / "images", "a.png")
    assert plan_moves(tmp_path)[0].dst.name == "a (1).png"

def test_collision_double(tmp_path):
    mk(tmp_path, "a.png"); d = tmp_path / "images"; d.mkdir(); mk(d, "a.png"); mk(d, "a (1).png")
    assert plan_moves(tmp_path)[0].dst.name == "a (2).png"

def test_unique_path_no_ext(tmp_path):
    p = tmp_path / "file"; p.write_bytes(b"")
    assert unique_path(p).name == "file (1)"

def test_skips_symlinks_dirs_and_includes_empty_unicode(tmp_path):
    mk(tmp_path, "empty.txt", b""); mk(tmp_path, "caf\u00e9 \U0001f600.png")
    (tmp_path / "sub").mkdir(); mk(tmp_path / "sub", "nested.png")
    try: os.symlink(tmp_path / "empty.txt", tmp_path / "link.png")
    except OSError: pytest.skip("symlinks unavailable")
    names = {m.src.name for m in plan_moves(tmp_path)}
    assert names == {"empty.txt", "caf\u00e9 \U0001f600.png"}

def test_by_date_filters_by_mtime(tmp_path):
    import datetime
    mk(tmp_path, "in.txt", mtime=datetime.datetime(2026, 12, 5, tzinfo=datetime.timezone.utc).timestamp())
    mk(tmp_path, "out.txt", mtime=datetime.datetime(2026, 11, 5, tzinfo=datetime.timezone.utc).timestamp())
    moves = plan_moves(tmp_path, by_date="2026-12")
    assert [m.src.name for m in moves] == ["in.txt"] and moves[0].dst.parent.name == "2026-12"

@pytest.mark.parametrize("bad", ["2026-13", "2026-1", "12-2026", "2026/12"])
def test_validate_by_date(bad):
    with pytest.raises(ValueError): validate_by_date(bad)

def test_plan_is_deterministic_and_pure(tmp_path):
    mk(tmp_path, "b.png"); mk(tmp_path, "a.png")
    assert plan_moves(tmp_path) == plan_moves(tmp_path)
    assert (tmp_path / "a.png").exists() and not (tmp_path / "images").exists()
