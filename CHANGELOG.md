# Changelog

All notable changes to md-flashdrill are documented here.

## [2.1.0] - 2026-12-25

### Added

- **Desktop GUI** (`flashdrill_app.py`) — a zero-dependency tkinter app
  sharing the exact same core logic as the CLI: open deck files or
  folders, load the built-in examples, big-card display with scrollable
  multi-line/code answers, Again/Hard/Good/Easy grading (keys `1`–`4`,
  Space to reveal), progress bar, streaks and a session summary.
- **GUI modes and panels** — all / due / missed review, tag dropdown
  filter, shuffle, reverse, typed-answer checking, a statistics panel,
  deck checking with an issue list, and CSV / Anki TSV export dialogs.
- **Bilingual UI** — English / 繁體中文 switcher (Traditional Chinese by
  default), remembered between launches.
- **Standalone Windows executable** — `BUILD_WINDOWS_EXE.bat` builds
  `md-flashdrill.exe` locally with PyInstaller (sample deck and examples
  embedded); `.github/workflows/build-exe.yml` builds it on
  `windows-latest` and publishes it to the matching GitHub Release.
- **Per-user persistence for the app** — progress lives in
  `%APPDATA%\md-flashdrill\stats.json` on Windows
  (`~/.local/share/md-flashdrill/` on Linux, Application Support on
  macOS), and recently opened decks reopen automatically at startup.
  `FLASHDRILL_HOME` / `FLASHDRILL_STATS_FILE` override the locations.
- Headless unit tests for the GUI session controller, app state and
  path logic (`tests/test_flashdrill_app.py`); `md-flashdrill` console
  script added to `pyproject.toml`.

### Compatibility

- CLI behaviour is unchanged; the GUI reads and writes the same
  version-2 stats format as the CLI.

## [2.0.0] - 2026-12-25

### Added

- **SM-2 spaced repetition** — grade each card Again / Hard / Good / Easy
  (`y`/`n` still work); ease, interval, reps, due date and last-reviewed
  date are stored per card. `--due-only` reviews only cards that are due.
- **Multi-line questions and answers**, including fenced code blocks
  (blank lines inside a fence no longer split a card).
- **Tags** — inline `#tag` in the question or a `Tags:` line;
  filter with repeatable `--tag`, inspect with `--list-tags`.
- **Cloze deletions** — `{{answer}}` in a question becomes the answer
  when no `A:` line is given, and is shown as `[...]`.
- **Reverse mode** (`--reverse`) and **typed-answer mode** (`--type`)
  with forgiving answer normalization.
- **Multiple decks and directories** — pass several files, or a directory
  to load every `*.md` deck recursively.
- **`--limit N`** and **`--seed`** for reproducible shuffled sessions.
- **`--check`** — validate decks (missing answers, duplicate cards,
  unclosed code fences) with `file:line` diagnostics.
- **`--stats`** — statistics report (reviewed, due, mastered, accuracy, tags).
- **`--export csv|anki`** with `--output` — CSV, or Anki-importable TSV.
- Terminal polish: progress bar, ANSI colors (`--no-color` / `NO_COLOR`
  honored, auto-disabled when not a TTY), streaks, and a session summary
  with accuracy, best streak and elapsed time.
- `pyproject.toml` — installable with pip, provides the `flashdrill`
  console script.
- Example decks in `examples/`, a unittest suite in `tests/`, and a
  complete English + Traditional Chinese README.

### Changed

- Stats are now stored in a versioned format keyed by a stable
  question+answer hash. **v1 stats files are migrated automatically.**
- Exit codes: `2` for missing files / usage errors, `1` for empty decks
  and `--check` problems, `0` otherwise.
- Progress is saved even when a session is interrupted (Ctrl+C).

### Compatibility

- The original usage still works unchanged:
  `python flashdrill.py sample_deck.md [--shuffle] [--missed-only]`

## [1.0.0]

### Added

- Initial release: parse Markdown `Q:`/`A:` cards, `--shuffle`,
  `--missed-only`, and JSON right/wrong statistics.
