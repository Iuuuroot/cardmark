# Changelog

All notable changes to CardMark (formerly md-flashdrill) are documented here.

## [3.5.3] - 2026-12-26

### Fixed

- **Mobile import never fails silently**: importing a `.md` file
  that parses to zero cards (or fails to read) now shows a toast
  naming the file and listing the supported formats, instead of
  doing nothing. CSV/TSV import read/parse errors, backup restore
  errors and unreadable photos likewise always toast; a successful
  import switches to the new deck and toasts how many cards landed
  in it. Long toasts stay up longer and wrap readably.

### Added

- **More deck formats** (desktop + mobile parsers in lockstep):
  `Question:`/`Answer:`, `題目：`/`答案：` (plus `Front:`/`Back:`,
  `正面：`/`背面：`), bold `**Q**`/`**A**` markers, `## Heading`
  question cards with the following content as the answer,
  front/back blocks separated by a `---` rule, and bullet-list
  Q&A (`- question` with indented `- answer` or plain answer, and
  `- front: back` pairs). `Hint:`/`提示：`, `Tags:`/`標籤：`,
  inline `#tags`, cloze and fenced code keep working in every
  format; the classic `Q:`/`A:` format is unchanged.

## [3.5.2] - 2026-12-26

### Fixed

- **Mobile responsive layout**: Statistics now sits as a pill
  to the right of the CARDMARK masthead on the same row (fluid
  `clamp()` masthead size, never squeezed or overlapped), with
  Night / language as two equal-width pills on the row below,
  so buttons never wrap into tall ovals or change size between
  English and 繁體中文. Global
  `overflow-x: hidden` plus `min-width: 0` on every row stops
  the page shifting sideways; the mode pill row scrolls inside
  the page. All buttons share one min-height/padding/font size
  with `white-space: nowrap` (360–430 px widths verified by
  CSS contract tests).

## [3.5.1] - 2026-12-26

### Changed

- **Dedicated Statistics page** (desktop + mobile): the 12-week
  heatmap moved off the home dashboard (which now shows only
  concise numbers) onto its own page — big today's date
  (month/day/weekday), daily-goal completion percent ring
  (today reviewed / goal), streak, total reviews, accuracy, due
  count, the heatmap with a legend (darker = more reviews that
  day, outlined cell = today), and last-7-days bars. Entry:
  toolbar / top "Statistics" button, with a Back button.
- **Custom deck picker on mobile**: the native `<select>` popup
  is gone; tapping the deck name opens an in-app bottom sheet
  (pure-white/night, rounded, slide-in) listing decks with card
  count, due count, star favorite and a check on the current
  deck; tap to switch, tap outside / Back to close. Desktop deck
  picking was already a custom dialog and stays consistent.
- **No clipped control text**: mobile controls get
  `line-height: 1.5` and taller min-heights so the rounded
  jf open 粉圓 glyphs are never cut off top/bottom (deck button,
  inputs, pills).

## [3.5.0] - 2026-12-25

### Added

- **Complete card library** (desktop + mobile): edit the current
  card's Q/A/Hint/Tags in place (written back to the deck file,
  photo syntax preserved; built-in examples are copied to personal
  decks first) and delete with confirmation.
- **CSV / TSV / Anki import**: `#separator`/`#columns` headers,
  Front/Back or 題目/答案 column mapping, quoted fields,
  `<br>`/HTML cleanup, duplicate questions skipped with warnings.
  CLI `--import FILE [--output deck.md]`.
- **Study heatmap + daily goal**: 12-week (84-day) heatmap and a
  daily goal (default 20, adjustable, persisted) with progress
  bar and reached celebration on both dashboards.
- **Leech cards**: wrong ≥ 4 or ease ≤ 1.6 auto-flagged with a
  card badge and a dedicated Leeches mode (`--leeches-only`).
- **Card browser**: searchable list sorted by due / accuracy /
  newest / question, multi-select bulk star / delete / add-tags.
- **Markdown formatting** on cards: **bold**, *italic*, `code`,
  links, lists, fenced code; raw HTML escaped, unsafe link
  schemes stay plain text (XSS-safe on mobile).
- **Duplicate detection**: `--check` and import flag normalized
  duplicate questions.
