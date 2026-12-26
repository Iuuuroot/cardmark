# Changelog

All notable changes to CardMark (formerly md-flashdrill) are documented here.

## [3.6.0] - 2026-12-27

Major update / 大更新： the complete study suite gathered into one
release, with a final regression sweep, performance work and a
fully rewritten bilingual README. 完整學習套件收官版：最終全面
回歸、效能優化、中英雙版 README 全面更新。Deck, stats and
backup formats are unchanged and backward compatible. 牌組、
進度與備份格式不變、向後相容。

### Added

- **Mode overview in the README** (English + 繁體中文， kept in
  sync): adaptive Learn, Match, Write, Spell, Test generator,
  Blocks, multiple choice, timed exam, starred-only practice,
  folders, mastery overview, Quizlet-format import and offline
  PWA — what each mode does, whether it records SM-2, and how the
  scope selector （全部 / 到期 / 錯題 / ★收藏 / 困難卡） drives them
  all. Feature tables cover every mode without broken rows.
  README 新增模式總覽（中英對等）：學習/配對/書寫/拼字/測驗/
  方塊/選擇題/計時考試/星號專練/資料夾/掌握度/匯入 Quizlet
  格式/離線，含各模式是否記錄 SM-2 與範圍選擇的關係。
- **In-app delete-confirm sheet** (mobile): deleting a card (or a
  bulk selection in the card browser) now asks in a frosted-glass
  bottom sheet with a danger pill — the last native `confirm()`
  dialog is gone, so every popup matches the app UI. 手機刪除
  確認改自製毛玻璃 sheet，不再用原生對話框。

### Fixed

- **Corrupt stats/daily data heals instead of crashing**
  (desktop core + mobile): non-object records, string/NaN/inf
  numbers and junk daily entries in stats files, backups or
  localStorage no longer crash the dashboard, mastery, Learn /
  Write / Spell queues, statistics page, streak or backup merge,
  and no longer poison totals with NaN or string concatenation.
  Records are healed at load/restore boundaries; unknown extra
  fields are preserved. 損壞的 stats/每日紀錄（非物件紀錄、
  字串/NaN/Inf 數字）自動修復，不再讓儀表板/掌握度/各模式/
  統計頁/備份合併 crash 或出現 NaN。
- **SM-2 values clamped**: ease is kept finite within
  [1.3, 10], counters never go negative, intervals cap at
  36500 days so a corrupt huge interval cannot overflow the due
  date, and unknown grades heal to Good (desktop + mobile).
- Progress bar can no longer overflow its width when done >
  total or totals are junk; `load_daily` / v1 stats migration
  tolerate non-numeric counts.

### Performance

- Mobile: `save()` serializes state once (was twice) and skips
  the localStorage write when nothing changed — render() saves on
  every interaction, so photo decks no longer re-write megabytes
  per tap. Dashboard is a single pass (card id hashed once per
  card, was three), and static `[data-i18n]` / scope-chip / grade
  node lists are cached instead of re-queried per render.
  手機效能：存檔只序列化一次、無變更不寫 localStorage、
  儀表板單趟計算、靜態節點清單快取。行為不變。

### Notes

- Same rules as always: only the Show-answer button reveals
  (tapping the card does nothing, no wobble), no native menus,
  pure-white + night themes, rounded Chinese font, icons
  unchanged, original wording throughout. 只有顯示答案按鈕
  顯示答案、點卡不反應不晃動；不用原生選單；純白＋夜晚；
  圓潤字體；圖示不動。

## [3.5.9] - 2026-12-27

### Added

- **Starred-only practice everywhere** (desktop + mobile): the
  scope selector （全部 / 到期 / 錯題 / ★收藏 / 困難卡） now drives
  *every* practice mode — Learn, Match, Write, Spell, Test,
  Blocks, multiple choice and the timed exam all draw from the
  current scope (distractor pools still use the whole deck, so
  even one starred card can start Learn/MC/Test). A one-tap
  星號專練 / Starred-only quick entry (mobile mode sheet banner
  with the starred count, desktop practice row) jumps straight
  into starred cards; with no starred cards it explains how to
  star some instead of opening an empty session. 星號專練：
  範圍選擇套用到所有模式（學習/配對/書寫/拼字/測驗/方塊/
  選擇題/計時考試都只出範圍內的卡，干擾選項仍用全牌組），
  一鍵入口附星號張數，沒有星號卡時給提示不開空場。
- **Mobile mode sheet**: the 14-pill scrolling mode bar is now
  scope chips + one 練習模式 button opening a frosted-glass
  bottom sheet (grabber, starred banner, 2-column equal mode
  tiles, spring press rebound). 手機模式入口整理成毛玻璃
  sheet，範圍 chips 留在首頁，按鈕尺寸/間距一致。
