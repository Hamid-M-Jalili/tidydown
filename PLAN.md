# tidydown — Plan

Part of a 4-project portfolio build (see sibling repos: urlclean, streaks, burnrate). Started 2026-12-29.

## Mission
Point it at a messy folder (Downloads, anyone?) and it sorts files into subfolders by type or date — safely. The safety story (dry-run, undo log) is the whole point.

## Scope — v0.1.0
- `tidydown scan <dir>` — preview the proposed tree, change nothing (`rich` for pretty output)
- `tidydown run <dir>` — executes moves; requires explicit confirmation (default posture: nothing moves until you say so)
- `tidydown undo` — reverses moves from the JSONL undo log; support undo by batch id
- Rule modes:
  - by type: extension groups (images / docs / video / audio / archives / code / other)
  - `--by-date YYYY-MM` — month subfolders from file mtime
- Collision handling: rename with numeric suffix, never overwrite
- Skip symlinks entirely; handle unicode filenames; atomic-ish moves within the same filesystem

## Explicitly out of scope (v0.1)
- Recursive nested sorting, cloud-provider dedupe, watching folders — keep it a batch tool

## Stack & conventions
- Python 3.12+, `uv`, `click`, `rich`
- Undo log: one JSONL file per run batch (`~/.tidydown/` or `<dir>/.tidydown-log.jsonl` — decide during build, document choice in README)
- `pytest` with adversarial fixtures: name collisions, unicode names, symlinks, empty files, hidden files, files with no extension
- `pyproject.toml` console script (`tidydown`); pipx-installable; conventional commits; tag v0.1.0

## Definition of done
- [ ] Organize a real 500-file folder, then `tidydown undo` restores it byte-for-byte (paths preserved)
- [ ] `scan` output matches what `run` actually does (test asserts this)
- [ ] All tests pass; README includes a GIF or terminal recording of scan → run → undo
- [ ] Tagged v0.1.0, repo public

## Resume angle
File I/O safety, transactional design (undo log), "I thought about failure modes."