- **Printable HTML export**: standalone bilingual Q/A table with
  print CSS (`--export print`; desktop save dialog, mobile
  download) for browser print / PDF.

## [3.4.5] - 2026-12-25

### Fixed

- **App icon white edge line removed**: cropped the outer 128px
  ring (the original artwork's faint outline stroke) from the
  2048 master and scaled back up, regenerated every icon size
  (exe ICO, Android adaptive foreground/background, PWA and
  store icons); the outer ring is now pure black with no
  near-white pixels, so launcher masks show no white border.

## [3.4.4] - 2026-12-25

### Fixed

- **APK fixed signing + versionCode bump**: the Android workflow
  now signs the release APK with a fixed key — the
  password-protected keystore lives in the repo at
  `signing/cardmark-release.keystore` (alias `cardmark`, key
  password = store password) and only its password is kept in
  the `ANDROID_KEYSTORE_PASSWORD` GitHub Secret (shared with the
  Play AAB workflow) — and bumps `versionCode` from
  `github.run_number` (`versionName` = app version), so newer
  APKs install **over** older ones keeping app data. Previously
  every CI run produced a debug APK with a fresh ephemeral debug
  key and a static versionCode, so Android refused overwrite
  installs ("app not installed"). Without the password secret
  the workflow falls back to a debug APK and warns in the log
  that it cannot overwrite-update.
  First migration only: uninstall the old debug-signed build once
  (export a progress backup first), then future updates are
  in-place.

## [3.4.3] - 2026-12-25

### Fixed

- **Reverted tap-to-flip**: only the **Show answer** button
  reveals the answer now (desktop Space is its keyboard
  equivalent). Tapping/clicking the card body — photo cards
  included — does nothing: no reveal, no hide, and no
  press-scale/flip (rotateX) animation, fixing the card wobble
  seen in v3.4.2. Mobile swipe-to-grade is kept but only grades
  after the answer is showing; swiping before revealing no
  longer reveals it. Multiple-choice/exam rules unchanged.
  Footer hint now reads 按「顯示答案」看答案 · 顯示後左右滑評分.

## [3.4.2] - 2026-12-25

### Fixed

- **Tap/click the card to flip** (desktop + mobile): tapping the
  card body — photo cards included — now reveals the answer, and
  tapping again hides it; the Show-answer button stays. Mobile
  gestures moved to Pointer Events with tap/swipe/scroll
  classification (swipe right = Good, left = Again once revealed),
  press feedback and a flip animation that respects
  `prefers-reduced-motion`. While multiple-choice options are
  showing (MC mode, or an exam question with options) taps and
  swipes can never reveal or bypass the answer. Also fixed the
  mobile footer hint, which shared a string key with the Hint
  button and rendered as its label.

## [3.4.1] - 2026-12-25

### Fixed

- **App icon white frame removed**: the cat-and-cards icon is now
  full-bleed black to all four corners (no white border under
  Android adaptive-icon masks), regenerated at higher resolution —
  2048×2048 master (`assets/icon.png`) with matching exe `.ico`,
  mobile, adaptive-icon and store icons.

## [3.4.0] - 2026-12-25

### Added

- **Text-to-speech** (desktop + mobile): Read question / Read answer
  buttons with automatic language detection (zh-TW / en-US / ja-JP /
  ko-KR). Desktop uses only built-in OS voices — Windows SAPI via
  PowerShell (card text passed through an environment variable,
  never interpolated into the script), macOS `say`, Linux
  `spd-say`/`espeak-ng`/`espeak` — so the exe gains no dependency;
  with no voice available it shows a gentle hint instead of
  crashing. Mobile uses the Web Speech API (`speechSynthesis`).
- **Multiple-choice mode** (desktop + mobile): three distractors
  auto-built from other cards' answers (same-tag first, then
  similar length), options shuffled, tap to answer with right/wrong
  colour feedback; correct grades **Good**, wrong grades **Again**.
  Small decks degrade to fewer options, and a deck with no usable
  distractor falls back to normal reveal/grade.
- **Timed exam mode** (desktop + mobile): configurable question
  count and minutes (default 20 / 10), live countdown, automatic
  hand-in when time expires, and a report card (score, accuracy,
  elapsed time, missed list) with one-tap retry-missed. Exam
  answers also feed SM-2 and the daily counts.