- **Offline / PWA hardening** (mobile): the service worker
  precaches the complete shell (HTML/CSS/JS, manifest, both
  icons + icon.svg, the rounded font and its licence), one
  missing asset no longer sinks the whole precache, only
  same-origin OK responses are cached, and the offline
  fallback serves index.html for navigations only. The app
  shows an offline banner, a back-online toast, an
  offline-ready toast on first install, and an update toast
  when a new version takes over. 離線/PWA 強化：完整快取
  清單（字體/圖示/全部靜態資源）、離線提示、更新提示 toast。

### Fixed

- Mobile: practice-mode buttons shared the scope chips' class,
  so tapping Learn/Match/… reset the scope to an invalid value
  and lit up every action button at once. Scope is now healed
  on load and only scope chips change it.
- Empty scopes no longer fall back to the whole deck in the
  timed exam / test generator (desktop + mobile): picking
  ★收藏 with no starred cards used to silently examine
  everything. Modes now say the scope is empty.
- Mobile: finishing Learn/Write/Spell/exam left a stale
  "again" handler that could hijack the next normal session
  after switching modes mid-flow; every session start resets it.
- Corrupt/junk stats values (strings, nulls) no longer crash
  the dashboard, statistics report, leech/accuracy checks or
  scope filtering (desktop core + AppState).
- Same Apple language throughout (spring easing, press
  rebound, continuous large radii, frosted-glass sheets,
  pure-white/night, rounded Chinese font, reduced-motion
  respected). The flashcard still never reacts to taps; only
  the Show-answer button reveals. Deck/backup formats are
  unchanged and backward compatible.

## [3.5.8] - 2026-12-27

### Added

- **Folders (local, desktop + mobile)**: group several decks
  into a folder, see the folder overview (deck count, card
  count, due, mastery progress bar), and practise the whole
  folder in one tap — cards from every deck merge into one
  session (duplicates practised once) and SM-2 progress writes
  back to each deck through the shared stats. Membership lives
  only in local settings/state; deck files and the deck format
  are untouched, and old backups without folders restore as
  before. 資料夾：把多個牌組歸入資料夾、總覽牌組/卡片/到期/
  掌握度、一鍵合併整個資料夾練習，進度回寫各牌組；資料只存
  本地設定，不動牌組檔案格式，舊備份可正常還原。
- **Mastery overview** (desktop + mobile): every deck (and
  folder) shows 未學 / 學習中 / 已掌握 (unseen / learning /
  mastered) counts with a segmented progress bar, and the card
  browser can filter by mastery bucket. 掌握度總覽：每牌組
  顯示未學/學習中/已掌握分級統計與進度條，卡片瀏覽器可依
  掌握度篩選。
- **Quizlet-format import** (desktop + mobile): paste or pick a
  Quizlet export, choose the term/definition separator (tab —
  the default export — comma, or custom) and the card separator
  (newline or custom), preview the first cards, then import as
  a new deck. Success and failure both give feedback (toast /
  summary line), duplicates and blanks are skipped with
  warnings. 匯入 Quizlet 格式：貼上或選檔、自製 sheet 選
  分隔方式（Tab/逗號/自訂、換行/自訂）、預覽前幾張再確認
  匯入，成功失敗都有回饋。
- Same Apple language throughout (spring easing, press rebound,
  continuous large radii, frosted-glass sheets on mobile,
  pure-white/night, rounded Chinese font, reduced-motion
  respected). The flashcard still never reacts to taps; only
  the Show-answer button reveals.

## [3.5.7] - 2026-12-27

### Added

- **Test generator** (desktop + mobile): pick the question count
  and any mix of multiple choice / true-false / matching /
  written, and CardMark builds one mixed paper (kinds cycled
  evenly, each card falling back to a kind it can serve — photo
  or very long cards sit out). It reuses the existing
  multiple-choice and tolerant typed-answer checking, and is the
  untimed sibling of the timed exam: SM-2 + the daily count are
  recorded exactly once per answered item (Good/Again). The
  report card shows the score, a per-kind breakdown, every
  question with your answer and the correct answer, and one-tap
  review of just the missed cards. 測驗產生器：自訂題數與題型
  組合（選擇/是非/配對/書寫混合出卷），成績單含分數、題型
  分項、每題回顧，錯題一鍵複習。
- **Blocks falling-word game** (desktop + mobile): a question
  block falls toward the ground — type its answer (tolerant
  checking; a near-miss spelling keeps your streak) to clear it
  before it lands. Clearing higher and on a streak pays more,
  every 5 clears raise the level and the fall speed, landing
  costs one of 3 lives, and the best score is kept locally.
  Pure game like Match: it never touches SM-2 stats or daily
  counts. 方塊遊戲：方塊落地前打出答案消除，速度漸增、生命值
  與計分、最佳成績本地保存，不影響複習進度。
