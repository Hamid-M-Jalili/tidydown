# tidydown

Sort a messy folder by type or date, safely: `scan` previews, `run --yes` moves, `undo` reverses it.


## Demo

```powershell
uv run python demo.py   # messy folder -> scan -> run --yes -> undo -> --by-date
```
## Install

```powershell
uv sync
uv run tidydown --help
```

## Usage

```powershell
tidydown scan  C:\Users\me\Downloads          # dry-run preview, changes nothing
tidydown run   C:\Users\me\Downloads --yes    # moves; --yes is required
tidydown run   C:\Users\me\Downloads --by-date 2026-12 --yes  # only files with mtime in 2026-12 -> 2026-12/
tidydown undo                              # reverse most recent batch
tidydown undo --batch <batch-id>           # reverse a specific batch
```

## Safety

- **Undo log:** one JSONL file per batch at `~/.tidydown/batches/<batch-id>.jsonl` (override with `$TIDYDOWN_HOME`). Each line: `batch_id`, `src`, `dst`, `size`, `mtime`. Written after each move, so a crash mid-run still leaves a reversible log. `undo` deletes the batch file.
- **Collisions:** never overwrite — `file (1).ext`, `file (2).ext`, ... checked against both existing destinations and already-planned moves.
- **Skips:** symlinks and subdirectories (top-level only). Hidden, extensionless, and empty files go to `other/`.
- **Moves:** `shutil.move` (atomic `os.rename` within a filesystem, copy fallback across devices).

## Groups

| Folder | Extensions |
|---|---|
| `images/` | png, jpg, jpeg, gif, webp, svg, bmp, ico, tiff, heic, avif |
| `docs/` | pdf, docx, txt, md, csv, xlsx, pptx, epub, ... |
| `video/` | mp4, mkv, mov, avi, webm, ... |
| `audio/` | mp3, wav, flac, ogg, m4a, ... |
| `archives/` | zip, tar, gz, 7z, rar, ... |
| `code/` | py, js, ts, java, c, cpp, go, rs, json, yaml, ... |
| `other/` | everything else, hidden files, no extension |

## Tests

```powershell
uv run pytest
```