- **Deck library**: desktop **Decks** panel lists current, starred
  and recent decks with per-deck card and due counts, one-tap
  switching and star-to-pin (persisted in settings). Mobile keeps
  several imported `.md` decks at once — import multiple files,
  switch from the dropdown, star favourites, counts shown; the
  old single-deck state migrates automatically.
- **Progress backup / restore** (desktop + mobile): export a
  versioned, timestamped JSON backup (stats, favourites, daily
  records, settings; mobile also carries its decks) and restore
  after confirmation as **merge** (per card the record with more
  reviews wins, stars are OR-ed, daily counts take the max — an
  older backup never erases newer study) or **overwrite**. The
  format is shared: every record carries its question/answer, so
  desktop and mobile re-key progress with their own card-id
  functions and the same file works both ways.

## [3.3.0] - 2026-12-25

### Changed

- **Rounded Chinese type**: bundled **jf open 粉圓 2.1** (justfont
  open huninn, SIL OFL 1.1) — every Chinese UI label
  （開啟／拍照圖片／搜尋／新增卡…) and Chinese card content now
  renders in the rounded face on desktop (privately registered TTF)
  and mobile (`@font-face` woff2 in `mobile/fonts/`, full glyph
  coverage). Latin keeps Playfair Display + Inter; system
  Traditional-Chinese fonts remain the fallback.

### Fixed

- Windows: legacy-data migration now reports copied files with
  posix separators (`decks/a.md`, not `decks\a.md`), fixing the
  v3.2.0 EXE workflow test failure on Windows.

## [3.2.0] - 2026-12-25

### Changed

- **Renamed to CardMark** (formerly MD-FLASHDRILL): display name
  CardMark / masthead CARDMARK, technical name `cardmark`, repo
  `Iuuuroot/cardmark`, downloads `cardmark.exe` /
  `cardmark-v<version>.apk`. Tagline: *Your Markdown notes are
  already flashcards.* / 你的 Markdown 筆記就是字卡。
- **New cat app icon** (professional black-and-white card + cat):
  Android adaptive icon, Windows exe icon, PWA icons and the Play
  store icon all use it.
- **Android package id** is now `com.iuuuroot.cardmark`, so phones
  treat CardMark as a new app: reinstall required and old mobile
  data does not migrate automatically. Desktop progress migrates
  automatically from `%APPDATA%\md-flashdrill\` to
  `%APPDATA%\cardmark\` (old folder kept); the mobile PWA copies
  its legacy `localStorage` key to the new one.
- CLI: new `cardmark` command; legacy `flashdrill` still works.

### Added

- **Google Play listing kit** (`store/`): bilingual store copy,
  privacy policy page, content-rating answers, closed-testing
  (12 testers × 14 days) steps, screenshot specs, and signing
  setup. New manual `build-aab.yml` workflow builds a signed
  Play Store AAB from GitHub Secrets (fails loudly without them).

## [3.1.0] - 2026-12-25

### Changed

- **Pure-white light theme**: the cool-mist field is retired — the
  light background is now pure white (`#ffffff`) on desktop and
  mobile, with whisper-grey (`#f7f7f8`) cards/panels, 1px hairlines
  and soft shadows keeping the layers readable on white.

### Added

- **Hint button** under Show answer (desktop + mobile, `H` key on
  desktop): shows the deck's optional `Hint:` line — new in the
  deck format, multi-line, before or after `A:` — or an auto hint
  (first character + length + tags) that never contains the full
  answer. The answer stays hidden.
- **Next card （下一題）**: skip without grading — no stats, daily
  count or streak change. Desktop button + `→` / `N` keys
  (Ctrl+N still creates a card); mobile button beside Hint.
- **Camera / Album split** (mobile): separate **拍照** (camera,
  `capture`) and **選圖** (album, no `capture` so the Android
  WebView opens the gallery picker) entries.
- **Night theme** (desktop + mobile): deep-black field (`#0b0b0f`),
  dark-grey cards, white labels and an inverted white pill with
  black text. Every surface follows — dashboard, search, popovers,
  summary sheet, switches, progress, grades and icons. Toggle with
  the ☀/☾ button in the header; the choice persists
  (`settings.json` on desktop, `localStorage` on mobile) and
  applies instantly without restarting.