- Both follow the same Apple language (spring easing with a
  gentle overshoot, press scale with rebound, continuous large
  radii, frosted-glass sheets on mobile, pure-white/night,
  `prefers-reduced-motion` respected on mobile). The flashcard
  itself still never reacts to taps; only the Show-answer
  button reveals, and reveal/grade/hint/skip stay disabled
  while a test item is being answered.

## [3.5.6] - 2026-12-27

### Added

- **Write mode** (desktop + mobile): see the question, type the
  answer. Checking is tolerant — case, punctuation, whitespace and
  full/half width are normalized, parenthetical notes and `/`
  alternatives are accepted, and a near-miss spelling says
  "almost, try again" without showing the answer. A plain wrong
  answer is shown and must be typed correctly once before the
  card counts as done. 書寫模式：看題目打字作答，容錯比對
  （大小寫/標點/空白/全半形正規化），拼字差一點會提示再試，
  答錯顯示正確答案並要求打對一次。
- **Spell mode** (desktop + mobile): TTS reads the answer aloud
  (question shown as the meaning clue), you type its spelling.
  A miss replays the audio and reveals one more letter of the
  masked answer; only when every letter is showing does it turn
  into the copy step. 拼字模式：語音朗讀答案、聽音拼寫，
  答錯重播並逐字提示。
- Both rounds take the 20 weakest typeable cards (long or
  photo-only answers sit out) and record SM-2 + the daily count
  exactly once per finished card — clean first try is Good,
  near-miss only is Hard, needing the copy step is Again — so
  retries never inflate intervals. The typed panel follows the
  same Apple language (spring press rebound, continuous large
  radii, frosted glass on mobile, pure-white/night); the
  flashcard itself still never reacts to taps, and reveal/grade/
  hint/skip are disabled while typing is the answer path.
  兩種模式都取最弱的 20 張可打字卡，SM-2 只在完成時記一次。

### Fixed

- **UTF-8 BOM no longer breaks the first card**: a BOM at the
  start of a deck (`\ufeffQ:` / `\ufeff## heading`, which used
  to parse as zero cards) or a CSV/TSV/Anki import (header row,
  first row, `#separator:` line, quoted first field) is stripped
  on desktop and mobile; BOM backups restore too.
  修 BOM bug：BOM 開頭的牌組/CSV 第一張卡不再解析壞掉，
  桌面與手機匯入都修。

## [3.5.5] - 2026-12-27

### Added

- **Adaptive Learn mode** (desktop + mobile): a round of the 20
  weakest cards (unseen/learning first, then due, then lowest
  accuracy). Each card needs two correct answers to be mastered —
  the second is asked reversed (answer → pick the question); a
  wrong answer drops the card back to level 0 and re-queues it
  soon, a correct-but-unmastered card returns later. SM-2 and the
  daily count are recorded exactly once per card, when it is
  mastered (Good if never missed this round, Hard otherwise), so
  rounds never inflate intervals. Mastery pips + a mastered/total
  progress bar track the round; the report lists anything still
  learning. 適應性學習模式：弱卡優先、答對升級反向出題、答錯
  重來，掌握時才記一次 SM-2。
- **Timed Match game** (desktop + mobile): pair 6 question tiles
  with their answer tiles against the clock (long/duplicate text
  sits out so every tile has exactly one partner). Mistakes are
  counted, the best time per board size is kept locally, and the
  game never touches SM-2 stats or daily counts. 計時配對遊戲：
  題目與答案配對、失誤計數、最佳成績紀錄，不影響複習進度。
- **Apple-style motion for the new modes**: spring easing with a
  gentle overshoot, press scale with rebound, staggered tile
  entrance, matched-tile pop, wrong-tile shake, and frosted-glass
  sheets (`backdrop-filter`) over continuous large radii — in
  both pure-white and night themes, with `prefers-reduced-motion`
  respected on mobile. The flashcard itself still never reacts
  to taps; only the Show-answer button reveals.

### Fixed

- **Desktop options panel no longer squeezes the card away**:
  in multiple-choice / exam / Learn the disabled Show-answer and
  grade rows hide while options are shown, so the question card
  keeps a readable height at the default window size (it had
  collapsed to ~11 px). 桌面選擇題/考試/學習模式時隱藏停用的
  顯示答案與評分列，題目卡不再被擠扁。

## [3.5.4] - 2026-12-26

### Changed

- **Mobile typography & spacing**: the question serif is slightly
  smaller with taller line-height, UI text drops the fake-bold
  (Huninn has one weight, so 600/700 rendered thick and cramped)
  in favour of 400/500, card padding and button-row gaps grow,
  and the reveal pill's letter-spacing tightens. Light/night and
  EN/ZH share the same sizes.
- **Multiple-choice options stack full-width** (mobile + desktop):
  long answers no longer squeeze into a 2x2 pill grid — each option
  is a full-width rounded card, left-aligned at 15px/1.6 with a
  circular A/B/C/D badge; short options stack too for consistency,
  and right/wrong colours are unchanged. Desktop options wrap
  instead of truncating.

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
