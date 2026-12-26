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

function stripBom(text) {
  // Windows editors/Excel write a UTF-8 BOM; left in place it
  // glued itself to the first line (\ufeffQ: / \ufeff## heading)
  // and the first card vanished.  Only the very start is touched.
  return String(text || "").replace(/^\uFEFF+/, "");
}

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

  const lines = stripBom(text).replace(/\r\n?/g, "\n").split("\n");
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

/* v3.6.0: corrupt stored numbers heal instead of poisoning sums
   with NaN / string concatenation.  Mirrors flashdrill._safe_int
   / _clean_stats / _daily_entry on desktop. */
function safeNum(value) {
  const n = Number(value);
  return Number.isFinite(n) ? Math.max(0, Math.floor(n)) : 0;
}
function safeEase(value) {
  const n = Number(value);
  return Number.isFinite(n) ? Math.min(10, Math.max(1.3, n)) : 2.5;
}
function cleanRecord(rec) {
  if (!rec || typeof rec !== "object" || Array.isArray(rec)) {
    return null;
  }
  const out = { ...rec };
  for (const field of ["right", "wrong", "reps", "interval"]) {
    if (field in out) out[field] = safeNum(out[field]);
  }
  if ("ease" in out) out.ease = safeEase(out.ease);
  if ("favorite" in out) {
    if (out.favorite) out.favorite = true;
    else delete out.favorite;
  }
  for (const field of ["due", "last_reviewed", "last"]) {
    if (field in out && out[field] != null) {
      out[field] = String(out[field]);
    }
  }
  return out;
}
function cleanStats(raw) {
  const out = {};
  if (!raw || typeof raw !== "object") return out;
  for (const [key, rec] of Object.entries(raw)) {
    const healed = cleanRecord(rec);
    if (healed) out[String(key)] = healed;
  }
  return out;
}
function cleanDaily(raw) {
  const out = {};
  if (!raw || typeof raw !== "object") return out;
  for (const [day, entry] of Object.entries(raw)) {
    if (!entry || typeof entry !== "object") continue;
    out[String(day)] = { reviewed: safeNum(entry.reviewed),
                         correct: safeNum(entry.correct) };
  }
  return out;
}
function dailyEntry(daily, day) {
  const entry = (daily || {})[day];
  if (!entry || typeof entry !== "object") {
    return { reviewed: 0, correct: 0 };
  }
  return { reviewed: safeNum(entry.reviewed),
           correct: safeNum(entry.correct) };
}