## [3.0.0] - 2026-12-25

### Added

- **Study dashboard**: a white rounded strip above the card shows
  due today, total cards, lifetime accuracy, the consecutive-day
  study streak, today's review count, and a canvas last-7-days bar
  chart. Daily review counts are recorded in the stats file
  (format v3, fully backward compatible: v1/v2 files load and
  migrate, and older callers saving stats never erase daily data).
- **Card search & browse** (toolbar / Ctrl+F): live search across
  question, answer and `#tags`; click a result to jump to that
  card. Empty results show a friendly hint.
- **New text card** (toolbar / Ctrl+N): add Q/A/tags in-app,
  appended to the open deck — or `decks/my-cards.md` in the
  app-data folder when only the built-in examples are open — then
  drill it immediately, mirroring the photo-card flow.
- **Star favourites**: star the current card (persisted in the
  stats record); a new **Starred / 收藏** mode drills only starred
  cards. CLI gains `--favorites-only` and `--search TEXT`.
- **Undo last grade**: Undo button, Ctrl+Z or U restores the card,
  its SM-2 record, session counters and daily counts.
- **Session summary sheet**: finishing a round shows accuracy,
  time, reviewed count and the Again/Hard/Good/Easy distribution
  as bars, with **Practice again** and **Missed only** actions
  (replacing the old summary popup).
- **Mobile PWA** (`mobile/`): installable, offline-capable single
  page app in the same cool-mist design — sample deck, `.md`
  import, tags/cloze/image rendering, tap/swipe flip and grading,
  SM-2 in `localStorage`, due/all/missed/starred modes, shuffle,
  search, favourites, text + photo cards (downscaled, storage
  hint), deck `.md` export, 繁中/English.
- **Android APK**: Capacitor config (`com.iuuuroot.mdflashdrill`,
  `webDir: mobile`) plus `.github/workflows/build-apk.yml`
  (Node 20 + Java 17, `cap add android` when missing, `cap sync`,
  `gradlew assembleDebug`) publishing
  `md-flashdrill-v<version>.apk` to the same GitHub Release as the
  Windows EXE, with appended notes and a shared concurrency group.

## [2.9.1] - 2026-12-25

### Fixed

- **拍照上傳 is back, first in the menu**: the toolbar button reads
  **拍照/圖片 (Photo / Image)** with the camera glyph, and its menu
  leads with **拍照上傳 (Take / upload photo)** — the v2.8.0 phone-photo
  flow — followed by 上傳圖片 / 多張上傳 / 貼上圖片 (Ctrl+V). All four
  actions, both languages, one tap away.
- **Apple-round everywhere**: the square native Tk menu is replaced by
  a canvas-drawn squircle popover (continuous-curvature radius 20,
  frosted white shell, soft stacked shadow, hairline edge, icon-badge
  rows, concentric rounded hover highlight, spring scale/fade
  entrance, outside-click/Esc dismissal, Up/Down + Enter). The tag
  picker drops the square native combobox listbox for the same
  rounded popover, text fields sit in squircle containers with a
  focus ring, and the adjust panel, statistics sheet and preview
  sheet are rounded panels with soft shadows. Corner radii step up
  across the board (card 28 → 34, panel 20 → 26, control 14 → 18,
  grade buttons fully capsule) and every rounded rect is now drawn
  as a superellipse arc, so curvature eases into the straight edges
  the way Apple's continuous corners do.

## [2.9.0] - 2026-12-25

### Added

- **Image upload （上傳圖片）**: the toolbar **Photo / 照片** button
  becomes **Image / 圖片** (new `image` glyph, 35 icons total) with
  a small menu — **Upload image**, **Upload multiple**, and
  **Paste image**. Multi-select walks the batch one preview sheet
  at a time （第 n / 共 m 張） with skip-this-one, cancel-all, and a
  **Use filenames as answers** quick path; saving lands on the
  first new card with an added-count summary.
