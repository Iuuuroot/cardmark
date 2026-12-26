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
  /* Deck formats (mirrored by flashdrill.parse_text on desktop):
     Q:/A:, Question:/Answer:, 題目：/答案：, bold Q / bold A,
     ## heading question + content answer, front --- back blocks,
     and bullet lists (- question / indented - answer, or
     "- front: back" pairs).  Cloze {{...}}, Hint:/提示： and
     Tags:/標籤： work with every format. */
  const cards = [];
  let q = null, a = null, hint = null, tags = [], inFence = false;
  let last = null, kind = null, pending = [], sawBlank = false;
  const Q_MARKER = new RegExp(
    "^(?:(?:\\*\\*|__)\\s*(?:q|question|front|題目|問題|正面)" +
    "\\s*[:：]?\\s*(?:\\*\\*|__)\\s*[:：]?\\s*|" +
    "(?:q|question|front|題目|問題|正面)\\s*[:：]\\s*)(.*)$", "i");
  const A_MARKER = new RegExp(
    "^(?:(?:\\*\\*|__)\\s*(?:a|answer|back|答案|背面)" +
    "\\s*[:：]?\\s*(?:\\*\\*|__)\\s*[:：]?\\s*|" +
    "(?:a|answer|back|答案|背面)\\s*[:：]\\s*)(.*)$", "i");
  const HINT_MARKER = new RegExp(
    "^(?:(?:\\*\\*|__)\\s*(?:hint|提示)\\s*[:：]?\\s*(?:\\*\\*|__)" +
    "\\s*[:：]?\\s*|(?:hint|提示)\\s*[:：]\\s*)(.*)$", "i");
  const TAGS_MARKER = new RegExp(
    "^(?:(?:\\*\\*|__)\\s*(?:tags?|標籤)\\s*[:：]?\\s*(?:\\*\\*|__)" +
    "\\s*[:：]?\\s*|(?:tags?|標籤)\\s*[:：]\\s*)(.*)$", "i");
  const extractTags = (first) => {
    for (const m of first.matchAll(/(?<!\S)#([A-Za-z0-9][\w\-/]*)/g)) {
      tags.push(m[1].toLowerCase());
    }
    return first.replace(/(?<!\S)#[A-Za-z0-9][\w\-/]*/g, "")
      .replace(/[ \t]{2,}/g, " ").trim();
  };
  const reset = () => {
    q = null; a = null; hint = null; tags = []; last = null; kind = null;
    sawBlank = false;
  };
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
    reset();
  };
  const discardable = () => q !== null && !(a || []).join("\n").trim() &&
    !/\{\{.+?\}\}/s.test(q.join("\n")) &&
    ["heading", "separator", "list"].includes(kind);
  const startQuestion = (first, cardKind) => {
    if (discardable()) reset(); else flush();
    pending = [];
    q = []; a = null; hint = null; tags = []; kind = cardKind; last = "q";
    const cleaned = extractTags(String(first || "").trim());
    if (cleaned) q.push(cleaned);
  };
  const startAnswer = (first) => {
    a = [];
    const cleaned = String(first || "").trim();
    if (cleaned) a.push(cleaned);
    last = "a";
  };
  const splitPair = (content) => {
    for (const sep of [/\s*::\s*/, /\s+[—–]\s+/, /\s+=\s+/,
                       /\s*[:：]\s*/, /\s+-\s+/]) {
      const m = content.match(sep);
      if (!m || m.index === undefined) continue;
      const left = content.slice(0, m.index).trim();
      const right = content.slice(m.index + m[0].length).trim();
      if (left && right && left.length <= 100 &&
          !/^https?$/i.test(left)) return { q: left, a: right };
    }
    return null;
  };
  const startListItem = (content) => {
    const pair = splitPair(content);
    if (pair) {
      startQuestion(pair.q, "list");
      startAnswer(pair.a);
    } else {
      startQuestion(content, "list");
    }
  };

  const lines = String(text || "").replace(/\r\n?/g, "\n").split("\n");
  for (let li = 0; li < lines.length; li++) {
    const raw = lines[li];
    const line = raw.trim();
    const fence = /^(```|~~~)/.test(line);
    if (inFence) {
      if (q !== null) {
        const target = last === "hint" ? hint : (a !== null ? a : q);
        if (target) target.push(raw.replace(/\s+$/, ""));
      }
      if (fence) inFence = false;
      continue;
    }
    if (fence) {
      inFence = true;
      if (q !== null) {
        const target = last === "hint" ? hint : (a !== null ? a : q);
        if (target) target.push(raw.replace(/\s+$/, ""));
      } else {
        pending = [];
      }
      continue;
    }
    // Front --- back separator (also a card separator after an answer).
    if (/^(-{3,}|\*{3,}|_{3,})$/.test(line)) {
      if (q !== null) {
        if (last === "a" || last === "hint") {
          flush();
        } else if (q.join("\n").trim() &&
                   !/\{\{.+?\}\}/s.test(q.join("\n"))) {
          kind = "separator";
          startAnswer("");
        } else if (/\{\{.+?\}\}/s.test(q.join("\n"))) {
          flush();
        } else {
          kind = "separator";  // empty front: keep collecting
        }
      } else if (pending.join("\n").trim()) {
        const front = pending.filter((l, i) =>
          l.trim() || (i > 0 && i < pending.length - 1));
        pending = [];
        q = []; a = null; hint = null; tags = [];
        kind = "separator"; last = "q";
        front.forEach((l, i) => {
          q.push(i === 0 || !q.length ? extractTags(l.trim()) : l);
        });
        q = q.filter((l, i) => l.trim() || i < q.length - 1);
        startAnswer("");
      } else {
        pending = [];
        q = []; a = null; hint = null; tags = [];
        kind = "separator"; last = "q";
      }
      continue;
    }
    // Headings: ## question, following content is the answer.
    const heading = line.match(/^(#{2,6})\s+(.+?)\s*#*\s*$/);
    if (heading) {
      const title = heading[2].trim();
      if (/^(?:a|answer|back|答案|背面)$/i.test(title) && q !== null) {
        startAnswer("");
      } else if (/^(?:q|question|front|題目|問題|正面)$/i.test(title)) {
        startQuestion("", "heading");
      } else {
        startQuestion(title, "heading");
      }
      continue;
    }
    if (/^#\s+/.test(line)) {  // deck/section title
      if (discardable()) reset(); else flush();
      pending = [];
      continue;
    }
    const listItem = raw.match(/^(\s*)(?:[-*+]|\d+[.)])\s+(\S.*?)\s*$/);
    const markerText = listItem ? listItem[2] : line;
    let m;
    if ((m = markerText.match(Q_MARKER))) {
      startQuestion(m[1], "explicit");
      continue;
    }
    if ((m = markerText.match(A_MARKER)) &&
        (q !== null ? (a === null || !(a || []).join("\n").trim())
                    : pending.join("\n").trim())) {
      if (q === null) {  // prose front, then 答案：/Answer:
        const front = pending.filter((l) => l.trim());
        pending = [];
        q = []; a = null; hint = null; tags = [];
        kind = "explicit"; last = "q";
        front.forEach((l, i) =>
          q.push(i === 0 ? extractTags(l.trim()) : l));
      }
      startAnswer(m[1]);
      continue;
    }
    if ((m = markerText.match(HINT_MARKER)) && q !== null) {
      hint = hint || [];
      if (m[1].trim()) hint.push(m[1].trim());
      last = "hint";
      continue;
    }
    if ((m = markerText.match(TAGS_MARKER)) && q !== null) {
      tags.push(...m[1].split(/[,\s]+/)
        .map((t) => t.replace(/^#/, "").toLowerCase()).filter(Boolean));
      if (last === "q") last = "tags";
      continue;
    }
    if (!line) {
      if (q !== null) sawBlank = true;
      if (last === "a" || last === "hint") {
        if (kind === "heading" || kind === "separator") {
          (last === "hint" ? hint : a).push("");
        } else {
          flush();
        }
      } else if (q === null && pending.length) {
        pending.push("");
      }
      continue;
    }
    if (listItem) {
      const indent = listItem[1].replace(/\t/g, "  ").length;
      const content = listItem[2];
      // A bullet list after a blank line under a heading/separator
      // card starts list cards (the heading was a section label, or
      // the previous card is done) when it looks like Q&A: a pair,
      // or a question followed by an indented answer.
      const nextLine = lines.slice(li + 1).find((l) => l.trim()) || "";
      const listQa = indent < 2 && sawBlank &&
        (splitPair(content) || /^\s{2,}\S/.test(nextLine));
      if (listQa && kind === "heading" && last === "q") {
        reset(); startListItem(content); continue;
      }
      if (listQa && (kind === "heading" || kind === "separator") &&
          last === "a") {
        flush(); startListItem(content); continue;
      }
      sawBlank = false;
      if (q === null) {
        startListItem(content);
      } else if (kind === "list" && last === "q") {
        if (indent >= 2) startAnswer(content);
        else startListItem(content);  // previous item had no answer
      } else if (kind === "list" && last === "a") {
        if (indent >= 2) a.push("- " + content);
        else { flush(); startListItem(content); }
      } else if (kind === "heading" && last === "q" &&
                 q.join("\n").trim()) {
        startAnswer(line);  // first content under ## is the answer
      } else if (last === "hint" && hint !== null) {
        hint.push(raw.replace(/\s+$/, ""));
      } else if (a !== null) {
        a.push(raw.replace(/\s+$/, ""));
      } else if (last !== "tags") {
        q.push(raw.replace(/\s+$/, ""));
      }
      continue;
    }
    sawBlank = false;
    if (kind === "list" && last === "q" && /^\s{2,}\S/.test(raw)) {
      startAnswer(line);  // indented plain answer under a bullet
    } else if (last === "hint" && hint !== null) {
      hint.push(raw.replace(/\s+$/, ""));
    } else if (a !== null) {
      a.push(raw.replace(/\s+$/, ""));
    } else if (kind === "heading" && last === "q" &&
               q.join("\n").trim()) {
      startAnswer(line);  // first content under ## is the answer
    } else if (q !== null) {
      if (last !== "tags") q.push(raw.replace(/\s+$/, ""));
    } else {
      pending.push(raw.replace(/\s+$/, ""));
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
    if (mode === "leeches") return isLeech(rec);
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
    app_version: "3.5.3",
    exported_at: exportedAt || new Date().toISOString(),
    stats, daily: state.daily || {},
    settings: { language: state.lang, theme: state.theme,
                mode: state.mode, shuffle: !!state.shuffle,
                daily_goal: cleanDailyGoal(state.dailyGoal) },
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

/* ---- v3.4.3: only the Show-answer button reveals ----
   Tapping/clicking the card body does nothing at all (no reveal,
   no hide, no press/flip animation — v3.4.2's tap-to-flip and its
   wobble are fully reverted).  A decisive horizontal swipe grades
   (right = Good, left = Again) only after the answer is already
   showing; swiping before revealing does nothing.  Scrolls,
   drags, taps and long presses are all inert. */
function classifyCardGesture(dx, dy, durationMs) {
  if (durationMs > 600) return null;
  if (Math.abs(dx) >= 48 && Math.abs(dx) > Math.abs(dy) * 1.5) {
    return dx > 0 ? "swipe-right" : "swipe-left";
  }
  return null;
}

function deckSummary(deck, stats) {
  const cards = (deck && deck.cards) || [];
  return { name: (deck && deck.name) || "—", cards: cards.length,
           due: cards.filter((c) => isDue((stats || {})[cardId(c)])).length,
           favorite: !!(deck && deck.favorite) };
}


/* ---- v3.5.0 pure helpers: leech, heatmap/goal, import, browser,
   Markdown formatting, printable HTML (mirrors desktop rules) ---- */
const LEECH_WRONG = 4, LEECH_EASE = 1.6, DEFAULT_DAILY_GOAL = 20;
function isLeech(rec) {
  if (!rec) return false;
  if ((rec.wrong || 0) >= LEECH_WRONG) return true;
  const reviews = (rec.right || 0) + (rec.wrong || 0);
  return reviews >= 3 && (rec.ease ?? 2.5) <= LEECH_EASE;
}
function cleanDailyGoal(value) {
  const goal = parseInt(value, 10);
  return Number.isFinite(goal)
    ? Math.max(1, Math.min(500, goal)) : DEFAULT_DAILY_GOAL;
}
function dailyGoalProgress(daily, goal, today = new Date()) {
  goal = cleanDailyGoal(goal);
  const done = ((daily || {})[today.toISOString().slice(0, 10)] || {})
    .reviewed || 0;
  return { goal, today: done, remaining: Math.max(0, goal - done),
           ratio: Math.min(1, done / goal), reached: done >= goal };
}
function heatmapData(daily, weeks = 12, today = new Date()) {
  const out = [], days = Math.max(1, weeks) * 7;
  for (let offset = days - 1; offset >= 0; offset--) {
    const day = new Date(today);
    day.setDate(day.getDate() - offset);
    const key = day.toISOString().slice(0, 10);
    const entry = (daily || {})[key] || {};
    const reviewed = entry.reviewed || 0;
    out.push({ date: key, reviewed, correct: entry.correct || 0,
      level: reviewed === 0 ? 0 : reviewed < 5 ? 1 : reviewed < 10 ? 2
        : reviewed < 20 ? 3 : 4,
      isToday: offset === 0 });
  }
  return out;
}
function statsSummary(cards, stats, daily, goal, today = new Date()) {
  // Dedicated Statistics page numbers (v3.5.1), mirrors desktop
  // flashdrill.statistics_page_data.
  cards = cards || []; stats = stats || {}; daily = daily || {};
  const right = cards.reduce(
    (n, c) => n + ((stats[cardId(c)] || {}).right || 0), 0);
  const wrong = cards.reduce(
    (n, c) => n + ((stats[cardId(c)] || {}).wrong || 0), 0);
  const goalInfo = dailyGoalProgress(daily, goal, today);
  const week = [];
  for (let offset = 6; offset >= 0; offset--) {
    const day = new Date(today);
    day.setDate(day.getDate() - offset);
    const key = day.toISOString().slice(0, 10);
    const entry = daily[key] || {};
    week.push({ date: key, weekday: (day.getDay() + 6) % 7,
                reviewed: entry.reviewed || 0,
                correct: entry.correct || 0, isToday: offset === 0 });
  }
  return {
    year: today.getFullYear(), month: today.getMonth() + 1,
    day: today.getDate(), weekday: (today.getDay() + 6) % 7,
    todayReviewed: goalInfo.today, dailyGoal: goalInfo.goal,
    goalRemaining: goalInfo.remaining, goalRatio: goalInfo.ratio,
    goalPercent: goalInfo.goal
      ? Math.round(100 * goalInfo.today / goalInfo.goal) : 100,
    goalReached: goalInfo.reached,
    streakDays: streakDays(daily, today),
    totalReviewed: Object.values(daily).reduce(
      (n, e) => n + ((e && e.reviewed) || 0), 0),
    totalCards: cards.length,
    accuracy: (right + wrong) ? right / (right + wrong) : 0,
    right, wrong,
    due: cards.filter((c) => isDue(stats[cardId(c)], today)).length,
    heatmap: heatmapData(daily, 12, today), week,
  };
}
function normalizeQuestion(text) {
  return normalizeChoice(String(text || "")
    .replace(/!\[[^\]]*\]\([^)]*\)/g, " ")
    .replace(/\{\{(.+?)\}\}/gs, "$1"));
}
function duplicateQuestions(cards) {
  const groups = new Map();
  for (const card of cards || []) {
    const key = normalizeQuestion(card.q);
    if (!key) continue;
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(card);
  }
  return [...groups.values()].filter((g) => g.length > 1);
}
function cardAccuracy(rec) {
  if (!rec) return null;
  const total = (rec.right || 0) + (rec.wrong || 0);
  return total ? (rec.right || 0) / total : null;
}
function sortCards(cards, stats, sort = "added") {
  const indexed = (cards || []).map((c, i) => [i, c]);
  if (sort === "question") {
    indexed.sort((a, b) => normalizeQuestion(a[1].q)
      .localeCompare(normalizeQuestion(b[1].q)));
  } else if (sort === "accuracy") {
    indexed.sort((a, b) => {
      const aa = cardAccuracy((stats || {})[cardId(a[1])]);
      const bb = cardAccuracy((stats || {})[cardId(b[1])]);
      if (aa === null && bb === null) return a[0] - b[0];
      if (aa === null) return 1;
      if (bb === null) return -1;
      return aa - bb || a[0] - b[0];
    });
  } else if (sort === "due") {
    indexed.sort((a, b) => {
      const da = ((stats || {})[cardId(a[1])] || {}).due || "";
      const db = ((stats || {})[cardId(b[1])] || {}).due || "";
      if (!da && !db) return a[0] - b[0];
      if (!da) return -1;
      if (!db) return 1;
      return da.localeCompare(db) || a[0] - b[0];
    });
  } else {
    indexed.sort((a, b) => b[0] - a[0]);  // added: newest first
  }
  return indexed.map(([, c]) => c);
}
function parseCsvRows(text, delimiter) {
  const rows = [];
  let row = [], field = "", quoted = false;
  const src = String(text || "");
  for (let i = 0; i < src.length; i++) {
    const ch = src[i];
    if (quoted) {
      if (ch === '"') {
        if (src[i + 1] === '"') { field += '"'; i++; }
        else quoted = false;
      } else field += ch;
    } else if (ch === '"' && field === "") {
      quoted = true;
    } else if (ch === delimiter) {
      row.push(field); field = "";
    } else if (ch === "\n" || ch === "\r") {
      if (ch === "\r" && src[i + 1] === "\n") i++;
      row.push(field); field = "";
      rows.push(row); row = [];
    } else field += ch;
  }
  if (field !== "" || row.length) { row.push(field); rows.push(row); }
  return rows.filter((r) => r.some((c) => c.trim()));
}
const IMPORT_HEADERS = { question: "q", front: "q", q: "q", "題目": "q",
  "問題": "q", answer: "a", back: "a", a: "a", "答案": "a",
  tags: "tags", tag: "tags", "標籤": "tags", hint: "hint", "提示": "hint" };
function cleanImportField(text) {
  return String(text || "")
    .replace(/<br\s*\/?>/gi, "\n")
    .replace(/<\/(?:div|p|li)>/gi, "\n")
    .replace(/<[^>]+>/g, "")
    .replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">")
    .replace(/&quot;/g, '"').replace(/&#39;/g, "'")
    .trim();
}
function parseImportText(text, fmt, existing) {
  let separator = null, columns = null;
  const body = [];
  for (const line of String(text || "").replace(/\r\n?/g, "\n").split("\n")) {
    const stripped = line.trim();
    if (stripped.startsWith("#")) {
      const low = stripped.toLowerCase();
      if (low.startsWith("#separator:")) {
        separator = { tab: "\t", comma: ",", semicolon: ";", pipe: "|" }
          [low.split(":")[1].trim()] || separator;
      } else if (low.startsWith("#columns:")) {
        columns = stripped.split(":").slice(1).join(":")
          .split(/[\t,;]/)
          .map((n) => IMPORT_HEADERS[n.trim().toLowerCase()] || "");
      }
      continue;
    }
    body.push(line);
  }
  fmt = String(fmt || "").toLowerCase().replace(/^\./, "");
  if (!separator) {
    if (["tsv", "anki", "txt"].includes(fmt)) separator = "\t";
    else if (fmt === "csv") separator = ",";
    else separator = (body.find((l) => l.trim()) || "").includes("\t")
      ? "\t" : ",";
  }
  let rows = parseCsvRows(body.join("\n"), separator);
  if (rows.length && !columns) {
    const header = rows[0].map(
      (c) => IMPORT_HEADERS[c.trim().toLowerCase()] || "");
    if (header.includes("q") && header.includes("a")) {
      columns = header; rows = rows.slice(1);
    }
  }
  if (!columns) columns = ["q", "a", "tags", "hint"];
  const seen = new Set((existing || [])
    .map((c) => normalizeQuestion(c.q)).filter(Boolean));
  const cards = [], warnings = [];
  rows.forEach((row, index) => {
    const fields = { q: "", a: "", tags: "", hint: "" };
    row.forEach((cell, i) => {
      const key = columns[i];
      if (key in fields && !fields[key]) fields[key] = cell;
    });
    let question = cleanImportField(fields.q);
    const answer = cleanImportField(fields.a);
    if (!question || !answer) {
      warnings.push(`row ${index + 1}: skipped (empty ` +
        (!question ? "question" : "answer") + ")");
      return;
    }
    const inlineTags = [];
    for (const m of question.matchAll(/(?<!\S)#([A-Za-z0-9][\w\-/]*)/g)) {
      inlineTags.push(m[1].toLowerCase());
    }
    question = question.replace(/(?<!\S)#[A-Za-z0-9][\w\-/]*/g, "")
      .replace(/[ \t]{2,}/g, " ").trim();
    const tags = [...new Set([...inlineTags,
      ...fields.tags.split(/[;,\s]+/)
        .map((t) => t.replace(/^#/, "").toLowerCase()).filter(Boolean)])]
      .sort();
    const key = normalizeQuestion(question);
    if (key && seen.has(key)) {
      warnings.push(`row ${index + 1}: duplicate question skipped: ` +
        question.split("\n")[0].slice(0, 60));
      return;
    }
    if (key) seen.add(key);
    cards.push({ q: question, a: answer, tags,
                 hint: cleanImportField(fields.hint) });
  });
  return { cards, warnings };
}
function escapeHtml(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;",
       "'": "&#39;" }[c]));
}
/* Safe Markdown subset -> HTML.  Everything is escaped first;
   only **bold**, *italic*, `code`, [link](http…), lists and
   images become markup.  javascript:/data:text hrefs stay text. */
function markdownToHtml(text) {
  const lines = String(text || "").split("\n");
  const out = [];
  let inFence = false, inList = false;
  const inline = (raw) => {
    let html = escapeHtml(raw);
    const codes = [];
    html = html.replace(/`([^`]+)`/g, (m, code) => {
      codes.push(code);
      return "\u0001" + (codes.length - 1) + "\u0002";
    });
    html = html.replace(/!\[([^\]]*)\]\(([^)\s]+)\)/g, (m, alt, src) => {
      const rawSrc = src.replace(/&amp;/g, "&");
      if (/^(?:https?:\/\/|data:image\/)/i.test(rawSrc) ||
          !/^[a-z][a-z0-9+.-]*:/i.test(rawSrc)) {
        return `<img class="card-img" alt="${alt}" src="${src}">`;
      }
      return m;
    });
    html = html.replace(/\[([^\]]+)\]\(((?:[^()\s]|\([^)]*\))+)\)/g,
      (m, label, href) => /^(?:https?:\/\/|mailto:)/i.test(href)
        ? `<a href="${href}" rel="noopener noreferrer">${label}</a>`
        : label);
    html = html.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
               .replace(/__(.+?)__/g, "<strong>$1</strong>")
               .replace(/\*([^*]+)\*/g, "<em>$1</em>")
               .replace(/_([^_]+)_/g, "<em>$1</em>");
    html = html.replace(/\u0001(\d+)\u0002/g,
      (m, i) => "<code>" + codes[Number(i)] + "</code>");
    return html;
  };
  for (const line of lines) {
    if (/^(```|~~~)/.test(line.trim())) {
      if (inList) { out.push("</ul>"); inList = false; }
      out.push(inFence ? "</code></pre>" : "<pre><code>");
      inFence = !inFence;
      continue;
    }
    if (inFence) { out.push(escapeHtml(line) + "\n"); continue; }
    const bullet = line.match(/^\s*[-*+]\s+(.*)$/);
    const numbered = line.match(/^\s*(\d+)[.)]\s+(.*)$/);
    if (bullet || numbered) {
      if (!inList) { out.push("<ul>"); inList = true; }
      out.push("<li>" + (numbered ? numbered[1] + ". " : "• ") +
        inline(bullet ? bullet[1] : numbered[2]) + "</li>");
      continue;
    }
    if (inList) { out.push("</ul>"); inList = false; }
    out.push(inline(line) + "<br>");
  }
  if (inList) out.push("</ul>");
  if (inFence) out.push("</code></pre>");
  return out.join("").replace(/(<br>)+$/, "");
}
function printableHtml(cards, title = "CardMark", lang = "zh") {
  const rows = (cards || []).map((c, i) =>
    `<tr><td class="num">${i + 1}</td><td>${markdownToHtml(c.q)}` +
    (c.hint ? `<div class="hint">💡 ${markdownToHtml(c.hint)}</div>` : "") +
    `<div class="tags">${escapeHtml((c.tags || [])
      .map((t) => "#" + t).join(" "))}</div></td>` +
    `<td>${markdownToHtml(c.a)}</td></tr>`).join("");
  return `<!DOCTYPE html>\n<html lang="${lang === "zh" ? "zh-Hant" : "en"}">` +
    `<head><meta charset="utf-8"><title>${escapeHtml(title)} — ` +
    `CardMark 字卡 / Flashcards</title><style>` +
    `body{font-family:sans-serif;margin:32px;color:#111}` +
    `table{border-collapse:collapse;width:100%}` +
    `th,td{border:1px solid #ddd;padding:10px 12px;vertical-align:top;` +
    `text-align:left;line-height:1.5}th{background:#f7f7f8}` +
    `.num{color:#888;width:2.5em;text-align:center}` +
    `.tags{color:#888;font-size:12px;margin-top:6px}` +
    `.hint{color:#666;font-size:13px;margin-top:6px}` +
    `code{background:#f0f0f2;padding:1px 5px;border-radius:5px}` +
    `img{max-width:100%;max-height:240px;border-radius:12px}` +
    `@media print{body{margin:12mm}tr{break-inside:avoid}}` +
    `</style></head><body><h1>CARDMARK · ${escapeHtml(title)}</h1>` +
    `<p>字卡列印版 / Printable flashcards · ${(cards || []).length} ` +
    `張 / cards</p><table><thead><tr><th>#</th>` +
    `<th>題目 / Question</th><th>答案 / Answer</th></tr></thead>` +
    `<tbody>${rows}</tbody></table></body></html>\n`;
}


if (typeof module !== "undefined" && module.exports) {
  module.exports = { SAMPLE_DECK, parseDeck, cardId, sm2Update, isDue,
                     searchCards, filterCards, formatDeck, streakDays, hintFor,
                     speechText, detectSpeechLanguage, makeMultipleChoice,
                     examReport, makeBackup, parseBackup, mergeBackupData,
                     deckSummary, classifyCardGesture, isLeech, cleanDailyGoal,
                     dailyGoalProgress, heatmapData, statsSummary, normalizeQuestion,
                     duplicateQuestions, cardAccuracy, sortCards,
                     parseImportText, escapeHtml, markdownToHtml,
                     printableHtml,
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
      imported: "✓ 已匯入 {n} 張卡",
      importedDeck: "✓ 已匯入 {n} 張卡到「{name}」",
      importNoCards: "⚠ 「{name}」沒有解析到卡片。支援格式：Q:/A:、題目：/答案：、## 題目＋內容、--- 分隔正反面、- 條列問答",
      importFailed: "⚠ 「{name}」匯入失敗：{e}",
      photoBad: "⚠ 圖片讀取失敗，請換一張試試", empty: "沒有符合條件的卡片，換個模式試試。",
      done: "練習完成！", again: "再練一次", revealHint: "按「顯示答案」看答案 · 顯示後左右滑評分",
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
      backupExported: "✓ 備份已匯出",
      leeches: "困難卡", leechBadge: "⚠ 困難卡",
      dailyGoal: "每日目標", dailyGoalTitle: "每日目標（張）",
      goalProgress: "今日目標 {today}/{goal}",
      goalReached: "🎉 今日目標達成！{today}/{goal}",
      goalSaved: "✓ 每日目標已設為 {goal} 張", heatmap: "近 12 週",
      statsPage: "統計", statsBack: "← 返回", statsToday: "今天",
      statsDate: "{month} 月 {day} 日", statsWeekday: "星期{weekday}",
      weekdays: "一二三四五六日",
      statsGoalDone: "今日完成 {today} / {goal} 張",
      statsGoalRemaining: "還差 {count} 張達標",
      statsStreak: "連續學習", statsTotalReviewed: "總複習數",
      heatmapLegend: "顏色越深 = 當天複習越多（0 / 1–4 / 5–9 / 10–19 / 20+ 張），黑框是今天",
      heatLess: "少", heatMore: "多", statsWeek: "近 7 天",
      deckTitle: "選擇牌組", deckCurrent: "目前牌組",
      browser: "瀏覽器", browserTitle: "卡片瀏覽器",
      editCard: "編輯卡", deleteCard: "刪除卡",
      deleteConfirm: "確定刪除這張卡？此動作無法復原。",
      deleteManyConfirm: "確定刪除選取的 {n} 張卡？此動作無法復原。",
      cardSaved: "✓ 卡片已更新", cardDeleted: "✓ 卡片已刪除",
      cardsDeleted: "✓ 已刪除 {n} 張卡",
      importCsv: "匯入 CSV", printExport: "列印 HTML",
      importNone: "⚠ 沒有可匯入的卡片：請確認 CSV/TSV 有題目與答案兩欄（重複或空白列已跳過）",
      sortDue: "排序：到期", sortAccuracy: "排序：正確率",
      sortAdded: "排序：新增", sortQuestion: "排序：題目",
      bulkFavorite: "批量收藏", bulkDelete: "批量刪除",
      bulkTag: "加標籤", bulkTagHint: "標籤（空格分隔）",
      bulkDone: "✓ 已處理 {n} 張卡", hintPh: "提示 Hint（可留空）" },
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
      importedDeck: "✓ Imported {n} cards into \u201c{name}\u201d",
      importNoCards: "⚠ No cards parsed from \u201c{name}\u201d. Supported: Q:/A:, Question:/Answer:, ## heading + content, --- front/back, - bullet Q&A",
      importFailed: "⚠ Import failed for \u201c{name}\u201d: {e}",
      photoBad: "⚠ Could not read that image — try another one",
      empty: "No cards match — try another mode.",
      done: "Session complete!", again: "Practice again",
      revealHint: "Tap Show answer to reveal · swipe to grade once shown",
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
      backupExported: "✓ Backup exported",
      leeches: "Leeches", leechBadge: "⚠ Leech",
      dailyGoal: "Daily goal", dailyGoalTitle: "Daily goal (cards)",
      goalProgress: "Today {today}/{goal}",
      goalReached: "🎉 Daily goal reached! {today}/{goal}",
      goalSaved: "✓ Daily goal set to {goal} cards",
      heatmap: "Last 12 weeks",
      statsPage: "Statistics", statsBack: "← Back", statsToday: "Today",
      statsDate: "{month}/{day}", statsWeekday: "{weekday}",
      weekdays: "Mon Tue Wed Thu Fri Sat Sun",
      statsGoalDone: "{today} / {goal} cards today",
      statsGoalRemaining: "{count} more to reach the goal",
      statsStreak: "Study streak", statsTotalReviewed: "Total reviews",
      heatmapLegend: "Darker = more reviews that day (0 / 1-4 / 5-9 / 10-19 / 20+), outlined cell is today",
      heatLess: "Less", heatMore: "More", statsWeek: "Last 7 days",
      deckTitle: "Choose deck", deckCurrent: "Current deck",
      browser: "Browser", browserTitle: "Card browser",
      editCard: "Edit card", deleteCard: "Delete card",
      deleteConfirm: "Delete this card? This cannot be undone.",
      deleteManyConfirm: "Delete the {n} selected cards? " +
        "This cannot be undone.",
      cardSaved: "✓ Card updated", cardDeleted: "✓ Card deleted",
      cardsDeleted: "✓ {n} cards deleted",
      importCsv: "Import CSV", printExport: "Print HTML",
      importNone: "⚠ No importable cards: check the CSV/TSV has question and answer columns (duplicates/blanks skipped)",
      sortDue: "Sort: due", sortAccuracy: "Sort: accuracy",
      sortAdded: "Sort: newest", sortQuestion: "Sort: question",
      bulkFavorite: "Star selected", bulkDelete: "Delete selected",
      bulkTag: "Add tags", bulkTagHint: "Tags (space-separated)",
      bulkDone: "✓ {n} cards updated", hintPh: "Hint (optional)" },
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
  state.dailyGoal = cleanDailyGoal(state.dailyGoal);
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
  let editingCard = null;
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
  let toastTimer = null;
  function toast(msg) {
    $("toast").textContent = msg;
    $("toast").classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => $("toast").classList.remove("show"),
      Math.min(8000, 2600 + String(msg).length * 70));
  }
  function esc(s) {
    return s.replace(/[&<>"']/g, (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }
  function renderRich(text) {
    return markdownToHtml(text);  // escaped first, safe subset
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
    if (!$("stats-page").hidden) renderStats();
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
        (isLeech(rec) ? `<div><span class="leech">${t("leechBadge")}</span></div>` : "") +
        (hintShown && !revealed
          ? `<div class="label answer-label">${t("hint")}</div>` +
            `<div class="hint-text">${renderRich(hintFor(card, state.lang))}</div>` : "") +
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
    const goalNow = dailyGoalProgress(state.daily, state.dailyGoal);
    if (goalNow.reached && goalNow.today === goalNow.goal) {
      toast(t("goalReached",
        { today: goalNow.today, goal: goalNow.goal }));
    }
    index++; revealed = false; hintShown = false;
    mcCurrent = null; mcAnswered = false;
    if (exam && index >= queue.length) { finishExam(false); return; }
    render();
  }
  function renderStats() {
    const data = statsSummary(state.cards, state.stats, state.daily,
                              state.dailyGoal);
    const weekdays = state.lang === "en"
      ? t("weekdays").split(" ") : [...t("weekdays")];
    $("stats-date").textContent =
      t("statsDate", { month: data.month, day: data.day });
    $("stats-weekday").textContent =
      t("statsWeekday", { weekday: weekdays[data.weekday] || "" });
    $("stats-goal-done").textContent = t("statsGoalDone",
      { today: data.todayReviewed, goal: data.dailyGoal });
    $("stats-goal-sub").textContent = data.goalReached
      ? t("goalReached", { today: data.todayReviewed,
                           goal: data.dailyGoal })
      : t("statsGoalRemaining", { count: data.goalRemaining });
    $("stats-percent").textContent = data.goalPercent + "%";
    const ring = $("stats-ring-fill");
    const circumference = 2 * Math.PI * 52;
    ring.style.strokeDasharray = circumference;
    ring.style.strokeDashoffset =
      circumference * (1 - data.goalRatio);
    ring.classList.toggle("reached", data.goalReached);
    $("s-streak").textContent = data.streakDays + " " + t("days");
    $("s-total-reviewed").textContent = data.totalReviewed;
    $("s-acc").textContent = (data.right + data.wrong)
      ? Math.round(data.accuracy * 100) + "%" : "—";
    $("s-due").textContent = data.due;
    const heat = $("heatmap");
    heat.innerHTML = "";
    for (const day of data.heatmap) {
      const cell = document.createElement("div");
      cell.className = "heat-cell l" + day.level +
        (day.isToday ? " today" : "");
      cell.title = day.date + " · " + day.reviewed;
      heat.appendChild(cell);
    }
    const weekEl = $("stats-week");
    weekEl.innerHTML = "";
    const peak = Math.max(1, ...data.week.map((d) => d.reviewed));
    for (const day of data.week) {
      const col = document.createElement("div");
      col.className = "week-col" + (day.isToday ? " today" : "");
      const pct = Math.round(100 * day.reviewed / peak);
      col.innerHTML = `<span class="week-count">${day.reviewed}</span>` +
        `<div class="week-bar-track"><div class="week-bar" ` +
        `style="height:${Math.max(day.reviewed ? 8 : 3, pct)}%"></div></div>` +
        `<span class="week-day">${esc(weekdays[day.weekday] || "")}</span>`;
      weekEl.appendChild(col);
    }
  }
  function openStats() {
    renderStats();
    $("stats-page").hidden = false;
    document.body.classList.add("stats-open");
    $("stats-page").scrollTop = 0;
  }
  function closeStats() {
    $("stats-page").hidden = true;
    document.body.classList.remove("stats-open");
  }
  function renderDecks() {
    // v3.5.1: custom in-app deck sheet — no native <select> popup.
    const active = state.decks[state.activeDeck];
    $("deck-name").textContent =
      (active.favorite ? "★ " : "") + active.name +
      ` (${active.cards.length})`;
    const sum = deckSummary(active, state.stats);
    $("deck-meta").textContent =
      t("deckMeta", { cards: sum.cards, due: sum.due });
    $("deck-star").textContent = active.favorite ? "★" : "☆";
    $("deck-star").classList.toggle("on", !!active.favorite);
    const list = $("deck-list");
    list.innerHTML = "";
    const order = state.decks.map((d, i) => i)
      .sort((a, b) => (state.decks[b].favorite ? 1 : 0) -
                      (state.decks[a].favorite ? 1 : 0));
    for (const i of order) {
      const d = state.decks[i];
      const dsum = deckSummary(d, state.stats);
      const row = document.createElement("div");
      row.className = "deck-item" +
        (i === state.activeDeck ? " current" : "");
      const main = document.createElement("button");
      main.className = "deck-item-main";
      main.innerHTML =
        `<span class="deck-item-name">${esc(d.name)}</span>` +
        `<span class="deck-item-meta">${esc(t("deckMeta",
          { cards: dsum.cards, due: dsum.due }))}` +
        (i === state.activeDeck
          ? ` · ${esc(t("deckCurrent"))}` : "") + "</span>";
      main.addEventListener("click", () => {
        closeDeckSheet();
        if (i !== state.activeDeck) switchDeck(i);
      });
      const star = document.createElement("button");
      star.className = "star deck-item-star" +
        (d.favorite ? " on" : "");
      star.textContent = d.favorite ? "★" : "☆";
      star.setAttribute("aria-label", "star deck");
      star.addEventListener("click", () => {
        d.favorite = !d.favorite;
        if (d.favorite) toast(t("deckStarred"));
        save(); renderDecks();
      });
      const check = document.createElement("span");
      check.className = "deck-check";
      check.textContent = i === state.activeDeck ? "✓" : "";
      row.append(main, star, check);
      list.appendChild(row);
    }
  }
  function openDeckSheet() {
    renderDecks();
    $("deck-sheet").hidden = false;
    requestAnimationFrame(() =>
      $("deck-sheet").classList.add("show"));
  }
  function closeDeckSheet() {
    const sheet = $("deck-sheet");
    sheet.classList.remove("show");
    setTimeout(() => { sheet.hidden = true; }, 220);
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
  // v3.4.3: ONLY this button reveals the answer.  Tapping the
  // card body does nothing (no reveal/hide, no animation).
  function revealAnswer() {
    if (!current() || revealed) return;
    if (practiceKind !== "normal" && mcCurrent) return;
    revealed = true;
    render();
  }
  $("reveal").addEventListener("click", revealAnswer);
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
  $("deck-open").addEventListener("click", openDeckSheet);
  $("deck-close").addEventListener("click", closeDeckSheet);
  $("deck-sheet").addEventListener("click", (e) => {
    if (e.target === $("deck-sheet")) closeDeckSheet();
  });
  $("stats-open").addEventListener("click", openStats);
  $("stats-back").addEventListener("click", closeStats);
  $("deck-star").addEventListener("click", () => {
    const deck = state.decks[state.activeDeck];
    deck.favorite = !deck.favorite;
    if (deck.favorite) toast(t("deckStarred"));
    render();
  });
  // Card gestures via Pointer Events: swipe-to-grade only, and
  // only once the answer is showing (revealed via the button).
  // Taps/clicks on the card are inert — no reveal, no hide, no
  // press scale/flip animation.  MC/exam options block swipe
  // grading so the answer can never be bypassed.
  let press = null;
  const cardEl = $("card");
  cardEl.addEventListener("pointerdown", (e) => {
    press = { id: e.pointerId, x: e.clientX, y: e.clientY,
              at: performance.now() };
  });
  const endPress = (e, cancelled) => {
    if (!press || e.pointerId !== press.id) return;
    const gesture = cancelled ? null : classifyCardGesture(
      e.clientX - press.x, e.clientY - press.y,
      performance.now() - press.at);
    press = null;
    if (!gesture) return;               // tap/scroll/drag: inert
    if (mcCurrent && practiceKind !== "normal") return;
    if (!revealed) return;              // swipe never reveals
    grade(gesture === "swipe-right" ? 3 : 1);
  };
  cardEl.addEventListener("pointerup", (e) => endPress(e, false));
  cardEl.addEventListener("pointercancel", (e) => endPress(e, true));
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
    e.target.value = "";
    if (!files.length) return;
    let firstNew = -1, total = 0, firstName = "";
    const failures = [];
    for (const file of files) {
      try {
        const cards = parseDeck(await file.text());
        if (!cards.length) {
          failures.push(t("importNoCards", { name: file.name }));
          continue;
        }
        const name = file.name.replace(/\.(md|markdown|txt)$/i, "");
        const existing = state.decks.findIndex((d) => d.name === name);
        if (existing >= 0) {
          state.decks[existing].cards = cards;
          if (firstNew < 0) { firstNew = existing; firstName = name; }
        } else {
          state.decks.push({ name, favorite: false, cards });
          if (firstNew < 0) {
            firstNew = state.decks.length - 1; firstName = name;
          }
        }
        total += cards.length;
      } catch (err) {
        failures.push(t("importFailed",
          { name: file.name, e: err.message || String(err) }));
      }
    }
    if (firstNew >= 0) {
      switchDeck(firstNew);
      toast(t("importedDeck", { n: total, name: firstName }) +
        (failures.length ? "；" + failures.join("；") : ""));
    } else {
      toast(failures.join("；") ||
        t("importNoCards", { name: files[0].name }));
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
    let merged;
    try {
      merged = mergeBackupData(state, pendingBackup, mode);
    } catch (err) {
      toast(t("backupBad", { e: err.message || String(err) }));
      return;
    }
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
    if (settings.daily_goal != null) {
      state.dailyGoal = cleanDailyGoal(settings.daily_goal);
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
    $("f-hint").placeholder = t("hintPh");
    $("f-tags").placeholder = t("tagsPh");
  }
  function closeSheet() {
    $("sheet").hidden = true; pendingPhoto = null; editingCard = null;
  }
  $("add").addEventListener("click", () => openSheet(null));
  $("sheet-cancel").addEventListener("click", closeSheet);
  $("sheet-save").addEventListener("click", () => {
    const q = $("f-q").value.trim();
    const a = $("f-a").value.trim();
    if (!a || (!q && !pendingPhoto)) { toast(t("required")); return; }
    const tags = $("f-tags").value.split(/[,\s]+/)
      .map((x) => x.replace(/^#/, "").toLowerCase()).filter(Boolean);
    const hint = $("f-hint").value.trim();
    if (editingCard) {
      // Photo syntax lives in q/a text and is preserved verbatim;
      // stats migrate to the edited card's new id.
      const oldId = cardId(editingCard);
      editingCard.q = q;
      editingCard.a = a;
      editingCard.hint = hint;
      editingCard.tags = tags;
      const newId = cardId(editingCard);
      if (newId !== oldId && state.stats[oldId]) {
        state.stats[newId] = state.stats[oldId];
        delete state.stats[oldId];
      }
      const card = editingCard;
      $("f-q").value = $("f-a").value = $("f-hint").value =
        $("f-tags").value = "";
      closeSheet();
      toast(t("cardSaved"));
      start(card);
      return;
    }
    const question = pendingPhoto
      ? `![photo](${pendingPhoto})` + (q ? "\n" + q : "") : q;
    const card = { q: question, a, tags, hint };
    state.cards.push(card);
    $("f-q").value = $("f-a").value = $("f-hint").value =
      $("f-tags").value = "";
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
    img.onerror = () => {
      URL.revokeObjectURL(img.src);
      toast(t("photoBad"));
    };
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
  // ---- v3.5: edit/delete, browser, import, print, goal ----
  function openEditSheet(card) {
    if (!card) return;
    editingCard = card;
    pendingPhoto = null;
    $("sheet").hidden = false;
    $("photo-preview").hidden = true;
    $("f-q").value = card.q;
    $("f-a").value = card.a;
    $("f-hint").value = card.hint || "";
    $("f-tags").value = (card.tags || []).join(" ");
    $("f-q").placeholder = t("qPh");
    $("f-a").placeholder = t("aPh");
    $("f-hint").placeholder = t("hintPh");
    $("f-tags").placeholder = t("tagsPh");
  }
  $("edit-card").addEventListener("click", () => openEditSheet(current()));
  $("delete-card").addEventListener("click", () => {
    const card = current();
    if (!card) return;
    if (!confirm(t("deleteConfirm"))) return;
    state.cards = state.cards.filter((c) => c !== card);
    toast(t("cardDeleted"));
    start();
  });
  $("goal-edit").addEventListener("click", () => {
    $("goal-input").value = state.dailyGoal;
    $("goal-sheet").hidden = false;
  });
  $("goal-cancel").addEventListener("click", () => {
    $("goal-sheet").hidden = true;
  });
  $("goal-save").addEventListener("click", () => {
    state.dailyGoal = cleanDailyGoal($("goal-input").value);
    $("goal-sheet").hidden = true;
    toast(t("goalSaved", { goal: state.dailyGoal }));
    render(); renderStats();
  });
  $("import-csv-file").addEventListener("change", async (e) => {
    const file = e.target.files[0];
    e.target.value = "";
    if (!file) return;
    try {
      const ext = (file.name.split(".").pop() || "").toLowerCase();
      const { cards, warnings } = parseImportText(
        await file.text(), ext, state.cards);
      if (!cards.length) {
        toast(t("importNone") +
          (warnings.length ? " " + warnings[0] : ""));
        return;
      }
      const name = file.name.replace(/\.(csv|tsv|txt)$/i, "");
      state.decks.push({ name, favorite: false, cards });
      switchDeck(state.decks.length - 1);
      toast(t("importedDeck", { n: cards.length, name }) +
        (warnings.length ? ` (${warnings.length} ⚠)` : ""));
    } catch (err) {
      toast(t("importFailed",
        { name: file.name, e: err.message || String(err) }));
    }
  });
  $("print-export").addEventListener("click", () => {
    const deck = state.decks[state.activeDeck];
    const blob = new Blob(
      [printableHtml(state.cards, deck ? deck.name : "CardMark",
                     state.lang)],
      { type: "text/html;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "cardmark-print.html";
    a.click();
    URL.revokeObjectURL(a.href);
  });
  // Card browser: search + sort + multi-select bulk actions.
  let browserSort = "added", browserCards = [];
  function renderBrowser() {
    browserCards = sortCards(
      searchCards(state.cards, $("browser-search").value),
      state.stats, browserSort);
    document.querySelectorAll("[data-sort]").forEach((b) =>
      b.classList.toggle("on", b.dataset.sort === browserSort));
    const list = $("browser-list");
    list.innerHTML = "";
    for (const card of browserCards) {
      const rec = state.stats[cardId(card)] || {};
      const acc = cardAccuracy(rec);
      const row = document.createElement("label");
      row.className = "browser-item";
      const box = document.createElement("input");
      box.type = "checkbox";
      box.dataset.id = cardId(card);
      const text = document.createElement("span");
      text.textContent =
        (rec.favorite ? "★ " : "") + (isLeech(rec) ? "⚠ " : "") +
        speechText(card.q) + " → " + speechText(card.a) +
        `  [${rec.due || "new"}${acc !== null
          ? " · " + Math.round(acc * 100) + "%" : ""}]` +
        (card.tags.length
          ? " " + card.tags.map((x) => "#" + x).join(" ") : "");
      row.appendChild(box);
      row.appendChild(text);
      list.appendChild(row);
    }
  }
  function browserSelected() {
    const ids = new Set([...document.querySelectorAll(
      "#browser-list input:checked")].map((b) => b.dataset.id));
    return browserCards.filter((c) => ids.has(cardId(c)));
  }
  $("browser").addEventListener("click", () => {
    $("browser-search").placeholder = t("search");
    $("browser-tag").placeholder = t("bulkTagHint");
    $("browser-sheet").hidden = false;
    renderBrowser();
  });
  $("browser-close").addEventListener("click", () => {
    $("browser-sheet").hidden = true;
  });
  $("browser-search").addEventListener("input", renderBrowser);
  document.querySelectorAll("[data-sort]").forEach((b) =>
    b.addEventListener("click", () => {
      browserSort = b.dataset.sort;
      renderBrowser();
    }));
  $("browser-fav").addEventListener("click", () => {
    const cards = browserSelected();
    for (const card of cards) {
      const id = cardId(card);
      (state.stats[id] || (state.stats[id] = {})).favorite = true;
    }
    if (cards.length) toast(t("bulkDone", { n: cards.length }));
    renderBrowser();
    dashboard();
    save();
  });
  $("browser-add-tag").addEventListener("click", () => {
    const cards = browserSelected();
    const tags = $("browser-tag").value.split(/[,\s]+/)
      .map((x) => x.replace(/^#/, "").toLowerCase()).filter(Boolean);
    if (!cards.length || !tags.length) return;
    for (const card of cards) {
      card.tags = [...new Set([...(card.tags || []), ...tags])].sort();
    }
    $("browser-tag").value = "";
    toast(t("bulkDone", { n: cards.length }));
    renderBrowser();
    save();
  });
  $("browser-delete").addEventListener("click", () => {
    const cards = browserSelected();
    if (!cards.length) return;
    if (!confirm(t("deleteManyConfirm", { n: cards.length }))) return;
    const drop = new Set(cards);
    state.cards = state.cards.filter((c) => !drop.has(c));
    toast(t("cardsDeleted", { n: cards.length }));
    renderBrowser();
    start();
  });
  if ("serviceWorker" in navigator &&
      location.protocol.startsWith("http")) {
    navigator.serviceWorker.register("sw.js").catch(() => {});
  }
  start();
}