const GRADES = { 1: 0, 2: 3, 3: 4, 4: 5 };
function sm2Update(rec, grade, today = new Date()) {
  const quality = GRADES[grade] ?? GRADES[3];  // unknown -> Good
  let ease = Math.min(10, Math.max(1.3,
    safeEase(rec.ease ?? 2.5) +
    (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))));
  rec.ease = Math.round(ease * 1000) / 1000;
  if (quality < 3) {
    rec.reps = 0; rec.interval = 1; rec.wrong = safeNum(rec.wrong) + 1;
  } else {
    rec.reps = safeNum(rec.reps) + 1;
    rec.interval = rec.reps === 1 ? 1
      : rec.reps === 2 ? 6
      : Math.min(36500, Math.max(1,
          Math.round(safeNum(rec.interval || 6) * ease)));
    rec.right = safeNum(rec.right) + 1;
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

/* ---- v3.5.9: starred-only practice + offline helpers ----
   The scope chips (all/due/missed/favorites/leeches) drive every
   practice mode, so starred practice is one scope with a quick
   entry.  An empty scope stays empty: modes say so instead of
   silently practising the whole deck. */
const PRACTICE_SCOPES = ["all", "due", "missed", "favorites",
                         "leeches"];
function cleanScope(scope) {
  return PRACTICE_SCOPES.includes(scope) ? scope : "all";
}
function starredCards(cards, stats) {
  const seen = new Set(), out = [];
  for (const card of cards || []) {
    const id = cardId(card);
    const rec = (stats || {})[id];
    if (seen.has(id) || !(rec && rec.favorite)) continue;
    seen.add(id);
    out.push(card);
  }
  return out;
}
function starredSummary(cards, stats) {
  const unique = new Map();
  for (const card of cards || []) unique.set(cardId(card), card);
  let starred = 0;
  for (const card of unique.values()) {
    const rec = (stats || {})[cardId(card)];
    if (rec && rec.favorite) starred++;
  }
  const total = unique.size;
  return { total, starred,
           fraction: total ? starred / total : 0 };
}
function practiceScopeCards(cards, stats, scope) {
  return filterCards(cards || [], stats || {}, cleanScope(scope));
}
// Static shell the service worker must precache for full offline
// use; tests cross-check this list against mobile/ on disk and
// sw.js so a new asset can never silently miss the cache.
const OFFLINE_SHELL = ["./", "index.html", "style.css", "app.js",
  "manifest.json", "icon-192.png", "icon-512.png", "icon.svg",
  "fonts/jf-openhuninn-2.1.woff2",
  "fonts/OFL-openhuninn.txt"];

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
  const studied = (d) => dailyEntry(daily, key(d)).reviewed > 0;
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

function makeMultipleChoice(card, pool, rng = Math.random,
                            reverse = false) {
  // reverse: prompt is the answer, options are questions (Learn
  // level 1+).  Mirrors flashdrill.make_multiple_choice.
  const correctRaw = reverse ? card.q : card.a;
  const correct = speechText(correctRaw) ||
    String(correctRaw || "").trim();
  const seen = new Set([normalizeChoice(correctRaw)]);
  const sameTag = [], other = [];
  for (const c of pool || []) {
    if (cardId(c) === cardId(card)) continue;
    const raw = reverse ? c.q : c.a;
    const clean = speechText(raw) || String(raw || "").trim();
    const key = normalizeChoice(raw);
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

/* ---- v3.5.5: adaptive Learn mode + timed Match game ----
   Mirrors flashdrill.py.  Learn: weakest cards first, a correct
   answer levels a card up (the last step asks reversed, answer ->
   question), a wrong answer drops it to level 0 and re-queues it
   soon; SM-2 is recorded once per card, when mastered (Good if
   never missed this round, Hard otherwise).  Match: pair question
   and answer tiles against the clock; no SM-2 side effects. */
const LEARN_TARGET = 2;
const LEARN_ROUND_SIZE = 20;
const MATCH_PAIRS = 6;
const MATCH_MAX_TEXT = 80;

function masteryLevel(rec) {
  if (!rec || typeof rec !== "object") return 0;
  const right = safeNum(rec.right);
  const wrong = safeNum(rec.wrong);
  if (!right && !wrong) return 0;
  const accuracy = right / (right + wrong);
  const reps = safeNum(rec.reps);
  if (reps >= 3 && accuracy >= 0.8) return 3;
  if (reps >= 1 && accuracy >= 0.6) return 2;
  return 1;
}

function learnQueue(cards, stats, limit = LEARN_ROUND_SIZE,
                    today = new Date()) {
  const seen = new Set();
  const ranked = [];
  (cards || []).forEach((card, index) => {
    const id = cardId(card);
    if (seen.has(id)) return;
    seen.add(id);
    if (!speechText(card.q) || !speechText(card.a)) return;
    const rec = (stats || {})[id];
    const accuracy = cardAccuracy(rec);
    ranked.push({ card, index, key: [
      masteryLevel(rec), isDue(rec, today) ? 0 : 1,
      accuracy === null ? -1 : accuracy,
      -Math.max(0, (rec || {}).wrong || 0)] });
  });
  ranked.sort((a, b) => {
    for (let i = 0; i < a.key.length; i++) {
      if (a.key[i] !== b.key[i]) return a.key[i] - b.key[i];
    }
    return a.index - b.index;
  });
  return ranked.slice(0, Math.max(0, limit)).map((r) => r.card);
}

function createLearnSession(cards, pool, target = LEARN_TARGET,
                            clock = () => Date.now() / 1000) {
  const state = new Map();
  const queue = [];
  for (const card of cards || []) {
    const id = cardId(card);
    if (state.has(id)) continue;
    state.set(id, { card, level: 0, correct: 0, wrong: 0,
                    mastered: false });
    queue.push(id);
  }
  const started = clock();
  let finishedAt = null, attempts = 0, correctAttempts = 0;
  const session = {
    target: Math.max(1, target),
    pool: pool || cards || [],
    get total() { return state.size; },
    get masteredCount() {
      return [...state.values()].filter((s) => s.mastered).length;
    },
    get done() { return queue.length === 0; },
    get progress() {
      return state.size ? session.masteredCount / state.size : 1;
    },
    get current() {
      return queue.length ? state.get(queue[0]).card : null;
    },
    levelOf(card) {
      const s = state.get(cardId(card));
      return s ? s.level : 0;
    },
    question(rng = Math.random) {
      const card = session.current;
      if (!card) return null;
      const level = session.levelOf(card);
      let reverse = level >= 1;
      let built = makeMultipleChoice(card, session.pool, rng, reverse);
      if (!built && reverse) {
        reverse = false;
        built = makeMultipleChoice(card, session.pool, rng, false);
      }
      if (!built) return null;
      return { card, level, reverse,
               prompt: reverse ? card.a : card.q,
               options: built.options,
               correctIndex: built.correctIndex,
               correct: built.correct };
    },
    answer(correct) {
      if (!queue.length) return null;
      const id = queue.shift();
      const s = state.get(id);
      attempts++;
      let masteredNow = false, grade = null;
      if (correct) {
        correctAttempts++;
        s.correct++; s.level++;
        if (s.level >= session.target) {
          s.mastered = true; masteredNow = true;
          grade = s.wrong === 0 ? 3 : 2;
        } else {
          queue.splice(Math.min(queue.length, 4), 0, id);
        }
      } else {
        s.wrong++; s.level = 0;
        queue.splice(Math.min(queue.length, 2), 0, id);
      }
      if (session.done && finishedAt === null) finishedAt = clock();
      return { card: s.card, correct: !!correct, level: s.level,
               masteredNow, grade, done: session.done,
               mastered: session.masteredCount, total: state.size };
    },
    elapsed() {
      return Math.max(0, (finishedAt === null ? clock() : finishedAt) -
        started);
    },
    report() {
      const elapsed = session.elapsed();
      const mm = Math.floor(elapsed / 60);
      const ss = String(Math.floor(elapsed % 60)).padStart(2, "0");
      return { total: state.size, mastered: session.masteredCount,
               attempts, correctAttempts,
               accuracy: attempts ? correctAttempts / attempts : 0,
               elapsedSeconds: elapsed,
               elapsedText: `${mm}m ${ss}s`, done: session.done,
               masteredCards: [...state.values()]
                 .filter((s) => s.mastered).map((s) => s.card),
               stillLearning: [...state.values()]
                 .filter((s) => !s.mastered).map((s) => s.card) };
    },
  };
  return session;
}

function matchBoard(cards, pairs = MATCH_PAIRS, rng = Math.random) {
  const seenQ = new Set(), seenA = new Set(), candidates = [];
  for (const card of cards || []) {
    const question = speechText(card.q);
    const answer = speechText(card.a);
    if (!question || !answer) continue;
    if (question.length > MATCH_MAX_TEXT ||
        answer.length > MATCH_MAX_TEXT) continue;
    const qKey = normalizeChoice(question);
    const aKey = normalizeChoice(answer);
    if (!qKey || !aKey || qKey === aKey) continue;
    if (seenQ.has(qKey) || seenA.has(aKey)) continue;
    seenQ.add(qKey); seenA.add(aKey);
    candidates.push({ card, question, answer });
  }
  for (let i = candidates.length - 1; i > 0; i--) {
    const j = Math.floor(rng() * (i + 1));
    [candidates[i], candidates[j]] = [candidates[j], candidates[i]];
  }
  const chosen = candidates.slice(0, Math.max(0, pairs));
  const tiles = [];
  for (const { card, question, answer } of chosen) {
    const id = cardId(card);
    tiles.push({ tileId: id + ":q", cardId: id, kind: "q",
                 text: question });
    tiles.push({ tileId: id + ":a", cardId: id, kind: "a",
                 text: answer });
  }
  for (let i = tiles.length - 1; i > 0; i--) {
    const j = Math.floor(rng() * (i + 1));
    [tiles[i], tiles[j]] = [tiles[j], tiles[i]];
  }
  return { pairs: chosen.length, tiles,
           cards: chosen.map((c) => c.card) };
}

function createMatchGame(cards, pairs = MATCH_PAIRS, rng = Math.random,
                         clock = () => Date.now() / 1000) {
  const board = matchBoard(cards, pairs, rng);
  const byTile = new Map(board.tiles.map((t) => [t.tileId, t]));
  const matched = new Set();
  const started = clock();
  let finishedAt = null, selected = null, mistakes = 0, attempts = 0;
  const game = {
    tiles: board.tiles, cards: board.cards, pairs: board.pairs,
    matched, get selected() { return selected; },
    get mistakes() { return mistakes; },
    get attempts() { return attempts; },
    get done() { return board.pairs > 0 && matched.size >= board.pairs; },
    pick(tileId) {
      const tile = byTile.get(tileId);
      if (!tile || game.done || matched.has(tile.cardId)) {
        return { result: "ignored", tileId };
      }
      if (selected === null) {
        selected = tileId;
        return { result: "selected", tileId };
      }
      if (selected === tileId) {
        selected = null;
        return { result: "deselected", tileId };
      }
      const first = byTile.get(selected);
      selected = null;
      attempts++;
      if (first.cardId === tile.cardId && first.kind !== tile.kind) {
        matched.add(tile.cardId);
        if (game.done) finishedAt = clock();
        return { result: "matched", tileId,
                 otherTileId: first.tileId, cardId: tile.cardId,
                 done: game.done };
      }
      mistakes++;
      return { result: "wrong", tileId, otherTileId: first.tileId };
    },
    elapsed() {
      return Math.max(0, (finishedAt === null ? clock() : finishedAt) -
        started);
    },
    report() {
      const elapsed = game.elapsed();
      const mm = Math.floor(elapsed / 60);
      const ss = (elapsed - mm * 60).toFixed(1).padStart(4, "0");
      return { pairs: board.pairs, matched: matched.size, mistakes,
               attempts,
               accuracy: attempts ? matched.size / attempts : 0,
               elapsedSeconds: elapsed,
               elapsedText: `${mm}:${ss}`, done: game.done,
               score: Math.max(0, board.pairs * 100 - mistakes * 15 -
                 Math.floor(elapsed)) };
    },
  };
  return game;
}

/* ---- v3.5.6: Write + Spell typed-answer modes ----
   Mirrors flashdrill.py.  Write: see the question, type the
   answer.  Spell: TTS reads the answer, type its spelling (the
   question is the meaning clue).  Checking is tolerant (case /
   punctuation / whitespace / full-half width normalized), a
   near-miss spelling is "almost" (retry, answer hidden), Write
   wrong shows the answer and requires one correct retype, Spell
   wrong replays the audio and reveals one more letter.  SM-2 is
   recorded once per finished card (clean Good, near-only Hard,
   needed copying Again) — retries never inflate stats. */
const WRITE_ROUND_SIZE = 20;
const SPELL_ROUND_SIZE = 20;
const WRITE_MAX_ANSWER = 100;
const SPELL_MAX_ANSWER = 60;

function normalizeTypedAnswer(text) {
  return speechText(stripBom(text).normalize("NFKC")).toLowerCase()
    .replace(/['\u2019]/g, "")
    .replace(/[^\p{L}\p{N}\s]/gu, " ").replace(/\s+/g, " ").trim();
}
function typedVariants(expected) {
  const display = speechText(expected);
  const variants = [];
  const add = (raw) => {
    const key = normalizeTypedAnswer(raw);
    if (key && !variants.includes(key)) variants.push(key);
  };
  const noParen = (s) => s.replace(/[（(][^）)]*[）)]/g, " ");
  add(display);
  add(noParen(display));
  for (const part of display.split(/[/;；]/)) {
    add(part);
    add(noParen(part));
  }
  return variants;
}
function editDistance(a, b) {
  // Levenshtein; adjacent transposition costs 1 (appel ~ apple).
  if (a === b) return 0;
  const la = a.length, lb = b.length;
  if (!la) return lb;
  if (!lb) return la;
  let prev2 = null, prev = Array.from({ length: lb + 1 }, (_, j) => j);
  for (let i = 1; i <= la; i++) {
    const cur = [i];
    for (let j = 1; j <= lb; j++) {
      const cost = a[i - 1] === b[j - 1] ? 0 : 1;
      cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost);
      if (prev2 && i > 1 && j > 1 &&
          a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) {
        cur[j] = Math.min(cur[j], prev2[j - 2] + 1);
      }
    }
    prev2 = prev; prev = cur;
  }
  return prev[lb];
}
function nearThreshold(length) {
  if (length < 3) return 0;
  if (length < 8) return 1;
  if (length < 16) return 2;
  return 3;
}
function checkTypedAnswer(typed, expected) {
  const display = speechText(expected) || String(expected || "").trim();
  const guess = normalizeTypedAnswer(typed);
  if (!guess) {
    return { result: "empty", correct: false, near: false,
             distance: null, expected: display };
  }
  const variants = typedVariants(expected);
  if (variants.includes(guess)) {
    return { result: "correct", correct: true, near: false,
             distance: 0, expected: display };
  }
  let distance = null, nearest = "";
  for (const v of variants) {
    const d = editDistance(guess, v);
    if (distance === null || d < distance) { distance = d; nearest = v; }
  }
  const near = distance !== null && distance > 0 &&
    distance <= nearThreshold(nearest.length);
  return { result: near ? "near" : "wrong", correct: false, near,
           distance, expected: display };
}
function spellHint(expected, typed = "", reveals = 0) {
  const display = speechText(expected) || String(expected || "").trim();
  let masked = "", shown = 0, letters = 0;
  for (const ch of display) {
    if (/[\p{L}\p{N}]/u.test(ch)) {
      letters++;
      if (shown < Math.max(0, reveals)) { masked += ch; shown++; }
      else masked += "_";
    } else masked += ch;
  }
  let firstDiff = null;
  const guess = normalizeTypedAnswer(typed);
  const target = normalizeTypedAnswer(display);
  if (guess && guess !== target) {
    firstDiff = Math.min(guess.length, target.length);
    for (let i = 0; i < firstDiff; i++) {
      if (guess[i] !== target[i]) { firstDiff = i; break; }
    }
  }
  return { masked, letters,
           reveals: Math.max(0, Math.min(reveals, letters)), firstDiff };
}
function typedEligible(card, mode) {
  const question = speechText(card.q);
  const answer = speechText(card.a);
  if (!question || !answer) return false;
  if (normalizeTypedAnswer(question) === normalizeTypedAnswer(answer)) {
    return false;
  }
  const limit = mode === "spell" ? SPELL_MAX_ANSWER : WRITE_MAX_ANSWER;
  if (answer.length > limit) return false;
  return /[\p{L}\p{N}]/u.test(answer);
}
function typedQueue(cards, stats, mode = "write", limit = null,
                    today = new Date()) {
  if (limit === null) {
    limit = mode === "spell" ? SPELL_ROUND_SIZE : WRITE_ROUND_SIZE;
  }
  const ranked = learnQueue(cards, stats, (cards || []).length, today);
  return ranked.filter((c) => typedEligible(c, mode))
    .slice(0, Math.max(0, limit));
}
function createTypedSession(cards, mode = "write",
                            clock = () => Date.now() / 1000) {
  mode = mode === "spell" ? "spell" : "write";
  const state = new Map();
  const queue = [];
  for (const card of cards || []) {
    const id = cardId(card);
    if (state.has(id) || !typedEligible(card, mode)) continue;
    state.set(id, { card, attempts: 0, wrong: 0, near: 0,
                    phase: "answering", done: false, grade: null,
                    firstTry: false });
    queue.push(id);
  }
  const started = clock();
  let finishedAt = null, attempts = 0, firstTryCorrect = 0;
  const session = {
    mode,
    get total() { return state.size; },
    get completed() {
      return [...state.values()].filter((s) => s.done).length;
    },
    get done() { return queue.length === 0; },
    get progress() {
      return state.size ? session.completed / state.size : 1;
    },
    get current() {
      return queue.length ? state.get(queue[0]).card : null;
    },
    get phase() {
      return queue.length ? state.get(queue[0]).phase : "done";
    },
    get expected() {
      const card = session.current;
      return card ? speechText(card.a) : "";
    },
    get prompt() {
      const card = session.current;
      return card ? card.q : "";
    },
    hint(typed = "") {
      if (!queue.length) return spellHint("", typed);
      const s = state.get(queue[0]);
      return spellHint(s.card.a, typed, s.wrong + s.near);
    },
    answer(typed) {
      if (!queue.length) return null;
      const s = state.get(queue[0]);
      const card = s.card;
      const checked = checkTypedAnswer(typed, card.a);
      let result = checked.result, grade = null, finishedCard = false;
      const event = () => ({
        card, mode, result,
        correct: result === "correct" || result === "copy_correct",
        near: result === "near",
        phase: finishedCard ? "done" : s.phase,
        expected: (result === "copy_wrong" ||
                   result === "copy_correct" || result === "correct" ||
                   (result === "wrong" && s.phase === "copying"))
          ? checked.expected : "",
        distance: checked.distance, grade, finishedCard,
        done: session.done, completed: session.completed,
        total: state.size, attempts: s.attempts,
        replay: mode === "spell" &&
          ["near", "wrong", "copy_wrong"].includes(result),
        hint: mode === "spell"
          ? spellHint(card.a, "", s.wrong + s.near) : null,
      });
      if (result === "empty") return event();
      s.attempts++; attempts++;
      if (s.phase === "copying") {
        if (result === "correct") {
          result = "copy_correct"; finishedCard = true;
        } else { result = "copy_wrong"; s.wrong++; }
      } else if (result === "correct") {
        finishedCard = true;
        if (s.attempts === 1) { s.firstTry = true; firstTryCorrect++; }
      } else if (result === "near") {
        s.near++;
      } else {
        s.wrong++;
        if (mode === "spell") {
          const letters = spellHint(card.a).letters;
          if (s.wrong + s.near >= letters) s.phase = "copying";
        } else s.phase = "copying";
      }
      if (finishedCard) {
        grade = s.wrong ? 1 : s.near ? 2 : 3;
        s.done = true; s.grade = grade;
        queue.shift();
        if (session.done && finishedAt === null) finishedAt = clock();
      }
      return event();
    },
    elapsed() {
      return Math.max(0, (finishedAt === null ? clock() : finishedAt) -
        started);
    },
    report() {
      const elapsed = session.elapsed();
      const mm = Math.floor(elapsed / 60);
      const ss = String(Math.floor(elapsed % 60)).padStart(2, "0");
      return { mode, total: state.size, completed: session.completed,
               firstTryCorrect, attempts,
               accuracy: state.size ? firstTryCorrect / state.size : 0,
               elapsedSeconds: elapsed, elapsedText: `${mm}m ${ss}s`,
               done: session.done,
               missedCards: [...state.values()]
                 .filter((s) => s.done && !s.firstTry).map((s) => s.card),
               stillLearning: [...state.values()]
                 .filter((s) => !s.done).map((s) => s.card) };
    },
  };
  return session;
}

/* ---- v3.5.7: Test generator + Blocks falling-word game ----
   Mirrors flashdrill.py.  Test builds one mixed paper from the
   picked kinds (choice / true-false / matching / written),
   reusing makeMultipleChoice + checkTypedAnswer; it is the
   untimed sibling of the timed exam (SM-2 once per answered card
   in the UI, full report card, missed cards re-studyable).
   Blocks is a pure game like Match: a question block falls, type
   its answer before it lands; speed rises with level, landing
   costs a life, SM-2/daily are never touched. */
const TEST_KINDS = ["choice", "truefalse", "matching", "written"];
const TEST_DEFAULT_COUNT = 20;
const TEST_MAX_COUNT = 100;
const BLOCKS_LIVES = 3;
const BLOCKS_MAX_ANSWER = 40;
const BLOCKS_MAX_QUESTION = 90;

function cleanTestKinds(kinds) {
  if (kinds == null) return TEST_KINDS.slice();
  const list = typeof kinds === "string" ? [kinds] : (kinds || []);
  const picked = new Set(list.map((k) => String(k).trim().toLowerCase()));
  return TEST_KINDS.filter((k) => picked.has(k));
}
function cleanTestCount(count) {
  const value = parseInt(count, 10);
  return Math.max(1, Math.min(TEST_MAX_COUNT,
    Number.isFinite(value) ? value : TEST_DEFAULT_COUNT));
}
function distinctAnswers(card, pool) {
  const seen = new Set([normalizeChoice(card.a)]);
  const answers = [];
  for (const other of pool || []) {
    if (cardId(other) === cardId(card)) continue;
    const clean = speechText(other.a) || String(other.a || "").trim();
    const key = normalizeChoice(other.a);
    if (clean && key && !seen.has(key)) {
      seen.add(key);
      answers.push(clean);
    }
  }
  return answers;
}
function testEligible(card, kind, pool) {
  const question = speechText(card.q);
  const answer = speechText(card.a);
  if (!question || !answer) return false;
  if (normalizeTypedAnswer(question) ===
      normalizeTypedAnswer(answer)) return false;
  if (kind === "choice") return distinctAnswers(card, pool).length > 0;
  if (kind === "matching") {
    return question.length <= MATCH_MAX_TEXT &&
      answer.length <= MATCH_MAX_TEXT &&
      distinctAnswers(card, pool).length > 0;
  }
  if (kind === "written") return typedEligible(card, "write");
  return kind === "truefalse";
}
function testKindCounts(cards, pool) {
  pool = pool || cards || [];
  const seen = new Set(), unique = [];
  for (const card of cards || []) {
    const id = cardId(card);
    if (!seen.has(id)) { seen.add(id); unique.push(card); }
  }
  const counts = {};
  for (const kind of TEST_KINDS) {
    counts[kind] = unique.filter((c) =>
      testEligible(c, kind, pool)).length;
  }
  return counts;
}
function shuffleInPlace(items, rng) {
  for (let i = items.length - 1; i > 0; i--) {
    const j = Math.floor(rng() * (i + 1));
    [items[i], items[j]] = [items[j], items[i]];
  }
  return items;
}
function buildTestPaper(cards, count = TEST_DEFAULT_COUNT, kinds = null,
                        pool = null, rng = Math.random) {
  const picked = cleanTestKinds(kinds);
  if (!picked.length) return [];
  pool = pool || cards || [];
  const seen = new Set(), unique = [];
  for (const card of cards || []) {
    const id = cardId(card);
    if (!seen.has(id)) { seen.add(id); unique.push(card); }
  }
  shuffleInPlace(unique, rng);
  const cycle = shuffleInPlace(picked.slice(), rng);
  const selected = [];
  let cursor = 0;
  for (const card of unique) {
    if (selected.length >= cleanTestCount(count)) break;
    for (let offset = 0; offset < cycle.length; offset++) {
      const kind = cycle[(cursor + offset) % cycle.length];
      if (testEligible(card, kind, pool)) {
        selected.push({ card, kind });
        cursor += offset + 1;
        break;
      }
    }
  }
  const matchingAnswers = selected
    .filter((s) => s.kind === "matching")
    .map((s) => speechText(s.card.a));
  const items = [];
  for (const { card, kind } of selected) {
    const correct = speechText(card.a) || String(card.a || "").trim();
    const item = { kind, card, prompt: card.q, correct, options: [],
                   correctIndex: null, statement: "", isTrue: null };
    if (kind === "choice") {
      const built = makeMultipleChoice(card, pool, rng);
      if (!built) continue;
      item.options = built.options;
      item.correctIndex = built.correctIndex;
      item.correct = built.correct;
    } else if (kind === "matching") {
      const seenKeys = new Set([normalizeChoice(correct)]);
      let distractors = [];
      for (const answer of matchingAnswers) {
        const key = normalizeChoice(answer);
        if (key && !seenKeys.has(key)) {
          seenKeys.add(key);
          distractors.push(answer);
        }
      }
      distractors = shuffleInPlace(distractors, rng).slice(0, 3);
      if (distractors.length < 3) {
        const extra = shuffleInPlace(
          distinctAnswers(card, pool).filter(
            (a) => !seenKeys.has(normalizeChoice(a))), rng);
        distractors = distractors.concat(
          extra.slice(0, 3 - distractors.length));
      }
      item.options = shuffleInPlace(distractors.concat([correct]), rng);
      item.correctIndex = item.options.indexOf(correct);
    } else if (kind === "truefalse") {
      const others = distinctAnswers(card, pool);
      const isTrue = !others.length || rng() < 0.5;
      item.isTrue = isTrue;
      item.statement = isTrue ? correct
        : others[Math.floor(rng() * others.length)];
      item.options = [true, false];
      item.correctIndex = isTrue ? 0 : 1;
    }
    items.push(item);
  }
  return items;
}
function createTestSession(items, clock = () => Date.now() / 1000) {
  items = (items || []).slice();
  const started = clock();
  let finishedAt = null, index = 0;
  const records = [];
  const session = {
    items, records,
    get total() { return items.length; },
    get answered() { return records.length; },
    get correctCount() {
      return records.filter((r) => r.correct).length;
    },
    get done() { return index >= items.length; },
    get progress() {
      return items.length ? records.length / items.length : 1;
    },
    get current() { return session.done ? null : items[index]; },
    answer(value) {
      const item = session.current;
      if (!item) return null;
      let given = value, correct = false;
      if (item.kind === "written") {
        const text = String(value || "").trim();
        if (!text) {
          return { result: "empty", correct: false, kind: item.kind,
                   card: item.card, grade: null, done: false,
                   answered: records.length, total: items.length };
        }
        correct = checkTypedAnswer(text, item.card.a).result ===
          "correct";
        given = text;
      } else if (item.kind === "truefalse") {
        const picked = typeof value === "boolean" ? value : value === 0;
        correct = picked === !!item.isTrue;
        given = picked;
      } else {
        const picked = Number.isInteger(value) ? value : -1;
        correct = picked === item.correctIndex;
        given = picked >= 0 && picked < item.options.length
          ? item.options[picked] : "";
      }
      const record = { number: index + 1, kind: item.kind,
                       card: item.card, prompt: item.prompt,
                       statement: item.statement || "", given,
                       correctAnswer: item.correct,
                       correct: !!correct };
      records.push(record);
      index++;
      if (session.done && finishedAt === null) finishedAt = clock();
      return { ...record,
               result: correct ? "correct" : "wrong",
               grade: correct ? 3 : 1, done: session.done,
               answered: records.length, total: items.length,
               correctCount: session.correctCount };
    },
    elapsed() {
      return Math.max(0,
        (finishedAt === null ? clock() : finishedAt) - started);
    },
    report() {
      const elapsed = session.elapsed();
      const mm = Math.floor(elapsed / 60);
      const ss = String(Math.floor(elapsed % 60)).padStart(2, "0");
      const byKind = {};
      for (const item of items) {
        if (!byKind[item.kind]) {
          byKind[item.kind] = { total: 0, correct: 0 };
        }
        byKind[item.kind].total++;
      }
      for (const record of records) {
        if (record.correct) byKind[record.kind].correct++;
      }
      const seen = new Set(), missedCards = [];
      for (const record of records) {
        const id = cardId(record.card);
        if (!record.correct && !seen.has(id)) {
          seen.add(id);
          missedCards.push(record.card);
        }
      }
      return { total: items.length, answered: records.length,
               correct: session.correctCount,
               accuracy: items.length
                 ? session.correctCount / items.length : 0,
               score: items.length
                 ? Math.round(100 * session.correctCount /
                              items.length) : 0,
               elapsedSeconds: elapsed,
               elapsedText: `${mm}m ${ss}s`, done: session.done,
               byKind, items: records.slice(), missedCards };
    },
  };
  return session;
}
function blocksEligible(card) {
  const question = speechText(card.q);
  const answer = speechText(card.a);
  if (!question || !answer) return false;
  if (question.length > BLOCKS_MAX_QUESTION ||
      answer.length > BLOCKS_MAX_ANSWER) return false;
  if (normalizeTypedAnswer(question) ===
      normalizeTypedAnswer(answer)) return false;
  return /[\p{L}\p{N}]/u.test(answer);
}
function blocksPool(cards) {
  const seen = new Set(), pool = [];
  for (const card of cards || []) {
    const id = cardId(card);
    if (!seen.has(id) && blocksEligible(card)) {
      seen.add(id);
      pool.push(card);
    }
  }
  return pool;
}
function createBlocksGame(cards, rng = Math.random,
                          clock = () => Date.now() / 1000,
                          lives = BLOCKS_LIVES) {
  const pool = blocksPool(cards);
  const started = clock();
  let finishedAt = null, queue = [], lastId = null;
  const game = {
    pool, current: null, y: 0, score: 0, cleared: 0, missed: 0,
    attempts: 0, streak: 0, bestStreak: 0,
    lives: Math.max(1, Math.floor(lives) || BLOCKS_LIVES),
    get level() { return 1 + Math.floor(game.cleared / 5); },
    get speed() {
      return Math.min(0.24, 0.055 + (game.level - 1) * 0.009 +
        game.cleared * 0.0012);
    },
    get done() { return !pool.length || game.lives <= 0; },
    get prompt() { return game.current ? game.current.q : ""; },
    tick(dt) {
      if (game.done || !game.current) return event("done", null);
      game.y += game.speed * Math.max(0, Number(dt) || 0);
      if (game.y < 1) return event("falling", game.current);
      const card = game.current;
      game.missed++; game.streak = 0; game.lives--;
      if (game.done) {
        game.current = null; game.y = 1;
        if (finishedAt === null) finishedAt = clock();
        return event("game_over", card);
      }
      spawn();
      return event("landed", card);
    },
    submit(typed) {
      if (game.done || !game.current) return event("done", null);
      const card = game.current;
      const checked = checkTypedAnswer(typed, card.a);
      if (checked.result === "empty") return event("empty", card);
      game.attempts++;
      if (checked.result === "correct") {
        const points = 100 +
          Math.round((1 - Math.min(game.y, 1)) * 50) +
          Math.min(game.streak, 10) * 5;
        game.score += points;
        game.cleared++; game.streak++;
        game.bestStreak = Math.max(game.bestStreak, game.streak);
        spawn();
        return event("cleared", card, points);
      }
      if (checked.result === "wrong") game.streak = 0;
      return event(checked.result, card);
    },
    elapsed() {
      return Math.max(0,
        (finishedAt === null ? clock() : finishedAt) - started);
    },
    report() {
      const elapsed = game.elapsed();
      const mm = Math.floor(elapsed / 60);
      const ss = String(Math.floor(elapsed % 60)).padStart(2, "0");
      const settled = game.cleared + game.missed;
      return { score: game.score, cleared: game.cleared,
               missed: game.missed, attempts: game.attempts,
               lives: game.lives, level: game.level,
               bestStreak: game.bestStreak,
               accuracy: settled ? game.cleared / settled : 0,
               elapsedSeconds: elapsed,
               elapsedText: `${mm}m ${ss}s`, done: game.done,
               pool: pool.length };
    },
  };
  function event(result, card, points = 0) {
    return { result, card, points, score: game.score,
             lives: game.lives, level: game.level,
             speed: game.speed, y: game.y, cleared: game.cleared,
             missed: game.missed, streak: game.streak,
             done: game.done,
             expected: card ? speechText(card.a) : "" };
  }
  function spawn() {
    if (game.done) { game.current = null; return; }
    if (!queue.length) {
      queue = shuffleInPlace(pool.slice(), rng);
      if (queue.length > 1 &&
          cardId(queue[queue.length - 1]) === lastId) {
        [queue[queue.length - 1], queue[0]] =
          [queue[0], queue[queue.length - 1]];
      }
    }
    game.current = queue.pop();
    lastId = cardId(game.current);
    game.y = 0;
  }
  spawn();
  return game;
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
    app_version: "3.6.0",
    exported_at: exportedAt || new Date().toISOString(),
    stats, daily: state.daily || {},
    settings: { language: state.lang, theme: state.theme,
                mode: state.mode, shuffle: !!state.shuffle,
                daily_goal: cleanDailyGoal(state.dailyGoal),
                folders: cleanFolders(state.folders) },
    decks: (state.decks || []).map((d) => ({
      id: d.id || null, name: d.name, favorite: !!d.favorite,
      cards: d.cards })),
    active_deck: state.activeDeck || 0,
  };
}

function parseBackup(data) {
  if (typeof data === "string") {
    try { data = JSON.parse(stripBom(data)); }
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
  if (!rec || typeof rec !== "object") return [-1, ""];
  return [safeNum(rec.right) + safeNum(rec.wrong),
          String(rec.last_reviewed || rec.last || "")];
}

function mergeBackupData(current, backup, mode = "merge") {
  if (mode !== "merge" && mode !== "overwrite") {
    throw new Error("unknown restore mode: " + mode);
  }
  const incoming = {};
  for (const [key, rec] of Object.entries(backup.stats || {})) {
    if (!rec || typeof rec !== "object") continue;
    const entry = cleanRecord(rec);
    if (!entry) continue;
    const id = (entry.question != null && entry.answer != null)
      ? cardId({ q: String(entry.question), a: String(entry.answer) })
      : key;
    incoming[id] = entry;
  }
  let stats, daily;
  if (mode === "overwrite") {
    stats = incoming;
    daily = cleanDaily(backup.daily);
  } else {
    stats = cleanStats(
      JSON.parse(JSON.stringify(current.stats || {})));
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
    daily = cleanDaily(
      JSON.parse(JSON.stringify(current.daily || {})));
    for (const [day, entry] of Object.entries(backup.daily || {})) {
      if (!entry || typeof entry !== "object") continue;
      const old = dailyEntry(daily, day);
      const fresh = dailyEntry(backup.daily, day);
      daily[day] = {
        reviewed: Math.max(old.reviewed, fresh.reviewed),
        correct: Math.max(old.correct, fresh.correct) };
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
           favorite: !!(deck && deck.favorite),
           mastery: masterySummary(cards, stats) };
}

/* ---- v3.5.8: folders, mastery overview, Quizlet import ----
   Mirrors flashdrill.py.  Folder membership lives in state only
   ([{id, name, decks: [deckId]}]); deck data is untouched and
   old state/backups without folders simply mean none yet. */
const MASTERY_BUCKETS = ["unseen", "learning", "mastered"];
function masteryBucket(rec) {
  const level = masteryLevel(rec);
  if (level <= 0) return "unseen";
  if (level >= 3) return "mastered";
  return "learning";
}
function masterySummary(cards, stats) {
  const counts = { unseen: 0, learning: 0, mastered: 0 };
  const seen = new Set();
  for (const card of cards || []) {
    const id = cardId(card);
    if (seen.has(id)) continue;
    seen.add(id);
    counts[masteryBucket((stats || {})[id])]++;
  }
  const total = counts.unseen + counts.learning + counts.mastered;
  const fractions = {};
  for (const bucket of MASTERY_BUCKETS) {
    fractions[bucket] = total ? counts[bucket] / total : 0;
  }
  return { total, unseen: counts.unseen, learning: counts.learning,
           mastered: counts.mastered, fractions,
           masteredFraction: fractions.mastered,
           progress: total
             ? (counts.mastered + 0.5 * counts.learning) / total
             : 0 };
}
function filterByMastery(cards, stats, bucket) {
  if (!MASTERY_BUCKETS.includes(bucket)) return (cards || []).slice();
  return (cards || []).filter(
    (c) => masteryBucket((stats || {})[cardId(c)]) === bucket);
}
const MAX_FOLDERS = 50, MAX_FOLDER_DECKS = 100;
function cleanFolders(raw) {
  const folders = [], used = new Set();
  for (const entry of Array.isArray(raw) ? raw : []) {
    if (!entry || typeof entry !== "object" ||
        folders.length >= MAX_FOLDERS) continue;
    const name = String(entry.name || "").trim().slice(0, 60) ||
      "Folder";
    let id = String(entry.id || "").trim().slice(0, 64);
    if (!id || used.has(id)) {
      let n = 1;
      while (used.has("folder-" + n)) n++;
      id = "folder-" + n;
    }
    used.add(id);
    const decks = [];
    for (const key of entry.decks || []) {
      const k = String(key || "").trim();
      if (k && !decks.includes(k)) decks.push(k);
      if (decks.length >= MAX_FOLDER_DECKS) break;
    }
    folders.push({ id, name, decks });
  }
  return folders;
}
function createFolder(folders, name, deckKeys) {
  const cleaned = cleanFolders(folders);
  const used = new Set(cleaned.map((f) => f.id));
  let n = 1;
  while (used.has("folder-" + n)) n++;
  const folder = { id: "folder-" + n,
    name: String(name || "").trim().slice(0, 60) || "Folder",
    decks: [] };
  for (const key of deckKeys || []) {
    const k = String(key || "").trim();
    if (k && !folder.decks.includes(k)) folder.decks.push(k);
  }
  return { folders: cleaned.concat([folder]), folder };
}
function renameFolder(folders, folderId, name) {
  const cleaned = cleanFolders(folders);
  for (const folder of cleaned) {
    if (folder.id === folderId) {
      folder.name = String(name || "").trim().slice(0, 60) ||
        folder.name;
    }
  }
  return cleaned;
}
function deleteFolder(folders, folderId) {
  return cleanFolders(folders).filter((f) => f.id !== folderId);
}
function setFolderDecks(folders, folderId, deckKeys) {
  const cleaned = cleanFolders(folders);
  for (const folder of cleaned) {
    if (folder.id === folderId) {
      const decks = [];
      for (const key of deckKeys || []) {
        const k = String(key || "").trim();
        if (k && !decks.includes(k)) decks.push(k);
      }
      folder.decks = decks.slice(0, MAX_FOLDER_DECKS);
    }
  }
  return cleaned;
}
function toggleDeckInFolder(folders, folderId, deckKey) {
  const cleaned = cleanFolders(folders);
  const key = String(deckKey || "").trim();
  let member = false;
  for (const folder of cleaned) {
    if (folder.id === folderId && key) {
      const at = folder.decks.indexOf(key);
      if (at >= 0) folder.decks.splice(at, 1);
      else { folder.decks.push(key); member = true; }
    }
  }
  return { folders: cleaned, member };
}
function folderCards(folder, decks) {
  // Merged cards in folder order; the same card in two decks
  // appears once so merged practice records progress once and
  // every deck containing it shares that progress (stats are
  // keyed by card id).  Deck entries are {key, cards}.
  const index = new Map();
  for (const deck of decks || []) {
    if (deck && deck.key != null && !index.has(String(deck.key))) {
      index.set(String(deck.key), deck);
    }
  }
  const merged = [], seen = new Set();
  for (const key of (folder && folder.decks) || []) {
    const deck = index.get(String(key));
    for (const card of (deck && deck.cards) || []) {
      const id = cardId(card);
      if (!seen.has(id)) { seen.add(id); merged.push(card); }
    }
  }
  return merged;
}
function folderSummary(folder, decks, stats) {
  const keys = ((folder && folder.decks) || []).map(String);
  const present = new Set((decks || [])
    .filter((d) => d && d.key != null).map((d) => String(d.key)));
  const cards = folderCards(folder, decks);
  return { id: (folder && folder.id) || "",
           name: (folder && folder.name) || "Folder",
           deckCount: keys.filter((k) => present.has(k)).length,
           missing: keys.filter((k) => !present.has(k)).length,
           cards: cards.length,
           due: cards.filter(
             (c) => isDue((stats || {})[cardId(c)])).length,
           mastery: masterySummary(cards, stats) };
}
function folderSummaries(folders, decks, stats) {
  return cleanFolders(folders).map(
    (folder) => folderSummary(folder, decks, stats));
}
function decodeSeparator(value, kind) {
  const named = kind === "card" ? { newline: "\n" }
    : { tab: "\t", comma: "," };
  const text = String(value || "");
  if (text in named) return named[text];
  if (["tab", "comma", "newline"].includes(text)) {
    return { tab: "\t", comma: ",", newline: "\n" }[text];
  }
  return text.replace(/\\\\/g, "\u0000")
    .replace(/\\t/g, "\t").replace(/\\n/g, "\n")
    .replace(/\\r/g, "\r").replace(/\u0000/g, "\\");
}
function parseQuizletText(text, termSep = "tab", cardSep = "newline",
                          existing) {
  // Quizlet-style export: term/definition pairs.  Only the first
  // term separator splits a card, so definitions may contain
  // commas/tabs.  Duplicates/blanks skipped with warnings.
  const raw = stripBom(text || "").replace(/\r\n?/g, "\n");
  const term = decodeSeparator(termSep, "term");
  const card = decodeSeparator(cardSep, "card");
  if (!term || !card) {
    return { cards: [], warnings: ["separator must not be empty"] };
  }
  if (term === card) {
    return { cards: [],
             warnings: ["term and card separators must differ"] };
  }
  const seen = new Set((existing || [])
    .map((c) => normalizeQuestion(c.q)).filter(Boolean));
  const cards = [], warnings = [];
  raw.split(card).forEach((chunk, index) => {
    const number = index + 1;
    chunk = chunk.trim();
    if (!chunk) return;
    const at = chunk.indexOf(term);
    if (at < 0) {
      warnings.push(`card ${number}: skipped (no term separator)`);
      return;
    }
    let question = cleanImportField(chunk.slice(0, at));
    const answer = cleanImportField(chunk.slice(at + term.length));
    if (!question || !answer) {
      warnings.push(`card ${number}: skipped (empty ` +
        (!question ? "term" : "definition") + ")");
      return;
    }
    const inlineTags = [];
    for (const m of question.matchAll(/(?<!\S)#([A-Za-z0-9][\w\-/]*)/g)) {
      inlineTags.push(m[1].toLowerCase());
    }
    question = question.replace(/(?<!\S)#[A-Za-z0-9][\w\-/]*/g, "")
      .replace(/[ \t]{2,}/g, " ").trim();
    const key = normalizeQuestion(question);
    if (key && seen.has(key)) {
      warnings.push(`card ${number}: duplicate question skipped: ` +
        question.split("\n")[0].slice(0, 60));
      return;
    }
    if (key) seen.add(key);
    cards.push({ q: question, a: answer,
                 tags: [...new Set(inlineTags)].sort(), hint: "" });
  });
  return { cards, warnings };
}
function quizletPreview(text, termSep, cardSep, existing, limit = 5) {
  const { cards, warnings } = parseQuizletText(
    text, termSep, cardSep, existing);
  return { cards: cards.slice(0, Math.max(0, limit)),
           total: cards.length, warnings };
}
function detectQuizletSeparators(text) {
  const raw = stripBom(text || "").replace(/\r\n?/g, "\n");
  const lines = raw.split("\n").filter((l) => l.trim());
  if (lines.length) {
    const tabbed = lines.filter((l) => l.includes("\t")).length;
    if (tabbed >= Math.max(1, Math.floor(lines.length / 2))) {
      return { term: "tab", card: "newline" };
    }
    const commaed = lines.filter((l) => l.includes(",")).length;
    if (commaed >= Math.max(1, Math.floor(lines.length / 2))) {
      return { term: "comma", card: "newline" };
    }
  }
  if (raw.includes(";") && raw.includes("\t")) {
    return { term: "tab", card: ";" };
  }
  return { term: "tab", card: "newline" };
}



/* ---- v3.5.0 pure helpers: leech, heatmap/goal, import, browser,
   Markdown formatting, printable HTML (mirrors desktop rules) ---- */
const LEECH_WRONG = 4, LEECH_EASE = 1.6, DEFAULT_DAILY_GOAL = 20;
function isLeech(rec) {
  if (!rec || typeof rec !== "object") return false;
  if (safeNum(rec.wrong) >= LEECH_WRONG) return true;
  const reviews = safeNum(rec.right) + safeNum(rec.wrong);
  return reviews >= 3 && safeEase(rec.ease ?? 2.5) <= LEECH_EASE;
}
function cleanDailyGoal(value) {
  const goal = parseInt(value, 10);
  return Number.isFinite(goal)
    ? Math.max(1, Math.min(500, goal)) : DEFAULT_DAILY_GOAL;
}
function dailyGoalProgress(daily, goal, today = new Date()) {
  goal = cleanDailyGoal(goal);
  const done = dailyEntry(
    daily, today.toISOString().slice(0, 10)).reviewed;
  return { goal, today: done, remaining: Math.max(0, goal - done),
           ratio: Math.min(1, done / goal), reached: done >= goal };
}
function heatmapData(daily, weeks = 12, today = new Date()) {
  const out = [], days = Math.max(1, weeks) * 7;
  for (let offset = days - 1; offset >= 0; offset--) {
    const day = new Date(today);
    day.setDate(day.getDate() - offset);
    const key = day.toISOString().slice(0, 10);
    const entry = dailyEntry(daily, key);
    const reviewed = entry.reviewed;
    out.push({ date: key, reviewed, correct: entry.correct,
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
    (n, c) => n + safeNum((stats[cardId(c)] || {}).right), 0);
  const wrong = cards.reduce(
    (n, c) => n + safeNum((stats[cardId(c)] || {}).wrong), 0);
  const goalInfo = dailyGoalProgress(daily, goal, today);
  const week = [];
  for (let offset = 6; offset >= 0; offset--) {
    const day = new Date(today);
    day.setDate(day.getDate() - offset);
    const key = day.toISOString().slice(0, 10);
    const entry = dailyEntry(daily, key);
    week.push({ date: key, weekday: (day.getDay() + 6) % 7,
                reviewed: entry.reviewed,
                correct: entry.correct, isToday: offset === 0 });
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
  if (!rec || typeof rec !== "object") return null;
  const total = safeNum(rec.right) + safeNum(rec.wrong);
  return total ? safeNum(rec.right) / total : null;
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
  return stripBom(text)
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
  for (const line of stripBom(text).replace(/\r\n?/g, "\n").split("\n")) {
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
                     printableHtml, masteryLevel, learnQueue,
                     createLearnSession, matchBoard, createMatchGame,
                     LEARN_TARGET, LEARN_ROUND_SIZE, MATCH_PAIRS,
                     stripBom, normalizeTypedAnswer, editDistance,
                     checkTypedAnswer, spellHint, typedQueue,
                     createTypedSession, WRITE_ROUND_SIZE,
                     SPELL_ROUND_SIZE, BACKUP_KIND,
                     cleanTestKinds, cleanTestCount, testKindCounts,
                     buildTestPaper, createTestSession, blocksPool,
                     createBlocksGame, TEST_KINDS, BLOCKS_LIVES,
                     MASTERY_BUCKETS, masteryBucket, masterySummary,
                     filterByMastery, cleanFolders, createFolder,
                     renameFolder, deleteFolder, setFolderDecks,
                     toggleDeckInFolder, folderCards, folderSummary,
                     folderSummaries, decodeSeparator,
                     parseQuizletText, quizletPreview,
                     detectQuizletSeparators,
                     PRACTICE_SCOPES, cleanScope, starredCards,
                     starredSummary, practiceScopeCards,
                     OFFLINE_SHELL, safeNum, cleanStats, cleanDaily,
                     dailyEntry };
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
      learnMode: "學習模式", matchMode: "配對遊戲",
      learnBar: "學習模式 · 已掌握 {m}/{n} · 答對升級、答錯重來",
      learnLevel: "這張 Lv.{level}/{target}",
      learnReverse: "答案（選出題目）",
      learnNo: "牌組卡片太少，無法開始學習模式",
      learnDone: "學習完成！掌握 {m}/{n} · 答對率 {acc} · 用時 {time}",
      learnAgain: "再學一輪",
      matchRestart: "重玩",
      matchStatus: "⏱ {time} · 已配對 {m}/{n} · 失誤 {x}",
      matchNo: "可配對的卡片太少（至少 2 對短題目/答案）",
      matchDone: "🎉 配對完成！用時 {time} · 失誤 {x} 次",
      matchBest: "最佳成績 {time}",
      matchRecord: "🏆 新紀錄！",
      writeMode: "書寫模式", spellMode: "拼字模式",
      writeBar: "書寫模式 · 已完成 {m}/{n} · 看題目打字作答",
      spellBar: "拼字模式 · 已完成 {m}/{n} · 聽發音拼出答案",
      writeChip: "✍️ 打出答案", spellChip: "🔊 聽發音，拼出答案",
      typedPh: "輸入答案…", spellPh: "拼寫聽到的單字…",
      typedCheck: "核對", typedCopyCheck: "打對一次",
      typedEmpty: "先輸入答案再核對",
      typedCorrect: "✓ 答對了！",
      typedNear: "差一點點！拼字接近了，再試一次",
      typedWrong: "✗ 正確答案：{a}\n請照著打對一次",
      typedCopyWrong: "還沒打對，照著正確答案再打一次：{a}",
      spellWrong: "✗ 再聽一次，提示多一個字母",
      spellCopy: "字母都提示完了，請照著打對一次：{a}",
      writeNo: "沒有適合書寫的卡片（答案太長或只有圖片）",
      spellNo: "沒有適合拼字的卡片（答案太長或只有圖片）",
      writeDone: "書寫完成！完成 {m}/{n} · 一次答對率 {acc} · 用時 {time}",
      spellDone: "拼字完成！完成 {m}/{n} · 一次答對率 {acc} · 用時 {time}",
      writeAgain: "再寫一輪", spellAgain: "再拼一輪",
      spellReplay: "🔊 重播",
      testMode: "測驗", blocksMode: "方塊遊戲",
      testTitle: "測驗產生器", testCount: "題數",
      testKinds: "題型（可複選）",
      testKindChoice: "選擇題", testKindTruefalse: "是非題",
      testKindMatching: "配對題", testKindWritten: "書寫題",
      testStart: "開始測驗", testNoneKind: "至少選一種題型",
      testNo: "沒有適合出題的卡片（太少、太長或只有圖片）",
      testBar: "測驗 · 第 {i}/{n} 題 · 已答對 {c}",
      testChipChoice: "選擇題 — 選出正確答案",
      testChipTruefalse: "是非題 — 這組題目與答案配對正確嗎？",
      testChipMatching: "配對題 — 選出屬於這題的答案",
      testChipWritten: "書寫題 — 打出答案",
      testStatement: "配對答案：{a}",
      testTrue: "正確", testFalse: "錯誤",
      testDoneTitle: "測驗成績單",
      testScore: "分數 {score} · 答對 {c}/{n}（{acc}）· 用時 {time}",
      testKindLine: "{kind} {c}/{n}",
      testYour: "你的答案：{a}", testCorrectAnswer: "正確答案：{a}",
      testReviewMissed: "複習錯題", testAgain: "再測一次",
      testNoMissed: "全部答對，沒有錯題 🎉",
      blocksStatus: "分數 {score} · 生命 {lives} · Lv.{level} · 已消除 {cleared}",
      blocksBest: "最佳成績 {score}", blocksRecord: "🏆 新紀錄！",
      blocksNo: "沒有適合方塊遊戲的卡片（答案太長或只有圖片）",
      blocksPh: "打出答案…", blocksSubmit: "消除",
      blocksCleared: "✓ 消除！+{points}",
      blocksNear: "差一點點！拼字接近了",
      blocksWrong: "✗ 不對，再想想",
      blocksLanded: "💥 方塊落地！正確答案：{a}",
      blocksGameOver: "遊戲結束！分數 {score} · 消除 {cleared} · Lv.{level}",
      blocksHint: "方塊落地前打出答案消除它，速度會越來越快。",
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
      deleteAction: "刪除",
      deleteManyConfirm: "確定刪除選取的 {n} 張卡？此動作無法復原。",
      cardSaved: "✓ 卡片已更新", cardDeleted: "✓ 卡片已刪除",
      cardsDeleted: "✓ 已刪除 {n} 張卡",
      importCsv: "匯入 CSV", printExport: "列印 HTML",
      importNone: "⚠ 沒有可匯入的卡片：請確認 CSV/TSV 有題目與答案兩欄（重複或空白列已跳過）",
      sortDue: "排序：到期", sortAccuracy: "排序：正確率",
      sortAdded: "排序：新增", sortQuestion: "排序：題目",
      bulkFavorite: "批量收藏", bulkDelete: "批量刪除",
      bulkTag: "加標籤", bulkTagHint: "標籤（空格分隔）",
      bulkDone: "✓ 已處理 {n} 張卡", hintPh: "提示 Hint（可留空）",
      folders: "資料夾", foldersTitle: "資料夾",
      folderNew: "新增資料夾", folderNamePh: "資料夾名稱",
      folderPractice: "用整個資料夾練習", folderEdit: "編輯",
      folderEditTitle: "編輯資料夾", folderDelete: "刪除",
      folderSave: "儲存資料夾",
      folderMeta: "{decks} 個牌組 · {cards} 張 · 到期 {due}",
      folderEmpty: "還沒有資料夾。建立一個，把多個牌組歸在一起，一鍵合併練習。",
      folderNoDecks: "這個資料夾還沒有牌組，先編輯加入牌組。",
      folderSaved: "✓ 資料夾已儲存",
      folderDeleted: "✓ 資料夾已刪除（牌組與進度保留）",
      folderStarted: "📁 資料夾「{name}」· {cards} 張合併練習",
      folderPickDecks: "勾選要放入這個資料夾的牌組",
      folderReadonly: "資料夾合併練習中：先切回單一牌組再編輯卡片",
      masteryAll: "全部掌握度", masteryUnseen: "未學",
      masteryLearning: "學習中", masteryMastered: "已掌握",
      masteryLine: "未學 {unseen} · 學習中 {learning} · 已掌握 {mastered}（{percent}%）",
      importQuizlet: "匯入 Quizlet", quizletTitle: "匯入 Quizlet 格式",
      quizletHint: "貼上 Quizlet 匯出的文字（或選檔案），選分隔方式，先預覽再匯入成新牌組。",
      quizletPastePh: "貼上詞彙與定義…", quizletFile: "選檔案",
      quizletNamePh: "新牌組名稱",
      quizletTermSep: "詞彙／定義分隔", quizletCardSep: "卡片分隔",
      sepTab: "Tab", sepComma: "逗號", sepNewline: "換行",
      sepCustom: "自訂", sepCustomPh: "自訂分隔符（可用 \\t \\n）",
      quizletPreview: "預覽：可匯入 {n} 張",
      quizletPreviewEmpty: "預覽：還沒有可匯入的卡片，檢查分隔方式。",
      quizletConfirm: "匯入 {n} 張",
      quizletNone: "⚠ 沒有可匯入的卡片，請檢查分隔方式（重複或空白已跳過）",
      quizletDone: "✓ 已匯入 {n} 張卡到「{name}」",
      modesTitle: "練習模式", modesCurrent: "目前：{mode}",
      modesScopeHint: "目前範圍會套用到所有模式；選「★ 收藏」就只練星號卡。",
      starredPractice: "星號專練",
      starredCount: "只練星號卡 · {n} 張",
      starredEmpty: "還沒有星號卡，先點 ☆ 收藏幾張再來專練。",
      starredStarted: "★ 星號專練 · {n} 張（所有模式都只出星號卡）",
      scopeEmpty: "這個範圍沒有卡片，換個範圍試試。",
      offlineReady: "✓ 已可離線使用",
      offlineNow: "目前離線 — 已快取的內容照常可用",
      onlineBack: "✓ 已回到線上",
      updateReady: "有新版本可用，重新開啟 App 就會更新" },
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
      learnMode: "Learn", matchMode: "Match",
      learnBar: "Learn · mastered {m}/{n} · correct levels up, wrong restarts",
      learnLevel: "This card Lv.{level}/{target}",
      learnReverse: "Answer (pick the question)",
      learnNo: "Too few cards to start Learn",
      learnDone: "Learn complete! Mastered {m}/{n} · accuracy {acc} · {time}",
      learnAgain: "Learn again",
      matchRestart: "Restart",
      matchStatus: "⏱ {time} · matched {m}/{n} · mistakes {x}",
      matchNo: "Too few pairable cards (need 2+ short Q/A pairs)",
      matchDone: "🎉 Matched! Time {time} · {x} mistakes",
      matchBest: "Best {time}",
      matchRecord: "🏆 New record!",
      writeMode: "Write", spellMode: "Spell",
      writeBar: "Write · done {m}/{n} · type the answer",
      spellBar: "Spell · done {m}/{n} · listen and spell it",
      writeChip: "✍️ Type the answer",
      spellChip: "🔊 Listen, then spell it",
      typedPh: "Type your answer…", spellPh: "Spell what you hear…",
      typedCheck: "Check", typedCopyCheck: "Type it right",
      typedEmpty: "Type an answer first",
      typedCorrect: "✓ Correct!",
      typedNear: "Almost! The spelling is close — try again",
      typedWrong: "✗ Correct answer: {a}\nType it correctly once",
      typedCopyWrong: "Not quite — type it exactly: {a}",
      spellWrong: "✗ Listen again — one more letter revealed",
      spellCopy: "All letters revealed — type it correctly: {a}",
      writeNo: "No cards suit Write (answers too long or photo-only)",
      spellNo: "No cards suit Spell (answers too long or photo-only)",
      writeDone: "Write complete! {m}/{n} done · first-try {acc} · {time}",
      spellDone: "Spell complete! {m}/{n} done · first-try {acc} · {time}",
      writeAgain: "Write again", spellAgain: "Spell again",
      spellReplay: "🔊 Replay",
      testMode: "Test", blocksMode: "Blocks",
      testTitle: "Test generator", testCount: "Questions",
      testKinds: "Question types (pick any)",
      testKindChoice: "Multiple choice",
      testKindTruefalse: "True / false",
      testKindMatching: "Matching", testKindWritten: "Written",
      testStart: "Start test",
      testNoneKind: "Pick at least one question type",
      testNo: "No cards suit a test (too few, too long or photo-only)",
      testBar: "Test · Q {i}/{n} · {c} correct",
      testChipChoice: "Multiple choice — pick the right answer",
      testChipTruefalse: "True / false — is this pairing correct?",
      testChipMatching: "Matching — pick this question's answer",
      testChipWritten: "Written — type the answer",
      testStatement: "Paired answer: {a}",
      testTrue: "True", testFalse: "False",
      testDoneTitle: "Test report",
      testScore: "Score {score} · {c}/{n} correct ({acc}) · {time}",
      testKindLine: "{kind} {c}/{n}",
      testYour: "Your answer: {a}",
      testCorrectAnswer: "Correct answer: {a}",
      testReviewMissed: "Review missed", testAgain: "Test again",
      testNoMissed: "All correct — no missed cards 🎉",
      blocksStatus: "Score {score} · Lives {lives} · Lv.{level} · Cleared {cleared}",
      blocksBest: "Best {score}", blocksRecord: "🏆 New record!",
      blocksNo: "No cards suit Blocks (answers too long or photo-only)",
      blocksPh: "Type the answer…", blocksSubmit: "Clear it",
      blocksCleared: "✓ Cleared! +{points}",
      blocksNear: "Almost! The spelling is close",
      blocksWrong: "✗ Not quite — think again",
      blocksLanded: "💥 It landed! Correct answer: {a}",
      blocksGameOver: "Game over! Score {score} · cleared {cleared} · Lv.{level}",
      blocksHint: "Type the answer before the block lands — it keeps speeding up.",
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
      deleteAction: "Delete",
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
      bulkDone: "✓ {n} cards updated", hintPh: "Hint (optional)",
      folders: "Folders", foldersTitle: "Folders",
      folderNew: "New folder", folderNamePh: "Folder name",
      folderPractice: "Practice whole folder", folderEdit: "Edit",
      folderEditTitle: "Edit folder", folderDelete: "Delete",
      folderSave: "Save folder",
      folderMeta: "{decks} decks · {cards} cards · {due} due",
      folderEmpty: "No folders yet. Create one to group decks and practise them together in one tap.",
      folderNoDecks: "This folder has no decks yet — edit it to add some.",
      folderSaved: "✓ Folder saved",
      folderDeleted: "✓ Folder deleted (decks and progress kept)",
      folderStarted: "📁 Folder \u201c{name}\u201d · {cards} cards merged",
      folderPickDecks: "Tick the decks that belong in this folder",
      folderReadonly: "Folder practice: switch back to one deck to edit cards",
      masteryAll: "All mastery", masteryUnseen: "Unseen",
      masteryLearning: "Learning", masteryMastered: "Mastered",
      masteryLine: "Unseen {unseen} · Learning {learning} · Mastered {mastered} ({percent}%)",
      importQuizlet: "Import Quizlet",
      quizletTitle: "Import Quizlet format",
      quizletHint: "Paste a Quizlet export (or pick a file), choose the separators, preview, then import as a new deck.",
      quizletPastePh: "Paste terms and definitions…",
      quizletFile: "Pick file", quizletNamePh: "New deck name",
      quizletTermSep: "Term / definition separator",
      quizletCardSep: "Card separator",
      sepTab: "Tab", sepComma: "Comma", sepNewline: "New line",
      sepCustom: "Custom", sepCustomPh: "Custom separator (\\t \\n ok)",
      quizletPreview: "Preview: {n} cards ready",
      quizletPreviewEmpty: "Preview: no importable cards yet — check the separators.",
      quizletConfirm: "Import {n} cards",
      quizletNone: "⚠ No importable cards — check the separators (duplicates/blanks skipped)",
      quizletDone: "✓ Imported {n} cards into \u201c{name}\u201d",
      modesTitle: "Practice modes",
      modesCurrent: "Now: {mode}",
      modesScopeHint: "The current scope applies to every mode; pick \u2605 Starred to practise starred cards only.",
      starredPractice: "Starred only",
      starredCount: "Starred cards only \u00b7 {n}",
      starredEmpty: "No starred cards yet \u2014 tap \u2606 to star a few first.",
      starredStarted: "\u2605 Starred only \u00b7 {n} cards (every mode uses starred cards)",
      scopeEmpty: "No cards in this scope \u2014 try another scope.",
      offlineReady: "\u2713 Ready to use offline",
      offlineNow: "You are offline \u2014 cached content still works",
      onlineBack: "\u2713 Back online",
      updateReady: "A new version is ready \u2014 reopen the app to update" },
  };
  function ensureDeckIds(st) {
    const used = new Set();
    for (const deck of st.decks || []) {
      if (deck.id && !used.has(deck.id)) used.add(deck.id);
      else deck.id = null;
    }
    let n = 1;
    for (const deck of st.decks || []) {
      if (!deck.id) {
        while (used.has("deck-" + n)) n++;
        deck.id = "deck-" + n;
        used.add(deck.id);
      }
    }
  }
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
  // v3.5.8: folders live in state; decks gain a stable id so
  // folder membership survives renames/reordering.  Old state
  // without either loads unchanged.
  state.folders = cleanFolders(state.folders);
  state.mode = cleanScope(state.mode);  // v3.5.9: heal bad scopes
  ensureDeckIds(state);
  state.stats = cleanStats(state.stats);  // v3.6.0 heal junk
  state.dailyGoal = cleanDailyGoal(state.dailyGoal);
  state.daily = cleanDaily(state.daily);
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
  let practiceKind = "normal";  // normal | mc | exam | learn
  let mcCurrent = null, mcAnswered = false, mcFeedback = "";
  let exam = null, examTimer = null, pendingBackup = null;
  let learn = null, learnQuestion = null;  // v3.5.5 Learn round
  let match = null, matchTimer = null;     // v3.5.5 Match game
  let typed = null, typedFeedback = "", typedFeedbackKind = "";
  let typedBusy = false;                   // v3.5.6 Write/Spell
  let test = null, testFeedback = "", testFeedbackKind = "";
  let testBusy = false, testDisplayItem = null;  // v3.5.7 Test
  let testConfig = { count: TEST_DEFAULT_COUNT,
                     kinds: TEST_KINDS.slice() };
  let testKindsPicked = new Set(TEST_KINDS);
  let blocks = null, blocksTimer = null;   // v3.5.7 Blocks
  let folderPractice = null;  // v3.5.8 merged folder session
  let blocksLastTick = 0;

  const t = (k, vars) => {
    let s = (STR[state.lang] || STR.zh)[k] || k;
    for (const [name, v] of Object.entries(vars || {})) {
      s = s.replace("{" + name + "}", v);
    }
    return s;
  };
  const testKindKey = (kind) =>
    "testKind" + kind[0].toUpperCase() + kind.slice(1);
  const testChipKey = (kind) =>
    "testChip" + kind[0].toUpperCase() + kind.slice(1);
  let lastSavedJson = null;
  function save() {
    ensureDeckIds(state);
    state.folders = cleanFolders(state.folders);
    // During merged folder practice state.cards is the union of
    // several decks — never write it back into a single deck.
    // Progress still persists: stats are keyed by card id.
    if (!folderPractice && state.decks &&
        state.decks[state.activeDeck]) {
      state.decks[state.activeDeck].cards = state.cards;
    }
    // v3.6.0 perf: render() calls save() on every interaction and
    // photo decks make state megabytes — serialize once (was
    // twice) and skip the localStorage write when nothing changed.
    const json = JSON.stringify(state);
    if (json !== lastSavedJson) {
      try {
        localStorage.setItem(KEY, json);
        lastSavedJson = json;
      } catch (e) { toast("⚠ localStorage full / 儲存空間不足"); }
    }
    const mb = (json.length / 1048576).toFixed(2);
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
    // v3.6.0 perf: one pass, cardId hashed once per card
    // (was three passes / three hashes per render).
    let right = 0, wrong = 0, due = 0;
    for (const c of state.cards) {
      const rec = state.stats[cardId(c)] || {};
      right += safeNum(rec.right);
      wrong += safeNum(rec.wrong);
      if (isDue(rec)) due++;
    }
    $("m-due").textContent = due;
    $("m-total").textContent = state.cards.length;
    $("m-acc").textContent =
      (right + wrong) ? Math.round(100 * right / (right + wrong)) + "%" : "—";
    $("m-streak").textContent = streakDays(state.daily) + " " + t("days");
  }
  // v3.5.9: one scope for every mode.  practiceCards() is the
  // starred/due/missed/... subset; distractor pools still use the
  // whole deck so a single starred card can start Learn/MC/Test.
  function practiceCards() {
    return practiceScopeCards(state.cards, state.stats, state.mode);
  }
  function scopeEmptyToast() {
    toast(t(state.mode === "favorites"
      ? "starredEmpty" : "scopeEmpty"));
  }
  function resetAgain() {
    // finish*() installs a mode-specific "again" handler; leaving
    // mid-flow must not let it hijack the next normal session.
    const again = $("again");
    again.onclick = null;
    again.textContent = t("again");
  }
  function openModeSheet() {
    refreshModeSheet();
    $("mode-sheet").hidden = false;
    requestAnimationFrame(() =>
      $("mode-sheet").classList.add("show"));
  }
  function closeModeSheet() {
    const sheet = $("mode-sheet");
    sheet.classList.remove("show");
    setTimeout(() => { sheet.hidden = true; }, 220);
  }
  function refreshModeSheet() {
    const summary = starredSummary(state.cards, state.stats);
    $("starred-count").textContent =
      t("starredCount", { n: summary.starred });
    $("starred-practice").classList.toggle(
      "on", state.mode === "favorites");
    const kindKeys = { mc: "mcMode", exam: "examMode",
      learn: "learnMode", write: "writeMode", spell: "spellMode",
      test: "testMode" };
    const scopeKeys = { all: "all", due: "dueM",
      missed: "missed", favorites: "fav", leeches: "leeches" };
    const label = t(kindKeys[practiceKind] ||
                    scopeKeys[cleanScope(state.mode)]);
    $("modes-open-current").textContent =
      t("modesCurrent", { mode: label });
  }
  function start(jumpTo, keepKind) {
    resetAgain();
    if (!keepKind) {
      practiceKind = "normal";
      exam = null;
      learn = null; learnQuestion = null;
      typed = null; typedFeedback = ""; typedBusy = false;
      test = null; testFeedback = ""; testBusy = false;
      testDisplayItem = null;
      $("learn-bar").hidden = true;
      $("typed-bar").hidden = true;
      $("test-bar").hidden = true;
      if (examTimer) { clearInterval(examTimer); examTimer = null; }
    }
    mcCurrent = null; mcAnswered = false; mcFeedback = "";
    queue = practiceCards();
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
  // Static shell nodes never change identity; cache the lists
  // instead of re-querying the DOM on every render (v3.6.0).
  const I18N_NODES = document.querySelectorAll("[data-i18n]");
  const SCOPE_NODES = document.querySelectorAll(".mode.scope");
  const GRADE_NODES = document.querySelectorAll(".grade");
  function render() {
    dashboard();
    if (!$("stats-page").hidden) renderStats();
    I18N_NODES.forEach((el) => {
      el.textContent = t(el.dataset.i18n);
    });
    $("search").placeholder = t("search");
    SCOPE_NODES.forEach((b) =>
      b.classList.toggle("on", b.dataset.mode === state.mode));
    refreshModeSheet();
    $("shuffle").classList.toggle("on", !!state.shuffle);
    $("lang").textContent = state.lang === "zh" ? "English" : "繁體中文";
    $("theme").textContent =
      t(state.theme === "night" ? "themeNight" : "themeLight");
    const card = current();
    const finished = !card && queue.length > 0;
    $("empty").hidden = !!card || finished;
    $("empty").textContent = t(state.mode === "favorites"
      ? "starredEmpty" : "empty");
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
      const learnQ = practiceKind === "learn" && learnQuestion &&
        cardId(learnQuestion.card) === cardId(card) ? learnQuestion : null;
      const pips = learnQ
        ? `<div><span class="learn-chip">${t("learnLevel",
            { level: learnQ.level, target: LEARN_TARGET })}` +
          `<span class="learn-pips">` +
          Array.from({ length: LEARN_TARGET }, (_, i) =>
            `<span class="learn-pip${i < learnQ.level ? " on" : ""}"></span>`
          ).join("") + `</span></span></div>` : "";
      const typedChip = typed &&
        (practiceKind === "write" || practiceKind === "spell")
        ? `<div><span class="typed-chip">${t(
            practiceKind === "spell" ? "spellChip" : "writeChip")}` +
          `</span></div>` : "";
      const testItem = test && practiceKind === "test"
        ? (testBusy && testDisplayItem ? testDisplayItem
           : test.current) : null;
      const testChip = testItem
        ? `<div><span class="typed-chip test-chip">${esc(
            t(testChipKey(testItem.kind)))}</span></div>` +
          (testItem.kind === "truefalse"
            ? `<div class="test-statement">${esc(
                t("testStatement", { a: testItem.statement }))}</div>`
            : "") : "";
      $("card").innerHTML =
        `<div class="label">${learnQ && learnQ.reverse
          ? t("learnReverse") : t("question")}</div>` +
        `<div class="q">${renderRich(learnQ ? learnQ.prompt : card.q)}</div>` +
        pips + typedChip + testChip +
        (card.tags.length
          ? `<div class="tags">${card.tags.map((x) => "#" + esc(x.toUpperCase())).join("  ")}</div>` : "") +
        (isLeech(rec) ? `<div><span class="leech">${t("leechBadge")}</span></div>` : "") +
        (hintShown && !revealed
          ? `<div class="label answer-label">${t("hint")}</div>` +
            `<div class="hint-text">${renderRich(hintFor(card, state.lang))}</div>` : "") +
        (revealed
          ? `<div class="label answer-label">${t("answer")}</div>` +
            `<div class="a">${renderRich(card.a)}</div>` : "");
      GRADE_NODES.forEach((b, i) => {
        b.textContent = t("grades")[i];
        b.disabled = !revealed;
      });
    }
    const total = queue.length;
    if (practiceKind === "learn" && learn) {
      $("bar-fill").style.width = (100 * learn.progress) + "%";
      $("progress").textContent =
        learn.masteredCount + " / " + learn.total;
      const rep = learn.report();
      $("session-acc").textContent = rep.attempts
        ? Math.round(100 * rep.accuracy) + "%" : "";
      $("learn-bar").hidden = false;
      $("learn-bar").textContent = t("learnBar",
        { m: learn.masteredCount, n: learn.total });
    } else if (test && practiceKind === "test") {
      $("bar-fill").style.width = (100 * test.progress) + "%";
      const at = Math.min(
        test.answered + (testBusy ? 0 : 1), test.total);
      $("progress").textContent =
        Math.max(1, at) + " / " + test.total;
      $("session-acc").textContent = test.answered
        ? Math.round(100 * test.correctCount / test.answered) + "%"
        : "";
      $("test-bar").hidden = false;
      $("test-bar").textContent = t("testBar", {
        i: Math.max(1, at), n: test.total, c: test.correctCount });
    } else if (typed && (practiceKind === "write" ||
                         practiceKind === "spell")) {
      $("bar-fill").style.width = (100 * typed.progress) + "%";
      $("progress").textContent = typed.completed + " / " + typed.total;
      const rep2 = typed.report();
      $("session-acc").textContent = rep2.attempts
        ? Math.round(100 * rep2.accuracy) + "%" : "";
      $("typed-bar").hidden = false;
      $("typed-bar").textContent = t(
        practiceKind === "spell" ? "spellBar" : "writeBar",
        { m: typed.completed, n: typed.total });
    } else {
      $("bar-fill").style.width =
        (total ? 100 * Math.min(index, total) / total : 0) + "%";
      $("progress").textContent = total
        ? t("progress", { i: Math.min(index + 1, total), n: total }) : "";
      $("session-acc").textContent =
        reviewed ? Math.round(100 * correct / reviewed) + "%" : "";
    }
    renderDecks();
    renderMc();
    $("mc-mode").classList.toggle("on", practiceKind === "mc");
    $("exam-mode").classList.toggle("on", practiceKind === "exam");
    $("learn-mode").classList.toggle("on", practiceKind === "learn");
    $("write-mode").classList.toggle("on", practiceKind === "write");
    $("spell-mode").classList.toggle("on", practiceKind === "spell");
    $("test-mode").classList.toggle("on", practiceKind === "test");
    renderTyped();
    if (practiceKind === "learn" || practiceKind === "test") {
      // Options/typing are the answer path: no hint/skip bypass.
      $("hint").disabled = true;
      $("next").disabled = true;
      $("speak-a").disabled = true;
    } else {
      $("next").disabled = false;
    }
    $("speak-q").disabled = !card;
    $("speak-a").disabled = !card || !revealed;
    if (practiceKind !== "normal" && mcCurrent) {
      $("reveal").hidden = true;
      GRADE_NODES.forEach((b) => b.disabled = true);
    }
    if (typed && (practiceKind === "write" ||
                  practiceKind === "spell")) {
      // Typing is the answer path: no reveal/grade/hint/skip bypass.
      $("reveal").hidden = true;
      $("grades").hidden = true;
      $("hint-next").hidden = true;
    }
    if (test && practiceKind === "test") {
      $("reveal").hidden = true;
      $("grades").hidden = true;
      $("hint-next").hidden = true;
    }
    save();
  }
  function grade(g) {
    const card = current();
    if (practiceKind === "test") return;  // test grades itself
    if (!card || !revealed) return;
    if (exam) exam.results[cardId(card)] = g >= 3;
    const id = cardId(card);
    let rec = state.stats[id];
    if (!rec || typeof rec !== "object") {
      rec = state.stats[id] = {};
    }
    if (rec.favorite) { /* keep star across reviews */ }
    sm2Update(rec, g);
    const day = new Date().toISOString().slice(0, 10);
    const entry = dailyEntry(state.daily, day);
    state.daily[day] = entry;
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
  function masteryLine(mastery) {
    return t("masteryLine", { unseen: mastery.unseen,
      learning: mastery.learning, mastered: mastery.mastered,
      percent: Math.round(100 * mastery.progress) });
  }
  function masteryBarHtml(mastery) {
    const f = mastery.fractions;
    return `<span class="mastery-bar" aria-hidden="true">` +
      `<i class="mb-learning" style="width:${(100 * f.learning).toFixed(1)}%"></i>` +
      `<i class="mb-mastered" style="width:${(100 * f.mastered).toFixed(1)}%"></i>` +
      `</span>`;
  }
  function deckEntries() {
    ensureDeckIds(state);
    return state.decks.map((d) => ({ key: d.id, name: d.name,
                                     cards: d.cards }));
  }
  function renderDecks() {
    // v3.5.1: custom in-app deck sheet — no native <select> popup.
    const active = state.decks[state.activeDeck];
    if (folderPractice) {
      $("deck-name").textContent =
        "📁 " + folderPractice.name + ` (${state.cards.length})`;
      $("deck-meta").textContent = masteryLine(
        masterySummary(state.cards, state.stats));
    } else {
      $("deck-name").textContent =
        (active.favorite ? "★ " : "") + active.name +
        ` (${active.cards.length})`;
      const sum = deckSummary(active, state.stats);
      $("deck-meta").textContent =
        t("deckMeta", { cards: sum.cards, due: sum.due });
    }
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
        (i === state.activeDeck && !folderPractice
          ? ` · ${esc(t("deckCurrent"))}` : "") + "</span>" +
        `<span class="deck-item-meta">${esc(
          masteryLine(dsum.mastery))}</span>` +
        masteryBarHtml(dsum.mastery);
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
    if (!folderPractice) {
      state.decks[state.activeDeck].cards = state.cards;
    }
    folderPractice = null;
    state.activeDeck = i;
    state.cards = state.decks[i].cards;
    state.mode = "all";
    start();
  }
  // ---- v3.5.8 folders ----
  let editingFolderId = null;
  function renderFolders() {
    ensureDeckIds(state);
    $("folder-name").placeholder = t("folderNamePh");
    const list = $("folder-list");
    list.innerHTML = "";
    const summaries = folderSummaries(
      state.folders, deckEntries(), state.stats);
    if (!summaries.length) {
      const empty = document.createElement("p");
      empty.className = "folder-empty";
      empty.textContent = t("folderEmpty");
      list.appendChild(empty);
    }
    summaries.forEach((summary, index) => {
      const folder = state.folders[index];
      const item = document.createElement("div");
      item.className = "folder-item";
      const head = document.createElement("div");
      head.className = "folder-item-head";
      head.innerHTML =
        `<span class="deck-item-name">📁 ${esc(folder.name)}</span>` +
        `<span class="deck-item-meta">${esc(t("folderMeta", {
          decks: summary.deckCount, cards: summary.cards,
          due: summary.due }))}</span>` +
        `<span class="deck-item-meta">${esc(
          masteryLine(summary.mastery))}</span>` +
        masteryBarHtml(summary.mastery);
      const actions = document.createElement("div");
      actions.className = "folder-actions";
      const practice = document.createElement("button");
      practice.className = "pill black";
      practice.textContent = t("folderPractice");
      practice.addEventListener("click", () =>
        practiceFolder(folder));
      const edit = document.createElement("button");
      edit.className = "pill ghost";
      edit.textContent = t("folderEdit");
      edit.addEventListener("click", () =>
        openFolderEdit(folder.id));
      const del = document.createElement("button");
      del.className = "pill ghost";
      del.textContent = t("folderDelete");
      del.addEventListener("click", () => {
        state.folders = deleteFolder(state.folders, folder.id);
        if (folderPractice && folderPractice.id === folder.id) {
          folderPractice = null;
          state.cards = state.decks[state.activeDeck].cards;
          start();
        }
        save(); renderFolders(); renderDecks();
        toast(t("folderDeleted"));
      });
      actions.append(practice, edit, del);
      item.append(head, actions);
      list.appendChild(item);
    });
  }
  function openFolders() {
    renderFolders();
    $("folder-sheet").hidden = false;
    requestAnimationFrame(() =>
      $("folder-sheet").classList.add("show"));
  }
  function closeFolders() {
    const sheet = $("folder-sheet");
    sheet.classList.remove("show");
    setTimeout(() => { sheet.hidden = true; }, 220);
  }
  function practiceFolder(folder) {
    // One tap: merged practice over the whole folder.  Stats are
    // keyed by card id, so grading writes progress back to every
    // deck containing the card; deck card lists are not touched.
    const merged = folderCards(folder, deckEntries());
    if (!merged.length) { toast(t("folderNoDecks")); return; }
    folderPractice = folder;
    state.cards = merged;
    state.mode = "all";
    closeFolders();
    closeDeckSheet();
    start();
    toast(t("folderStarted",
            { name: folder.name, cards: merged.length }));
  }
  function openFolderEdit(folderId) {
    const folder = state.folders.find((f) => f.id === folderId);
    if (!folder) return;
    editingFolderId = folderId;
    ensureDeckIds(state);
    $("folder-edit-name").value = folder.name;
    $("folder-edit-name").placeholder = t("folderNamePh");
    const members = new Set(folder.decks);
    const list = $("folder-edit-list");
    list.innerHTML = "";
    for (const deck of state.decks) {
      const sum = deckSummary(deck, state.stats);
      const row = document.createElement("button");
      row.className = "folder-deck-row" +
        (members.has(deck.id) ? " on" : "");
      row.dataset.deckId = deck.id;
      row.innerHTML =
        `<span class="folder-check">${members.has(deck.id)
          ? "✓" : "○"}</span>` +
        `<span class="folder-deck-main">` +
        `<span class="deck-item-name">${esc(deck.name)}</span>` +
        `<span class="deck-item-meta">${esc(t("deckMeta", {
          cards: sum.cards, due: sum.due }))} · ${esc(
          masteryLine(sum.mastery))}</span>` +
        masteryBarHtml(sum.mastery) + "</span>";
      row.addEventListener("click", () => {
        const on = row.classList.toggle("on");
        row.querySelector(".folder-check").textContent =
          on ? "✓" : "○";
      });
      list.appendChild(row);
    }
    $("folder-edit-sheet").hidden = false;
    requestAnimationFrame(() =>
      $("folder-edit-sheet").classList.add("show"));
  }
  function closeFolderEdit() {
    const sheet = $("folder-edit-sheet");
    sheet.classList.remove("show");
    setTimeout(() => { sheet.hidden = true; }, 220);
    editingFolderId = null;
  }
  // ---- v3.5.8 Quizlet import ----
  let quizletSep = { term: "tab", card: "newline" };
  function quizletSeparators() {
    return {
      term: quizletSep.term === "custom"
        ? $("quizlet-term-custom").value : quizletSep.term,
      card: quizletSep.card === "custom"
        ? $("quizlet-card-custom").value : quizletSep.card,
    };
  }
  function refreshQuizletPreview() {
    document.querySelectorAll("[data-term-sep]").forEach((b) =>
      b.classList.toggle("on",
        b.dataset.termSep === quizletSep.term));
    document.querySelectorAll("[data-card-sep]").forEach((b) =>
      b.classList.toggle("on",
        b.dataset.cardSep === quizletSep.card));
    const sep = quizletSeparators();
    const preview = quizletPreview(
      $("quizlet-text").value, sep.term, sep.card, state.cards);
    $("quizlet-preview-label").textContent = preview.total
      ? t("quizletPreview", { n: preview.total })
      : t("quizletPreviewEmpty");
    const box = $("quizlet-preview");
    box.innerHTML = "";
    for (const card of preview.cards) {
      const row = document.createElement("div");
      row.className = "quizlet-preview-item";
      row.textContent = card.q + "  →  " + card.a;
      box.appendChild(row);
    }
    if (preview.warnings.length) {
      const warn = document.createElement("div");
      warn.className = "quizlet-preview-warn";
      warn.textContent = "⚠ " + preview.warnings[0];
      box.appendChild(warn);
    }
    if (!preview.cards.length && !preview.warnings.length) {
      box.textContent = "—";
    }
    $("quizlet-confirm").textContent =
      t("quizletConfirm", { n: preview.total });
    return preview;
  }
  function openQuizletImport() {
    $("quizlet-text").placeholder = t("quizletPastePh");
    $("quizlet-name").placeholder = t("quizletNamePh");
    $("quizlet-term-custom").placeholder = t("sepCustomPh");
    $("quizlet-card-custom").placeholder = t("sepCustomPh");
    $("quizlet-sheet").hidden = false;
    requestAnimationFrame(() =>
      $("quizlet-sheet").classList.add("show"));
    refreshQuizletPreview();
  }
  function closeQuizletImport() {
    const sheet = $("quizlet-sheet");
    sheet.classList.remove("show");
    setTimeout(() => { sheet.hidden = true; }, 220);
  }
  let quizletBusy = false;
  function confirmQuizletImport() {
    if (quizletBusy) return;  // rapid double-tap imports once
    quizletBusy = true;
    setTimeout(() => { quizletBusy = false; }, 600);
    const sep = quizletSeparators();
    const { cards, warnings } = parseQuizletText(
      $("quizlet-text").value, sep.term, sep.card, state.cards);
    if (!cards.length) {
      // Import always gives feedback, even on failure.
      toast(t("quizletNone") +
        (warnings.length ? " " + warnings[0] : ""));
      refreshQuizletPreview();
      return;
    }
    const name = $("quizlet-name").value.trim() || "Quizlet";
    state.decks.push({ name, favorite: false, cards });
    ensureDeckIds(state);
    closeQuizletImport();
    switchDeck(state.decks.length - 1);
    toast(t("quizletDone", { n: cards.length, name }) +
      (warnings.length ? ` (${warnings.length} ⚠)` : ""));
  }
  function speak(which) {
    const card = current();
    if (!card) return;
    const text = speechText(
      practiceKind === "learn" && learnQuestion && which === "question"
        ? learnQuestion.prompt
        : which === "question" ? card.q : card.a);
    speakRaw(text);
  }
  function speakRaw(text) {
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
    if (practiceKind === "normal" || practiceKind === "write" ||
        practiceKind === "spell" || !card) {
      box.hidden = true;
      $("mc-feedback").hidden = true;
      if (!card) mcCurrent = null;
      return;
    }
    if (practiceKind === "test") {
      // Test reuses the MC panel for choice/true-false/matching;
      // written items use the typed panel instead.
      const item = testBusy && testDisplayItem ? testDisplayItem
        : (test && test.current);
      if (!item || item.kind === "written") {
        box.hidden = true;
        $("mc-feedback").hidden = true;
        mcCurrent = null;
        return;
      }
      const options = item.kind === "truefalse"
        ? [t("testTrue"), t("testFalse")] : item.options.slice();
      mcCurrent = { cardId: cardId(card), options,
                    correctIndex: item.correctIndex,
                    correct: item.kind === "truefalse"
                      ? options[item.correctIndex] : item.correct,
                    testKind: item.kind };
    } else if (practiceKind === "learn") {
      if (!learnQuestion) { box.hidden = true; return; }
      mcCurrent = { cardId: cardId(card), options: learnQuestion.options,
                    correctIndex: learnQuestion.correctIndex,
                    correct: learnQuestion.correct };
    } else if (!mcCurrent || mcCurrent.cardId !== cardId(card)) {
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
      const badgeText = mcCurrent.testKind === "truefalse"
        ? "✓✗"[i] : "ABCD"[i];
      btn.setAttribute("aria-label", badgeText + ". " + option);
      const badge = document.createElement("span");
      badge.className = "mc-badge";
      badge.textContent = badgeText;
      const label = document.createElement("span");
      label.className = "mc-label";
      label.textContent = option;
      btn.append(badge, label);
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
    const kindAtAnswer = practiceKind;
    const cardAtAnswer = card;
    setTimeout(() => {
      if (practiceKind !== kindAtAnswer ||
          current() !== cardAtAnswer) return;  // switched away
      if (practiceKind === "learn" && learn) { commitLearn(ok); return; }
      if (practiceKind === "test" && test) {
        commitTestChoice(i); return;
      }
      revealed = true;
      grade(ok ? 3 : 1);
    }, 950);
  }
  function recordMastered(card, g) {
    // SM-2 + daily exactly once per finished card (Learn mastery
    // or a finished Write/Spell card) — never per retry.
    const id = cardId(card);
    const rec = state.stats[id] || (state.stats[id] = {});
    sm2Update(rec, g);
    const day = new Date().toISOString().slice(0, 10);
    const entry = state.daily[day] ||
      (state.daily[day] = { reviewed: 0, correct: 0 });
    entry.reviewed++; if (g >= 2) entry.correct++;
    const goalNow = dailyGoalProgress(state.daily, state.dailyGoal);
    if (goalNow.reached && goalNow.today === goalNow.goal) {
      toast(t("goalReached",
        { today: goalNow.today, goal: goalNow.goal }));
    }
  }
  function startLearn() {
    resetAgain();
    if (!practiceCards().length) { scopeEmptyToast(); return; }
    const round = learnQueue(practiceCards(), state.stats);
    const session = createLearnSession(round, state.cards);
    learnQuestion = session.question();
    if (!round.length || !learnQuestion) {
      learn = null; learnQuestion = null;
      toast(t("learnNo"));
      return;
    }
    learn = session;
    typed = null; $("typed-bar").hidden = true;
    test = null; testBusy = false; $("test-bar").hidden = true;
    practiceKind = "learn";
    exam = null;
    if (examTimer) { clearInterval(examTimer); examTimer = null; }
    $("exam-bar").hidden = true;
    queue = [learn.current];
    index = 0; revealed = false; hintShown = false;
    mcCurrent = null; mcAnswered = false; mcFeedback = "";
    render();
  }
  function commitLearn(ok) {
    if (!learn) return;
    const event = learn.answer(ok);
    mcCurrent = null; mcAnswered = false; mcFeedback = "";
    if (event && event.grade) recordMastered(event.card, event.grade);
    if (!learn || learn.done) { finishLearn(); return; }
    learnQuestion = learn.question();
    if (!learnQuestion) { finishLearn(); return; }
    queue = [learn.current];
    index = 0; revealed = false; hintShown = false;
    render();
  }
  function finishLearn() {
    const report = learn ? learn.report() : null;
    learn = null; learnQuestion = null;
    practiceKind = "normal";
    $("learn-bar").hidden = true;
    queue = []; index = 0; revealed = false;
    render();
    $("done").hidden = false;
    $("empty").hidden = true;
    $("card-wrap").hidden = true;
    $("grades").hidden = true;
    $("reveal").hidden = true;
    $("hint-next").hidden = true;
    $("mc-options").hidden = true;
    $("mc-feedback").hidden = true;
    if (report) {
      $("done-text").textContent = t("learnDone", {
        m: report.mastered, n: report.total,
        acc: Math.round(100 * report.accuracy) + "%",
        time: report.elapsedText });
      $("bar-fill").style.width = "100%";
    }
    const again = $("again");
    again.textContent = t("learnAgain");
    again.onclick = () => {
      again.onclick = null;
      again.textContent = t("again");
      startLearn();
    };
  }
  function matchBestKey(pairs) { return "matchBest" + pairs; }
  function renderMatchStatus() {
    if (!match) return;
    const report = match.report();
    $("match-status").textContent = t("matchStatus", {
      time: report.elapsedText, m: report.matched,
      n: report.pairs, x: report.mistakes });
  }
  function openMatch() {
    if (!practiceCards().length) { scopeEmptyToast(); return; }
    match = createMatchGame(practiceCards(), MATCH_PAIRS);
    if (match.pairs < 2) {
      match = null;
      toast(t("matchNo"));
      return;
    }
    const grid = $("match-grid");
    grid.innerHTML = "";
    match.tiles.forEach((tile, i) => {
      const btn = document.createElement("button");
      btn.className = "match-tile";
      btn.textContent = tile.text;
      btn.dataset.tileId = tile.tileId;
      btn.style.animationDelay = (i * 45) + "ms";
      btn.setAttribute("aria-label", tile.text);
      btn.addEventListener("click", () => pickMatchTile(btn, tile));
      grid.appendChild(btn);
    });
    $("match-done").hidden = true;
    $("match-page").hidden = false;
    document.body.classList.add("stats-open");
    renderMatchStatus();
    if (matchTimer) clearInterval(matchTimer);
    matchTimer = setInterval(renderMatchStatus, 100);
  }
  function closeMatch() {
    $("match-page").hidden = true;
    document.body.classList.remove("stats-open");
    if (matchTimer) { clearInterval(matchTimer); matchTimer = null; }
    match = null;
  }
  function pickMatchTile(btn, tile) {
    if (!match || btn.classList.contains("matched")) return;
    const event = match.pick(tile.tileId);
    const tileEl = (id) => document.querySelector(
      `.match-tile[data-tile-id="${CSS.escape(id)}"]`);
    if (event.result === "selected") {
      btn.classList.add("selected");
    } else if (event.result === "deselected") {
      btn.classList.remove("selected");
    } else if (event.result === "matched") {
      for (const id of [event.tileId, event.otherTileId]) {
        const el = tileEl(id);
        if (el) {
          el.classList.remove("selected");
          el.classList.add("matched");
          el.disabled = true;
        }
      }
      if (event.done) finishMatch();
    } else if (event.result === "wrong") {
      for (const id of [event.tileId, event.otherTileId]) {
        const el = tileEl(id);
        if (!el) continue;
        el.classList.remove("selected");
        el.classList.add("wrong");
        setTimeout(() => el.classList.remove("wrong"), 420);
      }
    }
    renderMatchStatus();
  }
  function finishMatch() {
    if (matchTimer) { clearInterval(matchTimer); matchTimer = null; }
    const report = match.report();
    const key = matchBestKey(report.pairs);
    const previous = state[key];
    const isRecord = typeof previous !== "number" ||
      report.elapsedSeconds < previous;
    if (isRecord) state[key] = report.elapsedSeconds;
    save();
    const best = state[key];
    const mm = Math.floor(best / 60);
    const ss = (best - mm * 60).toFixed(1).padStart(4, "0");
    const done = $("match-done");
    done.hidden = false;
    done.textContent = t("matchDone",
        { time: report.elapsedText, x: report.mistakes }) + "\n" +
      (isRecord && typeof previous === "number"
        ? t("matchRecord") + " " : "") +
      t("matchBest", { time: `${mm}:${ss}` });
    renderMatchStatus();
  }
  // ---- v3.5.6: Write + Spell ----
  function renderTyped() {
    const panel = $("typed-panel");
    const testWritten = test && practiceKind === "test" &&
      ((testBusy && testDisplayItem &&
        testDisplayItem.kind === "written") ||
       (test.current && test.current.kind === "written"));
    const active = current() && ((typed &&
      (practiceKind === "write" || practiceKind === "spell")) ||
      testWritten);
    panel.hidden = !active;
    if (!active) return;
    const spell = practiceKind === "spell";
    const mask = $("typed-mask");
    mask.hidden = !spell;
    if (spell) mask.textContent = typed.hint().masked;
    $("typed-input").placeholder = t(spell ? "spellPh" : "typedPh");
    $("typed-input").disabled = typedBusy || testBusy;
    $("typed-check").disabled = typedBusy || testBusy;
    $("typed-check").textContent = t(
      typed && typed.phase === "copying"
        ? "typedCopyCheck" : "typedCheck");
    const replay = $("typed-replay");
    replay.hidden = !spell;
    replay.textContent = t("spellReplay");
    const fb = $("typed-feedback");
    const feedback = testWritten ? testFeedback : typedFeedback;
    fb.hidden = !feedback;
    fb.textContent = feedback;
    fb.className = "typed-feedback " +
      (testWritten ? testFeedbackKind : typedFeedbackKind);
  }
  function startTyped(mode) {
    resetAgain();
    if (!practiceCards().length) { scopeEmptyToast(); return; }
    const round = typedQueue(practiceCards(), state.stats, mode);
    const session = createTypedSession(round, mode);
    if (!session.total) {
      toast(t(mode === "spell" ? "spellNo" : "writeNo"));
      return;
    }
    typed = session;
    typedFeedback = ""; typedFeedbackKind = ""; typedBusy = false;
    test = null; testBusy = false; $("test-bar").hidden = true;
    practiceKind = mode;
    learn = null; learnQuestion = null;
    $("learn-bar").hidden = true;
    exam = null;
    if (examTimer) { clearInterval(examTimer); examTimer = null; }
    $("exam-bar").hidden = true;
    queue = [typed.current];
    index = 0; revealed = false; hintShown = false;
    mcCurrent = null; mcAnswered = false; mcFeedback = "";
    $("typed-input").value = "";
    render();
    $("typed-input").focus();
    if (mode === "spell") speakRaw(typed.expected);
  }
  function submitTyped() {
    if (!typed || typedBusy) return;
    const input = $("typed-input");
    const event = typed.answer(input.value);
    if (!event) return;
    const spell = practiceKind === "spell";
    if (event.result === "empty") {
      typedFeedback = t("typedEmpty"); typedFeedbackKind = "near";
      renderTyped();
      input.focus();
      return;
    }
    if (event.grade) recordMastered(event.card, event.grade);
    if (event.result === "correct" || event.result === "copy_correct") {
      typedFeedback = t("typedCorrect"); typedFeedbackKind = "good";
      typedBusy = true;
      render();
      const sessionAtAnswer = typed;
      setTimeout(() => {
        if (typed !== sessionAtAnswer) return;  // switched away
        typedBusy = false;
        typedFeedback = ""; typedFeedbackKind = "";
        if (!typed || typed.done) { finishTyped(); return; }
        queue = [typed.current];
        index = 0; revealed = false; hintShown = false;
        input.value = "";
        render();
        input.focus();
        if (spell) speakRaw(typed.expected);
      }, 700);
      return;
    }
    // Misses: shake the input only (the card never moves).
    input.classList.remove("shake");
    void input.offsetWidth;
    input.classList.add("shake");
    if (event.result === "near") {
      typedFeedback = t("typedNear"); typedFeedbackKind = "near";
      // Keep the text so one letter can be fixed.
    } else if (event.result === "copy_wrong") {
      typedFeedback = t("typedCopyWrong", { a: event.expected });
      typedFeedbackKind = "bad";
      input.value = "";
    } else if (spell && typed.phase !== "copying") {
      typedFeedback = t("spellWrong"); typedFeedbackKind = "bad";
      input.value = "";
    } else if (spell) {
      typedFeedback = t("spellCopy", { a: event.expected });
      typedFeedbackKind = "bad";
      input.value = "";
    } else {
      typedFeedback = t("typedWrong", { a: event.expected });
      typedFeedbackKind = "bad";
      input.value = "";
    }
    render();
    input.focus();
    if (event.replay) speakRaw(typed.expected);
  }
  function finishTyped() {
    const mode = practiceKind;
    const report = typed ? typed.report() : null;
    typed = null; typedFeedback = ""; typedBusy = false;
    practiceKind = "normal";
    $("typed-bar").hidden = true;
    $("typed-panel").hidden = true;
    queue = []; index = 0; revealed = false;
    render();
    $("done").hidden = false;
    $("empty").hidden = true;
    $("card-wrap").hidden = true;
    $("grades").hidden = true;
    $("reveal").hidden = true;
    $("hint-next").hidden = true;
    $("mc-options").hidden = true;
    $("mc-feedback").hidden = true;
    if (report) {
      $("done-text").textContent = t(
        mode === "spell" ? "spellDone" : "writeDone", {
          m: report.completed, n: report.total,
          acc: Math.round(100 * report.accuracy) + "%",
          time: report.elapsedText }) +
        (report.missedCards.length ? "\n" + report.missedCards
          .slice(0, 8).map((c) =>
            "• " + speechText(c.q).slice(0, 40) + " → " +
            speechText(c.a).slice(0, 40)).join("\n") : "");
      $("done-text").style.whiteSpace = "pre-line";
      $("bar-fill").style.width = "100%";
    }
    const again = $("again");
    again.textContent = t(mode === "spell" ? "spellAgain" : "writeAgain");
    again.onclick = () => {
      again.onclick = null;
      again.textContent = t("again");
      startTyped(mode);
    };
  }
  // ---- v3.5.7: Test generator ----
  function testSourceCards() {
    // v3.5.9: an empty scope stays empty (was: whole-deck fallback).
    return practiceCards();
  }
  function openTestSheet() {
    if (!practiceCards().length) { scopeEmptyToast(); return; }
    const counts = testKindCounts(testSourceCards(), state.cards);
    if (!TEST_KINDS.some((k) => counts[k] > 0)) {
      toast(t("testNo")); return;
    }
    if (![...testKindsPicked].some((k) => counts[k] > 0)) {
      testKindsPicked = new Set(
        TEST_KINDS.filter((k) => counts[k] > 0));
    }
    document.querySelectorAll(".test-kind").forEach((btn) => {
      const kind = btn.dataset.kind;
      btn.textContent = t(testKindKey(kind)) + " · " + counts[kind];
      btn.disabled = counts[kind] === 0;
      btn.classList.toggle("on", testKindsPicked.has(kind));
    });
    $("test-count").value = testConfig.count;
    $("test-start").textContent = t("testStart");
    $("test-hint").hidden = true;
    $("test-sheet").hidden = false;
    requestAnimationFrame(() =>
      $("test-sheet").classList.add("show"));
  }
  function closeTestSheet() {
    const sheet = $("test-sheet");
    sheet.classList.remove("show");
    setTimeout(() => { sheet.hidden = true; }, 220);
  }
  function startTest(count, kinds) {
    const paper = buildTestPaper(
      testSourceCards(), count, kinds, state.cards);
    if (!paper.length) { toast(t("testNo")); return false; }
    testConfig = { count: cleanTestCount(count),
                   kinds: kinds.slice() };
    test = createTestSession(paper);
    testFeedback = ""; testFeedbackKind = ""; testBusy = false;
    practiceKind = "test";
    typed = null; $("typed-bar").hidden = true;
    learn = null; learnQuestion = null;
    $("learn-bar").hidden = true;
    exam = null;
    if (examTimer) { clearInterval(examTimer); examTimer = null; }
    $("exam-bar").hidden = true;
    showTestItem();
    return true;
  }
  function showTestItem() {
    if (!test || !test.current) return;
    testDisplayItem = test.current;
    queue = [test.current.card];
    index = 0; revealed = false; hintShown = false;
    mcCurrent = null; mcAnswered = false; mcFeedback = "";
    $("typed-input").value = "";
    render();
    if (test.current.kind === "written") $("typed-input").focus();
  }
  function commitTestChoice(i) {
    if (!test || testBusy || !test.current) return;
    const item = test.current;
    const event = test.answer(
      item.kind === "truefalse" ? i === 0 : i);
    if (!event) return;
    // SM-2 + daily exactly once per answered item (exam policy).
    if (event.grade) recordMastered(event.card, event.grade);
    mcCurrent = null; mcAnswered = false; mcFeedback = "";
    if (test.done) { finishTest(); return; }
    showTestItem();
  }
  function submitTestWritten() {
    if (!test || testBusy || !test.current ||
        test.current.kind !== "written") return;
    const input = $("typed-input");
    const event = test.answer(input.value);
    if (!event) return;
    if (event.result === "empty") {
      testFeedback = t("typedEmpty"); testFeedbackKind = "near";
      renderTyped();
      input.focus();
      return;
    }
    if (event.grade) recordMastered(event.card, event.grade);
    testFeedback = event.correct ? t("mcCorrect")
      : t("mcWrong", { a: event.correctAnswer });
    testFeedbackKind = event.correct ? "good" : "bad";
    if (!event.correct) {
      input.classList.remove("shake");
      void input.offsetWidth;
      input.classList.add("shake");
    }
    testBusy = true;
    render();
    const sessionAtAnswer = test;
    setTimeout(() => {
      if (test !== sessionAtAnswer) return;  // switched away
      testBusy = false;
      testFeedback = ""; testFeedbackKind = "";
      if (!test || test.done) { finishTest(); return; }
      showTestItem();
    }, 950);
  }
  function finishTest() {
    const report = test ? test.report() : null;
    const config = testConfig;
    test = null; testBusy = false; testDisplayItem = null;
    testFeedback = "";
    practiceKind = "normal";
    $("test-bar").hidden = true;
    $("typed-panel").hidden = true;
    start();  // normal session waits behind the report sheet
    if (!report) return;
    $("test-report-score").textContent = t("testScore", {
      score: report.score, c: report.correct, n: report.total,
      acc: Math.round(100 * report.accuracy) + "%",
      time: report.elapsedText }) +
      (report.missedCards.length ? ""
        : "\n" + t("testNoMissed"));
    $("test-report-kinds").textContent =
      Object.entries(report.byKind).map(([kind, data]) =>
        t("testKindLine", { kind: t(testKindKey(kind)),
                            c: data.correct, n: data.total }))
        .join(" · ");
    const review = $("test-review");
    review.innerHTML = "";
    for (const record of report.items) {
      const row = document.createElement("div");
      row.className = "test-review-item " +
        (record.correct ? "right" : "wrong");
      const prompt = speechText(record.prompt) ||
        record.prompt.replace(/\n/g, " ");
      const given = typeof record.given === "boolean"
        ? t(record.given ? "testTrue" : "testFalse")
        : record.given;
      row.innerHTML =
        `<div class="test-review-q">${record.correct ? "✓" : "✗"} ` +
        `${record.number}. [${esc(t(testKindKey(record.kind)))}] ` +
        `${esc(prompt)}` +
        (record.kind === "truefalse"
          ? " → " + esc(record.statement) : "") + `</div>` +
        `<div class="test-review-a">${esc(
          t("testYour", { a: given }))}</div>` +
        (record.correct ? "" :
          `<div class="test-review-a">${esc(
            t("testCorrectAnswer",
              { a: record.correctAnswer }))}</div>`);
      review.appendChild(row);
    }
    const missedBtn = $("test-review-missed");
    missedBtn.textContent = t("testReviewMissed");
    missedBtn.disabled = !report.missedCards.length;
    missedBtn.onclick = () => {
      $("test-report-sheet").hidden = true;
      if (report.missedCards.length) {
        queue = report.missedCards.slice();
        index = 0; revealed = false; reviewed = 0; correct = 0;
        practiceKind = "normal";
        render();
      }
    };
    const againBtn = $("test-again");
    againBtn.textContent = t("testAgain");
    againBtn.onclick = () => {
      $("test-report-sheet").hidden = true;
      startTest(config.count, config.kinds.slice());
    };
    $("test-report-sheet").hidden = false;
    requestAnimationFrame(() =>
      $("test-report-sheet").classList.add("show"));
  }
  // ---- v3.5.7: Blocks falling-word game (pure game, no SM-2) ----
  function blocksBest() {
    return typeof state.blocksBest === "number"
      ? state.blocksBest : 0;
  }
  function recordBlocksBest() {
    if (!blocks || blocks.score <= blocksBest()) return false;
    state.blocksBest = blocks.score;
    save();
    return true;
  }
  function renderBlocksStatus() {
    if (!blocks) return;
    const hearts = "♥".repeat(Math.max(0, blocks.lives)) +
      "♡".repeat(Math.max(0, BLOCKS_LIVES - blocks.lives));
    $("blocks-status").textContent = t("blocksStatus", {
      score: blocks.score, lives: hearts, level: blocks.level,
      cleared: blocks.cleared }) + " · " +
      t("blocksBest", { score: Math.max(blocksBest(),
                                         blocks.score) });
    $("blocks-submit").textContent = t("blocksSubmit");
    $("blocks-input").placeholder = t("blocksPh");
  }
  function setBlocksFeedback(text, kind) {
    const fb = $("blocks-feedback");
    fb.textContent = text;
    fb.className = "blocks-feedback " + (kind || "");
  }
  function drawBlocks() {
    if (!blocks) return;
    const field = $("blocks-field");
    const block = $("blocks-block");
    if (!blocks.current) { block.hidden = true; return; }
    block.hidden = false;
    block.textContent = speechText(blocks.prompt) || blocks.prompt;
    const travel = Math.max(0,
      field.clientHeight - block.offsetHeight - 30);
    block.style.transform =
      `translate(-50%, ${Math.round(blocks.y * travel)}px)`;
    block.classList.toggle("danger", blocks.y > 0.8);
  }
  function blocksTick() {
    if (!blocks || blocks.done) return;
    const now = performance.now();
    const dt = Math.min(0.1,
      Math.max(0, (now - blocksLastTick) / 1000));
    blocksLastTick = now;
    const event = blocks.tick(dt);
    if (event.result === "landed" ||
        event.result === "game_over") {
      $("blocks-input").value = "";
      if (event.result === "game_over") { finishBlocks(); return; }
      setBlocksFeedback(
        t("blocksLanded", { a: event.expected }), "bad");
      const block = $("blocks-block");
      block.classList.remove("pop");
      void block.offsetWidth;
      block.classList.add("pop");
    }
    drawBlocks();
    renderBlocksStatus();
  }
  function openBlocks() {
    recordBlocksBest();
    if (!practiceCards().length) { scopeEmptyToast(); return; }
    blocks = createBlocksGame(practiceCards());
    if (!blocks.pool.length) {
      blocks = null;
      toast(t("blocksNo"));
      return;
    }
    $("blocks-input").value = "";
    $("blocks-input").disabled = false;
    $("blocks-submit").disabled = false;
    $("blocks-page").hidden = false;
    document.body.classList.add("stats-open");
    setBlocksFeedback(t("blocksHint"), "");
    renderBlocksStatus();
    drawBlocks();
    if (blocksTimer) clearInterval(blocksTimer);
    blocksLastTick = performance.now();
    blocksTimer = setInterval(blocksTick, 50);
    $("blocks-input").focus();
  }
  function closeBlocks() {
    recordBlocksBest();
    $("blocks-page").hidden = true;
    document.body.classList.remove("stats-open");
    if (blocksTimer) { clearInterval(blocksTimer); blocksTimer = null; }
    blocks = null;
  }
  function submitBlocks() {
    if (!blocks || blocks.done) return;
    const input = $("blocks-input");
    const event = blocks.submit(input.value);
    if (event.result === "empty") {
      setBlocksFeedback(t("typedEmpty"), "near");
    } else if (event.result === "cleared") {
      input.value = "";
      setBlocksFeedback(
        t("blocksCleared", { points: event.points }), "good");
      const block = $("blocks-block");
      block.classList.remove("pop");
      void block.offsetWidth;
      block.classList.add("pop");
    } else if (event.result === "near") {
      setBlocksFeedback(t("blocksNear"), "near");
      input.classList.remove("shake");
      void input.offsetWidth;
      input.classList.add("shake");
    } else {
      setBlocksFeedback(t("blocksWrong"), "bad");
      input.classList.remove("shake");
      void input.offsetWidth;
      input.classList.add("shake");
    }
    drawBlocks();
    renderBlocksStatus();
    input.focus();
  }
  function finishBlocks() {
    if (blocksTimer) { clearInterval(blocksTimer); blocksTimer = null; }
    const report = blocks.report();
    const isRecord = recordBlocksBest();
    setBlocksFeedback(
      t("blocksGameOver", { score: report.score,
                            cleared: report.cleared,
                            level: report.level }) + "\n" +
      (isRecord ? t("blocksRecord") + " " : "") +
      t("blocksBest", { score: blocksBest() }), "good");
    $("blocks-input").disabled = true;
    $("blocks-submit").disabled = true;
    drawBlocks();
    renderBlocksStatus();
  }
  function startExam(count, minutes) {
    resetAgain();
    let cards = practiceCards();
    if (!cards.length) { scopeEmptyToast(); return; }
    for (let i = cards.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [cards[i], cards[j]] = [cards[j], cards[i]];
    }
    queue = cards.slice(0, Math.max(1, count));
    index = 0; revealed = false; reviewed = 0; correct = 0;
    hintShown = false; mcCurrent = null; mcAnswered = false;
    mcFeedback = "";
    practiceKind = "exam";
    typed = null; $("typed-bar").hidden = true;
    test = null; testBusy = false; $("test-bar").hidden = true;
    learn = null; learnQuestion = null;
    $("learn-bar").hidden = true;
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
  // Scope chips only: practice-mode buttons must never reset the
  // scope (v3.5.8 bug: they shared .mode, so state.mode became
  // undefined and every action button lit up at once).
  document.querySelectorAll(".mode.scope[data-mode]").forEach((b) =>
    b.addEventListener("click", () => {
      state.mode = cleanScope(b.dataset.mode); start();
    }));
  $("modes-open").addEventListener("click", openModeSheet);
  $("mode-close").addEventListener("click", closeModeSheet);
  $("mode-sheet").addEventListener("click", (e) => {
    if (e.target === $("mode-sheet")) closeModeSheet();
  });
  document.querySelectorAll(".mode-tile").forEach((b) =>
    b.addEventListener("click", closeModeSheet));
  $("starred-practice").addEventListener("click", () => {
    const summary = starredSummary(state.cards, state.stats);
    if (!summary.starred) { toast(t("starredEmpty")); return; }
    state.mode = "favorites";
    closeModeSheet();
    start();
    toast(t("starredStarted", { n: summary.starred }));
  });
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
    if (practiceKind === "write" || practiceKind === "spell" ||
        practiceKind === "test") return;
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
    if (!current() || revealed || practiceKind === "test") return;
    hintShown = true; render();  // hint only — answer stays hidden
  });
  $("next").addEventListener("click", () => {
    if (!current() || practiceKind === "test") return;
    index++; revealed = false; hintShown = false;  // skip: no grading
    mcCurrent = null; mcAnswered = false;
    if (exam && index >= queue.length) { finishExam(false); return; }
    render();
  });
  $("speak-q").addEventListener("click", () => speak("question"));
  $("speak-a").addEventListener("click", () => speak("answer"));
  $("mc-mode").addEventListener("click", () => {
    if (practiceKind === "mc") { start(); return; }
    if (!practiceCards().length) { scopeEmptyToast(); return; }
    if (state.cards.length < 2) { toast(t("mcNo")); return; }
    learn = null; learnQuestion = null;
    typed = null; $("typed-bar").hidden = true;
    test = null; testBusy = false; $("test-bar").hidden = true;
    $("learn-bar").hidden = true;
    practiceKind = "mc";
    start(null, true);
    if (!mcCurrent && current()) toast(t("mcNo"));
  });
  $("exam-mode").addEventListener("click", () => {
    if (!practiceCards().length) { scopeEmptyToast(); return; }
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
  $("learn-mode").addEventListener("click", () => {
    if (practiceKind === "learn") { start(); return; }
    startLearn();
  });
  $("match-mode").addEventListener("click", openMatch);
  $("write-mode").addEventListener("click", () => {
    if (practiceKind === "write") { start(); return; }
    startTyped("write");
  });
  $("spell-mode").addEventListener("click", () => {
    if (practiceKind === "spell") { start(); return; }
    startTyped("spell");
  });
  $("test-mode").addEventListener("click", openTestSheet);
  document.querySelectorAll(".test-kind").forEach((btn) =>
    btn.addEventListener("click", () => {
      const kind = btn.dataset.kind;
      if (testKindsPicked.has(kind)) testKindsPicked.delete(kind);
      else testKindsPicked.add(kind);
      btn.classList.toggle("on", testKindsPicked.has(kind));
      $("test-hint").hidden = true;
    }));
  $("test-cancel").addEventListener("click", closeTestSheet);
  $("test-sheet").addEventListener("click", (e) => {
    if (e.target === $("test-sheet")) closeTestSheet();
  });
  $("test-start").addEventListener("click", () => {
    const kinds = TEST_KINDS.filter((k) => testKindsPicked.has(k));
    if (!kinds.length) {
      const hint = $("test-hint");
      hint.textContent = t("testNoneKind");
      hint.hidden = false;
      return;
    }
    closeTestSheet();
    startTest(cleanTestCount($("test-count").value), kinds);
  });
  $("test-report-close").addEventListener("click", () => {
    $("test-report-sheet").hidden = true;
  });
  $("blocks-mode").addEventListener("click", openBlocks);
  $("blocks-close").addEventListener("click", closeBlocks);
  $("blocks-restart").addEventListener("click", openBlocks);
  $("blocks-submit").addEventListener("click", submitBlocks);
  $("blocks-input").addEventListener("keydown", (e) => {
    if (e.key === "Enter") submitBlocks();
  });
  $("typed-check").addEventListener("click", () => {
    if (practiceKind === "test") submitTestWritten();
    else submitTyped();
  });
  $("typed-input").addEventListener("keydown", (e) => {
    if (e.key !== "Enter") return;
    if (practiceKind === "test") submitTestWritten();
    else submitTyped();
  });
  $("typed-replay").addEventListener("click", () => {
    if (typed && practiceKind === "spell") speakRaw(typed.expected);
  });
  $("match-close").addEventListener("click", closeMatch);
  $("match-restart").addEventListener("click", openMatch);
  $("folders-open").addEventListener("click", openFolders);
  $("folder-close").addEventListener("click", closeFolders);
  $("folder-sheet").addEventListener("click", (e) => {
    if (e.target === $("folder-sheet")) closeFolders();
  });
  let folderCreateBusy = false;
  $("folder-create").addEventListener("click", () => {
    if (folderCreateBusy) return;
    folderCreateBusy = true;
    setTimeout(() => { folderCreateBusy = false; }, 600);
    const name = $("folder-name").value.trim() || t("folders");
    const made = createFolder(state.folders, name);
    state.folders = made.folders;
    $("folder-name").value = "";
    save(); renderFolders();
    openFolderEdit(made.folder.id);
  });
  $("folder-edit-cancel").addEventListener("click",
    closeFolderEdit);
  $("folder-edit-save").addEventListener("click", () => {
    if (!editingFolderId) return;
    const picked = [...document.querySelectorAll(
      "#folder-edit-list .folder-deck-row.on")]
      .map((row) => row.dataset.deckId);
    state.folders = renameFolder(state.folders, editingFolderId,
      $("folder-edit-name").value.trim());
    state.folders = setFolderDecks(
      state.folders, editingFolderId, picked);
    if (folderPractice &&
        folderPractice.id === editingFolderId) {
      folderPractice = state.folders.find(
        (f) => f.id === editingFolderId) || null;
      if (folderPractice) {
        state.cards = folderCards(folderPractice, deckEntries());
        start();
      }
    }
    save(); closeFolderEdit(); renderFolders(); renderDecks();
    toast(t("folderSaved"));
  });
  $("quizlet-open").addEventListener("click", openQuizletImport);
  $("quizlet-cancel").addEventListener("click",
    closeQuizletImport);
  $("quizlet-confirm").addEventListener("click",
    confirmQuizletImport);
  $("quizlet-text").addEventListener("input",
    refreshQuizletPreview);
  $("quizlet-term-custom").addEventListener("input", () => {
    quizletSep.term = "custom"; refreshQuizletPreview();
  });
  $("quizlet-card-custom").addEventListener("input", () => {
    quizletSep.card = "custom"; refreshQuizletPreview();
  });
  document.querySelectorAll("[data-term-sep]").forEach((b) =>
    b.addEventListener("click", () => {
      quizletSep.term = b.dataset.termSep;
      refreshQuizletPreview();
    }));
  document.querySelectorAll("[data-card-sep]").forEach((b) =>
    b.addEventListener("click", () => {
      quizletSep.card = b.dataset.cardSep;
      refreshQuizletPreview();
    }));
  $("quizlet-file").addEventListener("change", async (e) => {
    const file = e.target.files[0];
    e.target.value = "";
    if (!file) return;
    try {
      const content = await file.text();
      $("quizlet-text").value = content;
      const detected = detectQuizletSeparators(content);
      quizletSep = { term: detected.term, card: detected.card };
      if (detected.term !== "tab" && detected.term !== "comma") {
        quizletSep.term = "custom";
        $("quizlet-term-custom").value = detected.term;
      }
      if (detected.card !== "newline") {
        quizletSep.card = "custom";
        $("quizlet-card-custom").value = detected.card;
      }
      refreshQuizletPreview();
    } catch (err) {
      toast(t("importFailed",
              { name: file.name, e: err.message || String(err) }));
    }
  });
  $("deck-open").addEventListener("click", openDeckSheet);
  $("deck-close").addEventListener("click", closeDeckSheet);
  $("deck-sheet").addEventListener("click", (e) => {
    if (e.target === $("deck-sheet")) closeDeckSheet();
  });
  $("stats-open").addEventListener("click", openStats);
  $("stats-back").addEventListener("click", closeStats);
  $("deck-star").addEventListener("click", () => {
    if (folderPractice) { toast(t("folderReadonly")); return; }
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
    if (practiceKind === "write" || practiceKind === "spell" ||
        practiceKind === "test") return;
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
    // Old backups have no folders field: keep local folders.
    if (Array.isArray(settings.folders)) {
      state.folders = cleanFolders(settings.folders);
    }
    ensureDeckIds(state);
    folderPractice = null;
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
  $("add").addEventListener("click", () => {
    if (folderPractice) { toast(t("folderReadonly")); return; }
    openSheet(null);
  });
  $("sheet-cancel").addEventListener("click", closeSheet);
  $("sheet-save").addEventListener("click", () => {
    if (folderPractice) {
      toast(t("folderReadonly")); closeSheet(); return;
    }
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
  $("edit-card").addEventListener("click", () => {
    if (folderPractice) { toast(t("folderReadonly")); return; }
    openEditSheet(current());
  });
  // v3.6.0: in-app frosted confirm sheet — the last native
  // dialog is gone, so every popup matches the app UI.
  let confirmAction = null;
  function askConfirm(message, action) {
    $("confirm-text").textContent = message;
    $("confirm-ok").textContent = t("deleteAction");
    confirmAction = action;
    const sheet = $("confirm-sheet");
    sheet.hidden = false;
    requestAnimationFrame(() => sheet.classList.add("show"));
  }
  function closeConfirm() {
    const sheet = $("confirm-sheet");
    sheet.classList.remove("show");
    setTimeout(() => { sheet.hidden = true; }, 220);
    confirmAction = null;
  }
  $("confirm-cancel").addEventListener("click", closeConfirm);
  $("confirm-sheet").addEventListener("click", (e) => {
    if (e.target === $("confirm-sheet")) closeConfirm();
  });
  $("confirm-ok").addEventListener("click", () => {
    const action = confirmAction;
    closeConfirm();
    if (action) action();
  });
  $("delete-card").addEventListener("click", () => {
    if (folderPractice) { toast(t("folderReadonly")); return; }
    const card = current();
    if (!card) return;
    askConfirm(t("deleteConfirm"), () => {
      state.cards = state.cards.filter((c) => c !== card);
      toast(t("cardDeleted"));
      start();
    });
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
  let browserMastery = "";
  function renderBrowser() {
    browserCards = sortCards(
      filterByMastery(
        searchCards(state.cards, $("browser-search").value),
        state.stats, browserMastery || null),
      state.stats, browserSort);
    document.querySelectorAll("[data-sort]").forEach((b) =>
      b.classList.toggle("on", b.dataset.sort === browserSort));
    document.querySelectorAll("[data-mastery]").forEach((b) =>
      b.classList.toggle("on",
        b.dataset.mastery === browserMastery));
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
  document.querySelectorAll("[data-mastery]").forEach((b) =>
    b.addEventListener("click", () => {
      browserMastery = b.dataset.mastery;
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
    if (folderPractice) { toast(t("folderReadonly")); return; }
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
    if (folderPractice) { toast(t("folderReadonly")); return; }
    const cards = browserSelected();
    if (!cards.length) return;
    askConfirm(t("deleteManyConfirm", { n: cards.length }), () => {
      const drop = new Set(cards);
      state.cards = state.cards.filter((c) => !drop.has(c));
      toast(t("cardsDeleted", { n: cards.length }));
      renderBrowser();
      start();
    });
  });
  // v3.5.9 offline/PWA: precached shell (see sw.js OFFLINE_SHELL)
  // + honest status — offline banner, back-online toast, and an
  // update toast when a new worker takes over.  Registration
  // failure (file://, old browser) never blocks the app.
  function refreshOfflineBar() {
    const bar = $("offline-bar");
    const offline = navigator.onLine === false;
    bar.hidden = !offline;
    if (offline) bar.textContent = t("offlineNow");
  }
  window.addEventListener("offline", refreshOfflineBar);
  window.addEventListener("online", () => {
    refreshOfflineBar();
    toast(t("onlineBack"));
  });
  refreshOfflineBar();
  if ("serviceWorker" in navigator &&
      location.protocol.startsWith("http")) {
    let hadController = !!navigator.serviceWorker.controller;
    navigator.serviceWorker.addEventListener(
      "controllerchange", () => {
        // First install also fires this; only a takeover of an
        // existing controller means a new version is ready.
        if (hadController) toast(t("updateReady"));
        hadController = true;
      });
    navigator.serviceWorker.register("sw.js").then((reg) => {
      if (reg.waiting && navigator.serviceWorker.controller) {
        toast(t("updateReady"));
      }
      reg.addEventListener("updatefound", () => {
        const worker = reg.installing;
        if (!worker) return;
        worker.addEventListener("statechange", () => {
          if (worker.state === "installed" &&
              navigator.serviceWorker.controller) {
            toast(t("updateReady"));
          } else if (worker.state === "activated" &&
                     !navigator.serviceWorker.controller) {
            toast(t("offlineReady"));
          }
        });
      });
    }).catch(() => {});
  }
  start();
}