- **Clipboard paste**: Ctrl+V anywhere outside a text field (or the
  menu item) pastes a copied picture straight into the preview
  sheet via Pillow `ImageGrab` — bundled in the exe; an empty
  clipboard or missing Pillow shows a quiet hint, never a crash.
  Text paste inside entries is untouched.
- **Image placement**: the preview sheet gains an **Image in
  Question / Answer** segmented control. Answer-side images write
  the prompt as the question and the Markdown image under `A:`
  (optional answer text below it); required-field wording follows
  the placement. Formats, EXIF orientation, timestamped `assets/`
  names and missing-image placeholders carry over from v2.8.0.
- Drag-and-drop is intentionally not bundled: `tkinterdnd2` ships
  native tkdnd binaries whose PyInstaller packaging could not be
  verified on Windows here, so multi-select + paste cover the flow
  without risking the exe build.

## [2.8.0] - 2026-12-25

### Added

- **Photo cards （拍照上傳）**: the desktop GUI toolbar gains a
  **Photo / 照片** button (new `camera` glyph, 32 icons total).
  Pick a phone photo (JPG/PNG/WebP/GIF/BMP), preview it in a white
  sheet in the same design language, add an optional question, the
  answer and tags, and save. The photo is copied into an `assets/`
  folder beside the deck with a timestamped filename (never
  overwritten), the card is appended to the deck as plain Markdown
  (`Q: ![photo](assets/...)`), and the drill jumps straight to the
  new card. With only the built-in examples open, photo cards are
  saved to a personal `decks/my-photos.md` in the app-data folder.
- **Photo rendering in cards**: Markdown images in a question or
  answer render inline — aspect preserved, rounded corners, height
  capped, refitted on window resize, EXIF orientation honoured, text
  and photo interleaved. A missing photo shows a graceful
  placeholder; CLI `--check` warns about missing image files without
  failing, and typed-answer checking ignores the image markup.
- **Pillow as the one optional dependency**: bundled into the
  Windows exe by both the GitHub Actions workflow and
  `BUILD_WINDOWS_EXE.bat`; from source it is the `gui` extra
  (`pip install ".[gui]"`). Without Pillow the app still runs —
  PNG/GIF photos render through Tk itself and other formats show a
  placeholder. The CLI remains zero-dependency.

## [2.7.1] - 2026-12-25

### Changed

- **All-caps wordmark**: the desktop GUI masthead now reads
  **MD-FLASHDRILL** in Playfair Display SemiBold with subtle
  letterspacing, stepping down 38 → 35 pt because all-caps runs
  wider, so it keeps clear air before the arch motif and language
  switch. The window title (English and 繁體中文) and the README
  main headings match. Technical names — repository, commands,
  paths, `md-flashdrill.exe` — stay lowercase `md-flashdrill`.
  Layout, palette, icons, motion and features are unchanged.

## [2.7.0] - 2026-12-25

### Changed

- **Fashion editorial typography** for the desktop GUI: the plain
  system sans is replaced by two bundled OFL families so the exe
  looks designed on every Windows machine. **Playfair Display
  SemiBold** (high-contrast display serif) sets the magazine-masthead
  wordmark — tracked `FLASHCARDS · SM-2` folio line above — and the
  card question; **Inter** Regular / Medium / SemiBold sets buttons,
  labels, answers and numbers. Section labels (Question / Mode /
  More, 題目／模式／更多) become letterspaced micro-labels, tags
  become uppercase folio marks, the reveal pill is tracked out, and
  the type scale (masthead 38 / question 27 / answer 20 / body 12 /
  micro-label 10) carries the hierarchy. Layout, cool-mist palette,
  icons and fluid motion from 2.6.0 are unchanged.
- **Bundled fonts, privately registered**: static TTF instances
  (variable fonts render unreliably through Tk/GDI) ship in `fonts/`
  (~1.2 MB total) with their SIL OFL 1.1 licence texts, embedded by
  both the GitHub Actions workflow and `BUILD_WINDOWS_EXE.bat`
  (`--add-data "fonts;fonts"`). At startup they are registered for
  this process only (`AddFontResourceExW` / `FR_PRIVATE` on Windows,
  fontconfig app fonts on Linux, CoreText process scope on macOS);
  any failure falls back to system font stacks without crashing.
  Chinese UI text routes to the platform Traditional-Chinese font
  (Microsoft JhengHei UI / PingFang TC / Noto Sans CJK TC) instead
  of relying on glyph substitution; card content falls back per
  glyph. Pure numbers keep a fixed-width face so counting values
  never jitter.

