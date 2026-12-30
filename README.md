<div align="center">

# 🃏 CardMark

### Your Markdown notes are already flashcards.

A zero-dependency Python flashcard tool — CLI **and** desktop GUI — that
turns plain Markdown `Q:`/`A:` notes into interactive drills with SM-2
spaced repetition. On Windows it ships as a single double-click `.exe`.

[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776ab?style=for-the-badge&logo=python&logoColor=white)](#installation)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero-2ea44f?style=for-the-badge)](#overview)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge)](LICENSE)
[![SM-2](https://img.shields.io/badge/Scheduling-SM--2-blue?style=for-the-badge)](#spaced-repetition-sm-2)

**[English](#overview) · [繁體中文](#繁體中文版)**

</div>

---

## Overview

Most flashcard apps require heavy desktop clients, accounts, or proprietary
formats. **CardMark** works directly on the Markdown files you already
keep under version control — using only the Python standard library.

Write questions and answers in plain Markdown, then drill them in your
terminal, the desktop GUI, or the mobile app (PWA + Android APK). Every
review is graded and scheduled with the SM-2 algorithm, so cards come
back right before you would forget them. A full study suite sits on top
of the same decks — adaptive Learn, Match, Write, Spell, Dictation, a mixed Test
generator, the Blocks falling-word game, multiple choice and a timed
exam — plus folders, a mastery overview, starred-only practice,
Quizlet-format import and full offline support. Tags, cloze deletions,
code-block answers, typed answers, deck validation, statistics, and
CSV/Anki export are all built in. Everything runs locally: no account,
no cloud, your decks stay plain files you own.

## Features

| Feature | Description |
| --- | --- |
| 📝 Markdown-native | Cards live in plain `.md` files — diffable, greppable, version-controlled |
| 🧠 SM-2 scheduling | Again / Hard / Good / Easy grading with ease, interval and due dates |
| 🧠 FSRS scheduling (v3.10.35) | Optional FSRS-4.5 scheduler (desired retention 80–97%) beside SM-2; switch in the daily-goal sheet, progress migrates both ways |
| 🏷️ Tags | Inline `#tag` or `Tags:` lines; filter drills by topic |
| ✂️ Cloze deletions | `{{answer}}` in a question becomes a fill-in-the-blank card |
| 🖼️ Image occlusion (v3.10.36) | `{{occ:x,y,w,h:label}}` percent rectangles cover a question image until reveal, on mobile and desktop |
| 💻 Code blocks | Multi-line answers with fenced code blocks, blank lines included |
| ⌨️ Typed answers | Type your answer and get it checked with forgiving normalization |
| 🔄 Reverse mode | Recall the question from the answer |
| 🎯 Focused review | `--due-only`, `--missed-only`, `--tag`, `--limit`, seeded `--shuffle` |
| 📚 Many decks at once | Multiple files, or a whole directory loaded recursively |
| ✅ Deck checking | `--check` finds missing answers, duplicates, unclosed fences |
| 📊 Statistics | `--stats` reports reviewed / due / mastered / accuracy / tags; Statistics page adds heatmap, 7-day bars and a 14-day due forecast |
| 📤 Export | CSV, or Anki-importable TSV (`--export csv\|anki`) |
| 🎨 Terminal polish | Progress bar, colors (`NO_COLOR` honored), streaks, session summary |
| 🖥️ Desktop GUI | Pure-white light + night themes, tkinter app: clean one-focus layout, whisper-grey floating cards, black/white pill actions, SF Symbols-grade icons, iOS fluid motion, fashion editorial typography (bundled Playfair Display + Inter + rounded jf open huninn for Chinese), EN/繁中 UI |
| 🪟 Windows EXE | Single-file `cardmark.exe`, examples embedded, no Python needed |
| 📊 Dashboard (v3) | Due today, total cards, accuracy, study streak and a last-7-days chart on the home screen |
| 🔎 Search & ⭐ favourites | Search question / answer / `#tag`, tap a result to drill it; star cards and drill starred-only |
| 🃏 Show-answer button | Only the **Show answer** button reveals the answer (desktop Space works too) — tapping/clicking the card itself does nothing, no flip or wobble animation. On mobile, swipe left/right grades once the answer is showing; swiping before revealing does nothing |
| 💡 Hint & ⏭️ Next | **Hint** button under Show answer (deck `Hint:` line, or auto first-letter/length/tags — never the full answer); **Next** skips a card without grading |
| ↩️ Undo & summary | Undo the last grade (Ctrl+Z / U); end-of-round sheet with accuracy, time and grade distribution |
| 🌙 18 themes | Light, night and 16 colour themes (sakura, matcha, lagoon, aurora…); pick in More/settings with instant preview, remembered on desktop and mobile |
| 📱 Mobile PWA + Android APK | `mobile/` installs to the home screen (offline); every release also carries a sideloadable `cardmark-v<version>.apk` |
| 📸 Photo / image upload | **Take / upload photo** first, then upload one image, many at once, or paste from the clipboard (Ctrl+V) — each becomes a card, image in the question or the answer, copied to `assets/` beside the deck |
| 🪶 Zero dependencies | CLI is Python 3.9+ standard library only; the GUI optionally uses Pillow for image decoding and clipboard paste (bundled in the exe) |
| 🔊 Text-to-speech (v3.4) | **Read question / Read answer** buttons on desktop + mobile; language auto-detected （中文 zh-TW / English / 日本語 / 한국어). Desktop uses built-in OS voices only (Windows SAPI via PowerShell, macOS `say`, Linux `spd-say`/`espeak-ng`) — zero new dependencies, gentle hint when no voice exists; mobile uses the Web Speech API |
| 🎯 Multiple choice (v3.4) | Distractors auto-built from other cards' answers (same-tag and similar-length first), shuffled; tap to answer — right grades **Good**, wrong grades **Again**. Small decks degrade gracefully to fewer options or normal mode |
| ⏱️ Timed exam (v3.4) | Set question count + minutes (default 20 questions / 10 minutes), live countdown, auto hand-in at zero, report card with score / accuracy / time / missed list, and one-tap retry-missed |
| 🗂️ Deck library (v3.4) | Desktop **Decks** panel lists current / starred / recent decks with card + due counts and one-tap switching (star to pin). Mobile imports several `.md` files at once into a switchable library (custom in-app deck picker bottom sheet + star + counts) |
| 💾 Progress backup (v3.4) | Export a JSON backup (decks with photos + stats + favourites + daily records + settings, versioned and timestamped) and restore with **merge** (keeps newer progress, never erases) or **overwrite**, after confirmation. The same file interchanges between desktop and mobile — decks and records carry question/answer so each side re-keys them; suspended cards auto-restore after 7 days on both |
| ✏️ Edit / delete cards (v3.5) | Edit the current card's Q/A/Hint/Tags in place (written back to the deck file, photo syntax preserved) or delete it after confirmation — desktop + mobile. Built-in examples are copied to your personal decks first, never modified |
| 📥 Import CSV/TSV/Anki (v3.5) | Import `.csv`, `.tsv` or Anki plain-text exports (`#separator`/`#columns` honoured, Front/Back or 題目/答案 headers, quoted fields, `<br>`/HTML cleanup) as a new deck; duplicate questions are skipped with warnings. CLI: `cardmark --import in.csv --output deck.md` |
| 🔥 Statistics page + daily goal (v3.5.1) | Dedicated Statistics page (toolbar / top button): today's date, daily-goal completion % ring, streak, total reviews, accuracy, due count, GitHub-style 12-week heatmap with legend, and 7-day bars. The home dashboard keeps only concise numbers; mobile deck picking is a custom in-app bottom sheet (no native dropdown) |
| ⚠ Leech cards (v3.5) | Cards missed ≥4 times or with ease ≤1.6 are auto-flagged as leeches (badge on the card) with a dedicated **Leeches** mode / `--leeches-only` |
| 🗂️ Card browser (v3.5) | Searchable card list sorted by due / accuracy / newest / question, multi-select bulk star, delete (confirmed) and add-tags |
| **B** Markdown formatting (v3.5) | `**bold**`, `*italic*`, `` `code` ``, links, bullet/numbered lists and fenced code render on the card (desktop + mobile); raw HTML is escaped, `javascript:` links stay plain text |
| 🔁 Duplicate detection (v3.5) | `--check` and import flag duplicate questions after normalization (case/punctuation/emphasis-insensitive) |
| 🖨️ Printable HTML (v3.5) | Export a standalone printable HTML Q/A table (bilingual headings, `@media print`) — open in a browser and print / save as PDF. CLI: `--export print` |
| 🧭 Adaptive Learn (v3.5.5) | Weakest cards first; a correct answer levels the card up to a reversed question (answer → question), a wrong one restarts it and brings it back soon. SM-2 is recorded once, when the card is mastered |
| 🧩 Match game (v3.5.5) | Pair 6 question tiles with their answer tiles against the clock; best time kept locally. Pure game — never touches SM-2 |
| ✍️ Write mode (v3.5.6) | See the question, type the answer. Tolerant checking (case / punctuation / spacing normalized), near-miss spelling is flagged, and a wrong answer must be retyped correctly once |
| 🔤 Spell mode (v3.5.6) | Text-to-speech reads the answer aloud; type its spelling. A miss replays the audio and reveals one more letter |
| 📝 Test generator (v3.5.7) | Pick the question count and any mix of multiple choice / true-false / matching / written; one mixed paper, a report card with score, per-kind breakdown and per-question review, plus one-tap review of just the missed cards |
| 🧱 Blocks game (v3.5.7) | A question block falls toward the ground — type its answer to clear it before it lands. Speed rises with level, 3 lives, best score kept locally. Pure game — never touches SM-2 |
| ⭐ Starred-only practice (v3.5.9) | One scope selector （全部 / 到期 / 錯題 / ★收藏 / 困難卡 — all / due / missed / starred / leeches) drives *every* mode, with a one-tap starred entry showing the starred count. An empty scope is explained, never silently replaced by the whole deck; distractor pools still use the whole deck, so even one starred card can start Learn / MC / Test |
| ✗ Mistake book (v3.6.1) | Cards you answer wrong auto-collect into a **Mistake book** scope beside starred-only, weakest first, with a one-tap entry on desktop + mobile. One correct answer demotes a card; two correct in a row graduate it out. Existing progress counts too — past misses are already in the book. CLI: `--mistakes-only` |
| 🎧 Dictation (v3.6.2) | Hear the answer read aloud and type what you hear — cloze cards read the full sentence (type the missing part), long answers read the question instead. Replay, slow replay, first-letter hint, tolerant checking; no-TTS devices fall back to clues |
| ⌨️ Keyboard shortcuts & accessibility (v3.6.2) | Press `?` for the in-app shortcut sheet (desktop + mobile external keyboards): reveal, grade, star, read aloud, modes, scope, theme/language. Aria labels/roles, visible focus and reduced-motion support |
| 📅 Study plan (v3.7.0) | Set a target date (e.g. exam day) + daily new/review quotas; CardMark spreads unseen cards and the SM-2 due distribution over the remaining days, shows today's plan card with a completion ring on the dashboard, projects the finish date, and flags ahead/behind with a streak reminder (mobile Notification permission is only requested from your tap) |
| 📦 Share packs (v3.7.0) | Export a deck as one `.cardmark.json` share pack (image references listed with a note — files are not embedded), preview name/card count before importing, or copy share text / a `CM1.` share code for a friend. Zero dependencies, no QR/CDN; the same pack and code work on desktop and mobile |
| ⚡ Typing sprint (v3.7.0) | 60 seconds, type answers against the clock: correct scores with a combo bonus, near misses score partly, skipping breaks the combo. Best score kept locally. Pure game — never touches SM-2 |
| 🎨 Deck covers + today's picks (v3.7.2) | Give every deck a cover colour + icon (custom picker sheet, shown on the dashboard and in the deck selector, stored locally only), and start one smart session with a single tap: mistake book + due reviews + new cards composed under your study-plan quotas and smart-shuffled (shortcut `Y`, CLI `--today`) |
| ↩️ Session resume + exam lock (v3.7.3) | Reload or restart and pick up your session where you left off (answers stay hidden until you press Show answer; exams never resume). During a timed exam, search and the card browser lock so answers can't be peeked, unlocking on hand-in. Sheets trap keyboard focus accessibly |
| ✨ Evening refinement (v3.7.5–v3.10.35) | Whole-UI consistency, iOS fluid motion everywhere, sheet drag physics, one keyboard rulebook, accessibility (reduced motion / touch targets / contrast / high-DPI), and 20,000-card decks stay fluid — startup, search, lists, grading and stats all frame-budgeted |
| ✨ UI smoothness (v3.7.5) | Desktop More menu fixed, sheets modal/smooth, assessment lock, corrupt-stats backup |
| ✨ Simpler toolbar (v3.7.4) | Mobile footer trimmed from 16 buttons to just More + Add card; everything else grouped in a frosted-glass More sheet. Desktop toolbar likewise. No feature removed |
| 🏅 Achievement badges (v3.6.1) | The Statistics page shows 12 badges — cumulative answers, longest study streak, mastered cards and Match best time — unlocked in colour, locked ones dimmed with a progress bar. Derived from your existing progress, so they unlock retroactively |
| 📁 Folders (v3.5.8) | Group decks into a folder, see its overview (decks / cards / due / mastery bar), and practise the whole folder in one merged session — progress writes back to each deck. Membership lives in local settings only; deck files are untouched |
| 🌱 Mastery overview (v3.5.8) | Every deck and folder shows unseen / learning / mastered counts with a segmented progress bar; the card browser filters by mastery bucket |
| 📥 Quizlet-format import (v3.5.8) | Paste or pick a Quizlet export, choose the term/definition separator (tab, comma, or custom) and card separator (newline or custom), preview the first cards, then import as a new deck — with feedback either way |
| 📴 Offline / PWA (v3.5.9) | The mobile app precaches its complete shell (HTML/CSS/JS, icons, rounded font), works fully offline once installed, and shows an offline banner plus back-online / offline-ready / update toasts |

## Study Modes

Four focused modes in the app: Learn, Multiple choice, Timed exam, Match. Photo/draw cards: take or pick a photo, annotate/draw/crop, or auto-make cards from an image with no typing and start quizzing immediately. (Legacy typed/game modes below remain in core/CLI.)

One deck, many ways to practise it. On desktop the modes live in the
practice row; on mobile the scope chips stay on the home screen and one
**Practice modes** button opens a frosted-glass sheet of equal mode
tiles, with the starred-only entry on top. Every mode draws from the
current scope — all cards, due, missed, ★ starred, leeches, or the
✗ mistake book — so
"starred-only Learn" or "missed-only Test" is one tap, and an empty
scope says so instead of quietly using the whole deck.

| Mode | How it works | Records SM-2? |
| --- | --- | --- |
| 🃏 Flashcards | Read the question, tap **Show answer** (the only way to reveal — tapping the card itself does nothing), grade Again / Hard / Good / Easy | Yes, per grade |
| 🧭 Learn | Weakest-first adaptive round (20 cards): correct answers level a card up to a reversed question, wrong answers restart it; mastered after 2 correct | Once, when mastered |
| 🧩 Match | 6 question/answer tile pairs against the clock, best time kept | No — pure game |
| ✍️ Write | Type the answer; tolerant checking, near-miss spelling hint, wrong answers retyped once | Once per finished card |
| 🔤 Spell | Hear the answer read aloud (TTS), type its spelling; misses replay audio and reveal a letter | Once per finished card |
| 🎧 Dictation | Hear the answer (full sentence for cloze, question for long answers), type what you hear; replay / slow / first-letter hint | Once per finished card |
| 📝 Test | Mixed paper you configure: multiple choice / true-false / matching / written, report card + missed-card review | Once per answered item |
| 🧱 Blocks | Type the falling block's answer before it lands; rising speed, lives, score, best score kept | No — pure game |
| ⚡ Sprint | 60-second timed typing: correct + combo bonus, near = partial points, skip breaks the combo | No — pure game |
| 🎯 Multiple choice | Options auto-built from other cards' answers (same-tag, similar-length first) | Yes — Good / Again |
| ⏱️ Timed exam | Question count + minutes, live countdown, auto hand-in, report card, retry-missed | Yes, per answer |

Around the modes: **folders** merge several decks into one practice
session with progress written back to each deck; the **mastery
overview** shows unseen / learning / mastered for every deck and
folder; **Quizlet-format import** brings in exported term/definition
lists with your choice of separators and a preview; and the mobile
app is **fully offline** once installed (complete precached shell,
offline banner, update toast). Photo and very long cards sit out the
modes they don't fit (typing, tiles, falling blocks) and stay in
normal flashcard practice.

## Installation

```bash
git clone https://github.com/Iuuuroot/cardmark.git
cd cardmark

# Option A: run it directly — no installation needed
python3 flashdrill.py sample_deck.md

# Option B: install the `cardmark` command (legacy `flashdrill` also works)
pip install .
cardmark sample_deck.md
```


## Download Windows EXE

Every [GitHub Release](https://github.com/Iuuuroot/cardmark/releases)
includes **`cardmark.exe`** — download it and double-click to start.
No Python installation is required, and the sample deck plus the
`examples/` decks are embedded, so you can drill immediately.

Progress and settings are stored per user in
`%APPDATA%\cardmark\` (`stats.json`, `settings.json`), and your most
recently opened decks reopen automatically at startup.

### Desktop GUI

The GUI (`flashdrill_app.py`, standard-library tkinter; Pillow is
the one optional dependency, for image decoding and clipboard
paste — bundled in the
exe, or `pip install ".[gui]"` from source; without it PNG/GIF
images still render and other formats show a placeholder) shares the exact same core logic as the CLI:

- **Open** deck files (multi-select) or a whole folder, or load the
  built-in examples.
- **Photo / image upload**: tap **Photo / Image** for an
  Apple-style rounded popover — **Take / upload photo** first
  (phone photo → card), then **Upload image**, **Upload multiple**,
  or **Paste image** (or press
  **Ctrl+V** anywhere outside a text field to paste a copied
  picture). Each image (JPG/PNG/WebP/GIF/BMP) opens a preview sheet:
  choose whether the image sits in the **question** or the
  **answer**, add the other side's text and tags, and save. A batch
  walks the images one sheet at a time (第 n / 共 m 張） with skip,
  cancel-all, and a **Use filenames as answers** quick path. Images
  are copied into an `assets/` folder beside the deck (timestamped
  name, never overwritten), cards are appended as plain Markdown
  (`Q: ![photo](assets/...)`, or the image under `A:`), and the
  drill jumps straight to the first new card. With only the
  built-in examples open, image cards go to a personal
  `decks/my-photos.md` in the app-data folder. Images render in the
  card with aspect preserved, rounded corners and EXIF orientation
  honoured; a missing image shows a placeholder, and `--check`
  warns about it without failing.
- **Dashboard**: due today, total cards, lifetime accuracy, study
  streak (consecutive days, from per-day review counts in the stats
  file) and a last-7-days bar chart sit in one white strip above
  the card.
- **Search** (toolbar or Ctrl+F): type to match question, answer or
  `#tag`; click a result to jump straight to that card. No match
  shows a friendly hint, never a dead end.
- **New text card** (toolbar or Ctrl+N): add Q/A/tags in-app; the
  card is appended to the open deck (or `decks/my-cards.md` in the
  app-data folder when only examples are open) and opened for drill.
- **Star favourites**: star the current card; the star persists in
  the stats file and **Starred** mode drills only starred cards.
- **Undo**: graded by mistake? Undo button, **Ctrl+Z** or **U**
  restores the card, its SM-2 record and the daily counts.
- **Session summary**: finishing a round shows accuracy, time,
  reviewed count and the Again/Hard/Good/Easy distribution, with
  **Practice again** and **Missed only** actions.
- **Scopes + study modes**: the scope selector (all / due / missed /
  ★ starred / leeches, plus a tag filter) drives every practice mode —
  Flashcards, adaptive **Learn**, **Match**, **Write**, **Spell**,
  the **Test** generator, **Blocks**, multiple choice and the timed
  exam — with a one-tap **Starred-only** entry. Shuffle, reverse and
  typed-answer checking included. See [Study Modes](#study-modes).
- **Drill** with big, scrollable cards (multi-line and code-block
  answers included), Space to reveal, keys `1`–`4` or buttons to grade
  Again / Hard / Good / Easy, a progress bar, streaks, and a session
  summary dialog.
- **Panels**: statistics (total / reviewed / due / missed / lifetime
  accuracy / tags) expand inline, deck checking shows an issue list,
  and CSV / Anki TSV export goes through save dialogs.
- **Bilingual UI**: switch between English and 繁體中文 (Traditional
  Chinese by default); the choice is remembered.
- **Clean one-focus layout**: the main screen is just the header,
  a slim Open / Photo-Image / Adjust / Start toolbar, one summary line
  (mode · tag · active options), the card, the black Show-answer
  pill, grades and progress. Mode, tag, shuffle / reverse / typed /
  reduce-motion switches and the folder / examples / statistics /
  export / check actions live in a collapsible **Adjust** panel —
  white Apple-Settings rows that height-morph open and closed.
- **Pure-white + night themes**: the light field is pure white
  (`#FFFFFF`); cards and panels are whisper-grey (`#F7F7F8`) with
  1px hairlines and soft shadows so layers read on white. The
  palette is white / light grey / grey / black, black the single
  accent — the primary action is a black pill with white text.
  Tap **☾ Night / ☀ Light** in the header for the night theme:
  deep-black field (`#0B0B0F`), dark-grey cards, white labels and
  an inverted white pill with black text, applied to the
  dashboard, search, menus, summary, switches and progress.
  It switches instantly and is remembered (`settings.json`). Generous whitespace, concentric corner radii,
  a quiet arch-and-sparkle motif, and semantic colours only as
  small desaturated grade glyphs. Menus, the tag picker, fields
  and sheets are canvas-drawn squircle surfaces (continuous
  curvature, soft shadows) — no square native widgets anywhere.
- **Fashion editorial typography**: three bundled OFL families carry
  the interface on every machine — **Playfair Display SemiBold**, a
  high-contrast display serif, for the all-caps magazine-masthead
  wordmark **CARDMARK** (tracked `FLASHCARDS · SM-2` folio
  line above) and Latin card questions; **Inter** Regular / Medium /
  SemiBold for Latin buttons, labels, answers and numbers; and
  **jf open 粉圓 2.1** (justfont's rounded Traditional-Chinese face)
  for every Chinese UI label and Chinese card content, so the
  toolbar matches the rounded surfaces. Section
  labels are letterspaced micro-labels, tags are uppercase folio
  marks, and the type scale (masthead 35 / question 27 / answer 20 /
  body 12 / micro-label 10) does the
  hierarchy work. Fonts in `fonts/` are registered privately at
  startup (never installed system-wide) with system-font fallback;
  Chinese renders in huninn first, then the platform
  Traditional-Chinese font (Microsoft JhengHei UI / PingFang TC /
  Noto Sans CJK TC). The mobile app bundles huninn as woff2 via
  `@font-face`.
- **SF Symbols-grade icons**: 44 vector glyphs on one 24x24 grid,
  single stroke weight, round terminals, two tonal layers, no emoji.
  Icon-first controls with short labels, Apple-Settings icon badges
  in the Adjust panel, glyph-led card labels; glyphs brighten and
  breathe with state changes.
- **Fluid motion**: the interface moves like a native iOS app —
  segmented controls with a spring-gliding pill, `UISwitch`-style
  toggles with press-stretch thumbs, tactile button press/rebound,
  card flips, directional slide-and-fade transitions, smooth panel
  height morphing and animated progress/numbers. Every animation is
  interruptible (re-tap mid-flight and motion redirects with its
  momentum), and a **Reduce motion** toggle collapses travel to
  instant cuts.

Run it from source with `python3 flashdrill_app.py`, or build the
executable yourself on Windows by double-clicking
`BUILD_WINDOWS_EXE.bat` (PyInstaller `--onefile --windowed`, output in
`dist\cardmark.exe`).

## Mobile (PWA) & Android APK

The `mobile/` folder is a self-contained progressive web app with
the same design language (pure-white background, whisper-grey
rounded cards, black pill actions, ☾/☀ night-theme toggle in the
header, remembered in `localStorage`): built-in sample deck, import `.md`
decks from the phone file picker, Q/A parsing with tags, cloze and
Markdown images, Show-answer button to reveal (tapping the card
does nothing, no wobble), swipe to grade once revealed, SM-2
scheduling in `localStorage`, and the full study suite — scope chips
(all / due / missed / ★ starred / leeches) on the home screen, one
**Practice modes** frosted sheet with Learn / Match / Write / Spell /
Test / Blocks / multiple-choice / timed-exam tiles and the
starred-only entry, folders with merged practice, mastery overview,
Quizlet-format and CSV/TSV/Anki import, statistics page with heatmap
and daily goal, search, star favourites, add/edit/delete cards
(delete asks in an in-app sheet, never a native dialog),
take/upload a photo card (downscaled before storing, with a
storage-usage hint), progress backup/restore, printable HTML export,
export the deck back to `.md`, and 繁體中文/English UI. The service
worker precaches the complete shell (including the rounded font and
icons), so it works fully offline once installed, with an offline
banner and update toasts.

**Open it**: deploy the repo with GitHub Pages (or serve `mobile/`
with any static host) and open the URL in the phone browser, then
**Add to Home Screen**. Locally: `python3 -m http.server -d mobile`.

**Android APK**: every [GitHub Release](https://github.com/Iuuuroot/cardmark/releases)
also carries **`cardmark-v<version>.apk`** (Capacitor wrapping
the same `mobile/` app, built by `.github/workflows/build-apk.yml`).
Download it on the phone, open it, and allow installs from your
browser/files app when prompted. Android may warn about an
unknown developer — expected for a sideloaded open-source build.
Since v3.4.4 the APK is signed with a fixed key (the
password-protected keystore is in the repo at
`signing/cardmark-release.keystore`; only its password is a
GitHub Secret) and a monotonically increasing `versionCode`,
so newer versions
install **over** the previous one keeping your data. First time
only: if you installed an older debug-signed build (≤ v3.4.3),
Android refuses the update — export a progress backup in the
app, uninstall the old build once, install the new one, then
restore the backup. Progress lives in the app's `localStorage`
on the phone.

> **Renamed in v3.2.0:** MD-FLASHDRILL is now **CardMark**. The
> Android package id changed to `com.iuuuroot.cardmark`, so the
> phone treats it as a brand-new app: install it fresh and note
> that old MD-FLASHDRILL mobile data does not migrate
> automatically. On desktop, progress migrates automatically
> from `%APPDATA%\md-flashdrill\` to `%APPDATA%\cardmark\`
> (the old folder is kept).

## Quick Start

```bash
# Drill a deck
flashdrill sample_deck.md

# Shuffle, but reproducibly
flashdrill sample_deck.md --seed 42

# Only cards that are due today, at most 20 of them
flashdrill examples/ --due-only --limit 20

# Only Python cards, typed answers
flashdrill examples/python-basics.md --tag python --type

# Validate your decks and see statistics
flashdrill examples/ --check
flashdrill examples/ --stats

# Export to Anki
flashdrill examples/ --export anki --output deck.tsv
```

During a drill, press Enter to reveal the answer, then grade yourself:
**1** Again · **2** Hard · **3** Good · **4** Easy (`y`/`n` also work,
`q` quits). Progress is saved to `.flashdrill_stats.json` in the current
directory (override with `--stats-file`), even if you quit with Ctrl+C.

## Deck Format

A card starts with `Q:` and its answer with `A:`. Deck titles and
prose outside cards are ignored, so decks can double as readable
notes. Since v3.5.3 the parser (desktop + mobile) also accepts
`Question:`/`Answer:`, `題目：`/`答案：`, bold `**Q**`/`**A**`
markers, `## Heading question` with the following content as the
answer, front/back blocks separated by a `---` rule, and bullet
lists (`- question` with an indented `- answer`, or `- front: back`
pairs) — so notes written for other tools import as-is. If a file
contains no recognizable cards, mobile import now says so (with the
supported formats) instead of silently doing nothing.

```markdown
# Geography

Q: What is the capital of Japan? #geography #asia
Hint: The largest city in the country.
A: Tokyo

Q: How do you print "hello" three times in Python?
A:
```python
for _ in range(3):

    print("hello")
```
Tags: python, loops

Q: In Python, you define a function with the {{def}} keyword.
```

Rules:

- **Multi-line** questions and answers: lines after `Q:`/`A:` continue
  the card until a blank line (answers) or the next `Q:`.
- **Fenced code blocks** (```` ``` ````) may contain blank lines without
  splitting the card.
- **Tags** come from inline `#tag` in the question and/or a `Tags:` line
  (comma- or space-separated). Inline tags are removed from the displayed
  question.
- **Cloze**: `{{answer}}` inside a question is shown as `[...]`; when no
  `A:` line is given, the cloze text becomes the answer. Multiple clozes
  in one question are joined with `; `.
- **Hints**: an optional `Hint:` line (before or after `A:`,
  multi-line until a blank line) is shown by the **Hint** button
  without revealing the answer. Cards without one get an auto hint
  (first character + length + tags) that never spells out the answer.
- A blank line between `Q:` and `A:` is allowed.
- **Photo cards**: a Markdown image in the question or answer,
  `Q: ![photo](assets/cat.jpg)`, renders as a photo in the GUI
  (path resolved relative to the deck file). The CLI treats it as
  ordinary text; `--check` warns — but does not fail — when the
  image file is missing.

See [`sample_deck.md`](sample_deck.md) and the [`examples/`](examples/)
directory for ready-to-drill decks.

## CLI Reference

```text
flashdrill [OPTIONS] DECK [DECK ...]
```

Decks may be Markdown files or directories (searched recursively for
`*.md`).

| Option | Description |
| --- | --- |
| `--shuffle` | Shuffle card order |
| `--seed N` | Reproducible shuffle with seed `N` (implies `--shuffle`) |
| `--limit N` | Drill at most `N` cards |
| `--tag TAG` | Only cards with this tag (repeatable; any match) |
| `--list-tags` | List all tags with card counts and exit |
| `--due-only` | Only cards due for review (including new cards) |
| `--favorites-only` | Only star-favourited cards |
| `--search TEXT` | Only cards whose question, answer or tags match `TEXT` |
| `--missed-only` | Only cards you previously missed |
| `--reverse` | Show the answer first, recall the question |
| `--type` | Type your answer; checked automatically |
| `--stats` | Print a statistics report and exit |
| `--check` | Validate decks; exit `1` if problems are found |
| `--leeches-only` | Only leech cards (wrong ≥ 4 or ease ≤ 1.6) |
| `--import FILE` | Import CSV/TSV/Anki txt, write Markdown deck to `--output` or stdout (duplicates skipped) |
| `--export csv\|anki\|print` | Export selected cards (print = printable HTML) and exit |
| `--output FILE` | Write export output to `FILE` instead of stdout |
| `--no-color` | Disable ANSI colors (also honors `NO_COLOR`) |
| `--stats-file FILE` | Stats file path (default `.flashdrill_stats.json`) |
| `--version` | Print version and exit |

Exit codes: `0` success · `1` no cards found or `--check` problems ·
`2` missing file / usage error.

## Spaced Repetition (SM-2)

Each card tracks an **ease factor**, **interval** (days), **repetitions**,
**due date**, and **last reviewed** date, stored in the stats file keyed by
a stable hash of the card's question and answer — so reordering a deck
never loses progress, and v1 stats files are migrated automatically.

| Grade | Meaning | Effect |
| --- | --- | --- |
| 1 · Again (`n`) | Forgot it | Repetitions reset; review again tomorrow; ease drops |
| 2 · Hard | Recalled with effort | Interval grows; ease drops slightly |
| 3 · Good (`y`) | Recalled correctly | Standard interval growth (1d → 6d → × ease) |
| 4 · Easy | Effortless | Interval grows; ease rises |

Use `--due-only` for your daily review queue: new cards are always due,
and reviewed cards return on their due date.

## Export

```bash
# CSV with question, answer, tags and source columns
flashdrill examples/ --export csv --output deck.csv

# Anki: tab-separated question / answer / tags,
# multi-line content converted to <br>
flashdrill examples/ --export anki --output deck.tsv
```

In Anki, choose **File → Import**, select the TSV file, and map the three
fields to Front, Back and Tags. Tag and other filters apply to exports
too, so `--tag python --export anki` exports only Python cards.

## Project Structure

```text
cardmark/
├── flashdrill.py        # Core + CLI: parser, SM-2, export, terminal drill
├── flashdrill_app.py    # Desktop GUI (tkinter) — the .exe entry point
├── mobile/              # Mobile PWA (HTML/CSS/JS + manifest + service worker)
├── assets/              # App icon (icon.png / icon.ico)
├── resources/           # Android adaptive-icon sources
├── store/               # Google Play listing kit (copy, privacy, AAB guide)
├── capacitor.config.json # Capacitor config (Android APK wraps mobile/)
├── package.json         # Capacitor dependencies + scripts
├── BUILD_WINDOWS_EXE.bat # One-click Windows packaging (PyInstaller)
├── .github/workflows/   # CI: build + publish cardmark.exe releases
├── fonts/               # Bundled OFL fonts (Playfair + Inter + jf open huninn) + licences
├── sample_deck.md       # Starter deck demonstrating every format feature
├── examples/            # Ready-to-drill example decks
│   ├── python-basics.md
│   └── git-essentials.md
├── tests/               # unittest suite (headless) + mobile node tests
│   ├── test_flashdrill.py / test_flashdrill_app.py  # core + GUI controller
│   ├── test_animation.py / test_design.py / test_theme.py
│   ├── test_icons.py / test_typography.py / test_rounded_font.py
│   ├── test_photo.py / test_image_upload.py / test_hint.py
│   ├── test_tap_flip.py        # only Show-answer reveals; card tap inert
│   ├── test_v3.py … test_v360.py  # per-release feature + regression guards
│   └── test_mobile.mjs         # Mobile JS logic (node tests/test_mobile.mjs)
├── pyproject.toml       # Packaging metadata (pip install .)
├── CHANGELOG.md
├── CONTRIBUTING.md
└── LICENSE
```

The core logic (parsing, scheduling, filtering, export) is kept separate
from both front ends — the terminal CLI and the tkinter GUI import the
same `flashdrill` module, and the GUI session controller is toolkit-free
so it is fully unit-testable without opening a window.

## Running Tests

```bash
python3 -m unittest discover -s tests -v
node tests/test_mobile.mjs   # mobile PWA logic
```

## License

Distributed under the [MIT License](LICENSE).

Bundled fonts are third-party works under the SIL Open Font
License 1.1, with licence texts in `fonts/`: **Playfair Display**
(© 2017 The Playfair Display Project Authors,
<https://github.com/clauseggers/Playfair-Display>) and **Inter**
(© 2020 The Inter Project Authors, <https://github.com/rsms/inter>),
both via the official Google Fonts repository, plus **jf open
粉圓 2.1** (© 2020–2024 justfont Co., LTD.,
<https://github.com/justfont/open-huninn-font>). See
[`fonts/README.md`](fonts/README.md).

© 2026 Iuuuroot

---

## 繁體中文版

### CardMark — 你的 Markdown 筆記就是字卡。

**CardMark** 是一個零依賴的 Python CLI 工具，把純 Markdown 的
`Q:`/`A:` 筆記變成終端機互動字卡練習，並以 SM-2 演算法安排複習間隔。

### 專案簡介

大多數字卡 App 需要笨重的桌面程式、帳號或專有格式。
**CardMark** 直接使用你已經用版本控制管理的 Markdown 檔案，
而且只用 Python 標準函式庫。

用純 Markdown 寫下問題與答案，就能在終端機、桌面 GUI 或手機版
（PWA + Android APK）裡練習。每次複習都會評分，並由 SM-2 演算法
排程，讓字卡在你快要忘記之前剛好回來。同一套牌組之上有一整套
學習模式 — 適應性學習 Learn、配對 Match、書寫 Write、拼字 Spell、聽寫 Dictation、
多題型測驗產生器 Test、掉落方塊 Blocks、選擇題與計時考試 — 還有
資料夾、掌握度總覽、星號專練、匯入 Quizlet 格式與完整離線支援。
標籤、填空題、程式碼區塊答案、打字作答、牌組檢查、統計報告，
以及 CSV/Anki 匯出，全部內建。全部在本機運作：不用帳號、不用
雲端，牌組永遠是你自己的純文字檔。

### 功能特色

| 功能 | 說明 |
| --- | --- |
| 📝 Markdown 原生 | 字卡就是純 `.md` 檔案，可 diff、可搜尋、可版本控制 |
| 🧠 SM-2 排程 | Again / Hard / Good / Easy 評分，含 ease、間隔與到期日 |
| 🧠 FSRS 排程（v3.10.35） | 可選 FSRS-4.5 排程（目標保留率 80–97%），與 SM-2 並存；在每日目標 sheet 切換，進度雙向遷移 |
| 🏷️ 標籤 | 題目內 `#tag` 或 `Tags:` 行，依主題過濾練習 |
| ✂️ Cloze 填空 | 題目中的 `{{答案}}` 自動變成填空卡 |
| 🖼️ 圖片遮擋（v3.10.36） | `{{occ:x,y,w,h:標籤}}` 百分比矩形在揭曉前遮住題目圖片，行動版與桌面版皆支援 |
| 💻 程式碼區塊 | 多行答案支援 fenced code block，含空行也不會切斷卡片 |
| ⌨️ 打字作答 | 輸入答案自動批改，比對時忽略大小寫與標點差異 |
| 🔄 反向模式 | 先看答案，回想問題 |
| 🎯 專注複習 | `--due-only`、`--missed-only`、`--tag`、`--limit`、可重現的 `--seed` 洗牌 |
| 📚 多牌組 | 可傳入多個檔案，或整個目錄遞迴載入 |
| ✅ 牌組檢查 | `--check` 找出缺答案、重複卡、未關閉的 code fence |
| 📊 統計報告 | `--stats` 顯示已複習／到期／已精通／正確率／標籤；統計頁含 heatmap、近 7 天與未來 14 天到期預測 |
| 📤 匯出 | CSV，或可匯入 Anki 的 TSV（`--export csv\|anki`） |
| 🎨 終端體驗 | 進度條、顏色（支援 `NO_COLOR`）、連勝、session 總結 |
| 🖥️ 桌面 GUI | 純白淺色 + 夜晚主題 tkinter 應用：簡潔單焦點版面、淺灰卡浮層、黑白膠囊主按鈕、SF Symbols 級圖示、iOS 流體動效、時尚編輯排版（內嵌 Playfair Display + Inter + jf open 粉圓圓體中文）、中英雙語介面 |
| 🪟 Windows EXE | 單檔 `cardmark.exe`，內建範例牌組，不需安裝 Python |
| 📊 學習儀表板（v3） | 首頁一眼看今日到期、總卡數、正確率、連續學習天數與最近 7 天複習量 |
| 🔎 搜尋與 ⭐ 收藏 | 搜尋題目／答案／`#標籤` 點結果直接練；星號收藏、只練收藏卡 |
| 🃏 顯示答案按鈕 | 只有按**顯示答案**才會顯示答案（桌面空白鍵亦可）；點卡片本體完全沒反應，不翻面、不晃動。手機版答案顯示後左右滑評分，未顯示時滑動也不會顯示答案 |
| 💡 提示與 ⏭️ 下一題 | 顯示答案下有**提示**鈕（牌組 `Hint:` 行，或自動開頭字／字數／標籤，絕不洩漏完整答案）；**下一題**不評分直接跳過 |
| ↩️ 復原與總結 | 評錯可復原（Ctrl+Z / U）；一輪結束有正確率／用時／評分分布總結與再練一次／只練錯題 |
| 🌙 18 套主題 | 淺色、夜晚加 16 套彩色主題（櫻吹雪粉、宇治抹茶、晴空潟湖、極光午夜…）；在「更多」設定點選即時預覽、會記住，桌面與手機版都有。拍照自動做卡用 Gemini 全自動（自己的 Key 只存裝置、額度不夠停並通知） |
| 📱 手機版 PWA + Android APK | `mobile/` 可加到主畫面離線使用；每個 release 附可直接安裝的 `cardmark-v<version>.apk` |
| 📸 拍照／圖片上傳 | **拍照上傳**領軍，再來上傳單張、多張批次，或 Ctrl+V 貼上剪貼簿圖片 — 每張變一張卡，圖片可放題目或答案，複製到牌組旁的 `assets/` |
| 🪶 零依賴 | CLI 只用 Python 3.9+ 標準函式庫；GUI 可選 Pillow 解碼圖片與剪貼簿貼上（exe 已內建） |
| 🔊 語音朗讀（v3.4） | 桌面＋手機都有**朗讀題目／朗讀答案**鈕，自動偵測語言（中文 zh-TW／英文／日文／韓文）。桌面只用系統內建語音（Windows SAPI 經 PowerShell、macOS `say`、Linux `spd-say`/`espeak-ng`），零新依賴，沒語音時溫和提示不崩潰；手機用 Web Speech API |
| 🎯 選擇題模式（v3.4） | 干擾選項自動取自其他卡的答案（同標籤、長度相近優先）並洗牌；點選即判對錯，答對評 **Good**、答錯評 **Again**。牌組太少自動降級（選項變少或回一般模式） |
| ⏱️ 計時考試（v3.4） | 自訂題數與時間（預設 20 題 10 分鐘）、倒數計時、時間到自動交卷、成績單（分數／答對率／用時／錯題清單）與一鍵重練錯題 |
| 🗂️ 牌組管理（v3.4） | 桌面**牌組**面板列出目前／收藏／最近牌組，顯示卡數與到期數，一鍵切換、星號收藏；手機可一次匯入多個 `.md` 成牌組庫（自製底部 sheet 牌組選擇＋星號＋計數） |
| 💾 進度備份（v3.4） | 匯出 JSON 備份（進度＋收藏＋每日紀錄＋設定，含版本與時間），還原可選**合併**（保留較新進度、不抹除）或**覆蓋**，還原前先確認。同一個檔案桌面手機互通 — 紀錄帶題目／答案，兩邊各自重新對應 |
| ✏️ 編輯／刪除卡片（v3.5） | 直接編輯目前卡的題目／答案／Hint／標籤並寫回牌組檔（照片語法保留），或確認後刪除 — 桌面＋手機都有。內建範例會先複製成個人牌組，絕不改到範例 |
| 📥 匯入 CSV/TSV/Anki（v3.5） | 匯入 `.csv`、`.tsv` 或 Anki 純文字匯出（支援 `#separator`／`#columns`、Front/Back 或題目／答案表頭、引號跳脫、`<br>`／HTML 清理）成新牌組；重複題目自動跳過並提示。CLI：`cardmark --import in.csv --output deck.md` |
| 🔥 統計頁＋每日目標（v3.5.1） | 獨立「統計」頁面（工具列／頂部按鈕）：今天日期、每日目標完成百分比圓環、連續天數、總複習數、正確率、到期數、近 12 週熱力圖（附圖例）、近 7 天長條。主畫面儀表板只留簡潔數字；手機選牌組改 App 內自製底部 sheet，不用原生下拉彈窗 |
| ⚠ 困難卡（v3.5） | 錯 ≥4 次或 ease ≤1.6 自動標記困難卡（卡面小標記），有專屬**困難卡**模式／`--leeches-only` |
| 🗂️ 卡片瀏覽器（v3.5） | 可搜尋卡片列表，依到期／正確率／新增／題目排序，多選批量收藏、刪除（需確認）、加標籤 |
| **B** Markdown 格式（v3.5） | `**粗體**`、`*斜體*`、`` `code` ``、連結、清單與 code block 直接在卡面渲染（桌面＋手機）；原始 HTML 會跳脫，`javascript:` 連結只顯示文字 |
| 🔁 重複卡偵測（v3.5） | `--check` 與匯入都會偵測正規化後相同的題目（忽略大小寫／標點／強調符號） |
| 🖨️ 列印 HTML（v3.5） | 匯出可列印的獨立 HTML 題目／答案表格（雙語標題、`@media print`），瀏覽器開啟即可列印／存 PDF。CLI：`--export print` |
| 🧭 適應性學習 Learn（v3.5.5） | 弱卡優先；答對升級成反向出題（看答案想題目），答錯重來並很快再出現。掌握時才記一次 SM-2 |
| 🧩 配對遊戲 Match（v3.5.5） | 6 對題目／答案磚計時配對，最佳成績本地保存。純遊戲，不影響 SM-2 |
| ✍️ 書寫模式 Write（v3.5.6） | 看題目打字作答。容錯比對（大小寫／標點／空白正規化）、拼字差一點會提示、答錯須打對一次 |
| 🔤 拼字模式 Spell（v3.5.6） | 語音朗讀答案，聽音拼寫；答錯重播語音並多揭示一個字母 |
| 📝 測驗產生器 Test（v3.5.7） | 自訂題數與題型組合（選擇／是非／配對／書寫）混合出卷，成績單含分數、題型分項、每題回顧，錯題一鍵複習 |
| 🧱 方塊遊戲 Blocks（v3.5.7） | 題目方塊往下掉，落地前打出答案消除。速度隨等級上升、3 條生命、最佳成績本地保存。純遊戲，不影響 SM-2 |
| ⭐ 星號專練（v3.5.9） | 一個範圍選擇（全部／到期／錯題／★收藏／困難卡）驅動*所有*模式，一鍵星號入口附星號張數。空範圍會明確提示，絕不偷偷改用全牌組；干擾選項仍用全牌組，一張星號卡也能開始 Learn／選擇題／測驗 |
| ✗ 錯題本（v3.6.1） | 答錯的卡自動收集成「錯題本」範圍，與星號專練並列、最弱的先練，桌面＋手機都有一鍵入口。答對一次降權，連對兩次從錯題本畢業。舊進度也算 — 以前答錯的卡已經在錯題本裡。CLI：`--mistakes-only` |
| 🎧 聽寫模式（v3.6.2） | 聽語音朗讀答案並打字聽寫 — 克漏字朗讀完整句（只打缺字）、長答案改朗讀題目。可重播、慢速重播、首字提示、容錯比對；無語音裝置看線索繼續 |
| ⌨️ 鍵盤快捷鍵與無障礙（v3.6.2） | 按 `?` 開自製快捷鍵一覽（桌面＋手機外接鍵盤）：顯示答案、評分、星號、朗讀、模式、範圍、主題／語言。aria 標籤、focus 可見、尊重 reduced-motion |
| 📅 學習計畫排程（v3.7.0） | 設定目標日期（如考試日）＋每日新卡／複習配額；CardMark 依未學卡與 SM-2 到期分布自動算每日配額，儀表板顯示今日計畫卡＋完成率環，預測完成日期並提示超前／落後與連續天數提醒（手機通知權限只在你點按鈕時請求） |
| 📦 分享包（v3.7.0） | 把牌組匯出成單一 `.cardmark.json` 分享包（圖片引用附清單說明，檔案未內嵌），匯入前先預覽名稱／張數確認，或複製分享文字／`CM1.` 分享碼傳給朋友。零依賴、不用 QR／CDN，桌面與手機互通 |
| ⚡ 打字競速（v3.7.0） | 60 秒限時打答案計分：答對得分＋連擊加成，差一點得部分分，跳過斷連擊，最佳成績本地保存。純遊戲，不影響 SM-2 |
| 🎨 牌組封面＋今日推薦（v3.7.2） | 每個牌組可自訂封面色＋圖示（自製選色 sheet、儀表板與牌組選擇器顯示、只存本地）；儀表板主按鈕一鍵開始智慧場次：錯題本＋到期複習＋新卡依學習計畫配額組場並智慧洗牌（快捷鍵 `Y`、CLI `--today`） |
| ↩️ 進度恢復＋考試鎖定（v3.7.3） | 重載或重開 App 自動恢復場次進度（答案仍須按「顯示答案」才顯示；考試永不恢復）。計時考試進行中搜尋與卡片瀏覽器自動鎖定防偷看答案，交卷自動解鎖；彈窗具備無障礙焦點管理 |
| ✨ 晚間精修（v3.7.5–v3.10.35） | 整體視覺一致、iOS 流體動效全覆蓋、sheet 拖曳物理、三端共用鍵盤規則、無障礙（減少動態／觸控目標／對比／高 DPI），20,000 張卡大牌組啟動、搜尋、列表、評分、統計全程流暢 |
| ✨ 介面順暢度（v3.7.5） | 桌面更多選單修復、sheet 順暢、考試鎖定、損壞統計備份 |
| ✨ 介面簡化（v3.7.4） | 手機工具列由 16 顆減為只剩更多＋新增卡，其餘功能收進分組毛玻璃「更多」sheet；桌面同步簡化，功能全保留 |
| 🏅 成就徽章（v3.6.1） | 統計頁新增 12 枚徽章 — 累計答題、最長連續學習、掌握卡數、Match 最佳成績 — 已解鎖彩色顯示，未解鎖淡化附進度條。依既有進度計算，舊進度直接追溯解鎖 |
| 📁 資料夾（v3.5.8） | 把多個牌組歸入資料夾，看總覽（牌組／卡片／到期／掌握度進度條），一鍵合併整個資料夾練習，進度回寫各牌組。歸屬只存本地設定，不動牌組檔案 |
| 🌱 掌握度總覽（v3.5.8） | 每個牌組與資料夾顯示未學／學習中／已掌握張數與分段進度條；卡片瀏覽器可依掌握度篩選 |
| 📥 匯入 Quizlet 格式（v3.5.8） | 貼上或選檔匯入 Quizlet 匯出內容，自選詞彙／定義分隔（Tab、逗號、自訂）與卡片分隔（換行、自訂），預覽前幾張再確認匯入，成功失敗都有回饋 |
| 📴 離線／PWA（v3.5.9） | 手機版完整快取外殼（HTML/CSS/JS、圖示、圓潤字體），安裝後完全離線可用，附離線提示與回線上／可離線／更新 toast |

### 學習模式總覽

同一套牌組，多種練法。桌面版模式在練習列；手機版範圍 chips 留在
首頁，按一顆**練習模式**鈕開啟毛玻璃 sheet，裡面是等寬的模式磚，
最上方是星號專練與錯題本入口。每個模式都只出目前範圍（全部／到期／
錯題／★收藏／困難卡／✗錯題本）的卡 — 「只練星號卡的 Learn」「只練錯題的測驗」
都是一鍵，空範圍會明確提示，不會偷偷改用全牌組。

| 模式 | 玩法 | 記錄 SM-2？ |
| --- | --- | --- |
| 🃏 字卡練習 | 看題目，按**顯示答案**（唯一顯示方式 — 點卡片本體完全沒反應），評分再來一次／困難／良好／簡單 | 是，每次評分 |
| 🧭 學習 Learn | 弱卡優先的適應性回合（20 張）：答對升級反向出題，答錯重來；答對 2 次掌握 | 掌握時記一次 |
| 🧩 配對 Match | 6 對題目／答案磚計時配對，保留最佳成績 | 否，純遊戲 |
| ✍️ 書寫 Write | 打字作答；容錯比對、拼字差一點提示、答錯須打對一次 | 每卡完成記一次 |
| 🔤 拼字 Spell | 語音朗讀答案，聽音拼寫；答錯重播並逐字提示 | 每卡完成記一次 |
| 🎧 聽寫 Dictation | 聽答案打字（克漏字聽完整句、長答案聽題目）；重播／慢速／首字提示 | 每卡完成記一次 |
| 📝 測驗 Test | 自訂混合卷：選擇／是非／配對／書寫，成績單＋錯題複習 | 每題記一次 |
| 🧱 方塊 Blocks | 方塊落地前打出答案消除；速度漸增、生命值、計分、最佳成績 | 否，純遊戲 |
| ⚡ 打字競速 Sprint | 60 秒限時打字：答對＋連擊加成，差一點得部分分，跳過斷連擊 | 否，純遊戲 |
| 🎯 選擇題 | 干擾選項自動取自其他卡答案（同標籤、長度相近優先） | 是，良好／再來一次 |
| ⏱️ 計時考試 | 自訂題數與分鐘、倒數、時間到自動交卷、成績單、重練錯題 | 是，每題 |

模式之外：**資料夾**把多個牌組合併成一場練習、進度回寫各牌組；
**掌握度總覽**顯示每牌組／資料夾的未學／學習中／已掌握；
**匯入 Quizlet 格式**以自選分隔方式匯入詞彙表並先預覽；手機版
安裝後**完全離線**（完整快取外殼、離線提示、更新 toast）。
照片卡與超長卡會自動退出不適合的模式（打字、配對磚、掉落方塊），
留在一般字卡練習。

### 安裝

```bash
git clone https://github.com/Iuuuroot/cardmark.git
cd cardmark

# 方式 A：直接執行，不需安裝
python3 flashdrill.py sample_deck.md

# 方式 B：安裝 cardmark 指令（舊指令 flashdrill 仍可使用）
pip install .
cardmark sample_deck.md
```


### 下載 Windows EXE

每個 [GitHub Release](https://github.com/Iuuuroot/cardmark/releases)
都附有 **`cardmark.exe`** — 下載後雙擊即可開始，不需安裝 Python，
而且範例牌組與 `examples/` 已內建，打開就能直接練習。

進度與設定會依使用者存放在 `%APPDATA%\cardmark\`
（`stats.json`、`settings.json`），最近開啟的牌組會在啟動時自動重新載入。

#### 桌面 GUI

GUI（`flashdrill_app.py`，標準函式庫 tkinter；唯一可選依賴是解碼圖片
與剪貼簿貼上用的 Pillow — exe 已內建，從原始碼可用 `pip install ".[gui]"` 安裝；
沒有 Pillow 時 PNG/GIF 圖片仍可顯示，其他格式顯示佔位文字）與 CLI
共用完全相同的核心邏輯：

- **開啟**牌組檔案（可多選）或整個資料夾，或載入內建範例。
- **拍照／圖片上傳**：點**拍照/圖片**開啟蘋果式圓角浮動選單 —
  首項**拍照上傳**（手機照片直接做卡），再來**上傳圖片**、**多張上傳**、
  **貼上圖片**（或在非輸入欄處按 **Ctrl+V** 直接貼上複製好的圖片）。
  每張圖片（JPG/PNG/WebP/GIF/BMP）都會開預覽 sheet：選擇圖片放在
  **題目**或**答案**，填另一邊的文字與標籤後儲存。多張批次會逐張
  顯示（第 n / 共 m 張），可跳過此張、全部取消，或一鍵**全部用檔名
  當答案**。圖片會複製到牌組旁的 `assets/` 資料夾（檔名加時間戳、
  永不覆寫），卡片以純 Markdown（`Q: ![photo](assets/...)`，或圖片
  放在 `A:` 底下）附加到牌組，並直接跳到第一張新卡開始練習。若目前
  只有內建範例，圖片卡會存到使用者資料目錄的 `decks/my-photos.md`。
  圖片在卡片中保持比例、圓角顯示並支援 EXIF 方向；圖片遺失時顯示
  佔位文字，`--check` 會警告但不報錯。
- **學習儀表板**：今日到期、總卡數、生涯正確率、連續學習天數（由
  stats 檔的每日複習記錄計算）與最近 7 天複習量長條圖，收在一條
  白色圓角帶裡，放在卡片上方。
- **搜尋**（工具列或 Ctrl+F）：輸入關鍵字比對題目、答案或 `#標籤`，
  點結果直接跳到該卡練習；無結果有友善提示。
- **新增文字卡**（工具列或 Ctrl+N）：在 App 內填 Q/A/標籤，寫回目前
  開啟的牌組（只有範例時存到使用者資料夾 `decks/my-cards.md`），
  存好直接跳到新卡。
- **星號收藏**：目前卡片一鍵收藏，狀態持久化在 stats 檔；**收藏**
  模式只練收藏卡。
- **復原評分**：評錯按復原鈕、**Ctrl+Z** 或 **U**，卡片位置、SM-2
  記錄與每日統計一起還原。
- **一輪總結**：練完顯示答對率、用時、複習張數與
  再來一次／困難／良好／簡單評分分布，可**再練一次**或**只練錯題**。
- **範圍＋學習模式**：範圍選擇（全部／到期／錯題／★收藏／困難卡，
  加標籤過濾）驅動所有練習模式 — 字卡、適應性**學習**、**配對**、
  **書寫**、**拼字**、**測驗**產生器、**方塊**、選擇題與計時考試，
  附一鍵**星號專練**入口；含洗牌、反向、打字作答核對。
  詳見[學習模式總覽](#學習模式總覽)。
- **練習**：大字卡片可捲動（多行與 code block 答案完整顯示），空白鍵
  翻卡，鍵盤 `1`–`4` 或按鈕評分 Again / Hard / Good / Easy，含進度條、
  連勝與 session 總結。
- **面板**：統計（總卡數／已複習／到期／錯題／生涯正確率／標籤）以
  內嵌面板展開、牌組檢查問題清單、CSV／Anki TSV 匯出存檔對話框。
- **雙語介面**：English／繁體中文切換（預設繁體中文），選擇會被記住。
- **簡潔單焦點版面**：主畫面只有標題、一排「開啟／拍照-圖片／調整／開始」工具列、
  一行狀態摘要（模式 · 標籤 · 啟用選項）、卡片、黑膠囊顯示答案、評分
  與進度。模式、標籤、洗牌／反向／打字／減少動態開關，以及資料夾／
  範例／統計／匯出／檢查，都收進可收合的**調整面板** — 白色 Apple
  設定列式排版，高度平滑展開收合。
- **純白 + 夜晚主題**：淺色背景是純白（`#FFFFFF`），卡片與面板用極淺灰
  （`#F7F7F8`）加 1px 淺灰邊線與柔和陰影做出層次，不會白成一片；
  色盤只有白／淺灰／灰／黑，黑色是唯一點綴色，主行動是黑膠囊白字。
  點頂部 **☾ 夜晚／☀ 淺色** 切換夜晚主題：深黑底（`#0B0B0F`）、深灰
  卡片、白字、白色膠囊黑字，儀表板／搜尋／選單／總結／開關／進度
  全部套色，即時生效不用重開，選擇會記住（`settings.json`）。極致留白、同心圓角、克制的拱形與星芒裝飾，語意色只剩
  低飽和的評分圖示與回饋文字。選單、標籤下拉、輸入框與 sheet 全是
  canvas 自繪的 squircle 連續圓角曲面（柔和陰影），沒有方形原生元件。
- **時尚編輯排版**：內嵌三套 OFL 開源字體，任何機器打開都是同一張臉 —
  **Playfair Display SemiBold** 高對比展示襯線負責全大寫雜誌刊頭
  wordmark **CARDMARK**（上方字距拉開的 `FLASHCARDS · SM-2`
  微標籤）與英文卡片題目；**Inter** Regular／Medium／SemiBold 負責
  英文按鈕、標籤、答案與數字；**jf open 粉圓 2.1**（justfont
  開源繁中圓體）負責所有中文介面與中文卡片內容，工具列跟圓角
  介面同一種圓潤感。區塊標籤是字距拉開的微標籤、標籤是
  全大寫刊頭式記號，字級階梯（刊頭 35／題目 27／答案 20／內文
  12／微標籤 10）撐起全部層次。`fonts/` 內
  字體啟動時私下註冊（不裝進系統），失敗自動 fallback 系統字；中文
  先走粉圓，缺字再 fallback 平台繁中字（微軟正黑體／蘋方／
  Noto Sans CJK TC）。手機版以 woff2 + `@font-face` 內嵌粉圓。
- **SF Symbols 級圖示系統**：44 個向量圖示共用 24x24 設計網格、統一
  線寬與圓角端點、單色雙層次，嚴禁彩色 emoji。圖示先行、文字精簡：
  調整面板內 Apple 設定頁式圖示徽章、卡片標籤由圖示領軍，狀態切換時
  圖示同步提亮呼吸。
- **流體動效**：介面像原生 iOS App 一樣滑順 — 分段控制的白色膠囊以
  阻尼彈簧滑動、開關是 `UISwitch` 級彈性滑塊（含按壓微拉長）、按鈕
  按壓微縮回彈、翻卡、方向性滑動淡入淡出、面板高度平滑長高收合、
  進度條與數字過渡。所有動畫都可中斷重導向（連點也不卡），另有
  **減少動態**開關可把位移縮減為即時切換。

從原始碼執行：`python3 flashdrill_app.py`；在 Windows 上想自己打包，
雙擊 `BUILD_WINDOWS_EXE.bat` 即可（PyInstaller `--onefile --windowed`，
輸出在 `dist\cardmark.exe`）。

### 手機版（PWA）與 Android APK

`mobile/` 是獨立的 PWA，設計延續桌面版（純白背景、淺灰大圓角卡、
黑 pill 按鈕，頂部 ☾/☀ 可切夜晚主題並記住選擇）：內建範例 deck、
從手機檔案選擇匯入 `.md`、Q/A 解析（含標籤、cloze、Markdown
圖片顯示）、只有按**顯示答案**才顯示答案（點卡片本體沒反應、
不晃動）、答案顯示後左右滑評分、SM-2 排程存 `localStorage`，
以及完整學習套件 — 首頁範圍 chips（全部／到期／錯題／★收藏／
困難卡）、一顆**練習模式**鈕開啟毛玻璃 sheet（學習／配對／書寫／
拼字／測驗／方塊／選擇題／計時考試模式磚＋星號專練入口）、
資料夾合併練習、掌握度總覽、匯入 Quizlet 格式與 CSV/TSV/Anki、
統計頁（熱力圖＋每日目標）、搜尋、星號收藏、新增／編輯／刪除
卡片（刪除確認用 App 內 sheet，不用原生對話框）、拍照／選圖
新增卡片（自動縮圖後儲存，並顯示儲存空間用量提示）、進度
備份／還原、列印 HTML 匯出、匯出 deck `.md`、繁中／英文切換。
Service worker 完整快取外殼（含圓潤字體與圖示），安裝後完全
離線可用，附離線提示與更新 toast。

**開啟方式**：把 repo 部署到 GitHub Pages（或任何靜態主機 serve
`mobile/`），用手機瀏覽器開啟網址後選「**加入主畫面**」即可。
本機測試：`python3 -m http.server -d mobile`。

**Android APK**：每個 [GitHub Release](https://github.com/Iuuuroot/cardmark/releases)
也附 **`cardmark-v<version>.apk`**（Capacitor 包裝同一個
`mobile/`，由 `.github/workflows/build-apk.yml` 建置）。在手機下載
後開啟安裝，系統提示允許「安裝未知應用程式」時同意即可。側載
版本 Android 可能警告未知開發者，屬正常現象。自 v3.4.4 起 APK
以固定金鑰簽章（密碼保護的 keystore 放在 repo 的
`signing/cardmark-release.keystore`，只有密碼存 GitHub
Secret）、versionCode 每版遞增，新版可直接覆蓋更新並
保留進度。第一次需注意：若你裝的是舊的 debug 簽章版
（≤ v3.4.3），Android 會拒絕覆蓋安裝 — 請先在 App 內匯出
進度備份、解除安裝舊版一次、安裝新版，再還原備份，之後就
不用再解除安裝。進度存在手機 App 的 `localStorage`。

> **v3.2.0 改名：** MD-FLASHDRILL 改名為 **CardMark**。Android
> package id 改為 `com.iuuuroot.cardmark`，手機會視為全新 App，
> 需重新安裝，舊版手機資料不會自動移轉。桌面版進度會自動從
> `%APPDATA%\md-flashdrill\` 遷移到 `%APPDATA%\cardmark\`
> （舊資料夾保留不刪）。

### 快速開始

```bash
# 練習一個牌組
flashdrill sample_deck.md

# 洗牌，而且可重現
flashdrill sample_deck.md --seed 42

# 只練今天到期的卡，最多 20 張
flashdrill examples/ --due-only --limit 20

# 只練 Python 標籤，打字作答
flashdrill examples/python-basics.md --tag python --type

# 檢查牌組並查看統計
flashdrill examples/ --check
flashdrill examples/ --stats

# 匯出到 Anki
flashdrill examples/ --export anki --output deck.tsv
```

練習時按 Enter 顯示答案，再幫自己評分：**1** Again · **2** Hard ·
**3** Good · **4** Easy（也可以用 `y`/`n`，`q` 離開）。進度會存到目前
目錄的 `.flashdrill_stats.json`（可用 `--stats-file` 指定路徑），
即使按 Ctrl+C 中斷也會存檔。

### 牌組格式

一張卡以 `Q:` 開始、答案以 `A:` 開始。牌組標題與卡片外的散文會被
忽略，所以牌組同時也能當可讀的筆記。v3.5.3 起解析器（桌面＋手機）
也支援 `Question:`/`Answer:`、`題目：`/`答案：`、粗體 `**Q**`/`**A**`
標記、`## 標題題目`＋後續內容當答案、`---` 分隔的正反面區塊，以及
條列問答（`- 題目`＋縮排 `- 答案`，或 `- 正面：背面`），其他工具寫的
筆記可以直接匯入。若檔案裡沒有可辨識的卡片，手機匯入會明確提示
（附支援格式），不再靜默沒反應。

```markdown
# Geography

Q: What is the capital of Japan? #geography #asia
Hint: 全國最大的城市。
A: Tokyo

Q: How do you print "hello" three times in Python?
A:
```python
for _ in range(3):

    print("hello")
```
Tags: python, loops

Q: In Python, you define a function with the {{def}} keyword.
```

格式規則：

- **多行**問題與答案：`Q:`/`A:` 後續的行會延續同一張卡，直到空行
  （答案結束）或下一個 `Q:`。
- **Fenced code block**（```` ``` ````）內可以有空行，不會切斷卡片。
- **標籤**來自題目內的 `#tag`，和／或 `Tags:` 行（逗號或空白分隔）。
  題目內的標籤不會顯示在題目文字中。
- **Cloze 填空**：題目中的 `{{答案}}` 會顯示為 `[...]`；若沒有 `A:`
  行，填空內容就成為答案。同一題多個填空會以 `; ` 連接。
- **提示**：可選的 `Hint:` 行（放在 `A:` 前或後皆可，多行到空行為止），
  按**提示**鈕顯示但不翻答案。沒有 Hint 的卡會自動產生提示
  （開頭字 + 字數 + 標籤），絕不洩漏完整答案。
- `Q:` 與 `A:` 之間允許空行。
- **照片卡**：題目或答案中的 Markdown 圖片
  `Q: ![photo](assets/cat.jpg)` 會在 GUI 顯示為照片（路徑相對於
  牌組檔案解析）。CLI 把它當一般文字；圖片檔遺失時 `--check`
  只警告、不報錯。

可直接練習的範例請見 [`sample_deck.md`](sample_deck.md) 與
[`examples/`](examples/) 目錄。

### CLI 參考

```text
flashdrill [OPTIONS] DECK [DECK ...]
```

牌組可以是 Markdown 檔案或目錄（遞迴搜尋 `*.md`）。

| 選項 | 說明 |
| --- | --- |
| `--shuffle` | 洗牌 |
| `--seed N` | 用種子 `N` 可重現地洗牌（自動啟用 `--shuffle`） |
| `--limit N` | 最多練 `N` 張卡 |
| `--tag TAG` | 只練含此標籤的卡（可重複，任一符合即可） |
| `--list-tags` | 列出所有標籤與卡片數後離開 |
| `--due-only` | 只練到期的卡（包含新卡） |
| `--favorites-only` | 只練星號收藏的卡 |
| `--search TEXT` | 只練題目、答案或標籤符合 `TEXT` 的卡 |
| `--missed-only` | 只練之前答錯的卡 |
| `--reverse` | 先顯示答案，回想問題 |
| `--type` | 打字作答，自動批改 |
| `--stats` | 印出統計報告後離開 |
| `--check` | 檢查牌組；有問題時 exit `1` |
| `--leeches-only` | 只練困難卡（錯 ≥ 4 次或 ease ≤ 1.6） |
| `--import FILE` | 匯入 CSV/TSV/Anki txt，寫成 Markdown 牌組到 `--output` 或 stdout（重複題目跳過） |
| `--export csv\|anki\|print` | 匯出選取的卡片後離開（print = 列印 HTML） |
| `--output FILE` | 把匯出結果寫到 `FILE` 而非 stdout |
| `--no-color` | 停用 ANSI 顏色（也支援 `NO_COLOR`） |
| `--stats-file FILE` | 統計檔案路徑（預設 `.flashdrill_stats.json`） |
| `--version` | 印出版本後離開 |

Exit codes：`0` 成功 · `1` 找不到卡片或 `--check` 有問題 ·
`2` 檔案不存在／用法錯誤。

### 間隔重複（SM-2）

每張卡會記錄 **ease factor**、**interval**（天）、**reps**（複習次數）、
**due**（到期日）與 **last_reviewed**（上次複習日），以題目＋答案的穩定
hash 為 key 存入統計檔——重新排列牌組不會遺失進度，v1 版統計檔也會
自動遷移。

| 評分 | 意義 | 效果 |
| --- | --- | --- |
| 1 · Again（`n`） | 忘記了 | 次數歸零；明天再複習；ease 下降 |
| 2 · Hard | 想得很辛苦 | 間隔增長；ease 小幅下降 |
| 3 · Good（`y`） | 正確想起 | 標準間隔增長（1 天 → 6 天 → × ease） |
| 4 · Easy | 輕而易舉 | 間隔增長；ease 上升 |

用 `--due-only` 取得每日複習佇列：新卡永遠到期，已複習的卡會在到期日
回來。

### 匯出

```bash
# CSV：question、answer、tags、source 四欄
flashdrill examples/ --export csv --output deck.csv

# Anki：tab 分隔的題目／答案／標籤，多行內容轉為 <br>
flashdrill examples/ --export anki --output deck.tsv
```

在 Anki 中選擇 **File → Import**，選取 TSV 檔案，將三個欄位對應到
Front、Back 與 Tags。標籤等過濾條件同樣適用於匯出，例如
`--tag python --export anki` 只匯出 Python 卡片。

### 專案結構

```text
cardmark/
├── flashdrill.py        # 核心 + CLI：parser、SM-2、匯出、終端練習
├── flashdrill_app.py    # 桌面 GUI（tkinter）— .exe 入口
├── mobile/              # 手機版 PWA（HTML/CSS/JS + manifest + service worker）
├── assets/              # App 圖示（icon.png / icon.ico）
├── resources/           # Android adaptive icon 來源圖
├── store/               # Google Play 上架素材（文案、隱私政策、AAB 說明）
├── capacitor.config.json # Capacitor 設定（Android APK 包裝 mobile/）
├── package.json         # Capacitor 依賴與 scripts
├── BUILD_WINDOWS_EXE.bat # Windows 一鍵打包（PyInstaller）
├── .github/workflows/   # CI：build 並發佈 cardmark.exe release
├── fonts/               # 內嵌 OFL 字體（Playfair + Inter + jf open 粉圓）與授權檔
├── sample_deck.md       # 展示所有格式功能的入門牌組
├── examples/            # 可直接練習的範例牌組
│   ├── python-basics.md
│   └── git-essentials.md
├── tests/               # unittest 測試（headless）+ 手機 node 測試
│   ├── test_flashdrill.py / test_flashdrill_app.py  # 核心 + GUI controller
│   ├── test_animation.py / test_design.py / test_theme.py
│   ├── test_icons.py / test_typography.py / test_rounded_font.py
│   ├── test_photo.py / test_image_upload.py / test_hint.py
│   ├── test_tap_flip.py        # 只有顯示答案鈕顯示答案、點卡不反應
│   ├── test_v3.py … test_v360.py  # 各版功能與回歸守護
│   └── test_mobile.mjs         # 手機版 JS 邏輯（node tests/test_mobile.mjs）
├── pyproject.toml       # 打包 metadata（pip install .）
├── CHANGELOG.md
├── CONTRIBUTING.md
└── LICENSE
```

核心邏輯（解析、排程、過濾、匯出）與兩個介面分離 — 終端 CLI 與
tkinter GUI 都 import 同一個 `flashdrill` 模組，GUI 的 session
controller 不依賴任何 tk 物件，不開視窗也能完整單元測試。

### 執行測試

```bash
python3 -m unittest discover -s tests -v
node tests/test_mobile.mjs   # 手機版 PWA 邏輯
```

### 授權條款

本專案採用 [MIT License](LICENSE) 授權。

內嵌字體為第三方作品，採 SIL Open Font License 1.1，授權全文在
`fonts/` 內：**Playfair Display**（© 2017 The Playfair Display
Project Authors）與 **Inter**（© 2020 The Inter Project Authors）
取自 Google Fonts 官方 repo，另有 **jf open 粉圓 2.1**
（© 2020–2024 justfont，<https://github.com/justfont/open-huninn-font>）。
詳見 [`fonts/README.md`](fonts/README.md)。

© 2026 Iuuuroot
