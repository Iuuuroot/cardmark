/* CardMark mobile (PWA + Capacitor) — logic + UI.
   Pure helpers are exported for Node tests; DOM code only runs
   in a browser. */
"use strict";

const SAMPLE_DECK = `# Sample
Q: What does HTTP 404 mean? #web #http
Hint: The server looked, but the page is not there.
A: Resource not found on the server.

Q: What command initializes a new Git repository? #git
A: git init

Q: In Python, you define a function with the {{def}} keyword. #python

Q: 台灣最高的山是哪一座？
A: 玉山（3,952 公尺）
Tags: geo taiwan

Q: What is spaced repetition, and why does it work?
A: Reviewing at increasing intervals, timed just before you would forget.
Tags: learning basics

Q: 水的化學式？
A: H2O
Tags: science
`;

function parseDeck(text) {
  const cards = [];
  let q = null, a = null, hint = null, tags = [], inFence = false, last = null;
  const flush = () => {
    if (q === null) return;
    let question = q.join("\n").trim();
    let answer = (a || []).join("\n").trim();
    const cloze = [...question.matchAll(/\{\{(.+?)\}\}/gs)];
    if (cloze.length) {
      question = question.replace(/\{\{(.+?)\}\}/gs, "[...]");
      if (!answer) answer = cloze.map((m) => m[1].trim()).join("; ");
    }
    if (question && answer) {
      cards.push({ q: question, a: answer, tags: [...new Set(tags)].sort(),
                   hint: (hint || []).join("\n").trim() });
    }
    q = null; a = null; hint = null; tags = []; last = null;
  };
  for (const raw of String(text || "").replace(/\r\n?/g, "\n").split("\n")) {
    const line = raw.trim();
    if (/^(```|~~~)/.test(line)) inFence = !inFence;
    if (!inFence && line.startsWith("Q:")) {
      flush();
      q = [];
      let first = line.slice(2).trim();
      for (const m of first.matchAll(/(?<!\S)#([A-Za-z0-9][\w\-/]*)/g)) {
        tags.push(m[1].toLowerCase());
      }
      first = first.replace(/(?<!\S)#[A-Za-z0-9][\w\-/]*/g, "").trim();
      if (first) q.push(first);
      a = null; hint = null; last = "q";
    } else if (!inFence && line.startsWith("A:") && q !== null) {
      a = [];
      const first = line.slice(2).trim();
      if (first) a.push(first);
      last = "a";
    } else if (!inFence && /^hint:/i.test(line) && q !== null) {
      hint = hint || [];
      const first = line.slice(5).trim();
      if (first) hint.push(first);
      last = "hint";
    } else if (!inFence && /^tags:/i.test(line) && q !== null) {
      tags.push(...line.slice(5).split(/[,\s]+/)
        .map((t) => t.replace(/^#/, "").toLowerCase()).filter(Boolean));
    } else if (!line && (a !== null || hint !== null) && !inFence) {
      flush();
    } else if (last === "hint" && hint !== null) {
      hint.push(raw.replace(/\s+$/, ""));
    } else if (a !== null) {
      a.push(raw.replace(/\s+$/, ""));
    } else if (q !== null && line) {
      q.push(raw.replace(/\s+$/, ""));
    }
  }
  flush();
  return cards;
}

function cardId(card) {
  let h1 = 0x811c9dc5, h2 = 0x01000193;
  const s = card.q + "\0" + card.a;
  for (let i = 0; i < s.length; i++) {
    h1 = Math.imul(h1 ^ s.charCodeAt(i), 0x01000193) >>> 0;
    h2 = Math.imul(h2 + s.charCodeAt(i), 31) >>> 0;
  }
  return h1.toString(16).padStart(8, "0") + h2.toString(16).padStart(8, "0");
}

const GRADES = { 1: 0, 2: 3, 3: 4, 4: 5 };
function sm2Update(rec, grade, today = new Date()) {
  const quality = GRADES[grade];
  let ease = Math.max(1.3,
    (rec.ease ?? 2.5) + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02)));
  rec.ease = Math.round(ease * 1000) / 1000;
  if (quality < 3) {
    rec.reps = 0; rec.interval = 1; rec.wrong = (rec.wrong || 0) + 1;
  } else {
    rec.reps = (rec.reps || 0) + 1;
    rec.interval = rec.reps === 1 ? 1
      : rec.reps === 2 ? 6
      : Math.max(1, Math.round((rec.interval || 6) * ease));
    rec.right = (rec.right || 0) + 1;
  }
  const due = new Date(today); due.setDate(due.getDate() + rec.interval);
  rec.due = due.toISOString().slice(0, 10);
  rec.last = today.toISOString().slice(0, 10);
  return rec;
}

function isDue(rec, today = new Date()) {
  if (!rec || !rec.due) return true;
  return rec.due <= today.toISOString().slice(0, 10);
}

function searchCards(cards, query) {
  const tokens = String(query || "").toLowerCase().split(/\s+/).filter(Boolean);
  if (!tokens.length) return cards.slice();
  return cards.filter((c) => {
    const hay = (c.q + " " + c.a + " " + (c.hint || "") + " " +
      c.tags.map((t) => "#" + t).join(" ") + " " + c.tags.join(" "))
      .replace(/!\[[^\]]*\]\([^)]*\)/g, "").toLowerCase();
    return tokens.every((t) => hay.includes(t));
  });
}

function filterCards(cards, stats, mode) {
  return cards.filter((c) => {
    const rec = stats[cardId(c)];
    if (mode === "due") return isDue(rec);
    if (mode === "missed") {
      return rec && rec.wrong > 0 && rec.wrong >= (rec.right || 0);
    }
    if (mode === "favorites") return !!(rec && rec.favorite);
    return true;
  });
}

function hintFor(card, lang = "zh") {
  if (card.hint) return card.hint;
  const text = String(card.a || "")
    .replace(/!\[[^\]]*\]\([^)]*\)/g, "")
    .replace(/^(```|~~~).*$/gm, "")
    .split(/\s+/).filter(Boolean).join(" ");
  const compact = text.replace(/ /g, "");
  const parts = [];
  if (compact.length >= 3) {
    parts.push(lang === "zh" ? `開頭是「${compact[0]}」`
                             : `Starts with \u201c${compact[0]}\u201d`);
  }
  if (compact) {
    parts.push(lang === "zh" ? `共 ${compact.length} 字`
                             : `${compact.length} characters`);
  }
  const words = text.split(" ").filter(Boolean);
  if (words.length >= 3) {
    parts.push(lang === "zh" ? `${words.length} 個詞` : `${words.length} words`);
  }
  if (card.tags && card.tags.length) {
    parts.push(card.tags.map((t) => "#" + t).join(" "));
  }
  return parts.length ? parts.join(" · ")
    : (lang === "zh" ? "想想看，答案就在題目附近。"
                     : "Think about the prompt once more.");
}

function formatDeck(cards) {
  return cards.map((c) => {
    let block = `Q: ${c.q}\nA: ${c.a}\n`;
    if (c.hint) block += `Hint: ${c.hint}\n`;
    if (c.tags && c.tags.length) block += `Tags: ${c.tags.join(" ")}\n`;
    return block;
  }).join("\n");
}

function streakDays(daily, today = new Date()) {
  const key = (d) => d.toISOString().slice(0, 10);
  const studied = (d) => ((daily[key(d)] || {}).reviewed || 0) > 0;
  const cursor = new Date(today);
  if (!studied(cursor)) cursor.setDate(cursor.getDate() - 1);
  let streak = 0;
  while (studied(cursor)) { streak++; cursor.setDate(cursor.getDate() - 1); }
  return streak;
}


/* ---- v3.4.0 pure helpers: TTS, multiple choice, exam, backup ---- */
function speechText(text) {
  return String(text || "")
    .replace(/!\[[^\]]*\]\([^)]*\)/g, " ")
    .replace(/```[a-zA-Z0-9_-]*/g, " ").replace(/```/g, " ")
    .replace(/\{\{|\}\}/g, "")
    .replace(/\[([^\]]+)\]\([^)]*\)/g, "$1")
    .replace(/[#>*_`~|]+/g, " ")
    .replace(/\s+/g, " ").trim();
}

function detectSpeechLanguage(text) {
  const clean = speechText(text);
  const count = (re) => (clean.match(re) || []).length;
  const kana = count(/[\u3040-\u30ff]/g);
  const han = count(/[\u4e00-\u9fff]/g);
  const hangul = count(/[\uac00-\ud7a3]/g);
  if (kana && kana >= han / 4) return "ja-JP";
  if (hangul > han && hangul > 0) return "ko-KR";
  if (han) return "zh-TW";
  return "en-US";
}

function normalizeChoice(text) {
  return speechText(text).toLowerCase()
    .replace(/[^\p{L}\p{N}\s]/gu, " ").replace(/\s+/g, " ").trim();
}

function makeMultipleChoice(card, pool, rng = Math.random) {
  const correct = speechText(card.a) || String(card.a || "").trim();
  const seen = new Set([normalizeChoice(card.a)]);
  const sameTag = [], other = [];
  for (const c of pool || []) {
    if (cardId(c) === cardId(card)) continue;
    const clean = speechText(c.a) || String(c.a || "").trim();
    const key = normalizeChoice(c.a);
    if (!clean || !key || seen.has(key)) continue;
    seen.add(key);
    ((c.tags || []).some((t) => (card.tags || []).includes(t))
      ? sameTag : other).push(clean);
  }
  if (!sameTag.length && !other.length) return null;
  const ranked = (items) => items.slice()
    .sort(() => rng() - 0.5)
    .sort((x, y) => Math.abs(x.length - correct.length) -
                    Math.abs(y.length - correct.length));
  const options = [...ranked(sameTag), ...ranked(other)].slice(0, 3);
  options.push(correct);
  for (let i = options.length - 1; i > 0; i--) {
    const j = Math.floor(rng() * (i + 1));
    [options[i], options[j]] = [options[j], options[i]];
  }
  return { options, correctIndex: options.indexOf(correct), correct };
}

function examReport(total, results, elapsedSeconds, limitSeconds) {
  const correct = Object.values(results || {}).filter(Boolean).length;
  const elapsed = Math.max(0, Math.round(elapsedSeconds || 0));
  return {
    total, answered: Object.keys(results || {}).length, correct,
    accuracy: total ? correct / total : 0,
    score: total ? Math.round(100 * correct / total) : 0,
    elapsedSeconds: elapsed,
    elapsedText: `${Math.floor(elapsed / 60)}m ` +
      `${String(elapsed % 60).padStart(2, "0")}s`,
    expired: limitSeconds != null && elapsedSeconds >= limitSeconds,
  };
}

/* Backup format is shared with desktop: every stats record carries
   question/answer so the other side can re-key it with its own
   card-id function. */
const BACKUP_KIND = "cardmark-backup";
function makeBackup(state, exportedAt) {
  const byId = {};
  for (const deck of state.decks || [{ cards: state.cards || [] }]) {
    for (const c of deck.cards || []) byId[cardId(c)] = c;
  }
  const stats = {};
  for (const [key, rec] of Object.entries(state.stats || {})) {
    const entry = { ...rec };
    const card = byId[key];
    if (card) {
      if (entry.question == null) entry.question = card.q;
      if (entry.answer == null) entry.answer = card.a;
    }
    stats[key] = entry;
  }
  return {
    app: "cardmark", kind: BACKUP_KIND, backup_version: 1,
    app_version: "3.4.2",
    exported_at: exportedAt || new Date().toISOString(),
    stats, daily: state.daily || {},
    settings: { language: state.lang, theme: state.theme,
                mode: state.mode, shuffle: !!state.shuffle },
    decks: (state.decks || []).map((d) => ({
      name: d.name, favorite: !!d.favorite, cards: d.cards })),
    active_deck: state.activeDeck || 0,
  };
}

function parseBackup(data) {
  if (typeof data === "string") {
    try { data = JSON.parse(data); }
    catch (e) { throw new Error("not a CardMark backup (bad JSON)"); }
  }
  if (!data || data.kind !== BACKUP_KIND) {
    throw new Error("not a CardMark backup file");
  }
  if ((data.backup_version || 0) > 1) {
    throw new Error("backup was made by a newer CardMark version");
  }
  return { stats: data.stats || {}, daily: data.daily || {},
           settings: data.settings || {}, decks: data.decks || null,
           active_deck: data.active_deck || 0,
           exported_at: data.exported_at || "",
           app_version: data.app_version || "" };
}

function recordStrength(rec) {
  return [(rec.right || 0) + (rec.wrong || 0),
          String(rec.last_reviewed || rec.last || "")];
}

function mergeBackupData(current, backup, mode = "merge") {
  if (mode !== "merge" && mode !== "overwrite") {
    throw new Error("unknown restore mode: " + mode);
  }
  const incoming = {};
  for (const [key, rec] of Object.entries(backup.stats || {})) {
    if (!rec || typeof rec !== "object") continue;
    const entry = { ...rec };
    const id = (entry.question != null && entry.answer != null)
      ? cardId({ q: String(entry.question), a: String(entry.answer) })
      : key;
    incoming[id] = entry;
  }
  let stats, daily;
  if (mode === "overwrite") {
    stats = incoming;
    daily = JSON.parse(JSON.stringify(backup.daily || {}));
  } else {
    stats = JSON.parse(JSON.stringify(current.stats || {}));
    for (const [id, entry] of Object.entries(incoming)) {
      const old = stats[id];
      const [en, ed] = recordStrength(entry);
      const [on, od] = old ? recordStrength(old) : [-1, ""];
      if (!old || en > on || (en === on && ed >= od)) {
        if (old && old.favorite) entry.favorite = true;
        stats[id] = entry;
      } else if (entry.favorite) {
        old.favorite = true;
      }
    }
    daily = JSON.parse(JSON.stringify(current.daily || {}));
    for (const [day, entry] of Object.entries(backup.daily || {})) {
      if (!entry || typeof entry !== "object") continue;
      const old = daily[day] || {};
      daily[day] = {
        reviewed: Math.max(old.reviewed || 0, entry.reviewed || 0),
        correct: Math.max(old.correct || 0, entry.correct || 0) };
    }
  }
  return { stats, daily, settings: backup.settings || {},
           decks: backup.decks || null,
           active_deck: backup.active_deck || 0 };
}

/* ---- v3.4.2 tap-to-flip ----
   Tapping the card toggles the answer (tap again hides it), the
   same on desktop.  While multiple-choice options are on screen
   (MC mode, or an exam question with options) a tap must never
   reveal the answer — picking an option is the only path.  An
   exam question with no buildable options falls back to the
   normal reveal/grade flow, so flipping stays allowed there. */
function tapFlipAction(state) {
  if (!state || !state.hasCard) return null;
  if ((state.practiceKind === "mc" || state.practiceKind === "exam") &&
      state.hasMcOptions) return null;
  return state.revealed ? "hide" : "reveal";
}

/* Classify a pointer gesture on the card so a swipe-to-grade is
   never mistaken for a tap (and a scroll/long-press for either):
   a quick, near-still touch is a tap; a decisive horizontal move
   is a swipe; anything else (vertical scroll, drag, long press)
   does nothing. */
function classifyCardGesture(dx, dy, durationMs) {
  if (durationMs > 600) return null;
  if (Math.abs(dx) >= 48 && Math.abs(dx) > Math.abs(dy) * 1.5) {
    return dx > 0 ? "swipe-right" : "swipe-left";
  }
  if (Math.hypot(dx, dy) <= 12) return "tap";
  return null;
}

function deckSummary(deck, stats) {
  const cards = (deck && deck.cards) || [];
  return { name: (deck && deck.name) || "—", cards: cards.length,
           due: cards.filter((c) => isDue((stats || {})[cardId(c)])).length,
           favorite: !!(deck && deck.favorite) };
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = { SAMPLE_DECK, parseDeck, cardId, sm2Update, isDue,
                     searchCards, filterCards, formatDeck, streakDays, hintFor,
                     speechText, detectSpeechLanguage, makeMultipleChoice,
                     examReport, makeBackup, parseBackup, mergeBackupData,
                     deckSummary, tapFlipAction, classifyCardGesture,
                     BACKUP_KIND };
}

/* ---------------- browser UI ---------------- */
if (typeof document !== "undefined") {
  const $ = (id) => document.getElementById(id);
  const STR = {
    zh: { due: "今日到期", total: "總卡數", acc: "正確率", streak: "連續學習",
      days: "天", all: "全部", dueM: "到期", missed: "錯題", fav: "收藏",
      shuffle: "洗牌", search: "搜尋題目 / 答案 / #標籤", noResult: "找不到符合的卡片",
      reveal: "顯示答案", grades: ["1 再來一次", "2 困難", "3 良好", "4 簡單"],
      question: "題目", answer: "答案", progress: "第 {i} / {n} 張",
      import: "匯入 .md", export: "匯出 .md", add: "新增卡", photo: "拍照",
      save: "儲存", cancel: "取消", qPh: "題目（必填）", aPh: "答案（必填）",
      tagsPh: "標籤（空格分隔）", added: "✓ 已加入卡片",
      imported: "✓ 已匯入 {n} 張卡", empty: "沒有符合條件的卡片，換個模式試試。",
      done: "練習完成！", again: "再練一次", tapHint: "點卡片翻面 · 左右滑評分",
      required: "題目和答案都要填", storage: "儲存空間約 {mb} MB（照片多時請留意）",
      sample: "範例", themeLight: "☀ 淺色", themeNight: "☾ 夜晚",
      hint: "💡 提示", next: "下一題 →", album: "選圖", camera: "拍照",
      speakQ: "🔊 朗讀題目", speakA: "🔊 朗讀答案",
      ttsNo: "這台裝置不支援語音朗讀", ttsEmpty: "沒有可朗讀的文字",
      mcMode: "選擇題", examMode: "計時考試",
      mcCorrect: "✓ 答對了", mcWrong: "✗ 正確答案：{a}",
      mcNo: "牌組卡片太少，無法產生選項",
      examTitle: "計時考試", examCount: "題數", examMinutes: "時間（分鐘）",
      examStart: "開始考試", examBar: "⏱ 剩 {time} · 第 {i}/{n} 題",
      examDone: "考試成績單：分數 {score} · 答對 {c}/{n}（{acc}）· 用時 {time}",
      examTimeUp: "時間到，自動交卷。", examMissed: "錯題 {n} 張",
      retryMissed: "重練錯題",
      deckMeta: "{cards} 張 · 到期 {due}", sampleDeck: "範例牌組",
      myDeck: "我的牌組", deckStarred: "★ 已收藏牌組",
      backupExport: "匯出備份", backupImport: "匯入備份",
      backupTitle: "進度備份 / 還原",
      backupChoose: "備份來自 {when}。合併保留較新的進度；覆蓋完全取代目前進度與牌組。",
      backupMerge: "合併還原", backupOverwrite: "覆蓋還原",
      backupDone: "✓ 已還原進度", backupBad: "無法還原：{e}",
      backupExported: "✓ 備份已匯出" },
    en: { due: "Due today", total: "Total", acc: "Accuracy", streak: "Streak",
      days: "days", all: "All", dueM: "Due", missed: "Missed", fav: "Starred",
      shuffle: "Shuffle", search: "Search question / answer / #tag",
      noResult: "No cards match", reveal: "Show answer",
      grades: ["1 Again", "2 Hard", "3 Good", "4 Easy"],
      question: "Question", answer: "Answer", progress: "Card {i} / {n}",
      import: "Import .md", export: "Export .md", add: "New card",
      photo: "Camera", save: "Save", cancel: "Cancel",
      qPh: "Question (required)", aPh: "Answer (required)",
      tagsPh: "Tags (space-separated)", added: "✓ Card added",
      imported: "✓ Imported {n} cards",
      empty: "No cards match — try another mode.",
      done: "Session complete!", again: "Practice again",
      tapHint: "Tap card to flip · swipe to grade",
      required: "Fill in both fields",
      storage: "Storage ≈ {mb} MB (watch photo cards)", sample: "Sample",
      themeLight: "☀ Light", themeNight: "☾ Night",
      hint: "💡 Hint", next: "Next →", album: "Album", camera: "Camera",
      speakQ: "🔊 Read question", speakA: "🔊 Read answer",
      ttsNo: "Speech is not supported on this device",
      ttsEmpty: "Nothing to read aloud",
      mcMode: "Multiple choice", examMode: "Timed exam",
      mcCorrect: "✓ Correct", mcWrong: "✗ Correct answer: {a}",
      mcNo: "Too few cards to build options",
      examTitle: "Timed exam", examCount: "Questions",
      examMinutes: "Time (minutes)", examStart: "Start exam",
      examBar: "⏱ {time} left · Q {i}/{n}",
      examDone: "Exam report: score {score} · {c}/{n} correct ({acc}) · {time}",
      examTimeUp: "Time is up — handed in automatically.",
      examMissed: "{n} missed", retryMissed: "Retry missed",
      deckMeta: "{cards} cards · {due} due", sampleDeck: "Sample deck",
      myDeck: "My deck", deckStarred: "★ Deck starred",
      backupExport: "Export backup", backupImport: "Import backup",
      backupTitle: "Progress backup / restore",
      backupChoose: "Backup from {when}. Merge keeps newer progress; overwrite replaces progress and decks.",
      backupMerge: "Merge restore", backupOverwrite: "Overwrite restore",
      backupDone: "✓ Progress restored", backupBad: "Could not restore: {e}",
      backupExported: "✓ Backup exported" },
  };
  const KEY = "cardmark.mobile.v1";
  const LEGACY_KEY = "mdflashdrill.mobile.v1";
  let state;
  try {
    state = JSON.parse(localStorage.getItem(KEY)) || null;
    if (!state) {  // migrate pre-v3.2 data, keep the old key intact
      const legacy = localStorage.getItem(LEGACY_KEY);
      if (legacy) { state = JSON.parse(legacy); localStorage.setItem(KEY, legacy); }
    }
  }
  catch (e) { state = null; }
  if (!state || (!Array.isArray(state.cards) &&
                  !Array.isArray(state.decks))) {
    state = { cards: parseDeck(SAMPLE_DECK), stats: {}, daily: {},
              lang: "zh", mode: "all", shuffle: false, theme: "light" };
  }
  if (state.theme !== "night") state.theme = "light";
  // v3.4 multi-deck: decks[] is the library, cards mirrors active.
  if (!Array.isArray(state.decks) || !state.decks.length) {
    state.decks = [{ name: state.lang === "en" ? "Sample deck" : "範例牌組",
                     favorite: false, cards: state.cards || [] }];
    state.activeDeck = 0;
  }
  state.decks = state.decks.filter(
    (d) => d && Array.isArray(d.cards));
  if (!state.decks.length) {
    state.decks = [{ name: "範例牌組", favorite: false,
                     cards: parseDeck(SAMPLE_DECK) }];
  }
  if (!(state.activeDeck >= 0 && state.activeDeck < state.decks.length)) {
    state.activeDeck = 0;
  }
  state.cards = state.decks[state.activeDeck].cards;
  state.stats = state.stats || {};
  state.daily = state.daily || {};
  function applyTheme() {
    document.documentElement.dataset.theme = state.theme;
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.content = state.theme === "night" ? "#0b0b0f" : "#ffffff";
  }
  applyTheme();
  let queue = [], index = 0, revealed = false, reviewed = 0, correct = 0;
  let hintShown = false;
  let pendingPhoto = null;
  // v3.4 practice kinds
  let practiceKind = "normal";  // normal | mc | exam
  let mcCurrent = null, mcAnswered = false, mcFeedback = "";
  let exam = null, examTimer = null, pendingBackup = null;

  const t = (k, vars) => {
    let s = (STR[state.lang] || STR.zh)[k] || k;
    for (const [name, v] of Object.entries(vars || {})) {
      s = s.replace("{" + name + "}", v);
    }
    return s;
  };
  function save() {
    if (state.decks && state.decks[state.activeDeck]) {
      state.decks[state.activeDeck].cards = state.cards;
    }
    try { localStorage.setItem(KEY, JSON.stringify(state)); }
    catch (e) { toast("⚠ localStorage full / 儲存空間不足"); }
    const mb = (JSON.stringify(state).length / 1048576).toFixed(2);
    $("storage").textContent = t("storage", { mb });
  }
  function toast(msg) {
    $("toast").textContent = msg;
    $("toast").classList.add("show");
    setTimeout(() => $("toast").classList.remove("show"), 2600);
  }
  function esc(s) {
    return s.replace(/[&<>"']/g, (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }
  function renderRich(text) {
    return esc(text).replace(/!\[([^\]]*)\]\(([^)\s]+)\)/g,
      (m, alt, src) => `<img class="card-img" alt="${alt}" src="${src}">`)
      .replace(/\n/g, "<br>");
  }
  function dashboard() {
    const right = state.cards.reduce(
      (n, c) => n + ((state.stats[cardId(c)] || {}).right || 0), 0);
    const wrong = state.cards.reduce(
      (n, c) => n + ((state.stats[cardId(c)] || {}).wrong || 0), 0);
    $("m-due").textContent =
      state.cards.filter((c) => isDue(state.stats[cardId(c)])).length;
    $("m-total").textContent = state.cards.length;
    $("m-acc").textContent =
      (right + wrong) ? Math.round(100 * right / (right + wrong)) + "%" : "—";
    $("m-streak").textContent = streakDays(state.daily) + " " + t("days");
  }
  function start(jumpTo, keepKind) {
    if (!keepKind) {
      practiceKind = "normal";
      exam = null;
      if (examTimer) { clearInterval(examTimer); examTimer = null; }
    }
    mcCurrent = null; mcAnswered = false; mcFeedback = "";
    queue = filterCards(state.cards, state.stats, state.mode);
    if (state.shuffle) {
      for (let i = queue.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));
        [queue[i], queue[j]] = [queue[j], queue[i]];
      }
    }
    index = 0; revealed = false; reviewed = 0; correct = 0; hintShown = false;
    if (jumpTo) {
      const at = queue.findIndex((c) => cardId(c) === cardId(jumpTo));
      if (at >= 0) index = at;
    }
    render();
  }
  function current() { return queue[index] || null; }
  function render() {
    dashboard();
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      el.textContent = t(el.dataset.i18n);
    });
    $("search").placeholder = t("search");
    document.querySelectorAll(".mode").forEach((b) =>
      b.classList.toggle("on", b.dataset.mode === state.mode));
    $("shuffle").classList.toggle("on", !!state.shuffle);
    $("lang").textContent = state.lang === "zh" ? "English" : "繁體中文";
    $("theme").textContent =
      t(state.theme === "night" ? "themeNight" : "themeLight");
    const card = current();
    const finished = !card && queue.length > 0;
    $("empty").hidden = !!card || finished;
    $("empty").textContent = t("empty");
    $("done").hidden = !finished;
    $("card-wrap").hidden = !card;
    $("grades").hidden = !card;
    $("reveal").hidden = !card || revealed;
    $("hint-next").hidden = !card;
    $("hint").disabled = !card || revealed || hintShown;
    if (finished) {
      $("done-text").textContent =
        `${t("done")} ${correct}/${reviewed} · ` +
        (reviewed ? Math.round(100 * correct / reviewed) : 0) + "%";
    }
    if (card) {
      const rec = state.stats[cardId(card)] || {};
      $("star").textContent = rec.favorite ? "★" : "☆";
      $("star").classList.toggle("on", !!rec.favorite);
      $("card").innerHTML =
        `<div class="label">${t("question")}</div>` +
        `<div class="q">${renderRich(card.q)}</div>` +
        (card.tags.length
          ? `<div class="tags">${card.tags.map((x) => "#" + esc(x.toUpperCase())).join("  ")}</div>` : "") +
        (hintShown && !revealed
          ? `<div class="label answer-label">${t("hint")}</div>` +
            `<div class="hint-text">${esc(hintFor(card, state.lang))}</div>` : "") +
        (revealed
          ? `<div class="label answer-label">${t("answer")}</div>` +
            `<div class="a">${renderRich(card.a)}</div>` : "");
      document.querySelectorAll(".grade").forEach((b, i) => {
        b.textContent = t("grades")[i];
        b.disabled = !revealed;
      });
    }
    const total = queue.length;
    $("bar-fill").style.width =
      (total ? 100 * Math.min(index, total) / total : 0) + "%";
    $("progress").textContent = total
      ? t("progress", { i: Math.min(index + 1, total), n: total }) : "";
    $("session-acc").textContent =
      reviewed ? Math.round(100 * correct / reviewed) + "%" : "";
    $("card").setAttribute("aria-pressed", revealed ? "true" : "false");
    renderDecks();
    renderMc();
    $("mc-mode").classList.toggle("on", practiceKind === "mc");
    $("exam-mode").classList.toggle("on", practiceKind === "exam");
    $("speak-q").disabled = !card;
    $("speak-a").disabled = !card || !revealed;
    if (practiceKind !== "normal" && mcCurrent) {
      $("reveal").hidden = true;
      document.querySelectorAll(".grade").forEach((b) => b.disabled = true);
    }
    save();
  }
  function grade(g) {
    const card = current();
    if (!card || !revealed) return;
    if (exam) exam.results[cardId(card)] = g >= 3;
    const id = cardId(card);
    const rec = state.stats[id] || (state.stats[id] = {});
    if (rec.favorite) { /* keep star across reviews */ }
    sm2Update(rec, g);
    const day = new Date().toISOString().slice(0, 10);
    const entry = state.daily[day] || (state.daily[day] = { reviewed: 0, correct: 0 });
    entry.reviewed++; if (g >= 2) entry.correct++;
    reviewed++; if (g >= 2) correct++;
    index++; revealed = false; hintShown = false;
    mcCurrent = null; mcAnswered = false;
    if (exam && index >= queue.length) { finishExam(false); return; }
    render();
  }
  function renderDecks() {
    const select = $("deck-select");
    const order = state.decks.map((d, i) => i)
      .sort((a, b) => (state.decks[b].favorite ? 1 : 0) -
                      (state.decks[a].favorite ? 1 : 0));
    select.innerHTML = "";
    for (const i of order) {
      const d = state.decks[i];
      const opt = document.createElement("option");
      opt.value = i;
      opt.textContent = (d.favorite ? "★ " : "") + d.name +
        ` (${d.cards.length})`;
      select.appendChild(opt);
    }
    select.value = state.activeDeck;
    const active = state.decks[state.activeDeck];
    const sum = deckSummary(active, state.stats);
    $("deck-meta").textContent =
      t("deckMeta", { cards: sum.cards, due: sum.due });
    $("deck-star").textContent = active.favorite ? "★" : "☆";
    $("deck-star").classList.toggle("on", !!active.favorite);
  }
  function switchDeck(i) {
    if (!state.decks[i]) return;
    state.decks[state.activeDeck].cards = state.cards;
    state.activeDeck = i;
    state.cards = state.decks[i].cards;
    state.mode = "all";
    start();
  }
  function speak(which) {
    const card = current();
    if (!card) return;
    const text = speechText(which === "question" ? card.q : card.a);
    if (!text) { toast(t("ttsEmpty")); return; }
    if (!("speechSynthesis" in window) ||
        typeof SpeechSynthesisUtterance === "undefined") {
      toast(t("ttsNo"));
      return;
    }
    const utter = new SpeechSynthesisUtterance(text);
    utter.lang = detectSpeechLanguage(text);
    const voice = speechSynthesis.getVoices()
      .find((v) => v.lang === utter.lang) ||
      speechSynthesis.getVoices()
        .find((v) => v.lang && v.lang.startsWith(utter.lang.slice(0, 2)));
    if (voice) utter.voice = voice;
    speechSynthesis.cancel();
    speechSynthesis.speak(utter);
  }
  function renderMc() {
    const box = $("mc-options");
    const card = current();
    if (practiceKind === "normal" || !card) {
      box.hidden = true;
      $("mc-feedback").hidden = true;
      if (!card) mcCurrent = null;
      return;
    }
    if (!mcCurrent || mcCurrent.cardId !== cardId(card)) {
      const built = makeMultipleChoice(card, state.cards);
      mcCurrent = built ? { cardId: cardId(card), ...built } : null;
      mcAnswered = false;
      if (!built) { box.hidden = true; return; }
    }
    box.hidden = false;
    box.innerHTML = "";
    mcCurrent.options.forEach((option, i) => {
      const btn = document.createElement("button");
      btn.className = "mc-option";
      btn.textContent = "ABCD"[i] + ". " + option;
      btn.disabled = mcAnswered;
      btn.addEventListener("click", () => answerMc(i));
      box.appendChild(btn);
    });
    const fb = $("mc-feedback");
    fb.hidden = !mcFeedback;
    fb.textContent = mcFeedback;
  }
  function answerMc(i) {
    const card = current();
    if (!card || !mcCurrent || mcAnswered) return;
    const ok = i === mcCurrent.correctIndex;
    mcAnswered = true;
    mcFeedback = ok ? t("mcCorrect")
                    : t("mcWrong", { a: mcCurrent.correct });
    document.querySelectorAll(".mc-option").forEach((btn, j) => {
      btn.disabled = true;
      if (j === mcCurrent.correctIndex) btn.classList.add("right");
      else if (j === i) btn.classList.add("wrong");
    });
    const fb = $("mc-feedback");
    fb.hidden = false;
    fb.textContent = mcFeedback;
    setTimeout(() => {
      revealed = true;
      grade(ok ? 3 : 1);
    }, 950);
  }
  function startExam(count, minutes) {
    let cards = filterCards(state.cards, state.stats, state.mode);
    if (!cards.length) cards = state.cards.slice();
    for (let i = cards.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [cards[i], cards[j]] = [cards[j], cards[i]];
    }
    queue = cards.slice(0, Math.max(1, count));
    index = 0; revealed = false; reviewed = 0; correct = 0;
    hintShown = false; mcCurrent = null; mcAnswered = false;
    mcFeedback = "";
    practiceKind = "exam";
    exam = { results: {}, startedAt: Date.now(),
             limitSeconds: Math.max(60, minutes * 60),
             total: queue.length, missed: [] };
    if (examTimer) clearInterval(examTimer);
    examTimer = setInterval(tickExam, 250);
    tickExam();
    render();
  }
  function tickExam() {
    if (!exam) return;
    const elapsed = (Date.now() - exam.startedAt) / 1000;
    const remaining = Math.max(0, exam.limitSeconds - elapsed);
    const bar = $("exam-bar");
    bar.hidden = false;
    const mm = Math.floor(remaining / 60);
    const ss = String(Math.floor(remaining % 60)).padStart(2, "0");
    bar.textContent = t("examBar", { time: `${mm}:${ss}`,
      i: Math.min(index + 1, queue.length), n: queue.length });
    if (remaining <= 0) finishExam(true);
  }
  function finishExam(timeUp) {
    if (!exam) return;
    const elapsed = Math.min((Date.now() - exam.startedAt) / 1000,
                             exam.limitSeconds);
    const report = examReport(exam.total, exam.results, elapsed,
                              exam.limitSeconds);
    const missed = queue.filter((c) => !exam.results[cardId(c)]);
    exam = null;
    practiceKind = "normal";
    if (examTimer) { clearInterval(examTimer); examTimer = null; }
    $("exam-bar").hidden = true;
    index = queue.length;
    revealed = false;
    render();
    $("done").hidden = false;
    $("card-wrap").hidden = true;
    $("grades").hidden = true;
    $("reveal").hidden = true;
    $("hint-next").hidden = true;
    $("mc-options").hidden = true;
    $("done-text").textContent =
      (timeUp ? t("examTimeUp") + " " : "") +
      t("examDone", { score: report.score, c: report.correct,
        n: report.total,
        acc: Math.round(report.accuracy * 100) + "%",
        time: report.elapsedText }) +
      " · " + t("examMissed", { n: missed.length }) +
      (missed.length ? "\n" + missed.slice(0, 8).map((c) =>
        "• " + speechText(c.q).slice(0, 40) + " → " +
        speechText(c.a).slice(0, 40)).join("\n") : "");
    $("done-text").style.whiteSpace = "pre-line";
    const again = $("again");
    again.textContent = missed.length ? t("retryMissed") : t("again");
    again.onclick = () => {
      again.onclick = null;
      again.textContent = t("again");
      if (missed.length) {
        queue = missed.slice();
        index = 0; revealed = false; reviewed = 0; correct = 0;
        practiceKind = "normal";
        render();
      } else start();
    };
  }
  // controls
  document.querySelectorAll(".mode").forEach((b) =>
    b.addEventListener("click", () => { state.mode = b.dataset.mode; start(); }));
  $("shuffle").addEventListener("click", () => {
    state.shuffle = !state.shuffle; start();
  });
  $("lang").addEventListener("click", () => {
    state.lang = state.lang === "zh" ? "en" : "zh"; render();
  });
  $("theme").addEventListener("click", () => {
    state.theme = state.theme === "night" ? "light" : "night";
    applyTheme(); render();  // render() saves state (theme persists)
  });
  // Tap/click the card itself to flip: reveal, tap again to hide.
  // The Show-answer button stays as the explicit path.
  function flipCard() {
    const action = tapFlipAction({
      hasCard: !!current(), revealed, practiceKind,
      hasMcOptions: !!mcCurrent });
    if (!action) return false;
    revealed = action === "reveal";
    render();
    const el = $("card");
    el.classList.remove("flip-in");
    void el.offsetWidth;  // restart the flip animation
    el.classList.add("flip-in");
    return true;
  }
  $("reveal").addEventListener("click", () => {
    if (!revealed) flipCard();
  });
  $("card").addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      flipCard();
    }
  });
  document.querySelectorAll(".grade").forEach((b) =>
    b.addEventListener("click", () => grade(Number(b.dataset.grade))));
  $("star").addEventListener("click", () => {
    const card = current(); if (!card) return;
    const id = cardId(card);
    const rec = state.stats[id] || (state.stats[id] = {});
    rec.favorite = !rec.favorite;
    if (!rec.favorite) delete rec.favorite;
    render();
  });
  $("again").addEventListener("click", () => start());
  $("hint").addEventListener("click", () => {
    if (!current() || revealed) return;
    hintShown = true; render();  // hint only — answer stays hidden
  });
  $("next").addEventListener("click", () => {
    if (!current()) return;
    index++; revealed = false; hintShown = false;  // skip: no grading
    mcCurrent = null; mcAnswered = false;
    if (exam && index >= queue.length) { finishExam(false); return; }
    render();
  });
  $("speak-q").addEventListener("click", () => speak("question"));
  $("speak-a").addEventListener("click", () => speak("answer"));
  $("mc-mode").addEventListener("click", () => {
    if (practiceKind === "mc") { start(); return; }
    if (state.cards.length < 2) { toast(t("mcNo")); return; }
    practiceKind = "mc";
    start(null, true);
    if (!mcCurrent && current()) toast(t("mcNo"));
  });
  $("exam-mode").addEventListener("click", () => {
    $("exam-title").textContent = t("examTitle");
    $("exam-count-label").textContent = t("examCount");
    $("exam-minutes-label").textContent = t("examMinutes");
    $("exam-start").textContent = t("examStart");
    $("exam-sheet").hidden = false;
  });
  $("exam-cancel").addEventListener("click", () => {
    $("exam-sheet").hidden = true;
  });
  $("exam-start").addEventListener("click", () => {
    const count = Math.max(1, parseInt($("exam-count").value) || 20);
    const minutes = Math.max(1, parseFloat($("exam-minutes").value) || 10);
    $("exam-sheet").hidden = true;
    startExam(count, minutes);
  });
  $("deck-select").addEventListener("change", (e) => {
    switchDeck(Number(e.target.value));
  });
  $("deck-star").addEventListener("click", () => {
    const deck = state.decks[state.activeDeck];
    deck.favorite = !deck.favorite;
    if (deck.favorite) toast(t("deckStarred"));
    render();
  });
  // Card gestures via Pointer Events (touch + mouse + pen in one
  // path — a plain click listener proved unreliable in the Android
  // WebView): tap flips, swipe right = Good, left = Again once the
  // answer is showing; a swipe before revealing just reveals.
  // classifyCardGesture keeps scrolls/drags/long-presses inert, and
  // MC/exam options block both tap-flip and swipe grading so the
  // answer can never leak or be bypassed.
  let press = null;
  let lastGestureAt = 0;
  const cardEl = $("card");
  cardEl.addEventListener("pointerdown", (e) => {
    press = { id: e.pointerId, x: e.clientX, y: e.clientY,
              at: performance.now() };
    cardEl.classList.add("pressed");
  });
  const endPress = (e, cancelled) => {
    cardEl.classList.remove("pressed");
    if (!press || e.pointerId !== press.id) return;
    const gesture = cancelled ? null : classifyCardGesture(
      e.clientX - press.x, e.clientY - press.y,
      performance.now() - press.at);
    press = null;
    if (!gesture) return;
    lastGestureAt = performance.now();
    if (gesture === "tap") { flipCard(); return; }
    if (mcCurrent && practiceKind !== "normal") return;
    if (!revealed) flipCard();
    else grade(gesture === "swipe-right" ? 3 : 1);
  };
  cardEl.addEventListener("pointerup", (e) => endPress(e, false));
  cardEl.addEventListener("pointercancel", (e) => endPress(e, true));
  // Fallback for engines without Pointer Events; suppressed right
  // after a handled gesture so one tap never flips twice.
  cardEl.addEventListener("click", () => {
    if (performance.now() - lastGestureAt < 500) return;
    flipCard();
  });
  // search
  $("search").addEventListener("input", (e) => {
    const results = searchCards(state.cards, e.target.value);
    const box = $("results");
    box.innerHTML = "";
    if (!e.target.value.trim()) { box.hidden = true; return; }
    box.hidden = false;
    if (!results.length) {
      box.innerHTML = `<div class="result empty">${t("noResult")}</div>`;
      return;
    }
    results.slice(0, 30).forEach((card) => {
      const div = document.createElement("button");
      div.className = "result";
      div.textContent = card.q.replace(/!\[[^\]]*\]\([^)]*\)/g, "🖼")
        .replace(/\n/g, " ") + " → " +
        card.a.replace(/\n/g, " ") +
        (card.tags.length ? "  " + card.tags.map((x) => "#" + x).join(" ") : "");
      div.addEventListener("click", () => {
        box.hidden = true; $("search").value = "";
        state.mode = "all"; state.shuffle = false; start(card);
      });
      box.appendChild(div);
    });
  });
  // import / export
  $("import-file").addEventListener("change", async (e) => {
    const files = [...e.target.files];
    if (!files.length) return;
    let firstNew = -1, total = 0;
    for (const file of files) {
      const cards = parseDeck(await file.text());
      if (!cards.length) continue;
      const name = file.name.replace(/\.(md|markdown|txt)$/i, "");
      const existing = state.decks.findIndex((d) => d.name === name);
      if (existing >= 0) {
        state.decks[existing].cards = cards;
        if (firstNew < 0) firstNew = existing;
      } else {
        state.decks.push({ name, favorite: false, cards });
        if (firstNew < 0) firstNew = state.decks.length - 1;
      }
      total += cards.length;
    }
    e.target.value = "";
    if (firstNew >= 0) {
      toast(t("imported", { n: total }));
      switchDeck(firstNew);
    }
  });
  $("backup-export").addEventListener("click", () => {
    const blob = new Blob(
      [JSON.stringify(makeBackup(state), null, 2)],
      { type: "application/json;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "cardmark-backup-" +
      new Date().toISOString().slice(0, 10).replace(/-/g, "") + ".json";
    a.click();
    URL.revokeObjectURL(a.href);
    toast(t("backupExported"));
  });
  $("backup-file").addEventListener("change", async (e) => {
    const file = e.target.files[0];
    e.target.value = "";
    if (!file) return;
    try {
      pendingBackup = parseBackup(await file.text());
    } catch (err) {
      toast(t("backupBad", { e: err.message }));
      return;
    }
    $("backup-title").textContent = t("backupTitle");
    $("backup-text").textContent = t("backupChoose", {
      when: String(pendingBackup.exported_at || "?")
        .slice(0, 19).replace("T", " ") });
    $("backup-merge").textContent = t("backupMerge");
    $("backup-overwrite").textContent = t("backupOverwrite");
    $("backup-sheet").hidden = false;
  });
  function applyPendingBackup(mode) {
    if (!pendingBackup) return;
    const merged = mergeBackupData(state, pendingBackup, mode);
    state.stats = merged.stats;
    state.daily = merged.daily;
    if (merged.decks && merged.decks.length) {
      const clean = merged.decks.filter(
        (d) => d && Array.isArray(d.cards));
      if (clean.length) {
        if (mode === "overwrite") {
          state.decks = clean;
          state.activeDeck = Math.min(merged.active_deck || 0,
                                      clean.length - 1);
        } else {
          for (const deck of clean) {
            if (!state.decks.some((d) => d.name === deck.name)) {
              state.decks.push(deck);
            }
          }
        }
      }
    }
    const settings = merged.settings || {};
    if (settings.language === "zh" || settings.language === "en") {
      state.lang = settings.language;
    }
    if (settings.theme === "light" || settings.theme === "night") {
      state.theme = settings.theme;
      applyTheme();
    }
    state.cards = state.decks[state.activeDeck].cards;
    state.mode = "all";
    pendingBackup = null;
    $("backup-sheet").hidden = true;
    toast(t("backupDone"));
    start();
  }
  $("backup-merge").addEventListener("click",
    () => applyPendingBackup("merge"));
  $("backup-overwrite").addEventListener("click",
    () => applyPendingBackup("overwrite"));
  $("backup-cancel").addEventListener("click", () => {
    pendingBackup = null;
    $("backup-sheet").hidden = true;
  });
  $("export").addEventListener("click", () => {
    const blob = new Blob([formatDeck(state.cards)],
      { type: "text/markdown;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "cardmark-deck.md";
    a.click();
    URL.revokeObjectURL(a.href);
  });
  $("sample").addEventListener("click", () => {
    const name = t("sampleDeck");
    let i = state.decks.findIndex((d) => d.name === name);
    if (i < 0) {
      state.decks.push({ name, favorite: false,
                         cards: parseDeck(SAMPLE_DECK) });
      i = state.decks.length - 1;
    }
    switchDeck(i);
  });
  // add card (text + photo)
  function openSheet(photo) {
    pendingPhoto = photo || null;
    $("sheet").hidden = false;
    $("photo-preview").hidden = !pendingPhoto;
    if (pendingPhoto) $("photo-preview").src = pendingPhoto;
    $("f-q").placeholder = t("qPh");
    $("f-a").placeholder = t("aPh");
    $("f-tags").placeholder = t("tagsPh");
  }
  function closeSheet() { $("sheet").hidden = true; pendingPhoto = null; }
  $("add").addEventListener("click", () => openSheet(null));
  $("sheet-cancel").addEventListener("click", closeSheet);
  $("sheet-save").addEventListener("click", () => {
    const q = $("f-q").value.trim();
    const a = $("f-a").value.trim();
    if (!a || (!q && !pendingPhoto)) { toast(t("required")); return; }
    const tags = $("f-tags").value.split(/[,\s]+/)
      .map((x) => x.replace(/^#/, "").toLowerCase()).filter(Boolean);
    const question = pendingPhoto
      ? `![photo](${pendingPhoto})` + (q ? "\n" + q : "") : q;
    const card = { q: question, a, tags };
    state.cards.push(card);
    $("f-q").value = $("f-a").value = $("f-tags").value = "";
    closeSheet();
    state.mode = "all"; state.shuffle = false;
    toast(t("added"));
    start(card);
  });
  // photo: camera (capture) and album (no capture, so Android
  // WebView opens the gallery picker) share one handler; images are
  // downscaled to max 1024px JPEG so localStorage survives.
  const onPhotoFile = (e) => {
    const file = e.target.files[0];
    if (!file) return;
    const img = new Image();
    img.onload = () => {
      const scale = Math.min(1, 1024 / Math.max(img.width, img.height));
      const canvas = document.createElement("canvas");
      canvas.width = Math.round(img.width * scale);
      canvas.height = Math.round(img.height * scale);
      canvas.getContext("2d").drawImage(img, 0, 0, canvas.width, canvas.height);
      openSheet(canvas.toDataURL("image/jpeg", 0.82));
      URL.revokeObjectURL(img.src);
    };
    img.src = URL.createObjectURL(file);
    e.target.value = "";
  };
  $("camera-file").addEventListener("change", onPhotoFile);
  $("album-file").addEventListener("change", onPhotoFile);
  if ("serviceWorker" in navigator &&
      location.protocol.startsWith("http")) {
    navigator.serviceWorker.register("sw.js").catch(() => {});
  }
  start();
}