### Compatibility

- CLI, core logic and the version-2 stats format are unchanged;
  `flashdrill.py` only carries the new version number. New
  `tests/test_typography.py` guards the font files, licences,
  embedding budget, registration fallback, type scale and
  letterspacing/CJK routing.

## [2.6.0] - 2026-12-25

### Changed

- **Cleaner, clearer main screen** for the desktop GUI: the six
  stacked control rows are gone. The main screen is now header, one
  slim Open / Adjust / Start toolbar, a one-line summary of the
  current mode, tag and active options, the card, the black
  Show-answer pill, grades and progress — the card is the single
  focal point.
- **Collapsible Adjust panel**: mode, tag, shuffle / reverse /
  typed-answer / reduce-motion switches, plus folder, examples,
  statistics, CSV / Anki export and deck check, move into a white
  Apple-Settings-style panel that height-morphs open and closed
  (default collapsed). The bottom button row is removed; the
  summary line keeps the collapsed state fully legible.
- **De-yellowed background**: the field shifts from yellow-leaning
  sage (`#C7D0C8`) to a cool blue-grey mist (`#C9D2D0`, blue
  channel at or above red), with void / shadow / track / hairline /
  badge tokens cooled to match. White cards and the black pill
  accent are unchanged; design tests now assert the field and its
  neighbours never read yellow (B >= R, hue in the cool sector)
  alongside the existing contrast contract.

### Compatibility

- CLI, core logic and the version-2 stats format are unchanged;
  `flashdrill.py` only carries the new version number. All icons
  and fluid motion (spring pill, switch stretch, press rebound,
  card flip, height morphing, reduce motion) are preserved; every
  previous control remains reachable in the Adjust panel.

## [2.5.0] - 2026-12-25

### Changed

- **Sage-mist light redesign** of the desktop GUI, following the
  reference artwork: soft sage-grey-green field (`#C7D0C8`), content
  floating on pure-white large-radius cards with soft sage shadows,
  and a white / light-grey / grey / black palette. Black replaces
  Apple blue as the single accent — the primary action is a black
  pill with white text, switches turn black when on, and progress
  is a fine black line. Segmented controls sit on a light-grey
  track with a white gliding pill; grade buttons are white cards
  with desaturated semantic glyphs.
- **Motif and material details**: a quiet arch outline with a
  four-point sparkle in the header echoes the reference; hairline
  dividers, concentric corner radii, generous whitespace, tabular
  numbers and the 30-glyph SF Symbols-grade icon system (now dark
  line work in light-grey icon badges) are preserved. Statistics
  sheet, typed-answer entry, tag combobox, dropdown and scrollbars
  are fully light — no dark components remain.
- Design-token tests rewritten for the light contract
  (`tests/test_design.py`): sage field, white cards, black accent,
  neutral surfaces, desaturated semantics and WCAG-style contrast
  ratios for text on white and on sage.

### Compatibility

- CLI, core logic and the version-2 stats format are unchanged;
  `flashdrill.py` only carries the new version number. All v2.4.0
  icons and v2.2.0 fluid motion are preserved.

## [2.4.0] - 2026-12-25

### Added

- **SF Symbols-grade icon system** for the desktop GUI: 30 vector
  glyphs (doc, folder, book, stack, clock, tag, shuffle, keyboard,
  eye/eye-slash, chart, shield, globe, flame, target, …) defined as
  data on one 24x24 design grid, drawn with a single stroke weight
  (1.875), round caps/joins and at most two tonal layers — no emoji,
  no mixed styles. Controls reference glyphs through one registry
  (`CONTROL_ICONS`), rendered on a fixed 16/18/20 px ladder and
  optically centred beside their labels.
- **Icon-first, fewer words**: toolbar, bottom actions and switches
  pair glyphs with short labels; mode segments carry glyphs; switch
  rows sit in Apple-Settings-style concentric icon badges that
  brighten toward the accent and breathe with the press-stretch;
  card Question/Answer labels, progress, streak and accuracy are
  glyph-led; the reveal button crossfades eye -> eye-slash.
- **Material refinement**: layered obsidian ladder
  (`#000000` -> `#0A0A0E` -> `#141418`), specular top-edge highlight
  on the card, buttons and badges (metal-chamfer light), hairline
  borders and diffuse shadows unchanged in spirit.
- Headless icon-contract tests (`tests/test_icons.py`): registry
  completeness, coordinates on-grid, single stroke/round terminals,
  size ladder, concentric badge radius, centred scaling.

### Compatibility

- CLI, core logic and the version-2 stats format are unchanged;
  `flashdrill.py` only carries the new version number. All v2.3.0
  restraint and v2.2.0 fluid motion are preserved.

## [2.3.0] - 2026-12-25

### Changed

- **Apple-grade restrained redesign** of the desktop GUI — less, but
  more expensive: obsidian/graphite surfaces (`#0B0B0F` / `#16161A`),
  a single accent (Apple blue `#0A84FF`) for the primary action,
  progress and switch-on state, and desaturated semantic colours
  reduced to small grade dots and feedback text. No gradients, no
  neon, no badges.
- **Breathing room**: 40 px page margins, a quiet wordmark header,
  secondary actions demoted to a calm toolbar, and the card left as
  the single focal point floating on the dark field with a hairline
  highlight border and an extremely diffuse shadow.
- **Continuous geometry**: concentric corner radii throughout
  (card 28, panel 20, controls 14, segmented pill = track − padding),
  pill-shaped secondary buttons, hairline outlines instead of fills.
- **Typography**: system sans stack (SF / Segoe UI / Microsoft
  JhengHei UI / PingFang TC), large tight title, muted secondary
  labels, tabular figures for progress and streak numbers.
- All v2.2.0 fluid motion is preserved (spring segmented pill,
  `UISwitch` press-stretch, press/rebound buttons, card flip,
  directional transitions, height morphing, reduce motion), plus a
  restrained fade-and-rise entrance.
- Headless design-token tests (`tests/test_design.py`) pin the
  restraint contract: neutral surfaces, exactly one saturated
  accent, concentric radii, spacing scale and font-stack order.

### Compatibility

- CLI, core logic and the version-2 stats format are unchanged;
  `flashdrill.py` only carries the new version number.

## [2.2.0] - 2026-12-25

### Added

- **iOS fluid-interface motion** for the desktop GUI — the whole
  interface now moves like a native SwiftUI app instead of snapping:
  - Segmented controls (language 繁體中文/English, mode
    all/due/missed) with a white pill that glides on a damped spring
    (~320 ms), label colours crossfading as it passes.
  - Native `UISwitch`-style toggles (shuffle / reverse / typed answer
    / reduce motion): spring thumb with slight overshoot, press-and-
    hold thumb stretch, drag-to-toggle, track colour crossfade.
  - Tactile button feedback everywhere: press shrinks to scale 0.965
    with a brightness lift (80 ms), release rebounds on the iOS
    damping curve (220 ms).
  - Card flip on reveal, directional slide + fade between cards,
    modes and languages, smooth height morphing for the typed-answer
    row and the statistics panel (the bottom bar never jumps or
    clips), an animated progress bar, and streak/accuracy numbers
    that count to their new values.
  - Every animation is interruptible: re-tapping mid-flight redirects
    motion from its current value and velocity instead of queueing.
- **Reduce motion** toggle (remembered in settings) collapses all
  travel to instant cuts/fades.
- Headless unit tests for the motion engine (`tests/test_animation.py`):
  easing curves, spring convergence/overshoot, interrupt retargeting,
  colour/geometry helpers and reduced-motion behaviour.

### Changed

- GUI visual refresh: deeper iOS-style dark theme, rounded shadowed
  card, colour-coded grade buttons, refined spacing and type scale.
- Mode/language/tag changes now restart the session immediately with
  a directional transition (no separate Start press needed, though
  the Start button remains).
- Statistics open as an inline expanding panel instead of a dialog.

### Compatibility

- CLI, core logic and the version-2 stats format are unchanged;
  `flashdrill.py` only carries the new version number.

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
