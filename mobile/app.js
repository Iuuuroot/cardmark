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


// v3.7.2 perf: cardId/search haystacks cached per card object
// (WeakMap, verified against current q/a/tags so edits never
// serve stale values).  A 5000-card render used to re-hash every
// card in every summary pass.
const _cardIdCache = new WeakMap();
const _searchCache = new WeakMap();
function cardId(card) {
  if (card && typeof card === "object") {
    const hit = _cardIdCache.get(card);
    if (hit && hit.q === card.q && hit.a === card.a) return hit.id;
  }
  let h1 = 0x811c9dc5, h2 = 0x01000193;
  const s = card.q + "\0" + card.a;
  for (let i = 0; i < s.length; i++) {
    h1 = Math.imul(h1 ^ s.charCodeAt(i), 0x01000193) >>> 0;
    h2 = Math.imul(h2 + s.charCodeAt(i), 31) >>> 0;
  }
  const id = h1.toString(16).padStart(8, "0") +
    h2.toString(16).padStart(8, "0");
  if (card && typeof card === "object") {
    _cardIdCache.set(card, { q: card.q, a: card.a, id });
  }
  return id;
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
  for (const field of ["due", "last_reviewed", "last",
                       "last_wrong"]) {
    if (field in out && out[field] != null) {
      out[field] = String(out[field]);
    }
  }
  if ("recent_results" in out) {
    // v3.6.1 mistake book: last answers, 1 = correct, 0 = wrong.
    const recent = Array.isArray(out.recent_results)
      ? out.recent_results
          .filter((x) => typeof x === "boolean" ||
                         (typeof x === "number" &&
                          Number.isFinite(x)))
          .map((x) => (x ? 1 : 0)).slice(-RECENT_RESULTS_MAX)
      : [];
    if (recent.length) out.recent_results = recent;
    else delete out.recent_results;
  }
  return out;
}
// v3.7.2 QA: assigning a "__proto__" key with [] would mutate
// the object's prototype instead of storing data (and JSON
// would then drop it).  defineProperty always creates a plain
// own data property, so hostile/corrupt keys round-trip safely.
function setOwn(obj, key, value) {
  Object.defineProperty(obj, key, { value, writable: true,
    enumerable: true, configurable: true });
  return obj;
}
function cleanStats(raw) {
  const out = {};
  if (!raw || typeof raw !== "object") return out;
  for (const [key, rec] of Object.entries(raw)) {
    const healed = cleanRecord(rec);
    if (healed) setOwn(out, String(key), healed);
  }
  return out;
}
function cleanDaily(raw) {
  const out = {};
  if (!raw || typeof raw !== "object") return out;
  for (const [day, entry] of Object.entries(raw)) {
    if (!entry || typeof entry !== "object") continue;
    // v3.6.1: junk date keys no longer pollute streak/heatmap.
    if (!/^\d{4}-\d{2}-\d{2}$/.test(String(day)) ||
        Number.isNaN(Date.parse(day + "T00:00:00Z")) ||
        new Date(day + "T00:00:00Z").toISOString()
          .slice(0, 10) !== String(day)) continue;
    setOwn(out, String(day), { reviewed: safeNum(entry.reviewed),
                         correct: safeNum(entry.correct) });
  }
  return out;
}
function dailyEntry(daily, day) {
  const entry = daily &&
    Object.prototype.hasOwnProperty.call(daily, day)
    ? daily[day] : null;
  if (!entry || typeof entry !== "object") {
    return { reviewed: 0, correct: 0 };
  }
  return { reviewed: safeNum(entry.reviewed),
           correct: safeNum(entry.correct) };
}

/* v3.7.2 QA: stored/imported content healing.  A deck whose
   cards carry numbers/objects instead of strings (hand-edited
   state, a damaged backup, another tab's older build) used to
   crash rendering (card.tags.length, esc(), cardId hashing).
   Every load / restore / cross-tab sync now passes through
   healState(), so the UI only ever sees well-typed cards. */
function cleanTextField(value) {
  if (typeof value === "string") return value;
  if (typeof value === "number" || typeof value === "boolean") {
    return String(value);
  }
  return "";
}
function cleanCard(raw) {
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) {
    return null;
  }
  const q = cleanTextField(raw.q ?? raw.question);
  const a = cleanTextField(raw.a ?? raw.answer);
  if (!q && !a) return null;
  const tags = [];
  for (const tag of Array.isArray(raw.tags) ? raw.tags : []) {
    const cleaned = cleanTextField(tag).trim().replace(/^#/, "");
    if (cleaned && !tags.includes(cleaned)) tags.push(cleaned);
  }
  const card = { ...raw, q, a, tags,
                 hint: cleanTextField(raw.hint) };
  delete card.question;
  delete card.answer;
  if ("cloze" in card) card.cloze = !!card.cloze;
  return card;
}
function cleanCards(raw) {
  if (!Array.isArray(raw)) return [];
  const cards = [];
  for (const entry of raw) {
    const card = cleanCard(entry);
    if (card) cards.push(card);
  }
  return cards;
}
function cleanDeck(raw, fallbackName) {
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) {
    return null;
  }
  const name = cleanTextField(raw.name).trim() ||
    fallbackName || "Deck";
  return { ...raw, name, favorite: !!raw.favorite,
           id: typeof raw.id === "string" && raw.id.trim()
             ? raw.id.trim() : null,
           cards: cleanCards(raw.cards) };
}
function cleanDecks(raw) {
  const decks = [];
  for (const entry of Array.isArray(raw) ? raw : []) {
    const deck = cleanDeck(entry);
    if (deck) decks.push(deck);
  }
  // Stable unique ids (folder membership keys off them).
  const used = new Set();
  for (const deck of decks) {
    if (deck.id && !used.has(deck.id)) used.add(deck.id);
    else deck.id = null;
  }
  let n = 1;
  for (const deck of decks) {
    if (!deck.id) {
      while (used.has("deck-" + n)) n++;
      deck.id = "deck-" + n;
      used.add(deck.id);
    }
  }
  return decks;
}
// Integer index, clamped into range: 1.5 / -3 / 999 / "x" /
// null can never address decks[activeDeck] out of bounds.
function clampActiveDeck(value, deckCount) {
  const count = safeNum(deckCount);
  if (!count || typeof value === "boolean") return 0;
  const n = Number(value);
  if (!Number.isFinite(n)) return 0;
  return Math.min(count - 1, Math.max(0, Math.floor(n)));
}
// Heal a parsed state object, or return null when it is not
// recognisably CardMark state at all (caller quarantines the
// raw text and falls back instead of silently discarding it).
function healState(raw) {
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) {
    return null;
  }
  if (!Array.isArray(raw.decks) && !Array.isArray(raw.cards)) {
    return null;
  }
  const state = { ...raw };
  state.lang = raw.lang === "en" ? "en" : "zh";
  state.theme = raw.theme === "night" ? "night" : "light";
  state.mode = cleanScope(raw.mode);
  state.shuffle = !!raw.shuffle;
  state.decks = cleanDecks(raw.decks);
  if (!state.decks.length) {
    state.decks = [{ id: "deck-1",
      name: state.lang === "en" ? "Sample deck" : "範例牌組",
      favorite: false, cards: cleanCards(raw.cards) }];
  }
  state.activeDeck = clampActiveDeck(raw.activeDeck,
                                     state.decks.length);
  state.cards = state.decks[state.activeDeck].cards;
  state.folders = cleanFolders(raw.folders);
  state.stats = cleanStats(raw.stats);
  state.daily = cleanDaily(raw.daily);
  state.dailyGoal = cleanDailyGoal(raw.dailyGoal);
  state.studyPlan = cleanStudyPlan(raw.studyPlan);
  state.deckCovers = cleanDeckCovers(raw.deckCovers);
  for (const key of Object.keys(state)) {
    if (key === "sprintBest" || key === "blocksBest" ||
        key.startsWith("matchBest")) {
      if (typeof state[key] !== "number" ||
          !Number.isFinite(state[key]) || state[key] < 0) {
        if (key.startsWith("matchBest")) delete state[key];
        else state[key] = 0;
      }
    }
  }
  return state;
}
// v3.7.2 QA (H5): importing a .md whose name already exists
// must never overwrite the old deck.  The import is renamed
// "name (2)", "name (3)", ... so both decks survive; the same
// applies to several same-named files in one batch, and the
// reported card total is the sum actually added.
function uniqueDeckName(name, takenNames) {
  const base = cleanTextField(name).trim() || "Deck";
  const taken = new Set(takenNames || []);
  if (!taken.has(base)) return base;
  let n = 2;
  while (taken.has(`${base} (${n})`)) n++;
  return `${base} (${n})`;
}
function planMdImport(existingNames, parsed) {
  const taken = [...(existingNames || [])];
  const decks = [], renamed = [];
  let total = 0;
  for (const entry of parsed || []) {
    const cards = cleanCards(entry && entry.cards);
    if (!cards.length) continue;
    const wanted = cleanTextField(entry.name).trim() || "Deck";
    const name = uniqueDeckName(wanted, taken);
    taken.push(name);
    if (name !== wanted) renamed.push({ from: wanted, to: name });
    decks.push({ name, favorite: false, cards });
    total += cards.length;
  }
  return { decks, renamed, total };
}

const RECENT_RESULTS_MAX = 10;  // v3.6.1 mistake-book window
const GRADES = { 1: 0, 2: 3, 3: 4, 4: 5 };
function sm2Update(rec, grade, today = new Date()) {
  const quality = GRADES[grade] ?? GRADES[3];  // unknown -> Good
  // v3.6.2: legacy mistake-book cards demote on first correct,
  // not graduate instantly (seed the historical miss below).
  const legacyInBook = !recentResults(rec).length &&
    mistakeScore(rec) > 0;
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
  rec.due = localDayKey(due);
  rec.last = localDayKey(today);
  // v3.6.1: feed the mistake book (mirrors flashdrill.sm2_update).
  const recent = recentResults(rec);
  if (!recent.length && legacyInBook) recent.push(0);
  recent.push(quality < 3 ? 0 : 1);
  rec.recent_results = recent.slice(-RECENT_RESULTS_MAX);
  if (quality < 3) rec.last_wrong = rec.last;
  return rec;
}

function isDue(rec, today = new Date()) {
  if (!rec || !rec.due) return true;
  // v3.7.2: junk due values heal to due (mirrors desktop is_due);
  // a shaped-but-impossible day (2026-13-99) is junk too.
  const due = String(rec.due);
  if (!/^\d{4}-\d{2}-\d{2}$/.test(due)) return true;
  const month = Number(due.slice(5, 7)), day = Number(due.slice(8, 10));
  if (month < 1 || month > 12 || day < 1 || day > 31) return true;
  return due <= localDayKey(today);
}

function searchCards(cards, query) {
  const tokens = String(query || "").toLowerCase().split(/\s+/).filter(Boolean);
  if (!tokens.length) return cards.slice();
  return cards.filter((c) => {
    const tagsKey = (c.tags || []).join("\0");
    let hit = _searchCache.get(c);
    if (!hit || hit.q !== c.q || hit.a !== c.a ||
        hit.hint !== (c.hint || "") || hit.tags !== tagsKey) {
      const hay = (c.q + " " + c.a + " " + (c.hint || "") + " " +
        (c.tags || []).map((t) => "#" + t).join(" ") + " " +
        (c.tags || []).join(" "))
        .replace(/!\[[^\]]*\]\([^)]*\)/g, "").toLowerCase();
      hit = { q: c.q, a: c.a, hint: c.hint || "",
              tags: tagsKey, hay };
      _searchCache.set(c, hit);
    }
    return tokens.every((t) => hit.hay.includes(t));
  });
}

function filterCards(cards, stats, mode) {
  return cards.filter((c) => {
    const rec = stats[cardId(c)];
    if (mode === "due") return isDue(rec);
    if (mode === "missed") {
      // safeNum: junk string counters must not string-compare.
      return !!rec && safeNum(rec.wrong) > 0 &&
        safeNum(rec.wrong) >= safeNum(rec.right);
    }
    if (mode === "favorites") return !!(rec && rec.favorite);
    if (mode === "leeches") return isLeech(rec);
    if (mode === "mistakes") return inMistakeBook(rec);
    return true;
  });
}

/* ---- v3.5.9: starred-only practice + offline helpers ----
   The scope chips (all/due/missed/favorites/leeches) drive every
   practice mode, so starred practice is one scope with a quick
   entry.  An empty scope stays empty: modes say so instead of
   silently practising the whole deck. */
const PRACTICE_SCOPES = ["all", "due", "missed", "favorites",
                         "leeches", "mistakes"];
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
  // Mistake book drills weakest-first, not deck order.
  if (cleanScope(scope) === "mistakes") {
    return mistakeCards(cards || [], stats || {});
  }
  return filterCards(cards || [], stats || {}, cleanScope(scope));
}

/* ---- v3.6.1: mistake book (mirrors flashdrill.py) ----
   Wrong answers auto-collect; one correct demotes, two correct
   in a row graduates the card out.  Legacy records without
   recent_results score from lifetime counters at lower weight. */
const MISTAKE_GRADUATE_STREAK = 2;
function recentResults(rec) {
  if (!rec || !Array.isArray(rec.recent_results)) return [];
  return rec.recent_results
    .filter((x) => typeof x === "boolean" ||
                   (typeof x === "number" && Number.isFinite(x)))
    .map((x) => (x ? 1 : 0)).slice(-RECENT_RESULTS_MAX);
}
function mistakeScore(rec) {
  if (!rec || typeof rec !== "object") return 0;
  const recent = recentResults(rec);
  if (recent.length) {
    if (!recent.includes(0)) return 0;
    let trailing = 0;
    for (let i = recent.length - 1; i >= 0 && recent[i]; i--) {
      trailing++;
    }
    if (trailing >= MISTAKE_GRADUATE_STREAK) return 0;
    let score = 0;
    for (let age = 0; age < recent.length; age++) {
      if (!recent[recent.length - 1 - age]) {
        score += Math.pow(0.75, age);
      }
    }
    return score * Math.pow(0.5, trailing);
  }
  const right = safeNum(rec.right), wrong = safeNum(rec.wrong);
  if (!wrong) return 0;
  if (wrong >= right || !safeNum(rec.reps)) {
    return 0.4 + 0.1 * Math.min(wrong, 6);
  }
  return 0;
}
function inMistakeBook(rec) { return mistakeScore(rec) > 0; }
function mistakeCards(cards, stats) {
  const seen = new Set(), ranked = [];
  (cards || []).forEach((card, index) => {
    const id = cardId(card);
    if (seen.has(id)) return;
    seen.add(id);
    const rec = (stats || {})[id];
    const score = mistakeScore(rec);
    if (score <= 0) return;
    ranked.push({ card, index, score,
                  lastWrong: String((rec || {}).last_wrong || "") });
  });
  const validDay = (d) => /^\d{4}-\d{2}-\d{2}$/.test(d) &&
    !Number.isNaN(Date.parse(d + "T00:00:00Z")) &&
    new Date(d + "T00:00:00Z").toISOString().slice(0, 10) === d;
  ranked.sort((a, b) => b.score - a.score ||
    // Junk last_wrong dates sort last, never first (v3.6.2).
    ((validDay(b.lastWrong) ? b.lastWrong : "") <
     (validDay(a.lastWrong) ? a.lastWrong : "") ? -1 :
     (validDay(b.lastWrong) ? b.lastWrong : "") >
     (validDay(a.lastWrong) ? a.lastWrong : "") ? 1 : 0) ||
    a.index - b.index);
  return ranked.map((r) => r.card);
}
function mistakeSummary(cards, stats) {
  const unique = new Map();
  for (const card of cards || []) unique.set(cardId(card), card);
  let mistakes = 0;
  for (const card of unique.values()) {
    if (inMistakeBook((stats || {})[cardId(card)])) mistakes++;
  }
  const total = unique.size;
  return { total, mistakes,
           fraction: total ? mistakes / total : 0 };
}
// Static shell the service worker must precache for full offline
// use; tests cross-check this list against mobile/ on disk and
// sw.js so a new asset can never silently miss the cache.
const OFFLINE_SHELL = ["./", "index.html", "style.css", "app.js",
  "manifest.json", "icon-192.png", "icon-512.png", "icon.svg",
  "fonts/jf-openhuninn-2.1.woff2",
  "fonts/OFL-openhuninn.txt"];

function hintFor(card, lang = "zh") {
  if (typeof card.hint === "string" && card.hint) return card.hint;
  const text = String(card.a || "")
    .replace(/!\[[^\]]*\]\([^)]*\)/g, "")
    .replace(/^(```|~~~).*$/gm, "")
    .split(/\s+/).filter(Boolean).join(" ");
  const compact = text.replace(/ /g, "");
  // v3.7.2 QA: count/quote by code point, so an astral first
  // character (emoji, rare CJK) is never split into surrogates.
  const chars = [...compact];
  const parts = [];
  if (chars.length >= 3) {
    parts.push(lang === "zh" ? `開頭是「${chars[0]}」`
                             : `Starts with \u201c${chars[0]}\u201d`);
  }
  if (compact) {
    parts.push(lang === "zh" ? `共 ${chars.length} 字`
                             : `${chars.length} characters`);
  }
  const words = text.split(" ").filter(Boolean);
  if (words.length >= 3) {
    parts.push(lang === "zh" ? `${words.length} 個詞` : `${words.length} words`);
  }
  if (Array.isArray(card.tags) && card.tags.length) {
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

function longestStreakDays(daily) {
  // Longest run of study days ever; streak badges key off this so
  // they never re-lock when a current streak breaks (v3.6.1).
  const days = new Set();
  for (const day of Object.keys(daily || {})) {
    if (dailyEntry(daily, day).reviewed <= 0) continue;
    const parsed = Date.parse(day + "T00:00:00Z");
    if (!Number.isNaN(parsed)) days.add(parsed / 86400000);
  }
  let best = 0, run = 0, previous = null;
  for (const ordinal of [...days].sort((a, b) => a - b)) {
    run = previous !== null && ordinal === previous + 1 ? run + 1 : 1;
    best = Math.max(best, run);
    previous = ordinal;
  }
  return best;
}

function streakDays(daily, today = new Date()) {
  const key = (d) => localDayKey(d);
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
/* v3.6.2 Dictation: hear it, type what you heard (mirrors
   flashdrill.py dictation_plan).  Cloze cards read the full
   sentence and expect the missing part; normal cards read the
   answer; long-answer cards read the question instead. */
const DICTATION_ROUND_SIZE = 20;
const DICTATION_MAX_TEXT = 160;
const DICTATION_NORMAL_RATE = 0.95;
const DICTATION_SLOW_RATE = 0.65;
const TYPED_MODES = ["write", "spell", "dictation"];
function cleanSpeechRate(rate) {
  if (typeof rate === "boolean") return 1;
  const n = Number(rate);
  return Number.isFinite(n) && n > 0
    ? Math.min(1.5, Math.max(0.5, n)) : 1;
}
function dictationPlan(card) {
  const question = speechText(card.q);
  const answer = speechText(card.a);
  if (!question || !answer) return null;
  if (normalizeTypedAnswer(question) ===
      normalizeTypedAnswer(answer)) return null;
  if (String(card.q).includes("[...]")) {
    const parts = answer.split(/[;；]/).map((x) => x.trim())
      .filter(Boolean);
    let spoken = String(card.q);
    for (const part of parts) spoken = spoken.replace("[...]", part);
    spoken = speechText(spoken.replaceAll("[...]", " "));
    if (spoken && answer.length <= DICTATION_MAX_TEXT &&
        /[\p{L}\p{N}]/u.test(answer)) {
      return { kind: "cloze", speakText: spoken, expected: answer,
               prompt: card.q,
               language: detectSpeechLanguage(spoken) };
    }
  }
  if (answer.length <= DICTATION_MAX_TEXT &&
      /[\p{L}\p{N}]/u.test(answer)) {
    return { kind: "answer", speakText: answer, expected: answer,
             prompt: card.q, language: detectSpeechLanguage(answer) };
  }
  if (question.length <= DICTATION_MAX_TEXT &&
      /[\p{L}\p{N}]/u.test(question)) {
    return { kind: "question", speakText: question,
             expected: question, prompt: card.a,
             language: detectSpeechLanguage(question) };
  }
  return null;
}
function dictationHint(expected) {
  const display = speechText(expected) ||
    String(expected || "").trim();
  const first = [...display].find(
    (ch) => /[\p{L}\p{N}]/u.test(ch)) || "";
  return { first,
           characters: normalizeTypedAnswer(display)
             .replace(/ /g, "").length,
           words: display.split(/\s+/).filter(Boolean).length };
}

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
function editDistance(a, b, limit = null) {
  // Levenshtein; adjacent transposition costs 1 (appel ~ apple).
  // With a limit the DP stays in a diagonal band and returns
  // limit + 1 once the distance is known to exceed it (v3.6.1:
  // a huge paste must not freeze Write/Spell).
  if (a === b) return 0;
  const la = a.length, lb = b.length;
  if (limit !== null) {
    limit = Math.max(0, Math.floor(limit) || 0);
    if (Math.abs(la - lb) > limit) return limit + 1;
  }
  if (!la) return limit === null ? lb : Math.min(lb, limit + 1);
  if (!lb) return limit === null ? la : Math.min(la, limit + 1);
  const band = limit === null ? lb : limit;
  const inf = la + lb + 1;
  let prev2 = null, prev = Array.from({ length: lb + 1 }, (_, j) => j);
  for (let i = 1; i <= la; i++) {
    const cur = new Array(lb + 1).fill(inf);
    cur[0] = i;
    const lo = Math.max(1, i - band), hi = Math.min(lb, i + band);
    let rowMin = lo === 1 ? cur[0] : inf;
    for (let j = lo; j <= hi; j++) {
      const cost = a[i - 1] === b[j - 1] ? 0 : 1;
      cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost);
      if (prev2 && i > 1 && j > 1 &&
          a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) {
        cur[j] = Math.min(cur[j], prev2[j - 2] + 1);
      }
      rowMin = Math.min(rowMin, cur[j]);
    }
    if (limit !== null && rowMin > limit) return limit + 1;
    prev2 = prev; prev = cur;
  }
  return limit === null ? prev[lb] : Math.min(prev[lb], limit + 1);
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
    const d = editDistance(guess, v, nearThreshold(v.length));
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
  if (mode === "dictation") return dictationPlan(card) !== null;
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
    limit = mode === "spell" ? SPELL_ROUND_SIZE
      : mode === "dictation" ? DICTATION_ROUND_SIZE
      : WRITE_ROUND_SIZE;
  }
  const ranked = learnQueue(cards, stats, (cards || []).length, today);
  return ranked.filter((c) => typedEligible(c, mode))
    .slice(0, Math.max(0, limit));
}
function createTypedSession(cards, mode = "write",
                            clock = () => Date.now() / 1000) {
  mode = TYPED_MODES.includes(mode) ? mode : "write";
  const state = new Map();
  const queue = [];
  for (const card of cards || []) {
    const id = cardId(card);
    if (state.has(id) || !typedEligible(card, mode)) continue;
    state.set(id, { card, attempts: 0, wrong: 0, near: 0,
                    phase: "answering", done: false, grade: null,
                    firstTry: false, hintUsed: false,
                    plan: mode === "dictation"
                      ? dictationPlan(card) : null });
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
      if (!card) return "";
      const plan = state.get(queue[0]).plan;
      return plan ? plan.expected : speechText(card.a);
    },
    get prompt() {
      const card = session.current;
      if (!card) return "";
      const plan = state.get(queue[0]).plan;
      return plan ? plan.prompt : card.q;
    },
    get plan() {
      return queue.length ? state.get(queue[0]).plan : null;
    },
    get speakText() {
      const plan = session.plan;
      return plan ? plan.speakText : session.expected;
    },
    requestHint() {
      if (!queue.length) return dictationHint("");
      state.get(queue[0]).hintUsed = true;
      return dictationHint(session.expected);
    },
    hint(typed = "") {
      if (!queue.length) return spellHint("", typed);
      const s = state.get(queue[0]);
      if (mode === "dictation") {
        return spellHint(session.expected, typed,
                         s.hintUsed || s.wrong > 0 ? 1 : 0);
      }
      return spellHint(s.card.a, typed, s.wrong + s.near);
    },
    answer(typed) {
      if (!queue.length) return null;
      const s = state.get(queue[0]);
      const card = s.card;
      const checked = checkTypedForCard(
        typed, s.plan ? s.plan.expected : card.a,
        !!card.cloze || String(card.q).includes("[...]"));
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
        replay: (mode === "spell" || mode === "dictation") &&
          ["near", "wrong", "copy_wrong"].includes(result),
        hint: mode === "spell"
          ? spellHint(card.a, "", s.wrong + s.near)
          : mode === "dictation" && s.plan
            ? spellHint(s.plan.expected, "", s.hintUsed ? 1 : 0)
            : null,
        firstHint: mode === "dictation" && s.plan
          ? dictationHint(s.plan.expected) : null,
        speakText: s.plan ? s.plan.speakText : "",
      });
      if (result === "empty") return event();
      s.attempts++; attempts++;
      if (s.phase === "copying") {
        if (result === "correct") {
          result = "copy_correct"; finishedCard = true;
        } else { result = "copy_wrong"; s.wrong++; }
      } else if (result === "correct") {
        finishedCard = true;
        if (s.attempts === 1 && !s.hintUsed) {
          s.firstTry = true; firstTryCorrect++;
        }
      } else if (result === "near") {
        s.near++;
      } else {
        s.wrong++;
        if (mode === "spell") {
          const letters = spellHint(card.a).letters;
          if (s.wrong + s.near >= letters) s.phase = "copying";
        } else if (mode === "dictation") {
          s.hintUsed = true;
          if (s.wrong >= 2) s.phase = "copying";
        } else s.phase = "copying";
      }
      if (finishedCard) {
        grade = s.wrong && (mode !== "dictation" || s.wrong >= 2 ||
                            s.phase === "copying") ? 1
          : (s.near || s.hintUsed || s.wrong) ? 2 : 3;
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

/* ---- v3.6.2: keyboard shortcuts (mirrors flashdrill.py) ----
   One mapping for desktop + mobile external keyboards; the ?
   sheet renders KEYBOARD_SHORTCUTS.  Plain keys pause while
   typing; Ctrl/Cmd combos and Escape still work. */
const KEYBOARD_SHORTCUTS = [
  ["shortcuts", "?"], ["reveal", "Space"], ["grade", "1–4"],
  ["option", "A–D"], ["next", "N / →"], ["hint", "H"],
  ["favorite", "F"], ["read_aloud", "R"],
  ["read_slow", "Shift+R"], ["scope_prev", "["],
  ["scope_next", "]"], ["mistakes", "K"], ["starred", "*"],
  ["learn", "L"], ["write", "W"], ["spell", "S"],
  ["dictation", "D"], ["choice", "C"], ["test", "T"],
  ["exam", "X"], ["match", "G"], ["blocks", "B"],
  ["sprint", "V"], ["today", "Y"],
  ["stats", "I"], ["search", "/"], ["theme", "Shift+T"],
  ["language", "Shift+L"], ["undo", "Ctrl+Z"],
  ["new_card", "Ctrl+N"], ["close", "Esc"],
];
function shortcutAction(key, opts = {}) {
  const { ctrl = false, meta = false, shift = false, alt = false,
          typing = false, optionsVisible = false } = opts;
  if (alt) return null;
  const raw = String(key || "");
  const lowered = raw.toLowerCase();
  if (ctrl || meta) {
    return { z: "undo", f: "search", n: "new_card",
             "/": "shortcuts" }[lowered] || null;
  }
  if (lowered === "escape" || lowered === "esc") return "close";
  if (typing) return null;
  if (shift && { r: 1, t: 1, l: 1 }[lowered]) {
    return { r: "read_slow", t: "theme",
             l: "language" }[lowered];
  }
  if (optionsVisible && "abcd".includes(lowered) &&
      lowered.length === 1) {
    return "option_" + (lowered.charCodeAt(0) - 97);
  }
  if (["1", "2", "3", "4"].includes(lowered)) {
    return optionsVisible ? "option_" + (Number(lowered) - 1)
                          : "grade_" + lowered;
  }
  if (raw === "?") return "shortcuts";
  return { "?": "shortcuts", " ": "reveal", space: "reveal",
           spacebar: "reveal",
           n: "next", arrowright: "next", right: "next",
           h: "hint", f: "favorite", r: "read_aloud",
           "[": "scope_prev", "]": "scope_next",
           k: "mistakes", "*": "starred", l: "learn",
           w: "write", s: "spell", d: "dictation",
           c: "choice", t: "test", x: "exam", g: "match",
           b: "blocks", v: "sprint", y: "today", i: "stats",
           "/": "search" }[lowered] ||
    null;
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
  const decks = cleanDecks(state.decks && state.decks.length
    ? state.decks
    : (state.cards && state.cards.length
       ? [{ name: "Deck", favorite: false, cards: state.cards }]
       : []));
  const byId = {};
  for (const deck of decks) {
    for (const c of deck.cards) byId[cardId(c)] = c;
  }
  const stats = {};
  for (const [key, rec] of Object.entries(state.stats || {})) {
    if (!rec || typeof rec !== "object") continue;
    const entry = { ...rec };
    const card = Object.prototype.hasOwnProperty.call(byId, key)
      ? byId[key] : null;
    if (card) {
      if (entry.question == null) entry.question = card.q;
      if (entry.answer == null) entry.answer = card.a;
    }
    setOwn(stats, key, entry);
  }
  return {
    app: "cardmark", kind: BACKUP_KIND, backup_version: 1,
    app_version: "3.7.4",
    exported_at: exportedAt || new Date().toISOString(),
    stats, daily: state.daily || {},
    settings: { language: state.lang, theme: state.theme,
                mode: state.mode, shuffle: !!state.shuffle,
                daily_goal: cleanDailyGoal(state.dailyGoal),
                folders: cleanFolders(state.folders),
                study_plan: cleanStudyPlan(state.studyPlan),
                deck_covers: cleanDeckCovers(state.deckCovers),
                sprint_best: typeof state.sprintBest === "number"
                  ? state.sprintBest : 0 },
    decks: decks.map((d) => ({
      id: d.id || null, name: d.name, favorite: !!d.favorite,
      cards: d.cards })),
    // v3.7.2 QA: always an in-range integer, never 1.5 / -1.
    active_deck: clampActiveDeck(state.activeDeck, decks.length),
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
  // v3.6.1: junk backup_version (list/text) is a damaged backup,
  // not silently version 0 (mirrors desktop parse_backup).
  const rawVersion = data.backup_version ?? 0;
  const version = typeof rawVersion === "number" ||
      typeof rawVersion === "string"
    ? Number(rawVersion) : NaN;
  if (!Number.isFinite(version)) {
    throw new Error("backup file is damaged (bad version)");
  }
  if (version > 1) {
    throw new Error("backup was made by a newer CardMark version");
  }
  // v3.7.2 QA: decks/cards healed on the way in and
  // active_deck clamped to an in-range integer, so a damaged
  // backup can never address decks[1.5] / decks[-1] on restore.
  const decks = Array.isArray(data.decks)
    ? cleanDecks(data.decks) : null;
  return { stats: (data.stats && typeof data.stats === "object" &&
                   !Array.isArray(data.stats)) ? data.stats : {},
           // v3.7.2: junk daily/settings heal to {} on restore.
           daily: (data.daily && typeof data.daily === "object" &&
                   !Array.isArray(data.daily)) ? data.daily : {},
           settings: (data.settings &&
                      typeof data.settings === "object" &&
                      !Array.isArray(data.settings))
             ? data.settings : {},
           decks,
           active_deck: clampActiveDeck(data.active_deck,
                                        decks ? decks.length : 0),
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
    setOwn(incoming, id, entry);
  }
  let stats, daily;
  if (mode === "overwrite") {
    stats = incoming;
    daily = cleanDaily(backup.daily);
  } else {
    stats = cleanStats(
      JSON.parse(JSON.stringify(current.stats || {})));
    for (const [id, entry] of Object.entries(incoming)) {
      const old = Object.prototype.hasOwnProperty.call(stats, id)
        ? stats[id] : null;
      const [en, ed] = recordStrength(entry);
      const [on, od] = old ? recordStrength(old) : [-1, ""];
      if (!old || en > on || (en === on && ed >= od)) {
        if (old && old.favorite) entry.favorite = true;
        setOwn(stats, id, entry);
      } else if (entry.favorite) {
        old.favorite = true;
      }
    }
    daily = cleanDaily(
      JSON.parse(JSON.stringify(current.daily || {})));
    // v3.7.2 QA: merge only cleaned daily entries — junk day
    // keys ("__proto__", "2026-13-99", string counts) can no
    // longer pollute the prototype or the streak/heatmap.
    for (const [day, fresh] of
         Object.entries(cleanDaily(backup.daily))) {
      const old = dailyEntry(daily, day);
      setOwn(daily, day, {
        reviewed: Math.max(old.reviewed, fresh.reviewed),
        correct: Math.max(old.correct, fresh.correct) });
    }
  }
  const decks = Array.isArray(backup.decks)
    ? cleanDecks(backup.decks) : null;
  return { stats, daily,
           settings: (backup.settings &&
                      typeof backup.settings === "object" &&
                      !Array.isArray(backup.settings))
             ? backup.settings : {},
           decks,
           active_deck: clampActiveDeck(backup.active_deck,
                                        decks ? decks.length : 0) };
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
/* ---- v3.6.1: achievement badges (mirrors flashdrill.py) ----
   Pure derivation from existing data; names live in STR. */
const ACHIEVEMENT_BADGES = [
  ["first_steps", "\u{1F331}", "answers", 10],
  ["answers_100", "\u{1F4DA}", "answers", 100],
  ["answers_500", "\u{1F3AF}", "answers", 500],
  ["answers_1000", "\u{1F3C6}", "answers", 1000],
  ["streak_3", "\u{1F525}", "streak", 3],
  ["streak_7", "\u2B50", "streak", 7],
  ["streak_30", "\u{1F451}", "streak", 30],
  ["mastered_10", "\u{1F9E0}", "mastered", 10],
  ["mastered_50", "\u{1F48E}", "mastered", 50],
  ["mastered_100", "\u{1F393}", "mastered", 100],
  ["match_60", "\u26A1", "match", 60],
  ["match_30", "\u{1F680}", "match", 30],
];
function achievementBadges(cards, stats, daily, matchBestSeconds,
                           today = new Date()) {
  stats = stats || {}; daily = daily || {};
  const unique = new Map();
  for (const card of cards || []) unique.set(cardId(card), card);
  let cardAnswers = 0, mastered = 0;
  for (const id of unique.keys()) {
    const rec = stats[id] || {};
    cardAnswers += safeNum(rec.right) + safeNum(rec.wrong);
    if (masteryBucket(stats[id]) === "mastered") mastered++;
  }
  let dailyAnswers = 0;
  for (const day of Object.keys(daily)) {
    // v3.6.2: junk date keys cannot unlock answer badges.
    if (!/^\d{4}-\d{2}-\d{2}$/.test(day) ||
        Number.isNaN(Date.parse(day + "T00:00:00Z")) ||
        new Date(day + "T00:00:00Z").toISOString()
          .slice(0, 10) !== day) continue;
    dailyAnswers += dailyEntry(daily, day).reviewed;
  }
  const answers = Math.max(cardAnswers, dailyAnswers);
  const streak = Math.max(longestStreakDays(daily),
                          streakDays(daily, today));
  const bestNum = typeof matchBestSeconds === "boolean"
    ? NaN : Number(matchBestSeconds);
  const best = Number.isFinite(bestNum) && bestNum > 0 ? bestNum : 0;
  const currentByKind = { answers, streak, mastered,
    match: best ? Math.round(best * 10) / 10 : 0 };
  return ACHIEVEMENT_BADGES.map(([id, icon, kind, target]) => {
    const current = currentByKind[kind];
    const unlocked = kind === "match"
      ? !!best && best <= target : current >= target;
    const progress = kind === "match"
      ? (best ? Math.min(1, target / best) : 0)
      : Math.min(1, current / target);
    return { id, icon, kind, target, current, unlocked, progress };
  });
}
function achievementSummary(badges) {
  const total = (badges || []).length;
  const unlocked = (badges || []).filter((b) => b.unlocked).length;
  return { total, unlocked,
           fraction: total ? unlocked / total : 0 };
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
    // v3.7.2: junk string decks must not split into 1-letter keys.
    for (const key of Array.isArray(entry.decks)
           ? entry.decks : []) {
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
  // v3.7.2 QA: enforce the cap at creation time (cleanFolders
  // would otherwise silently drop the new folder on save).
  if (cleaned.length >= MAX_FOLDERS) {
    return { folders: cleaned, folder: null };
  }
  const used = new Set(cleaned.map((f) => f.id));
  let n = 1;
  while (used.has("folder-" + n)) n++;
  const folder = { id: "folder-" + n,
    name: String(name || "").trim().slice(0, 60) || "Folder",
    decks: [] };
  for (const key of deckKeys || []) {
    const k = String(key || "").trim();
    if (k && !folder.decks.includes(k)) folder.decks.push(k);
    if (folder.decks.length >= MAX_FOLDER_DECKS) break;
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
  let member = false, full = false;
  for (const folder of cleaned) {
    if (folder.id === folderId && key) {
      const at = folder.decks.indexOf(key);
      if (at >= 0) folder.decks.splice(at, 1);
      else if (folder.decks.length >= MAX_FOLDER_DECKS) {
        full = true;  // v3.7.2 QA: cap checked when adding
      } else { folder.decks.push(key); member = true; }
    }
  }
  return { folders: cleaned, member, full };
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
  for (const key of Array.isArray(folder && folder.decks)
         ? folder.decks : []) {
    const deck = index.get(String(key));
    for (const card of (deck && deck.cards) || []) {
      const id = cardId(card);
      if (!seen.has(id)) { seen.add(id); merged.push(card); }
    }
  }
  return merged;
}
function folderSummary(folder, decks, stats) {
  const keys = (Array.isArray(folder && folder.decks)
    ? folder.decks : []).map(String);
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
  // v3.7.2 QA: hasOwn, not `in` — "__proto__"/"constructor"
  // are inherited keys and must stay literal separators.
  if (Object.prototype.hasOwnProperty.call(named, text)) {
    return named[text];
  }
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
    daily, localDayKey(today)).reviewed;
  return { goal, today: done, remaining: Math.max(0, goal - done),
           ratio: Math.min(1, done / goal), reached: done >= goal };
}
function heatmapData(daily, weeks = 12, today = new Date()) {
  const out = [],
    days = Math.min(53, Math.max(1, Math.floor(weeks) || 1)) * 7;
  for (let offset = days - 1; offset >= 0; offset--) {
    const day = new Date(today);
    day.setDate(day.getDate() - offset);
    const key = localDayKey(day);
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
  stats = stats || {}; daily = daily || {};
  // v3.6.1: duplicate card ids count once (folder decks).
  const unique = new Map();
  for (const c of cards || []) unique.set(cardId(c), c);
  cards = [...unique.values()];
  const right = cards.reduce(
    (n, c) => n + safeNum((stats[cardId(c)] || {}).right), 0);
  const wrong = cards.reduce(
    (n, c) => n + safeNum((stats[cardId(c)] || {}).wrong), 0);
  const goalInfo = dailyGoalProgress(daily, goal, today);
  const week = [];
  for (let offset = 6; offset >= 0; offset--) {
    const day = new Date(today);
    day.setDate(day.getDate() - offset);
    const key = localDayKey(day);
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
    // v3.7.0 regression: junk date keys / string counts used
    // to inflate (or string-concatenate) the lifetime total.
    totalReviewed: Object.keys(daily).reduce(
      (n, day) => n + (isIsoDay(day)
        ? dailyEntry(daily, day).reviewed : 0), 0),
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



/* ---- v3.7.0: study plan, share packs, typing sprint ----
   Mirrors flashdrill.py.  Study plan = target date + daily
   new/review quotas -> today's quota, SM-2 due-distribution
   forecast, ahead/behind projection, streak reminder copy.
   Share pack = one .cardmark.json (image references listed,
   files not embedded) + CM1. copyable share code.  Sprint =
   timed typing game, no SM-2/daily side effects. */
function localDayKey(date = new Date()) {
  // v3.7.0 regression: day keys used toISOString() (UTC), so in
  // Taiwan (UTC+8) the daily goal / streak / due date rolled
  // over at 08:00 local instead of midnight.  Local components
  // only, everywhere a calendar day is meant.
  const d = date instanceof Date ? date : new Date(date);
  const pad = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-` +
    pad(d.getDate());
}
function parseDayKey(key) {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(key || ""));
  if (!m) return null;
  const d = new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]));
  return localDayKey(d) === String(key) ? d : null;
}
function isIsoDay(key) { return parseDayKey(key) !== null; }
function addDays(date, n) {
  const d = new Date(date.getFullYear(), date.getMonth(),
                     date.getDate());
  d.setDate(d.getDate() + n);
  return d;
}
const PLAN_DEFAULT_NEW = 10, PLAN_DEFAULT_REVIEW = 50;
const PLAN_MAX_NEW = 500, PLAN_MAX_REVIEW = 1000;
const PLAN_FORECAST_DAYS = 60;
function planInt(value, fallback, cap) {
  if (typeof value === "boolean") return fallback;
  const n = parseInt(value, 10);
  return Number.isFinite(n) ? Math.max(0, Math.min(cap, n))
                            : fallback;
}
function cleanStudyPlan(raw) {
  if (!raw || typeof raw !== "object") return null;
  let target = String(raw.target_date || raw.targetDate || "")
    .trim();
  if (target && !isIsoDay(target)) target = "";
  const hasQuota = "daily_new" in raw || "daily_review" in raw ||
    "dailyNew" in raw || "dailyReview" in raw;
  if (!target && !hasQuota) return null;
  return {
    target_date: target,
    daily_new: planInt(raw.daily_new ?? raw.dailyNew,
                       PLAN_DEFAULT_NEW, PLAN_MAX_NEW),
    daily_review: planInt(raw.daily_review ?? raw.dailyReview,
                          PLAN_DEFAULT_REVIEW, PLAN_MAX_REVIEW),
    reminder: raw.reminder !== false,
  };
}
function ceilDiv(total, per) {
  return per > 0 ? Math.ceil(Math.max(0, total) / per) : 0;
}
function studyReminder(info) {
  let code = "rest";
  if (info.active) {
    if (info.status === "done") code = "plan_done";
    else if (info.todayTarget &&
             info.todayDone >= info.todayTarget) {
      code = "today_done";
    } else if (info.streak > 0 && info.todayDone === 0) {
      code = "streak_risk";
    } else if (info.status === "behind" ||
               info.status === "past") code = "behind";
    else if (info.dueToday) code = "due_today";
    else if (info.unseen) code = "start_new";
  } else if (info.streak > 0 && info.todayDone === 0) {
    code = "streak_risk";
  } else if (info.dueToday) code = "due_today";
  return { code, streak: info.streak,
           remaining: info.todayRemaining,
           dueToday: info.dueToday, daysLeft: info.daysLeft };
}
function studyPlanForecast(cards, stats, daily, plan,
                           today = new Date()) {
  daily = daily || {}; stats = stats || {};
  const cleaned = cleanStudyPlan(plan);
  const todayDate = addDays(today, 0);
  const unique = new Map();
  for (const c of cards || []) unique.set(cardId(c), c);
  let unseen = 0, learning = 0, mastered = 0;
  let dueToday = 0, overdue = 0;
  const dueBuckets = new Map(), seenDue = [];
  for (const cid of unique.keys()) {
    const rec = (stats[cid] &&
                 typeof stats[cid] === "object")
      ? stats[cid] : {};
    const right = safeNum(rec.right), wrong = safeNum(rec.wrong);
    if (right + wrong === 0) { unseen++; continue; }
    if (masteryBucket(rec) === "mastered") mastered++;
    else learning++;
    const dueDay = parseDayKey(rec.due) || todayDate;
    seenDue.push(dueDay);
    if (dueDay <= todayDate) {
      dueToday++;
      if (dueDay < todayDate) overdue++;
      const key = localDayKey(todayDate);
      dueBuckets.set(key, (dueBuckets.get(key) || 0) + 1);
    } else {
      const key = localDayKey(dueDay);
      dueBuckets.set(key, (dueBuckets.get(key) || 0) + 1);
    }
  }
  const info = {
    active: cleaned !== null, plan: cleaned,
    targetDate: cleaned ? cleaned.target_date : "",
    daysLeft: null, studyDays: null,
    total: unique.size, unseen, learning, mastered,
    dueToday, overdue, dueBeforeTarget: dueToday,
    beyondTarget: 0,
    dailyNew: cleaned ? cleaned.daily_new : 0,
    dailyReview: cleaned ? cleaned.daily_review : 0,
    requiredNew: 0, requiredReview: 0,
    newQuota: 0, reviewQuota: 0, todayTarget: 0,
    todayDone: dailyEntry(daily, localDayKey(todayDate)).reviewed,
    todayRemaining: 0, todayRatio: 0, todayPercent: 0,
    projectedFinish: "", slackDays: null,
    status: "none", forecast: [],
    streak: streakDays(daily, todayDate),
  };
  if (!cleaned) { info.reminder = studyReminder(info); return info; }
  let target = null;
  if (cleaned.target_date) {
    target = parseDayKey(cleaned.target_date);
    info.daysLeft = Math.round((target - todayDate) / 86400000);
    info.studyDays = target >= todayDate
      ? info.daysLeft + 1 : 0;
    info.dueBeforeTarget =
      seenDue.filter((d) => d <= target).length;
    info.beyondTarget =
      seenDue.filter((d) => d > target).length;
  }
  if (info.studyDays) {
    info.requiredNew = ceilDiv(unseen, info.studyDays);
    info.requiredReview =
      ceilDiv(info.dueBeforeTarget, info.studyDays);
  } else if (target) {
    info.requiredNew = unseen;
    info.requiredReview = dueToday;
  } else {
    info.requiredNew = Math.min(unseen, cleaned.daily_new);
    info.requiredReview =
      Math.min(dueToday, cleaned.daily_review);
  }
  info.newQuota = Math.min(unseen, Math.max(
    cleaned.daily_new, info.requiredNew));
  info.reviewQuota = Math.min(dueToday, Math.max(
    cleaned.daily_review, info.requiredReview));
  info.todayTarget = info.newQuota + info.reviewQuota;
  info.todayRemaining =
    Math.max(0, info.todayTarget - info.todayDone);
  if (info.todayTarget) {
    info.todayRatio =
      Math.min(1, info.todayDone / info.todayTarget);
    info.todayPercent =
      Math.round(100 * info.todayDone / info.todayTarget);
  } else { info.todayRatio = 1; info.todayPercent = 100; }
  let paceDays = 0, never = false;
  if (unseen) {
    if (cleaned.daily_new > 0) {
      paceDays = Math.max(paceDays,
        ceilDiv(unseen, cleaned.daily_new));
    } else never = true;
  }
  const reviewLoad = target ? info.dueBeforeTarget : dueToday;
  if (reviewLoad) {
    if (cleaned.daily_review > 0) {
      paceDays = Math.max(paceDays,
        ceilDiv(reviewLoad, cleaned.daily_review));
    } else never = true;
  }
  let finish = null;
  if (!never) {
    finish = paceDays ? addDays(todayDate, paceDays - 1)
                      : todayDate;
    info.projectedFinish = localDayKey(finish);
  }
  if (unseen === 0 && dueToday === 0) info.status = "done";
  else if (target && target < todayDate) info.status = "past";
  else if (!target) info.status = "on_track";
  else if (never || (finish && finish > target)) {
    info.status = "behind";
  } else {
    const slack = Math.round((target - finish) / 86400000);
    info.slackDays = slack;
    info.status = slack >= Math.max(
      3, Math.floor((info.studyDays || 0) / 5))
      ? "ahead" : "on_track";
  }
  if (target && finish && info.slackDays === null) {
    info.slackDays = Math.round((target - finish) / 86400000);
  }
  const horizon = Math.min(PLAN_FORECAST_DAYS,
    info.studyDays ? info.studyDays : 14);
  const plannedPerDay = Math.max(
    cleaned.daily_new, info.requiredNew);
  let remainingNew = unseen;
  const newByDay = [];
  for (let i = 0; i < horizon; i++) {
    const take = Math.min(remainingNew, plannedPerDay);
    newByDay.push(take); remainingNew -= take;
  }
  for (let offset = 0; offset < horizon; offset++) {
    const day = addDays(todayDate, offset);
    const existing = dueBuckets.get(localDayKey(day)) || 0;
    let returns = 0;
    if (offset >= 1) returns += newByDay[offset - 1];
    if (offset >= 7) returns += newByDay[offset - 7];
    const load = existing + returns;
    info.forecast.push({
      date: localDayKey(day), due: existing,
      new: newByDay[offset], reviewLoad: load,
      total: newByDay[offset] + load,
    });
  }
  info.reminder = studyReminder(info);
  return info;
}

const SHARE_KIND = "cardmark-share", SHARE_VERSION = 1;
const SHARE_MAX_CARDS = 10000, SHARE_MAX_FIELD = 100000;
const SHARE_CODE_PREFIX = "CM1.";
const SHARE_CODE_MAX_CHARS = 200000;
const SHARE_IMAGE_NOTE =
  "Image files are not embedded in this pack; card text keeps " +
  "its Markdown image references (listed under \"images\"), so " +
  "photo cards show a placeholder until the image files are " +
  "placed next to the deck. / 圖片檔案未內嵌於分享包；卡片文字" +
  "保留 Markdown 圖片引用（見 images 清單），照片卡在圖片檔案" +
  "放到牌組旁邊之前會顯示預留位置。";
function shareCardFields(card) {
  const src = card || {};
  const question = src.question ?? src.q ?? "";
  const answer = src.answer ?? src.a ?? "";
  const tags = [];
  for (const raw of Array.isArray(src.tags) ? src.tags : []) {
    const tag = String(raw).trim().replace(/^#/, "")
      .toLowerCase().slice(0, 64);
    if (tag && !tags.includes(tag)) tags.push(tag);
  }
  return {
    question: String(question || "").slice(0, SHARE_MAX_FIELD),
    answer: String(answer || "").slice(0, SHARE_MAX_FIELD),
    tags: tags.slice(0, 32),
    hint: String(src.hint || "").slice(0, SHARE_MAX_FIELD),
    cloze: !!src.cloze || String(question).includes("[...]"),
  };
}
function extractImageRefs(text) {
  const out = [];
  const re = /!\[([^\]]*)\]\(\s*(?:<([^>]+)>|([^\s)]+))\)/g;
  let m;
  while ((m = re.exec(String(text || ""))) !== null) {
    out.push({ alt: m[1], reference: m[2] || m[3] });
  }
  return out;
}
function makeSharePack(cards, name = "", exportedAt = null) {
  const entries = [], images = [];
  for (const card of cards || []) {
    const fields = shareCardFields(card);
    if (!fields.question.trim() && !fields.answer.trim()) {
      continue;
    }
    if (entries.length >= SHARE_MAX_CARDS) break;
    const index = entries.length;
    entries.push(fields);
    for (const side of ["question", "answer"]) {
      for (const img of extractImageRefs(fields[side])) {
        images.push({ card_index: index, side,
                      alt: img.alt,
                      reference: img.reference });
      }
    }
  }
  return {
    app: "cardmark", kind: SHARE_KIND,
    share_version: SHARE_VERSION, app_version: "3.7.4",
    name: String(name || "").trim().slice(0, 120) ||
      "CardMark deck",
    exported_at: exportedAt || new Date().toISOString(),
    card_count: entries.length, cards: entries,
    images, image_note: SHARE_IMAGE_NOTE,
  };
}
function parseSharePack(data) {
  if (typeof data === "string") {
    try { data = JSON.parse(stripBom(data)); }
    catch (e) {
      throw new Error(
        "not a CardMark share pack (bad JSON: " + e.message + ")");
    }
  }
  if (!data || typeof data !== "object" ||
      data.kind !== SHARE_KIND) {
    throw new Error("not a CardMark share pack file");
  }
  // v3.7.2 QA: strict version — "1abc" / 1.5 / "1" / missing
  // are damaged packs, not silently version 1.
  const version = data.share_version;
  if (typeof version !== "number" || !Number.isInteger(version) ||
      version < 1) {
    throw new Error("share pack is damaged (bad version)");
  }
  if (version > SHARE_VERSION) {
    throw new Error(
      "share pack was made by a newer CardMark version");
  }
  if (!Array.isArray(data.cards)) {
    throw new Error("share pack cards are damaged");
  }
  const cards = [];
  for (const entry of data.cards.slice(0, SHARE_MAX_CARDS)) {
    if (!entry || typeof entry !== "object") continue;
    const f = shareCardFields(entry);
    if (!f.question.trim() || !f.answer.trim()) continue;
    cards.push({ q: f.question, a: f.answer, tags: f.tags,
                 hint: f.hint, cloze: f.cloze });
  }
  if (!cards.length) {
    throw new Error("share pack contains no usable cards");
  }
  // v3.7.2 QA: a non-array images field is a friendly error,
  // not a string iterated character by character.
  if (data.images != null && !Array.isArray(data.images)) {
    throw new Error("share pack images are damaged");
  }
  let images = [];
  for (const entry of data.images || []) {
    if (entry && typeof entry === "object" &&
        typeof entry.reference === "string" && entry.reference) {
      images.push({
        card_index: safeNum(entry.card_index),
        side: String(entry.side || "question"),
        alt: String(entry.alt || ""),
        reference: String(entry.reference).slice(0, 2000),
      });
    }
  }
  if (!images.length) {
    cards.forEach((card, index) => {
      for (const [side, text] of
           [["question", card.q], ["answer", card.a]]) {
        for (const img of extractImageRefs(text)) {
          images.push({ card_index: index, side,
                        alt: img.alt,
                        reference: img.reference });
        }
      }
    });
  }
  return {
    name: String(data.name || "CardMark deck").slice(0, 120),
    cards, images, cardCount: cards.length,
    exportedAt: String(data.exported_at || ""),
    appVersion: String(data.app_version || ""),
    imageNote: String(data.image_note || SHARE_IMAGE_NOTE),
  };
}
function sharePackPreview(data) {
  const parsed = parseSharePack(data);
  const tags = [...new Set(
    parsed.cards.flatMap((c) => c.tags))].sort();
  const samples = parsed.cards.slice(0, 3).map((card) => {
    const text = speechText(card.q) || card.q.trim();
    return text.slice(0, 80) + (text.length > 80 ? "…" : "");
  });
  return { name: parsed.name, cardCount: parsed.cardCount,
           imageCount: parsed.images.length,
           tags: tags.slice(0, 12), samples,
           exportedAt: parsed.exportedAt,
           appVersion: parsed.appVersion };
}
function utf8ToBase64Url(text) {
  const bytes = new TextEncoder().encode(text);
  let binary = "";
  for (let i = 0; i < bytes.length; i += 8192) {
    binary += String.fromCharCode(
      ...bytes.subarray(i, i + 8192));
  }
  return btoa(binary).replace(/\+/g, "-").replace(/\//g, "_")
    .replace(/=+$/, "");
}
function base64UrlToUtf8(token) {
  const padded = token.replace(/-/g, "+").replace(/_/g, "/") +
    "=".repeat((4 - token.length % 4) % 4);
  const binary = atob(padded);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) {
    bytes[i] = binary.charCodeAt(i);
  }
  return new TextDecoder().decode(bytes);
}
function encodeShareCode(pack) {
  return SHARE_CODE_PREFIX + utf8ToBase64Url(JSON.stringify(pack));
}
function decodeShareCode(text) {
  const match = new RegExp(
    SHARE_CODE_PREFIX.replace(".", "\\.") +
    "[A-Za-z0-9_\\-]+").exec(String(text || ""));
  if (!match) {
    throw new Error("no CardMark share code found in text");
  }
  const token = match[0].slice(SHARE_CODE_PREFIX.length);
  if (token.length > SHARE_CODE_MAX_CHARS) {
    throw new Error("share code is too large");
  }
  let raw;
  try { raw = base64UrlToUtf8(token); }
  catch (e) {
    throw new Error("share code is damaged (" + e.message + ")");
  }
  return parseSharePack(raw);
}
function shareText(pack, language = "zh", includeCode = true) {
  const name = String(pack.name || "CardMark deck");
  const count = safeNum(pack.card_count) ||
    (pack.cards || []).length;
  const imageCount = (pack.images || []).length;
  let code = includeCode ? encodeShareCode(pack) : "";
  if (code.length > 8000) code = "";
  const lines = language === "en" ? [
    `📚 CardMark deck: ${name} (${count} cards)`,
    "Import: open CardMark → Share pack → Import, then pick " +
      "the .cardmark.json file" +
      (code ? " or paste the share code below." : "."),
  ] : [
    `📚 CardMark 牌組：${name}（${count} 張卡）`,
    "匯入方式：開啟 CardMark → 分享包 → 匯入，選擇 " +
      ".cardmark.json 檔案" +
      (code ? "，或貼上下方的分享碼。" : "。"),
  ];
  if (imageCount) {
    lines.push(language === "en"
      ? `Note: ${imageCount} image reference(s) are listed in ` +
        "the pack; image files are not embedded."
      : `注意：分享包內列出 ${imageCount} 個圖片引用；` +
        "圖片檔案本身未內嵌。");
  }
  if (code) lines.push(code);
  return lines.join("\n");
}

const SPRINT_DEFAULT_SECONDS = 60;
const SPRINT_MIN_SECONDS = 15, SPRINT_MAX_SECONDS = 300;
function cleanSprintSeconds(value) {
  if (typeof value === "boolean") return SPRINT_DEFAULT_SECONDS;
  const n = parseInt(value, 10);
  return Number.isFinite(n)
    ? Math.max(SPRINT_MIN_SECONDS,
               Math.min(SPRINT_MAX_SECONDS, n))
    : SPRINT_DEFAULT_SECONDS;
}
function sprintPool(cards) { return blocksPool(cards); }
function createSprintGame(cards, seconds = SPRINT_DEFAULT_SECONDS,
                          rng = Math.random,
                          clock = () => Date.now() / 1000) {
  const pool = sprintPool(cards);
  const totalSeconds = cleanSprintSeconds(seconds);
  const started = clock();
  let finishedAt = null, queue = [], lastId = null;
  const game = {
    pool, seconds: totalSeconds, score: 0, correct: 0,
    near: 0, wrong: 0, skipped: 0, attempts: 0, combo: 0,
    bestCombo: 0, current: null,
    get elapsed() {
      return Math.max(0,
        (finishedAt === null ? clock() : finishedAt) - started);
    },
    get remaining() {
      return Math.max(0, totalSeconds - game.elapsed);
    },
    get done() {
      if (!pool.length) return true;
      if (game.remaining <= 0) {
        if (finishedAt === null) {
          finishedAt = started + totalSeconds;
        }
        return true;
      }
      return false;
    },
    get prompt() { return game.current ? game.current.q : ""; },
    submit(typed) {
      if (game.done || !game.current) return event("done", null);
      const card = game.current;
      const checked = checkTypedAnswer(typed, card.a);
      if (checked.result === "empty") return event("empty", card);
      game.attempts++;
      const answerLen = normalizeTypedAnswer(card.a)
        .replace(/ /g, "").length;
      let points = 0, result;
      if (checked.result === "correct") {
        points = 100 + Math.min(50, answerLen * 2) +
          Math.min(game.combo, 20) * 5;
        game.score += points; game.correct++;
        game.combo++;
        game.bestCombo = Math.max(game.bestCombo, game.combo);
        result = "correct";
      } else if (checked.result === "near") {
        points = 25 + Math.min(game.combo, 20) * 2;
        game.score += points; game.near++;
        game.combo = Math.floor(game.combo / 2);
        result = "near";
      } else {
        game.wrong++; game.combo = 0; result = "wrong";
      }
      spawn();
      return event(result, card, points);
    },
    skip() {
      if (game.done || !game.current) return event("done", null);
      const card = game.current;
      game.skipped++; game.combo = 0;
      spawn();
      return event("skipped", card);
    },
    report() {
      const settled = game.correct + game.near + game.wrong;
      return { score: game.score, correct: game.correct,
               near: game.near, wrong: game.wrong,
               skipped: game.skipped, attempts: game.attempts,
               bestCombo: game.bestCombo,
               accuracy: settled ? game.correct / settled : 0,
               seconds: totalSeconds,
               elapsedSeconds: Math.round(game.elapsed * 10) / 10,
               done: game.done, pool: pool.length };
    },
  };
  function spawn() {
    if (!pool.length) { game.current = null; return; }
    if (!queue.length) {
      queue = pool.slice();
      for (let i = queue.length - 1; i > 0; i--) {
        const j = Math.floor(rng() * (i + 1));
        [queue[i], queue[j]] = [queue[j], queue[i]];
      }
      if (queue.length > 1 &&
          cardId(queue[queue.length - 1]) === lastId) {
        [queue[queue.length - 1], queue[0]] =
          [queue[0], queue[queue.length - 1]];
      }
    }
    game.current = queue.pop();
    lastId = cardId(game.current);
  }
  function event(result, card, points = 0) {
    return { result, card, points, score: game.score,
             combo: game.combo, bestCombo: game.bestCombo,
             correct: game.correct, near: game.near,
             wrong: game.wrong, skipped: game.skipped,
             attempts: game.attempts,
             remaining: Math.round(game.remaining * 10) / 10,
             done: game.done,
             expected: card ? speechText(card.a) : "" };
  }
  spawn();
  return game;
}
function checkTypedForCard(typed, expected, cloze = false) {
  // v3.7.0 regression: multi-blank cloze ("France; Germany")
  // accepted just one part via the alternatives splitter.
  if (!cloze) return checkTypedAnswer(typed, expected);
  const parts = String(speechText(expected) || "")
    .split(/[;；]/).map(normalizeTypedAnswer).filter(Boolean);
  if (parts.length < 2) return checkTypedAnswer(typed, expected);
  const display = speechText(expected) ||
    String(expected || "").trim();
  const guess = normalizeTypedAnswer(typed);
  if (!guess) {
    return { result: "empty", correct: false, near: false,
             distance: null, expected: display };
  }
  const joined = parts.join(" ");
  const typedParts = String(typed || "").split(/[;；,，、\n]+/)
    .map(normalizeTypedAnswer).filter(Boolean);
  if (guess === joined ||
      (typedParts.length === parts.length &&
       typedParts.every((p, i) => p === parts[i]))) {
    return { result: "correct", correct: true, near: false,
             distance: 0, expected: display };
  }
  const threshold = nearThreshold(joined.length);
  const distance = editDistance(guess, joined, threshold);
  const near = distance > 0 && distance <= threshold;
  return { result: near ? "near" : "wrong", correct: false,
           near, distance, expected: display };
}



/* ---- v3.7.2: deck covers + smart today recommendation ----
   Mirrors flashdrill.py.  Covers live in state.deckCovers
   ({deckId: {color, icon}}, additive — old state/backups mean
   derived defaults).  Today's picks compose mistakes + due +
   new under the plan quotas, smart-shuffled with a stable
   per-day hash order so dashboard and session agree. */
const DECK_COVER_COLORS = [
  ["ink", "#1C1C1E"], ["coral", "#FF6B5E"], ["amber", "#F5A623"],
  ["mint", "#2FBF8F"], ["sky", "#3B82F6"], ["violet", "#8B5CF6"],
  ["rose", "#EC4899"], ["teal", "#14B8A6"],
];
const DECK_COVER_ICONS = ["book", "star", "flame", "globe",
                          "target", "cards", "bulb", "moon"];
const DECK_COVER_GLYPHS = { book: "📖", star: "⭐", flame: "🔥",
  globe: "🌐", target: "🎯", cards: "🃏", bulb: "💡", moon: "🌙" };
const DECK_COVER_MAX = 200;
function coverHash(text) {
  let h = 0x811c9dc5;
  const s = String(text || "");
  for (let i = 0; i < s.length; i++) {
    h = Math.imul(h ^ s.charCodeAt(i), 0x01000193) >>> 0;
  }
  return h;
}
function coverDefault(deckKey) {
  const h = coverHash(deckKey);
  const color = DECK_COVER_COLORS[h % DECK_COVER_COLORS.length];
  const icon = DECK_COVER_ICONS[
    Math.floor(h / 256) % DECK_COVER_ICONS.length];
  return { color: color[0], icon, colorHex: color[1],
           glyph: DECK_COVER_GLYPHS[icon], custom: false };
}
function cleanDeckCover(raw, deckKey = "") {
  if (raw && typeof raw === "object" && !Array.isArray(raw)) {
    const color = DECK_COVER_COLORS.find(
      ([name]) => name === String(raw.color || ""));
    const icon = String(raw.icon || "");
    if (color && DECK_COVER_ICONS.includes(icon)) {
      return { color: color[0], icon, colorHex: color[1],
               glyph: DECK_COVER_GLYPHS[icon], custom: true };
    }
  }
  return coverDefault(deckKey);
}
function cleanDeckCovers(raw) {
  const covers = {};
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) {
    return covers;
  }
  for (const [key, value] of Object.entries(raw)) {
    if (Object.keys(covers).length >= DECK_COVER_MAX) break;
    const deckKey = String(key || "").trim().slice(0, 512);
    if (!deckKey || !value || typeof value !== "object") continue;
    const color = String(value.color || "");
    const icon = String(value.icon || "");
    if (DECK_COVER_COLORS.some(([name]) => name === color) &&
        DECK_COVER_ICONS.includes(icon)) {
      setOwn(covers, deckKey, { color, icon });
    }
  }
  return covers;
}
function deckCoverFor(covers, deckKey) {
  const cleaned = cleanDeckCovers(covers);
  return cleanDeckCover(cleaned[String(deckKey || "")],
                        String(deckKey || ""));
}
function setDeckCover(covers, deckKey, color, icon) {
  const cleaned = cleanDeckCovers(covers);
  const key = String(deckKey || "").trim().slice(0, 512);
  if (!key) return cleaned;
  if (DECK_COVER_COLORS.some(([name]) => name === color) &&
      DECK_COVER_ICONS.includes(icon)) {
    setOwn(cleaned, key, { color, icon });
  } else {
    delete cleaned[key];
  }
  return cleaned;
}
const TODAY_DEFAULT_REVIEW = 40, TODAY_DEFAULT_NEW = 10;
const TODAY_MAX_SESSION = 200;
function smartShuffle(cards, seed = "") {
  // Precompute hash keys once (a comparator re-hashing per
  // comparison made 5000-card shuffles crawl).
  return (cards || [])
    .map((card) => ({ card, id: cardId(card),
                      key: coverHash(seed + "\0" + cardId(card)) }))
    .sort((a, b) => a.key - b.key ||
      (a.id < b.id ? -1 : a.id > b.id ? 1 : 0))
    .map((entry) => entry.card);
}
function todayRecommendation(cards, stats, daily, plan,
                             today = new Date()) {
  stats = stats || {};
  const info = studyPlanForecast(cards, stats, daily, plan, today);
  let reviewQuota = info.active ? info.reviewQuota
    : TODAY_DEFAULT_REVIEW;
  let newQuota = info.active ? info.newQuota : TODAY_DEFAULT_NEW;
  reviewQuota = Math.max(0, Math.min(TODAY_MAX_SESSION,
                                     reviewQuota));
  newQuota = Math.max(0, Math.min(TODAY_MAX_SESSION - reviewQuota,
                                  newQuota));
  const unique = new Map();
  for (const card of cards || []) {
    const id = cardId(card);
    if (!unique.has(id)) unique.set(id, card);
  }
  const mistakes = mistakeCards([...unique.values()], stats);
  const mistakeIds = new Set(mistakes.map((c) => cardId(c)));
  const due = [], fresh = [];
  for (const card of unique.values()) {
    if (mistakeIds.has(cardId(card))) continue;
    const rec = stats[cardId(card)] || {};
    const seen = safeNum(rec.right) + safeNum(rec.wrong) > 0;
    if (!seen) fresh.push(card);
    else if (isDue(rec, today)) due.push(card);
  }
  const seed = localDayKey(today);
  const dueShuffled = smartShuffle(due, seed + ":due");
  const newShuffled = smartShuffle(fresh, seed + ":new");
  const mistakeCap = reviewQuota
    ? Math.max(1, Math.ceil(reviewQuota / 2)) : 0;
  const pickedM = mistakes.slice(0, mistakeCap);
  const pickedD = dueShuffled.slice(
    0, Math.max(0, reviewQuota - pickedM.length));
  const pickedN = newShuffled.slice(0, newQuota);
  const picked = [...pickedM, ...pickedD, ...pickedN];
  const target = reviewQuota + newQuota;
  if (picked.length < target) {
    const chosen = new Set(picked.map((c) => cardId(c)));
    // New cards never backfill past their quota (mirrors desktop).
    for (const [pool, bucket] of [[mistakes, pickedM],
                                  [dueShuffled, pickedD]]) {
      for (const card of pool) {
        if (picked.length >= target) break;
        if (!chosen.has(cardId(card))) {
          chosen.add(cardId(card));
          picked.push(card);
          bucket.push(card);
        }
      }
    }
  }
  const queues = [pickedM.slice(), pickedD.slice(),
                  pickedN.slice()];
  const session = [];
  while (queues.some((q) => q.length)) {
    for (const slot of [0, 1, 1, 2]) {
      if (queues[slot].length) session.push(queues[slot].shift());
    }
  }
  return { cards: session, total: session.length,
           mistakes: pickedM.length, due: pickedD.length,
           new: pickedN.length,
           availableMistakes: mistakes.length,
           availableDue: due.length,
           availableNew: fresh.length,
           reviewQuota, newQuota, planActive: info.active,
           date: seed,
           status: session.length ? "ready" : "empty" };
}

/* ---- v3.7.3 pure helpers: session persistence, focus trap,
   exam lock.  Session records carry card ids only — never
   question/answer text — and only for kinds whose whole state
   is (queue, index): normal and multiple choice (options are
   rebuilt on render).  Exam/learn/typed/test sessions hold
   internal state a queue cannot reproduce, so they are never
   persisted; a reload simply starts fresh instead of resuming
   a half-true (or, for exams, cheat-able) session. ---- */
const SESSION_PERSIST_VERSION = 1;
const SESSION_MAX_AGE_MS = 24 * 60 * 60 * 1000;
const SESSION_MAX_QUEUE = 10000;
const SESSION_PERSIST_KINDS = ["normal", "mc"];
function cleanSessionCount(value) {
  const n = Math.floor(Number(value));
  return Number.isFinite(n) && n > 0 ? n : 0;
}
function makePersistedSession(input, now = Date.now()) {
  if (!input || typeof input !== "object" || input.exam) return null;
  if (!SESSION_PERSIST_KINDS.includes(input.practiceKind)) return null;
  const queueIds = (Array.isArray(input.queueIds)
    ? input.queueIds : [])
    .filter((id) => typeof id === "string" && id &&
            id.length <= 200)
    .slice(0, SESSION_MAX_QUEUE);
  if (!queueIds.length) return null;
  const index = Math.floor(Number(input.index));
  if (!Number.isFinite(index) || index >= queueIds.length) {
    return null;  // finished session: nothing to resume
  }
  const savedAt = Number(now);
  if (!Number.isFinite(savedAt) || savedAt <= 0) return null;
  const reviewed = cleanSessionCount(input.reviewed);
  return { v: SESSION_PERSIST_VERSION,
           deckId: typeof input.deckId === "string" &&
                   input.deckId.trim()
             ? input.deckId.trim().slice(0, 200) : null,
           deckName: typeof input.deckName === "string"
             ? input.deckName.slice(0, 200) : "",
           mode: cleanScope(input.mode),
           practiceKind: input.practiceKind,
           queueIds,
           index: Math.max(0, index),
           // Revealed is never persisted: after a reload the
           // answer stays hidden until 顯示答案 is pressed.
           revealed: false,
           reviewed,
           correct: Math.min(reviewed,
                             cleanSessionCount(input.correct)),
           savedAt };
}
// Silent-drop parser: corrupt JSON, wrong version, a non-
// persistable kind (incl. a forged "exam"), an empty/oversized
// queue, a finished index, a future timestamp beyond clock
// skew, or an age over SESSION_MAX_AGE_MS all yield null.
function parsePersistedSession(raw, now = Date.now()) {
  let data = raw;
  if (typeof raw === "string") {
    if (!raw.trim()) return null;
    try { data = JSON.parse(raw); } catch (e) { return null; }
  }
  if (!data || typeof data !== "object" || Array.isArray(data)) {
    return null;
  }
  if (data.v !== SESSION_PERSIST_VERSION) return null;
  const savedAt = Number(data.savedAt);
  const at = Number(now);
  if (!Number.isFinite(savedAt) || !Number.isFinite(at)) return null;
  if (savedAt > at + 5 * 60 * 1000) return null;
  if (at - savedAt > SESSION_MAX_AGE_MS) return null;
  if (Array.isArray(data.queueIds) &&
      data.queueIds.length > SESSION_MAX_QUEUE) return null;
  // Rebuild through makePersistedSession so every field is
  // re-cleaned (extra fields, incl. any answer text a forged
  // record smuggled in, are dropped).
  return makePersistedSession(data, savedAt);
}
// Validate a parsed record against the live decks.  The deck
// must still exist (by id; by name only when the record has no
// id), queue ids that no longer exist are dropped, and the
// index lands on the first surviving card at/after the saved
// position — if none survives there, the session is done.
function validatePersistedSession(session, decks, now = Date.now()) {
  const clean = parsePersistedSession(session, now);
  if (!clean || !Array.isArray(decks)) return null;
  let deckIndex = -1;
  if (clean.deckId) {
    deckIndex = decks.findIndex((d) => d && d.id === clean.deckId);
  } else if (clean.deckName) {
    deckIndex = decks.findIndex((d) => d &&
                                d.name === clean.deckName);
  }
  if (deckIndex < 0) return null;
  const deck = decks[deckIndex];
  const byId = new Map();
  for (const card of Array.isArray(deck.cards) ? deck.cards : []) {
    if (card && typeof card === "object" &&
        !byId.has(cardId(card))) byId.set(cardId(card), card);
  }
  const cards = [], queueIds = [];
  let index = -1;
  clean.queueIds.forEach((id, at) => {
    const card = byId.get(id);
    if (!card) return;
    if (index < 0 && at >= clean.index) index = cards.length;
    cards.push(card);
    queueIds.push(id);
  });
  if (!cards.length || index < 0) return null;
  return { deckIndex, deckId: deck.id || clean.deckId,
           deckName: deck.name || clean.deckName,
           mode: clean.mode, practiceKind: clean.practiceKind,
           queueIds, cards, index, revealed: false,
           reviewed: clean.reviewed, correct: clean.correct,
           savedAt: clean.savedAt };
}
// Focus-trap arithmetic: given the focusable count, the index
// of the currently focused element (-1 when focus is outside
// the sheet), and Tab direction, return the index focus must
// move to, or null to let Tab proceed naturally inside.
function focusTrapTarget(count, currentIndex, shiftKey) {
  const n = Math.floor(Number(count));
  if (!Number.isFinite(n) || n <= 0) return null;
  const at = Math.floor(Number(currentIndex));
  if (!Number.isFinite(at) || at < 0 || at >= n) {
    return shiftKey ? n - 1 : 0;
  }
  if (shiftKey && at === 0) return n - 1;
  if (!shiftKey && at === n - 1) return 0;
  return null;
}
// Exam lock gate for search / card browser: while an exam is
// running neither may surface answer content.
function isExamLocked(exam) { return !!exam; }
function examLockGate(exam) {
  const locked = isExamLocked(exam);
  return { locked, showAnswers: !locked };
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
                     SPELL_ROUND_SIZE, DICTATION_ROUND_SIZE,
                     DICTATION_NORMAL_RATE, DICTATION_SLOW_RATE,
                     cleanSpeechRate, dictationPlan, dictationHint,
                     KEYBOARD_SHORTCUTS, shortcutAction,
                     BACKUP_KIND,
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
                     RECENT_RESULTS_MAX, mistakeScore, inMistakeBook,
                     mistakeCards, mistakeSummary, longestStreakDays,
                     ACHIEVEMENT_BADGES, achievementBadges,
                     achievementSummary,
                     OFFLINE_SHELL, safeNum, cleanStats, cleanDaily,
                     dailyEntry, localDayKey, parseDayKey,
                     isIsoDay, cleanStudyPlan,
                     studyPlanForecast, SHARE_KIND,
                     makeSharePack, parseSharePack,
                     sharePackPreview, encodeShareCode,
                     decodeShareCode, shareText,
                     cleanSprintSeconds, sprintPool,
                     createSprintGame, checkTypedForCard,
                     DECK_COVER_COLORS, DECK_COVER_ICONS,
                     DECK_COVER_GLYPHS, cleanDeckCover,
                     cleanDeckCovers, deckCoverFor, setDeckCover,
                     smartShuffle, todayRecommendation,
                     TODAY_DEFAULT_REVIEW, TODAY_DEFAULT_NEW,
                     setOwn, cleanCard, cleanCards, cleanDeck,
                     cleanDecks, clampActiveDeck, healState,
                     uniqueDeckName, planMdImport,
                     MAX_FOLDERS, MAX_FOLDER_DECKS,
                     SESSION_PERSIST_VERSION, SESSION_MAX_AGE_MS,
                     SESSION_MAX_QUEUE, SESSION_PERSIST_KINDS,
                     makePersistedSession, parsePersistedSession,
                     validatePersistedSession, focusTrapTarget,
                     isExamLocked, examLockGate };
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
      import: "匯入 .md", export: "匯出 .md", add: "＋ 新增卡", photo: "拍照",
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
      more: "⋯ 更多", moreTitle: "更多", image: "圖片",
      imageTitle: "圖片", moreGroupAdd: "新增與匯入", moreGroupDeck: "牌組",
      moreGroupIo: "匯入匯出", moreGroupOther: "其他",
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
      dictationMode: "聽寫模式",
      dictationBar: "聽寫模式 · 已完成 {m}/{n} · 聽語音寫下來",
      dictationChip: "🎧 聽語音，寫下聽到的內容",
      dictationPh: "寫下聽到的內容…",
      dictationWrong: "✗ 再聽一次（已給首字提示），或按慢速重播",
      dictationCopy: "✗ 正確內容：{a}\n請照著打對一次",
      dictationNo: "沒有適合聽寫的卡片（太長或只有圖片）",
      dictationDone: "聽寫完成！完成 {m}/{n} · 一次答對率 {acc} · 用時 {time}",
      dictationAgain: "再聽一輪",
      dictationReplay: "🔊 重播", dictationSlow: "🐢 慢速",
      dictationHintBtn: "首字提示",
      dictationHintText: "首字提示：「{first}」· 共 {characters} 字",
      dictationNoTts: "這台裝置不支援語音朗讀；可看題目線索＋首字提示繼續，或換裝置練習聽寫",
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
      examLocked: "🔒 考試進行中，搜尋與卡片瀏覽已鎖定，交卷後自動解鎖",
      sessionRestored: "✓ 已恢復上次進度（第 {i} / {n} 張）",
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
      folderDeleteConfirm: "刪除資料夾「{name}」？牌組與學習進度會保留。",
      folderLimit: "⚠ 資料夾已達上限（{n} 個），先刪除一個再新增",
      folderDeckLimit: "⚠ 一個資料夾最多放 {n} 個牌組",
      importRenamed: "同名牌組已保留，匯入的改名為「{names}」",
      storageSynced: "✓ 已同步其他分頁的更新",
      stateRecovered: "⚠ 本機資料損壞，已隔離備份並重置（範例牌組）",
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
      mistakes: "錯題本",
      mistakesPractice: "錯題本專練",
      mistakesCount: "答錯自動收集 · {n} 張（連對兩次畢業）",
      mistakesEmpty: "錯題本是空的，答錯的卡會自動收集到這裡。",
      mistakesStarted: "\u2717 錯題本 · {n} 張（最弱的先練，所有模式都只出錯題）",
      badgesTitle: "成就徽章",
      badgesCount: "已解鎖 {unlocked} / {total}",
      badgeProgress: "{current} / {target}",
      badgeMatchBest: "最佳 {seconds} 秒",
      badgeMatchNone: "尚未完成配對遊戲",
      badge_first_steps: "初試身手", badge_answers_100: "累積百題",
      badge_answers_500: "五百題挑戰", badge_answers_1000: "千題大師",
      badge_streak_3: "三日連續", badge_streak_7: "七日連續",
      badge_streak_30: "三十日連續", badge_mastered_10: "掌握十張",
      badge_mastered_50: "掌握五十張", badge_mastered_100: "掌握百張",
      badge_match_60: "配對一分鐘", badge_match_30: "配對三十秒",
      plan: "學習計畫", planTitle: "學習計畫排程",
      planHint: "設定目標日期（如考試日）與每日新卡／複習量，CardMark 會依 SM-2 到期分布自動算今日配額與完成預測。",
      planTarget: "目標日期（可留空）",
      planDailyNew: "每日新卡（張）",
      planDailyReview: "每日複習（張）",
      planReminder: "本地提醒（開啟 App 時提示）",
      planNotify: "開啟通知提醒",
      planNotifyOn: "✓ 通知提醒已開啟",
      planNotifyOff: "通知未授權或不支援，改用 App 內提醒",
      planSave: "儲存計畫", planClear: "清除計畫",
      planSaved: "✓ 學習計畫已儲存", planCleared: "學習計畫已清除",
      planBadDate: "日期格式不對，請選一個日期或留空只用每日配額。",
      planToday: "今日計畫 {done}/{target} 張 · 新卡 {new} · 複習 {review}",
      planNone: "尚未設定學習計畫 — 點這裡設定目標日期與每日配額",
      planStatusAhead: "超前進度", planStatusOnTrack: "進度正常",
      planStatusBehind: "落後進度，建議提高每日配額",
      planStatusDone: "計畫完成 🎉",
      planStatusPast: "目標日期已過，重新設定一個吧",
      planForecast: "目標 {target}（剩 {days} 天）· 預計 {finish} 完成 · 未學 {unseen} · 今日到期 {due}",
      planForecastNoTarget: "未學 {unseen} · 今日到期 {due} · 預計 {finish} 完成",
      reminderStreakRisk: "🔥 連續學習 {streak} 天 — 今天還沒開始，今日計畫還差 {remaining} 張，別讓連續紀錄中斷！",
      reminderBehind: "📅 學習計畫落後了 — 今日還差 {remaining} 張，目標剩 {days} 天。",
      reminderDueToday: "⏰ 今天有 {due} 張到期卡，今日計畫還差 {remaining} 張。",
      reminderTodayDone: "🎉 今日計畫完成！連續學習 {streak} 天。",
      reminderPlanDone: "🎓 學習計畫全部完成，太強了！",
      reminderStartNew: "🌱 今天來學新卡吧，今日計畫還差 {remaining} 張。",
      reminderRest: "☕ 今天沒有到期卡，可以休息或預習新卡。",
      share: "分享包", shareTitle: "分享包（.cardmark.json）",
      shareHint: "把目前牌組匯出成單一分享包檔案，或複製分享文字／分享碼傳給朋友；匯入時會先預覽張數與名稱，確認後才加入。",
      shareCurrent: "目前牌組：{name} · {count} 張卡 · {images} 個圖片引用",
      shareExportFile: "匯出分享包檔案",
      shareCopyText: "複製分享文字", shareCopyCode: "複製分享碼",
      shareImportFile: "匯入分享包檔案",
      sharePasteHint: "或貼上分享碼（CM1.…）",
      sharePasteImport: "用分享碼匯入",
      shareExported: "✓ 分享包已匯出",
      shareCopiedText: "✓ 分享文字已複製，貼給朋友即可",
      shareCopiedCode: "✓ 分享碼已複製",
      shareCopyFailed: "複製失敗，請長按選取文字手動複製",
      shareCodeTooBig: "牌組太大，分享碼不適合複製 — 請改用分享包檔案匯出。",
      shareBad: "分享包無法匯入：{e}",
      sharePreviewTitle: "匯入分享包預覽",
      sharePreview: "「{name}」· {count} 張卡 · {images} 個圖片引用",
      sharePreviewSamples: "預覽：{samples}",
      sharePreviewImages: "注意：圖片檔案未內嵌，照片卡會先顯示預留位置（引用清單在分享包內）。",
      shareConfirm: "確認匯入 {count} 張",
      shareDone: "✓ 已匯入分享包「{name}」{count} 張卡",
      shareEmpty: "目前沒有卡片可分享，先開啟或新增牌組。",
      sprintMode: "打字競速", sprintTitle: "打字競速（60 秒）",
      sprintHint: "限時打答案計分：答對得分＋連擊加成，差一點得部分分，跳過斷連擊。不影響 SM-2 進度。",
      sprintStatus: "⏱ {seconds} 秒 · 分數 {score} · 連擊 ×{combo} · 答對 {correct}",
      sprintBest: "最佳 {score} 分", sprintPh: "打出答案…",
      sprintSubmit: "送出", sprintSkip: "跳過",
      sprintRestart: "再來一局",
      sprintCorrect: "✓ +{points} 分",
      sprintNear: "差一點 +{points} 分（正確：{a}）",
      sprintWrong: "✗ 正確答案：{a}",
      sprintSkipped: "已跳過（正確：{a}）",
      sprintDone: "🏁 時間到！分數 {score} · 答對 {correct} · 最高連擊 ×{combo}",
      sprintRecord: "🏆 新紀錄！",
      sprintNo: "沒有適合打字競速的卡片（答案太長或只有圖片），換個範圍試試。",
      ariaPlan: "今日學習計畫", ariaShare: "分享包",
      todayTitle: "今日推薦",
      todayMix: "錯題 {mistakes} · 到期 {due} · 新卡 {new}",
      todayStart: "▶ 一鍵開始 {count} 張",
      todayEmpty: "今天沒有到期／錯題／新卡，休息一下 🎉",
      todayStarted: "今日推薦 {count} 張 · 錯題 {mistakes} · 到期 {due} · 新卡 {new}",
      todayNone: "今日推薦是空的 — 沒有到期、錯題或新卡",
      coverTitle: "牌組封面",
      coverHint: "為「{name}」選封面色與圖示（只存在本機，不改牌組檔）。",
      coverColor: "封面色", coverIcon: "圖示",
      coverReset: "恢復預設", coverDone: "完成",
      coverSaved: "✓ 封面已更新",
      ariaToday: "今日推薦", ariaCover: "自訂牌組封面",
      shortcut_today: "今日推薦一鍵開始",
      ariaSprint: "打字競速答案",
      shortcutsTitle: "鍵盤快捷鍵",
      shortcutsHint: "打字輸入時單鍵快捷鍵不會觸發；Ctrl 組合與 Esc 仍可用。",
      shortcut_shortcuts: "開啟快捷鍵一覽",
      shortcut_reveal: "顯示答案（只有此按鈕／空白鍵）",
      shortcut_grade: "評分：再來一次／困難／良好／簡單",
      shortcut_option: "選擇題選項 A–D",
      shortcut_next: "下一題（不評分）",
      shortcut_hint: "提示（聽寫：首字提示）",
      shortcut_favorite: "收藏／取消星號",
      shortcut_read_aloud: "朗讀／重播",
      shortcut_read_slow: "慢速重播（聽寫）",
      shortcut_scope_prev: "上一個練習範圍",
      shortcut_scope_next: "下一個練習範圍",
      shortcut_mistakes: "錯題本專練",
      shortcut_starred: "星號專練",
      shortcut_learn: "學習模式", shortcut_write: "書寫模式",
      shortcut_spell: "拼字模式", shortcut_dictation: "聽寫模式",
      shortcut_choice: "選擇題模式", shortcut_test: "測驗產生器",
      shortcut_exam: "計時考試", shortcut_match: "配對遊戲",
      shortcut_blocks: "方塊遊戲",
      shortcut_sprint: "打字競速", shortcut_stats: "統計頁",
      shortcut_search: "搜尋卡片",
      shortcut_theme: "切換淺色／夜晚",
      shortcut_language: "切換繁中／English",
      shortcut_undo: "復原上一次評分",
      shortcut_new_card: "新增卡片",
      shortcut_close: "關閉彈窗／返回",
      ariaCard: "字卡", ariaProgress: "練習進度",
      ariaScope: "練習範圍", ariaDashboard: "學習總覽",
      ariaStar: "收藏這張卡", ariaStarDeck: "收藏這個牌組",
      ariaTheme: "切換淺色／夜晚主題",
      ariaLanguage: "切換語言", ariaSearch: "搜尋卡片",
      ariaTyped: "輸入你的答案", ariaHeatmap: "近 12 週學習熱力圖",
      ariaBadges: "成就徽章列表", badgeUnlocked: "已解鎖",
      badgeLocked: "未解鎖",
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
      import: "Import .md", export: "Export .md", add: "+ New card",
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
      more: "⋯ More", moreTitle: "More", image: "Image",
      imageTitle: "Image", moreGroupAdd: "Add & import", moreGroupDeck: "Deck",
      moreGroupIo: "Import & export", moreGroupOther: "Other",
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
      dictationMode: "Dictation",
      dictationBar: "Dictation · done {m}/{n} · type what you hear",
      dictationChip: "🎧 Listen, then type what you hear",
      dictationPh: "Type what you hear…",
      dictationWrong: "✗ Listen again (first letter shown), or use slow replay",
      dictationCopy: "✗ It was: {a}\nType it correctly once",
      dictationNo: "No cards suit Dictation (too long or photo-only)",
      dictationDone: "Dictation complete! {m}/{n} done · first-try {acc} · {time}",
      dictationAgain: "Dictate again",
      dictationReplay: "🔊 Replay", dictationSlow: "🐢 Slow",
      dictationHintBtn: "First-letter hint",
      dictationHintText: "Starts with \u201c{first}\u201d · {characters} characters",
      dictationNoTts: "Speech is not supported here; use the clue + first-letter hint, or try Dictation on another device",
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
      examLocked: "🔒 Exam in progress — search and the card browser are locked until you hand in",
      sessionRestored: "✓ Resumed where you left off (card {i} / {n})",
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
      folderDeleteConfirm: "Delete folder \u201c{name}\u201d? Decks and progress are kept.",
      folderLimit: "⚠ Folder limit reached ({n}); delete one first",
      folderDeckLimit: "⚠ A folder holds at most {n} decks",
      importRenamed: "Existing deck kept; import renamed to \u201c{names}\u201d",
      storageSynced: "✓ Synced changes from another tab",
      stateRecovered: "⚠ Saved data was damaged; it was quarantined and reset",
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
      mistakes: "Mistakes",
      mistakesPractice: "Mistake book",
      mistakesCount: "Auto-collected misses \u00b7 {n} cards (two correct in a row graduates)",
      mistakesEmpty: "The mistake book is empty \u2014 missed cards collect here automatically.",
      mistakesStarted: "\u2717 Mistake book \u00b7 {n} cards (weakest first, every mode uses them)",
      badgesTitle: "Achievements",
      badgesCount: "{unlocked} of {total} unlocked",
      badgeProgress: "{current} / {target}",
      badgeMatchBest: "Best {seconds}s",
      badgeMatchNone: "No finished Match game yet",
      badge_first_steps: "First steps", badge_answers_100: "100 answers",
      badge_answers_500: "500 answers", badge_answers_1000: "1,000 answers",
      badge_streak_3: "3-day streak", badge_streak_7: "7-day streak",
      badge_streak_30: "30-day streak", badge_mastered_10: "10 mastered",
      badge_mastered_50: "50 mastered", badge_mastered_100: "100 mastered",
      badge_match_60: "Match under 1:00", badge_match_30: "Match under 0:30",
      plan: "Study plan", planTitle: "Study plan",
      planHint: "Set a target date (e.g. exam day) and daily new/review budgets; CardMark derives today's quota and a finish forecast from the SM-2 due distribution.",
      planTarget: "Target date (optional)",
      planDailyNew: "New cards per day",
      planDailyReview: "Reviews per day",
      planReminder: "Local reminder (on app open)",
      planNotify: "Enable notification reminder",
      planNotifyOn: "✓ Notification reminder on",
      planNotifyOff: "Notifications not granted or unsupported; in-app reminder instead",
      planSave: "Save plan", planClear: "Clear plan",
      planSaved: "✓ Study plan saved", planCleared: "Study plan cleared",
      planBadDate: "Pick a valid date, or leave it empty for quota-only.",
      planToday: "Today's plan {done}/{target} · new {new} · review {review}",
      planNone: "No study plan yet — tap to set a target date and daily quotas",
      planStatusAhead: "Ahead of schedule", planStatusOnTrack: "On track",
      planStatusBehind: "Behind — consider raising the daily quota",
      planStatusDone: "Plan complete 🎉",
      planStatusPast: "Target date passed — set a new one",
      planForecast: "Target {target} ({days} days left) · projected finish {finish} · unseen {unseen} · due today {due}",
      planForecastNoTarget: "Unseen {unseen} · due today {due} · projected finish {finish}",
      reminderStreakRisk: "🔥 {streak}-day streak — not started today, {remaining} cards left in today's plan. Keep it alive!",
      reminderBehind: "📅 The study plan is behind — {remaining} cards left today, {days} days to the target.",
      reminderDueToday: "⏰ {due} cards due today, {remaining} left in today's plan.",
      reminderTodayDone: "🎉 Today's plan complete! {streak}-day streak.",
      reminderPlanDone: "🎓 Study plan fully complete. Amazing!",
      reminderStartNew: "🌱 Learn some new cards today — {remaining} left in today's plan.",
      reminderRest: "☕ Nothing due today. Rest, or preview new cards.",
      share: "Share pack", shareTitle: "Share pack (.cardmark.json)",
      shareHint: "Export the current deck as one share-pack file, or copy share text / a share code for a friend; imports preview name and card count before anything is added.",
      shareCurrent: "Current deck: {name} · {count} cards · {images} image reference(s)",
      shareExportFile: "Export pack file",
      shareCopyText: "Copy share text", shareCopyCode: "Copy share code",
      shareImportFile: "Import pack file",
      sharePasteHint: "Or paste a share code (CM1.…)",
      sharePasteImport: "Import from code",
      shareExported: "✓ Share pack exported",
      shareCopiedText: "✓ Share text copied — paste it to a friend",
      shareCopiedCode: "✓ Share code copied",
      shareCopyFailed: "Copy failed — long-press to copy manually",
      shareCodeTooBig: "Deck too big for a copyable code — export the pack file instead.",
      shareBad: "Share pack cannot be imported: {e}",
      sharePreviewTitle: "Import share pack preview",
      sharePreview: "“{name}” · {count} cards · {images} image reference(s)",
      sharePreviewSamples: "Preview: {samples}",
      sharePreviewImages: "Note: image files are not embedded; photo cards show a placeholder first (references are listed in the pack).",
      shareConfirm: "Import {count} cards",
      shareDone: "✓ Imported share pack “{name}” ({count} cards)",
      shareEmpty: "No cards to share yet — open or add a deck first.",
      sprintMode: "Typing sprint", sprintTitle: "Typing sprint (60s)",
      sprintHint: "Type answers against the clock: correct scores with combo bonus, near misses score partly, skipping breaks the combo. SM-2 progress is untouched.",
      sprintStatus: "⏱ {seconds}s · score {score} · combo ×{combo} · correct {correct}",
      sprintBest: "Best {score}", sprintPh: "Type the answer…",
      sprintSubmit: "Submit", sprintSkip: "Skip",
      sprintRestart: "Play again",
      sprintCorrect: "✓ +{points}",
      sprintNear: "Near +{points} (answer: {a})",
      sprintWrong: "✗ Answer: {a}",
      sprintSkipped: "Skipped (answer: {a})",
      sprintDone: "🏁 Time! Score {score} · correct {correct} · best combo ×{combo}",
      sprintRecord: "🏆 New record!",
      sprintNo: "No cards suit the typing sprint (too long or photo-only) — try another scope.",
      ariaPlan: "Today's study plan", ariaShare: "Share pack",
      todayTitle: "Today's picks",
      todayMix: "Mistakes {mistakes} · due {due} · new {new}",
      todayStart: "▶ Start {count} cards",
      todayEmpty: "Nothing due, missed or new today — rest day 🎉",
      todayStarted: "Today's picks: {count} cards · mistakes {mistakes} · due {due} · new {new}",
      todayNone: "Today's picks are empty — nothing due, missed or new",
      coverTitle: "Deck cover",
      coverHint: "Pick a cover colour and icon for \u201c{name}\u201d (stored locally; the deck file is untouched).",
      coverColor: "Colour", coverIcon: "Icon",
      coverReset: "Reset to default", coverDone: "Done",
      coverSaved: "\u2713 Cover updated",
      ariaToday: "Today's picks", ariaCover: "Customise deck cover",
      shortcut_today: "Start today's picks",
      ariaSprint: "Typing sprint answer",
      shortcutsTitle: "Keyboard shortcuts",
      shortcutsHint: "Single-key shortcuts pause while you type; Ctrl combos and Esc still work.",
      shortcut_shortcuts: "Open this shortcut sheet",
      shortcut_reveal: "Show answer (button / Space only)",
      shortcut_grade: "Grade Again / Hard / Good / Easy",
      shortcut_option: "Pick multiple-choice option A–D",
      shortcut_next: "Next card (no grade)",
      shortcut_hint: "Hint (Dictation: first letter)",
      shortcut_favorite: "Star / unstar card",
      shortcut_read_aloud: "Read aloud / replay",
      shortcut_read_slow: "Slow replay (Dictation)",
      shortcut_scope_prev: "Previous practice scope",
      shortcut_scope_next: "Next practice scope",
      shortcut_mistakes: "Mistake-book practice",
      shortcut_starred: "Starred-only practice",
      shortcut_learn: "Learn mode", shortcut_write: "Write mode",
      shortcut_spell: "Spell mode",
      shortcut_dictation: "Dictation mode",
      shortcut_choice: "Multiple-choice mode",
      shortcut_test: "Test generator",
      shortcut_exam: "Timed exam", shortcut_match: "Match game",
      shortcut_blocks: "Blocks game",
      shortcut_sprint: "Typing sprint",
      shortcut_stats: "Statistics page",
      shortcut_search: "Search cards",
      shortcut_theme: "Toggle light / night",
      shortcut_language: "Toggle 繁中 / English",
      shortcut_undo: "Undo last grade",
      shortcut_new_card: "New card",
      shortcut_close: "Close sheet / go back",
      ariaCard: "Flashcard", ariaProgress: "Practice progress",
      ariaScope: "Practice scope", ariaDashboard: "Study overview",
      ariaStar: "Star this card", ariaStarDeck: "Star this deck",
      ariaTheme: "Toggle light / night theme",
      ariaLanguage: "Switch language", ariaSearch: "Search cards",
      ariaTyped: "Type your answer",
      ariaHeatmap: "Study heatmap, last 12 weeks",
      ariaBadges: "Achievement badges",
      badgeUnlocked: "unlocked", badgeLocked: "locked",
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
  // v3.7.2 QA (H2): damaged state is quarantined under a
  // separate key before any reset, so the raw bytes survive
  // for recovery; a parse failure on the main key still tries
  // the legacy key instead of giving up on both.
  let state = null, stateRecovered = false;
  function quarantineState(storageKey, raw) {
    try { localStorage.setItem(storageKey + ".corrupt", raw); }
    catch (e) { /* full/blocked storage: reset still proceeds */ }
    stateRecovered = true;
  }
  function readStoredState(storageKey) {
    let raw = null;
    try { raw = localStorage.getItem(storageKey); }
    catch (e) { return null; }
    if (raw == null || raw === "") return null;
    try {
      const healed = healState(JSON.parse(raw));
      if (healed) return healed;
    } catch (e) { /* fall through to quarantine */ }
    quarantineState(storageKey, raw);
    return null;
  }
  state = readStoredState(KEY);
  if (!state) {  // migrate pre-v3.2 data, keep the old key intact
    state = readStoredState(LEGACY_KEY);
    if (state) {
      const migrated = state;
      try { localStorage.setItem(KEY, JSON.stringify(migrated)); }
      catch (e) { /* save() will retry on first render */ }
    }
  }
  if (!state) {
    state = healState({ cards: parseDeck(SAMPLE_DECK), stats: {},
      daily: {}, lang: "zh", mode: "all", shuffle: false,
      theme: "light" });
  }
  function applyTheme() {
    document.documentElement.dataset.theme = state.theme;
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.content = state.theme === "night" ? "#0b0b0f" : "#ffffff";
  }
  applyTheme();
  let queue = [], index = 0, revealed = false, reviewed = 0, correct = 0;
  let lastGradeUndo = null;  // v3.6.2 Ctrl+Z
  // v3.7.2 QA: every new session (start / deck / mode switch)
  // bumps the token and drops the undo snapshot, so a pending
  // MC timeout or Ctrl+Z can never grade into a later session
  // that happens to show the same card again.
  let sessionToken = 0;
  function bumpSession() {
    sessionToken++;
    lastGradeUndo = null;
  }
  // v3.7.2 QA (M4): a finished Learn/Write/Exam screen is a
  // descriptor render() re-applies, so switching language or
  // theme re-renders it (in the new language) instead of
  // wiping it back to the empty state.
  let doneScreen = null;  // {text: () => string, againLabel,
                          //  again: () => void}
  let lastTestReport = null;  // {report, config} for re-render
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
    const s = (STR[state.lang] || STR.zh)[k] || k;
    if (typeof s !== "string") return s;  // e.g. grades array
    // v3.7.2 QA (L1): replacer function, single pass — a value
    // containing "$&" / "$'" / "{other}" stays literal.
    return s.replace(/\{(\w+)\}/g, (match, name) =>
      vars && Object.prototype.hasOwnProperty.call(vars, name)
        ? String(vars[name] ?? "") : match);
  };
  const testKindKey = (kind) =>
    "testKind" + kind[0].toUpperCase() + kind.slice(1);
  const testChipKey = (kind) =>
    "testChip" + kind[0].toUpperCase() + kind.slice(1);
  let lastSavedJson = null;
  function save() {
    ensureDeckIds(state);
    state.folders = cleanFolders(state.folders);
    state.deckCovers = cleanDeckCovers(state.deckCovers);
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
    const seen = new Set();  // v3.6.1: duplicate ids count once
    for (const c of state.cards) {
      const id = cardId(c);
      if (seen.has(id)) continue;
      seen.add(id);
      const rec = state.stats[id] || {};
      right += safeNum(rec.right);
      wrong += safeNum(rec.wrong);
      if (isDue(rec)) due++;
    }
    $("m-due").textContent = due;
    $("m-total").textContent = seen.size;
    $("m-acc").textContent =
      (right + wrong) ? Math.round(100 * right / (right + wrong)) + "%" : "—";
    $("m-streak").textContent = streakDays(state.daily) + " " + t("days");
    renderPlanCard();
    renderTodayCard();
  }
  // v3.5.9: one scope for every mode.  practiceCards() is the
  // starred/due/missed/... subset; distractor pools still use the
  // whole deck so a single starred card can start Learn/MC/Test.
  function practiceCards() {
    return practiceScopeCards(state.cards, state.stats, state.mode);
  }
  function scopeEmptyToast() {
    toast(t(state.mode === "favorites" ? "starredEmpty"
      : state.mode === "mistakes" ? "mistakesEmpty" : "scopeEmpty"));
  }
  function resetAgain() {
    // finish*() installs a mode-specific "again" handler; leaving
    // mid-flow must not let it hijack the next normal session.
    doneScreen = null;
    const again = $("again");
    again.onclick = null;
    again.textContent = t("again");
  }
  /* v3.7.3 a11y focus trap, shared by every sheet/page.
     showSheet/hideSheet hook it synchronously (token guard
     untouched); sheets toggled via hidden= directly are caught
     by one MutationObserver, so no sheet needs its own copy.
     A stack handles nesting (confirm over browser, folder-edit
     over folder): only the top sheet traps Tab, and closing it
     returns focus to the element that opened it.  Esc stays
     with the existing shortcut dispatch, which closes the
     topmost sheet and thereby triggers the focus return. */
  const TRAP_SELECTOR = '[id$="-sheet"], #sheet, #stats-page,' +
    " #match-page, #blocks-page, #sprint-page";
  const sheetFocusStack = [];  // [{id, returnFocus}]
  function focusableIn(root) {
    return [...root.querySelectorAll(
      'button, input, textarea, select, a[href], ' +
      '[tabindex]:not([tabindex="-1"])')]
      .filter((el) => !el.disabled && el.type !== "hidden" &&
              !el.closest("[hidden]"));
  }
  function focusIntoSheet(id) {
    const sheet = $(id);
    if (!sheet || sheet.hidden) return;
    if (sheet.contains(document.activeElement)) return;
    const items = focusableIn(sheet);
    if (items.length) { items[0].focus(); return; }
    const card = sheet.querySelector(".sheet-card") || sheet;
    if (!card.hasAttribute("tabindex")) {
      card.setAttribute("tabindex", "-1");
    }
    card.focus();
  }
  function activateFocusTrap(id) {
    const sheet = $(id);
    if (!sheet || sheet.hidden) return;
    const at = sheetFocusStack.findIndex((e) => e.id === id);
    if (at >= 0) {
      // showSheet already activated synchronously; the observer
      // echo must not recapture (focus is inside by then, and
      // the original opener would be lost).  Just re-top it.
      const [entry] = sheetFocusStack.splice(at, 1);
      sheetFocusStack.push(entry);
      focusIntoSheet(id);
      return;
    }
    const opener = document.activeElement;
    sheetFocusStack.push({ id,
      returnFocus: opener && opener !== document.body &&
                   !sheet.contains(opener) ? opener : null });
    focusIntoSheet(id);
  }
  function deactivateFocusTrap(id) {
    const at = sheetFocusStack.findIndex((e) => e.id === id);
    if (at < 0) return;
    const [entry] = sheetFocusStack.splice(at, 1);
    if (at !== sheetFocusStack.length) return;  // not top: keep focus
    const back = entry.returnFocus;
    if (back && document.contains(back) && !back.closest("[hidden]")) {
      back.focus();
      return;
    }
    // Opener gone or inside a now-closed sheet: land in the
    // sheet still open underneath, if any.
    const top = sheetFocusStack[sheetFocusStack.length - 1];
    if (top) focusIntoSheet(top.id);
  }
  document.addEventListener("keydown", (e) => {
    if (e.key !== "Tab" || !sheetFocusStack.length) return;
    const top = sheetFocusStack[sheetFocusStack.length - 1];
    const sheet = $(top.id);
    if (!sheet || sheet.hidden) return;
    const items = focusableIn(sheet);
    const target = focusTrapTarget(
      items.length, items.indexOf(document.activeElement),
      e.shiftKey);
    if (target === null) {
      if (!items.length) e.preventDefault();
      return;
    }
    e.preventDefault();
    items[target].focus();
  }, true);
  if (typeof MutationObserver !== "undefined") {
    const trapObserver = new MutationObserver((records) => {
      for (const record of records) {
        const el = record.target;
        if (!el.id) continue;
        if (el.hidden) deactivateFocusTrap(el.id);
        else activateFocusTrap(el.id);
      }
    });
    document.querySelectorAll(TRAP_SELECTOR).forEach((el) =>
      trapObserver.observe(el,
        { attributes: true, attributeFilter: ["hidden"] }));
  }
  // v3.6.2: sheet show/hide race guard — rapid close→reopen
  // must not let the close timer hide the reopened sheet.
  function showSheet(id) {
    const sheet = $(id);
    sheet.dataset.sheetToken =
      String(Number(sheet.dataset.sheetToken || 0) + 1);
    const token = sheet.dataset.sheetToken;
    sheet.hidden = false;
    activateFocusTrap(id);
    requestAnimationFrame(() => {
      if (sheet.dataset.sheetToken === token) {
        sheet.classList.add("show");
      }
    });
  }
  function hideSheet(id) {
    const sheet = $(id);
    sheet.dataset.sheetToken =
      String(Number(sheet.dataset.sheetToken || 0) + 1);
    const token = sheet.dataset.sheetToken;
    sheet.classList.remove("show");
    deactivateFocusTrap(id);
    setTimeout(() => {
      if (sheet.dataset.sheetToken === token) sheet.hidden = true;
    }, 220);
  }
  function openModeSheet() {
    refreshModeSheet();
    syncSegIndicator();
    showSheet("mode-sheet");
    $("modes-open").setAttribute("aria-expanded", "true");
  }
  function closeModeSheet() {
    hideSheet("mode-sheet");
    $("modes-open").setAttribute("aria-expanded", "false");
  }
  /* v3.7.4: footer slimmed to import / image / more / add.
     The More and Image sheets reuse showSheet/hideSheet, so
     the shared focus trap (id$="-sheet") and Esc dispatch
     cover them like every other sheet.  The open flags guard
     the double click a <label> fires (label + its file input
     both bubble to the sheet) so close runs exactly once. */
  let moreSheetOpen = false;
  let imageSheetOpen = false;
  function openMoreSheet() {
    moreSheetOpen = true;
    showSheet("more-sheet");
    $("more-open").setAttribute("aria-expanded", "true");
  }
  function closeMoreSheet() {
    if (!moreSheetOpen) return;
    moreSheetOpen = false;
    hideSheet("more-sheet");
    $("more-open").setAttribute("aria-expanded", "false");
  }
  function openImageSheet() {
    imageSheetOpen = true;
    showSheet("image-sheet");
    $("image-open").setAttribute("aria-expanded", "true");
  }
  function closeImageSheet() {
    if (!imageSheetOpen) return;
    imageSheetOpen = false;
    hideSheet("image-sheet");
    $("image-open").setAttribute("aria-expanded", "false");
  }
  function refreshModeSheet() {
    const summary = starredSummary(state.cards, state.stats);
    $("starred-count").textContent =
      t("starredCount", { n: summary.starred });
    $("starred-practice").classList.toggle(
      "on", state.mode === "favorites");
    const book = mistakeSummary(state.cards, state.stats);
    $("mistakes-count").textContent =
      t("mistakesCount", { n: book.mistakes });
    $("mistakes-practice").classList.toggle(
      "on", state.mode === "mistakes");
    const kindKeys = { mc: "mcMode", exam: "examMode",
      learn: "learnMode", write: "writeMode", spell: "spellMode",
      dictation: "dictationMode", test: "testMode" };
    const scopeKeys = { all: "all", due: "dueM",
      missed: "missed", favorites: "fav", leeches: "leeches",
      mistakes: "mistakes" };
    const label = t(kindKeys[practiceKind] ||
                    scopeKeys[cleanScope(state.mode)]);
    $("modes-open-current").textContent =
      t("modesCurrent", { mode: label });
  }
  function start(jumpTo, keepKind, cardsOverride) {
    bumpSession();  // v3.7.2: undo/pending MC die with session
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
    queue = cardsOverride ? cardsOverride.slice() : practiceCards();
    if (state.shuffle && !cardsOverride) {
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
  /* v3.7.3 session persistence.  A separate localStorage key
     from the main state: the cross-tab "storage" sync only
     listens to KEY, so session writes never ping-pong between
     tabs, and another tab's session record is simply ignored
     here (last writer wins on next reload).  render() is the
     single update point — mode switches, grading, next-card
     and reveal all re-render — and anything non-persistable
     (exam, learn/typed/test, folder practice, finished or
     done screen) clears the record instead. */
  const SESSION_KEY = "cardmark.mobile.session.v1";
  let lastPersistedCore;  // undefined = unknown (boot)
  function clearPersistedSession() {
    lastPersistedCore = null;
    try { localStorage.removeItem(SESSION_KEY); }
    catch (e) { /* blocked storage: session just won't resume */ }
  }
  function persistSession() {
    if (folderPractice || exam || doneScreen) {
      if (lastPersistedCore !== null) clearPersistedSession();
      return;
    }
    ensureDeckIds(state);
    const deck = state.decks[state.activeDeck] || {};
    const session = makePersistedSession({
      deckId: deck.id, deckName: deck.name, mode: state.mode,
      practiceKind, queueIds: queue.map((c) => cardId(c)),
      index, reviewed, correct, exam: !!exam });
    if (!session) {
      if (lastPersistedCore !== null) clearPersistedSession();
      return;
    }
    // Compare without savedAt: re-renders that change nothing
    // (language/theme) neither rewrite storage nor extend the
    // 24h expiry — it runs from the last real progress change.
    const { savedAt, ...core } = session;
    const coreJson = JSON.stringify(core);
    if (coreJson === lastPersistedCore) return;
    // A queue that no longer belongs to the active deck (e.g.
    // state replaced by another tab's sync) must not be saved
    // against this deck.
    const deckIds = new Set(state.cards.map((c) => cardId(c)));
    if (!session.queueIds.every((id) => deckIds.has(id))) {
      clearPersistedSession();
      return;
    }
    try {
      localStorage.setItem(SESSION_KEY, JSON.stringify(session));
      lastPersistedCore = coreJson;
    } catch (e) { /* full/blocked: degrade to no resume */ }
  }
  function restoreSession() {
    let raw = null;
    try { raw = localStorage.getItem(SESSION_KEY); }
    catch (e) { return false; }
    if (raw == null) return false;
    ensureDeckIds(state);
    const restored = validatePersistedSession(
      parsePersistedSession(raw), state.decks);
    if (!restored) { clearPersistedSession(); return false; }
    bumpSession();
    resetAgain();
    folderPractice = null;
    exam = null; learn = null; learnQuestion = null;
    typed = null; typedFeedback = ""; typedBusy = false;
    test = null; testFeedback = ""; testBusy = false;
    testDisplayItem = null;
    if (examTimer) { clearInterval(examTimer); examTimer = null; }
    $("exam-bar").hidden = true;
    $("learn-bar").hidden = true;
    $("typed-bar").hidden = true;
    $("test-bar").hidden = true;
    state.activeDeck = restored.deckIndex;
    state.cards = state.decks[restored.deckIndex].cards;
    state.mode = restored.mode;
    practiceKind = restored.practiceKind;
    queue = restored.cards.slice();
    index = restored.index;
    revealed = false;  // answer only via 顯示答案, even resumed
    hintShown = false;
    reviewed = restored.reviewed;
    correct = restored.correct;
    mcCurrent = null; mcAnswered = false; mcFeedback = "";
    render();
    toast(t("sessionRestored",
            { i: index + 1, n: queue.length }));
    return true;
  }
  /* v3.7.3 exam lock: while exam != null, search and the card
     browser show the lock notice and never answer content.
     render() refreshes on lock-state change only, so starting,
     finishing, timing out, or leaving an exam for another mode
     all lock/unlock automatically. */
  let lastExamLocked = false;
  function showExamLockResults() {
    const box = $("results");
    box.innerHTML = "";
    const div = document.createElement("div");
    div.className = "result empty exam-locked";
    div.textContent = t("examLocked");
    box.appendChild(div);
    box.hidden = false;
  }
  function refreshExamLock() {
    const locked = isExamLocked(exam);
    if (locked === lastExamLocked) {
      // Keep a visible lock notice in the current language.
      if (locked) document.querySelectorAll(".exam-locked")
        .forEach((el) => { el.textContent = t("examLocked"); });
      return;
    }
    lastExamLocked = locked;
    if (locked) {
      // Purge anything already on screen that shows answers.
      $("search").value = "";
      const box = $("results");
      box.innerHTML = "";
      box.hidden = true;
    } else if ($("results").querySelector(".exam-locked")) {
      $("results").innerHTML = "";
      $("results").hidden = true;
    }
    if (!$("browser-sheet").hidden) renderBrowser();
  }
  // Static shell nodes never change identity; cache the lists
  // instead of re-querying the DOM on every render (v3.6.0).
  const I18N_NODES = document.querySelectorAll("[data-i18n]");
  const SCOPE_NODES = document.querySelectorAll(".mode.scope");
  const GRADE_NODES = document.querySelectorAll(".grade");
  // iOS segmented control: one sliding capsule indicator,
  // retargetable mid-flight (transition re-aims, never queues).
  function syncSegIndicator() {
    document.querySelectorAll(".modes").forEach((nav) => {
      let ind = nav.querySelector(".seg-indicator");
      if (!ind) {
        ind = document.createElement("span");
        ind.className = "seg-indicator";
        ind.setAttribute("aria-hidden", "true");
        nav.prepend(ind);
      }
      const on = nav.querySelector(".mode.scope.on");
      if (!on) { ind.style.opacity = "0"; return; }
      ind.style.opacity = "1";
      ind.style.width = on.offsetWidth + "px";
      ind.style.transform =
        "translate3d(" + on.offsetLeft + "px,0,0)";
    });
  }
  window.addEventListener("resize", syncSegIndicator);
  function render() {
    dashboard();
    if (!$("stats-page").hidden) renderStats();
    I18N_NODES.forEach((el) => {
      el.textContent = t(el.dataset.i18n);
    });
    document.querySelectorAll("[data-i18n-aria]").forEach((el) =>
      el.setAttribute("aria-label", t(el.dataset.i18nAria)));
    document.documentElement.lang =
      state.lang === "en" ? "en" : "zh-Hant";
    $("search").placeholder = t("search");
    SCOPE_NODES.forEach((b) => {
      const on = b.dataset.mode === state.mode;
      b.classList.toggle("on", on);
      if (on) b.setAttribute("aria-current", "true");
      else b.removeAttribute("aria-current");
    });
    refreshModeSheet();
    syncSegIndicator();
    $("shuffle").classList.toggle("on", !!state.shuffle);
    $("shuffle").setAttribute("aria-checked",
                              String(!!state.shuffle));
    $("lang").textContent = state.lang === "zh" ? "English" : "繁體中文";
    $("theme").textContent =
      t(state.theme === "night" ? "themeNight" : "themeLight");
    const card = current();
    const finished = !card && queue.length > 0;
    $("empty").hidden = !!card || finished;
    $("empty").textContent = t(state.mode === "favorites"
      ? "starredEmpty" : state.mode === "mistakes"
      ? "mistakesEmpty" : "empty");
    $("done").hidden = !finished;
    $("card-wrap").hidden = !card;
    // v3.7.4 minimal: grades appear only after the answer is
    // shown; before that the row takes no space at all.
    $("grades").hidden = !card || !revealed;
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
      $("star").setAttribute("aria-checked",
                             String(!!rec.favorite));
      const learnQ = practiceKind === "learn" && learnQuestion &&
        cardId(learnQuestion.card) === cardId(card) ? learnQuestion : null;
      const pips = learnQ
        ? `<div><span class="learn-chip">${t("learnLevel",
            { level: learnQ.level, target: LEARN_TARGET })}` +
          `<span class="learn-pips">` +
          Array.from({ length: LEARN_TARGET }, (_, i) =>
            `<span class="learn-pip${i < learnQ.level ? " on" : ""}"></span>`
          ).join("") + `</span></span></div>` : "";
      const typedChip = typed && TYPED_MODES.includes(practiceKind)
        ? `<div><span class="typed-chip">${t(
            practiceKind === "spell" ? "spellChip"
            : practiceKind === "dictation" ? "dictationChip"
            : "writeChip")}` +
          `</span></div>` : "";
      const dictationFirst = typed &&
        practiceKind === "dictation" && typed.hint().reveals
        ? `<div class="hint-text">${esc(t("dictationHintText",
            dictationHint(typed.expected)))}</div>` : "";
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
        `<div class="q">${renderRich(learnQ ? learnQ.prompt
          : typed && practiceKind === "dictation"
            ? typed.prompt : card.q)}</div>` +
        pips + typedChip + dictationFirst + testChip +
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
    } else if (typed && TYPED_MODES.includes(practiceKind)) {
      $("bar-fill").style.width = (100 * typed.progress) + "%";
      $("progress").textContent = typed.completed + " / " + typed.total;
      const rep2 = typed.report();
      $("session-acc").textContent = rep2.attempts
        ? Math.round(100 * rep2.accuracy) + "%" : "";
      $("typed-bar").hidden = false;
      $("typed-bar").textContent = t(
        practiceKind === "spell" ? "spellBar"
        : practiceKind === "dictation" ? "dictationBar"
        : "writeBar",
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
    $("dictation-mode").classList.toggle(
      "on", practiceKind === "dictation");
    $("test-mode").classList.toggle("on", practiceKind === "test");
    document.querySelectorAll(".mode-tile").forEach((b) => {
      if (b.classList.contains("on")) {
        b.setAttribute("aria-current", "true");
      } else b.removeAttribute("aria-current");
    });
    const barPct = parseFloat($("bar-fill").style.width) || 0;
    document.querySelector(".bar").setAttribute(
      "aria-valuenow", String(Math.round(
        Math.min(100, Math.max(0, barPct)))));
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
    if (typed && TYPED_MODES.includes(practiceKind)) {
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
    // v3.7.2 QA (M4): re-apply a finished mode's completion
    // screen on every render (language/theme switches included)
    // instead of letting the empty-queue logic wipe it.
    if (doneScreen && !card) {
      $("done").hidden = false;
      $("empty").hidden = true;
      $("card-wrap").hidden = true;
      $("grades").hidden = true;
      $("reveal").hidden = true;
      $("hint-next").hidden = true;
      $("mc-options").hidden = true;
      $("mc-feedback").hidden = true;
      $("done-text").textContent = doneScreen.text();
      $("done-text").style.whiteSpace = "pre-line";
      $("bar-fill").style.width = "100%";
      const again = $("again");
      again.textContent = doneScreen.againLabel();
      again.onclick = doneScreen.again;
    }
    persistSession();
    refreshExamLock();
    save();
  }
  function grade(g) {
    const card = current();
    if (practiceKind === "test") return;  // test grades itself
    if (!card || !revealed) return;
    const undoDay = localDayKey();
    lastGradeUndo = {
      token: sessionToken,  // v3.7.2: undo is session-bound
      id: cardId(card),
      rec: state.stats[cardId(card)]
        ? JSON.parse(JSON.stringify(state.stats[cardId(card)]))
        : null,
      day: undoDay,
      daily: state.daily[undoDay]
        ? { ...state.daily[undoDay] } : null,
      index, reviewed, correct,
      examResult: exam ? exam.results[cardId(card)] : undefined,
    };
    if (exam) exam.results[cardId(card)] = g >= 3;
    const id = cardId(card);
    let rec = state.stats[id];
    if (!rec || typeof rec !== "object") {
      rec = state.stats[id] = {};
    }
    if (rec.favorite) { /* keep star across reviews */ }
    sm2Update(rec, g);
    const day = localDayKey();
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
    // v3.7.2 QA (M1): feedback belongs to the answered card;
    // clear it so the next question never shows the last result.
    mcCurrent = null; mcAnswered = false; mcFeedback = "";
    if (exam && index >= queue.length) { finishExam(false); return; }
    render();
  }
  function undoGrade() {
    if (!lastGradeUndo) return;
    const snap = lastGradeUndo;
    lastGradeUndo = null;
    if (snap.token !== sessionToken) return;  // stale session
    if (snap.rec) state.stats[snap.id] = snap.rec;
    else delete state.stats[snap.id];
    if (snap.daily) state.daily[snap.day] = snap.daily;
    else delete state.daily[snap.day];
    index = snap.index; reviewed = snap.reviewed;
    correct = snap.correct;
    revealed = true; hintShown = false;
    if (exam) {
      if (snap.examResult === undefined) {
        delete exam.results[snap.id];
      } else exam.results[snap.id] = snap.examResult;
    }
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
    renderBadges();
  }
  function matchBestSeconds() {
    let best = null;
    for (const [key, value] of Object.entries(state)) {
      if (!key.startsWith("matchBest")) continue;
      if (typeof value === "number" && value > 0) {
        best = best === null ? value : Math.min(best, value);
      }
    }
    return best;
  }
  function renderBadges() {
    // v3.6.1 achievement badges: unlocked in colour, locked dim
    // with a progress bar toward the target.
    const badges = achievementBadges(state.cards, state.stats,
      state.daily, matchBestSeconds());
    const summary = achievementSummary(badges);
    $("badges-count").textContent = t("badgesCount",
      { unlocked: summary.unlocked, total: summary.total });
    const grid = $("badges-grid");
    grid.innerHTML = "";
    for (const badge of badges) {
      const cell = document.createElement("div");
      cell.className = "badge-cell" +
        (badge.unlocked ? " unlocked" : " locked");
      cell.setAttribute("role", "listitem");
      const detail = badge.kind === "match"
        ? (badge.current
            ? t("badgeMatchBest",
                { seconds: Math.round(badge.current) })
            : t("badgeMatchNone"))
        : t("badgeProgress", { current: badge.current,
                               target: badge.target });
      cell.setAttribute("aria-label",
        t("badge_" + badge.id) + " · " + detail + " · " +
        t(badge.unlocked ? "badgeUnlocked" : "badgeLocked"));
      cell.innerHTML =
        `<span class="badge-icon" aria-hidden="true">${badge.icon}</span>` +
        `<span class="badge-name">${esc(t("badge_" + badge.id))}</span>` +
        `<span class="badge-detail">${esc(detail)}</span>` +
        `<span class="badge-bar"><i style="width:` +
        `${Math.round(100 * badge.progress)}%"></i></span>`;
      grid.appendChild(cell);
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
    ensureDeckIds(state);
    const activeCover = deckCoverFor(state.deckCovers, active.id);
    const coverEl = $("deck-cover");
    coverEl.textContent = activeCover.glyph;
    coverEl.style.background = activeCover.colorHex;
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
      const cover = deckCoverFor(state.deckCovers, d.id);
      const coverBtn = document.createElement("button");
      coverBtn.className = "deck-item-cover";
      coverBtn.textContent = cover.glyph;
      coverBtn.style.background = cover.colorHex;
      coverBtn.setAttribute("aria-label", t("ariaCover"));
      coverBtn.addEventListener("click", () => {
        closeDeckSheet();
        openCoverSheet(d.id, d.name);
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
      row.append(coverBtn, main, star, check);
      list.appendChild(row);
    }
  }
  function openDeckSheet() {
    renderDecks();
    showSheet("deck-sheet");
    $("deck-open").setAttribute("aria-expanded", "true");
  }
  function closeDeckSheet() {
    hideSheet("deck-sheet");
    $("deck-open").setAttribute("aria-expanded", "false");
  }
  function switchDeck(i) {
    if (!state.decks[i]) return;
    clearPersistedSession();  // old deck's session never resumes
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
        // v3.7.2 QA (M10): in-app confirm sheet, never a
        // one-tap irreversible folder delete.
        askConfirm(t("folderDeleteConfirm", { name: folder.name }),
          () => {
            state.folders = deleteFolder(state.folders, folder.id);
            if (folderPractice && folderPractice.id === folder.id) {
              folderPractice = null;
              state.cards = state.decks[state.activeDeck].cards;
              start();
            }
            save(); renderFolders(); renderDecks();
            toast(t("folderDeleted"));
          });
      });
      actions.append(practice, edit, del);
      item.append(head, actions);
      list.appendChild(item);
    });
  }
  function openFolders() {
    renderFolders();
    showSheet("folder-sheet");
  }
  function closeFolders() {
    hideSheet("folder-sheet");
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
        // v3.7.2 QA (M10): cap checked while picking, with a
        // toast — not silently truncated on save.
        if (!row.classList.contains("on") &&
            document.querySelectorAll(
              "#folder-edit-list .folder-deck-row.on").length >=
              MAX_FOLDER_DECKS) {
          toast(t("folderDeckLimit", { n: MAX_FOLDER_DECKS }));
          return;
        }
        const on = row.classList.toggle("on");
        row.querySelector(".folder-check").textContent =
          on ? "✓" : "○";
      });
      list.appendChild(row);
    }
    showSheet("folder-edit-sheet");
  }
  function closeFolderEdit() {
    hideSheet("folder-edit-sheet");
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
    showSheet("quizlet-sheet");
    refreshQuizletPreview();
  }
  function closeQuizletImport() {
    hideSheet("quizlet-sheet");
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
  function speakRaw(text, rate = 1, noTtsKey = "ttsNo") {
    if (!text) { toast(t("ttsEmpty")); return false; }
    if (!("speechSynthesis" in window) ||
        typeof SpeechSynthesisUtterance === "undefined") {
      // Graceful degradation: the round continues on clues.
      toast(t(noTtsKey));
      return false;
    }
    const utter = new SpeechSynthesisUtterance(text);
    utter.rate = cleanSpeechRate(rate);
    utter.lang = detectSpeechLanguage(text);
    const voice = speechSynthesis.getVoices()
      .find((v) => v.lang === utter.lang) ||
      speechSynthesis.getVoices()
        .find((v) => v.lang && v.lang.startsWith(utter.lang.slice(0, 2)));
    if (voice) utter.voice = voice;
    speechSynthesis.cancel();
    speechSynthesis.speak(utter);
    return true;
  }
  function speakDictation(rate = DICTATION_NORMAL_RATE) {
    if (!typed) return false;
    return speakRaw(typed.speakText, rate, "dictationNoTts");
  }
  function renderMc() {
    const box = $("mc-options");
    const card = current();
    if (practiceKind === "normal" ||
        TYPED_MODES.includes(practiceKind) || !card) {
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
      mcFeedback = "";  // v3.7.2 (M1): new question, no old result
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
    // v3.7.2 QA (M2): session token guard — restarting the
    // same deck/mode within the feedback pause shows the same
    // card object again, and identity checks alone would let
    // this stale timeout grade the new session.
    const tokenAtAnswer = sessionToken;
    setTimeout(() => {
      if (tokenAtAnswer !== sessionToken) return;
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
    const day = localDayKey();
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
    bumpSession();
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
    bumpSession();
    // v3.7.2 (M4): descriptor, re-rendered by render() so a
    // language/theme switch keeps (and translates) this screen.
    doneScreen = report ? {
      text: () => t("learnDone", {
        m: report.mastered, n: report.total,
        acc: Math.round(100 * report.accuracy) + "%",
        time: report.elapsedText }),
      againLabel: () => t("learnAgain"),
      again: () => startLearn(),
    } : null;
    render();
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
    bumpSession();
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
      TYPED_MODES.includes(practiceKind)) || testWritten);
    panel.hidden = !active;
    if (!active) return;
    const spell = practiceKind === "spell";
    const dictation = practiceKind === "dictation";
    const mask = $("typed-mask");
    mask.hidden = !spell;
    if (spell) mask.textContent = typed.hint().masked;
    $("typed-input").placeholder = t(
      spell ? "spellPh" : dictation ? "dictationPh" : "typedPh");
    $("typed-input").disabled = typedBusy || testBusy;
    $("typed-check").disabled = typedBusy || testBusy;
    $("typed-check").textContent = t(
      typed && typed.phase === "copying"
        ? "typedCopyCheck" : "typedCheck");
    const replay = $("typed-replay");
    replay.hidden = !(spell || dictation);
    replay.textContent = t(dictation ? "dictationReplay"
                                     : "spellReplay");
    const slow = $("typed-slow");
    slow.hidden = !dictation;
    slow.textContent = t("dictationSlow");
    const hintBtn = $("typed-hint");
    hintBtn.hidden = !dictation;
    hintBtn.textContent = t("dictationHintBtn");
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
      toast(t(mode === "spell" ? "spellNo"
              : mode === "dictation" ? "dictationNo" : "writeNo"));
      return;
    }
    typed = session;
    bumpSession();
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
    if (mode === "dictation") speakDictation();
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
        if (practiceKind === "dictation") speakDictation();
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
    } else if (practiceKind === "dictation" &&
               typed.phase !== "copying") {
      typedFeedback = t("dictationWrong"); typedFeedbackKind = "bad";
      input.value = "";
    } else if (practiceKind === "dictation") {
      typedFeedback = t("dictationCopy", { a: event.expected });
      typedFeedbackKind = "bad";
      input.value = "";
    } else {
      typedFeedback = t("typedWrong", { a: event.expected });
      typedFeedbackKind = "bad";
      input.value = "";
    }
    render();
    input.focus();
    if (event.replay && practiceKind === "dictation") {
      speakDictation();
    } else if (event.replay) speakRaw(typed.expected);
  }
  function finishTyped() {
    const mode = practiceKind;
    const report = typed ? typed.report() : null;
    typed = null; typedFeedback = ""; typedBusy = false;
    practiceKind = "normal";
    $("typed-bar").hidden = true;
    $("typed-panel").hidden = true;
    queue = []; index = 0; revealed = false;
    bumpSession();
    doneScreen = report ? {
      text: () => t(
        mode === "spell" ? "spellDone"
        : mode === "dictation" ? "dictationDone" : "writeDone", {
          m: report.completed, n: report.total,
          acc: Math.round(100 * report.accuracy) + "%",
          time: report.elapsedText }) +
        (report.missedCards.length ? "\n" + report.missedCards
          .slice(0, 8).map((c) =>
            "• " + speechText(c.q).slice(0, 40) + " → " +
            speechText(c.a).slice(0, 40)).join("\n") : ""),
      againLabel: () => t(mode === "spell" ? "spellAgain"
        : mode === "dictation" ? "dictationAgain" : "writeAgain"),
      again: () => startTyped(mode),
    } : null;
    render();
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
    showSheet("test-sheet");
  }
  function closeTestSheet() {
    hideSheet("test-sheet");
  }
  function startTest(count, kinds) {
    const paper = buildTestPaper(
      testSourceCards(), count, kinds, state.cards);
    if (!paper.length) { toast(t("testNo")); return false; }
    testConfig = { count: cleanTestCount(count),
                   kinds: kinds.slice() };
    test = createTestSession(paper);
    bumpSession();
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
    // v3.7.2 (M4): keep the report so a language/theme switch
    // re-renders the sheet instead of leaving stale text.
    lastTestReport = { report, config };
    renderTestReport(report, config);
    showSheet("test-report-sheet");
  }
  function renderTestReport(report, config) {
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
        bumpSession();
        doneScreen = null;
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
    bumpSession();
    $("blocks-input").value = "";
    $("blocks-input").disabled = false;
    $("blocks-submit").disabled = false;
    $("blocks-page").hidden = false;
    activateFocusTrap("blocks-page");  // capture opener pre-input-focus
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
  // ---- v3.7.0: study plan card + local reminder ----
  function planInfo() {
    return studyPlanForecast(state.cards, state.stats,
                             state.daily, state.studyPlan);
  }
  function reminderText(info) {
    const r = info.reminder || {};
    const key = { streak_risk: "reminderStreakRisk",
      behind: "reminderBehind", due_today: "reminderDueToday",
      today_done: "reminderTodayDone",
      plan_done: "reminderPlanDone",
      start_new: "reminderStartNew",
      rest: "reminderRest" }[r.code] || "reminderRest";
    return t(key, { streak: r.streak || 0,
      remaining: r.remaining || 0, due: r.dueToday || 0,
      days: r.daysLeft == null ? "—" : r.daysLeft });
  }
  function planStatusText(info) {
    const key = { ahead: "planStatusAhead",
      on_track: "planStatusOnTrack",
      behind: "planStatusBehind", done: "planStatusDone",
      past: "planStatusPast" }[info.status];
    return key ? t(key) : "";
  }
  function renderPlanCard() {
    const info = planInfo();
    const ring = $("plan-ring-fill");
    const circumference = 2 * Math.PI * 26;
    ring.style.strokeDasharray = String(circumference);
    ring.style.strokeDashoffset = String(
      circumference * (1 - (info.active ? info.todayRatio : 0)));
    ring.classList.toggle("reached",
      info.active && info.todayRemaining === 0 &&
      info.todayTarget > 0);
    $("plan-percent").textContent =
      (info.active ? info.todayPercent : 0) + "%";
    if (info.active) {
      $("plan-today").textContent = t("planToday", {
        done: info.todayDone, target: info.todayTarget,
        new: info.newQuota, review: info.reviewQuota });
      $("plan-sub").textContent = [planStatusText(info),
        reminderText(info)].filter(Boolean).join(" · ");
    } else {
      $("plan-today").textContent = t("plan");
      $("plan-sub").textContent = t("planNone");
    }
    maybePlanReminder(info);
  }
  function maybePlanReminder(info) {
    // Local reminder only: toast on open, plus a Notification
    // when the user already granted permission via the plan
    // sheet button.  Permission is never requested here.
    const plan = state.studyPlan;
    if (!plan || plan.reminder === false) return;
    const code = (info.reminder || {}).code;
    if (!["streak_risk", "behind", "due_today"].includes(code)) {
      return;
    }
    const today = localDayKey();
    if (state.planRemindedDate === today) return;
    state.planRemindedDate = today;
    save();
    const text = reminderText(info);
    toast(text);
    if (state.planNotify && "Notification" in window &&
        Notification.permission === "granted") {
      try { new Notification("CardMark", { body: text }); }
      catch (e) { /* in-app toast already shown */ }
    }
  }
  let planReminderOn = true;
  function draftPlan() {
    return cleanStudyPlan({
      target_date: $("plan-target").value.trim(),
      daily_new: $("plan-daily-new").value,
      daily_review: $("plan-daily-review").value,
      reminder: planReminderOn,
    });
  }
  function refreshPlanPreview() {
    const info = studyPlanForecast(
      state.cards, state.stats, state.daily, draftPlan());
    const forecast = info.targetDate
      ? t("planForecast", { target: info.targetDate,
          days: info.daysLeft,
          finish: info.projectedFinish || "—",
          unseen: info.unseen, due: info.dueToday })
      : t("planForecastNoTarget", { unseen: info.unseen,
          due: info.dueToday,
          finish: info.projectedFinish || "—" });
    $("plan-preview").textContent = [
      t("planToday", { done: info.todayDone,
        target: info.todayTarget, new: info.newQuota,
        review: info.reviewQuota }),
      forecast, planStatusText(info),
    ].filter(Boolean).join("\n");
    const sw = $("plan-reminder-switch");
    sw.classList.toggle("on", planReminderOn);
    sw.setAttribute("aria-checked", String(planReminderOn));
    sw.textContent = t("planReminder") +
      (planReminderOn ? " ✓" : "");
  }
  function openPlanSheet() {
    const plan = state.studyPlan || {};
    $("plan-target").value = plan.target_date || "";
    $("plan-target").placeholder = "YYYY-MM-DD";
    $("plan-daily-new").value =
      plan.daily_new ?? PLAN_DEFAULT_NEW;
    $("plan-daily-review").value =
      plan.daily_review ?? PLAN_DEFAULT_REVIEW;
    planReminderOn = plan.reminder !== false;
    refreshPlanPreview();
    showSheet("plan-sheet");
  }
  function closePlanSheet() { hideSheet("plan-sheet"); }
  // ---- v3.7.0: share pack ----
  let pendingShare = null;
  function currentSharePack() {
    const deck = state.decks[state.activeDeck] || {};
    return makeSharePack(state.cards, deck.name || "CardMark");
  }
  function openShareSheet() {
    const pack = currentSharePack();
    $("share-current").textContent = t("shareCurrent", {
      name: pack.name, count: pack.card_count,
      images: pack.images.length });
    $("share-paste").value = "";
    showSheet("share-sheet");
  }
  function closeShareSheet() { hideSheet("share-sheet"); }
  async function copyShareText(text, doneKey) {
    // navigator.share first when available (user gesture),
    // clipboard next, honest toast when both are unavailable.
    try {
      if (navigator.share) {
        await navigator.share({ title: "CardMark", text });
        closeShareSheet();
        return;
      }
      throw new Error("no share");
    } catch (e) {
      if (e && e.name === "AbortError") return;
    }
    try {
      await navigator.clipboard.writeText(text);
      closeShareSheet();
      toast(t(doneKey));
    } catch (e) {
      toast(t("shareCopyFailed"));
    }
  }
  function openSharePreview(parsed) {
    pendingShare = parsed;
    const preview = sharePackPreview(
      makeSharePack(parsed.cards.map((c) => ({
        question: c.q, answer: c.a, tags: c.tags,
        hint: c.hint, cloze: c.cloze })), parsed.name,
        parsed.exportedAt || null));
    const lines = [t("sharePreview", { name: parsed.name,
      count: parsed.cardCount,
      images: parsed.images.length })];
    if (preview.samples.length) {
      lines.push(t("sharePreviewSamples",
                   { samples: preview.samples.join(" · ") }));
    }
    if (parsed.images.length) {
      lines.push(t("sharePreviewImages"));
    }
    $("share-preview-text").textContent = lines.join("\n\n");
    $("share-confirm").textContent =
      t("shareConfirm", { count: parsed.cardCount });
    showSheet("share-preview-sheet");
  }
  function closeSharePreview() {
    pendingShare = null;
    hideSheet("share-preview-sheet");
  }
  function confirmShareImport() {
    if (!pendingShare) return;
    const parsed = pendingShare;
    pendingShare = null;
    hideSheet("share-preview-sheet");
    state.decks.push({ name: parsed.name, favorite: false,
                       cards: parsed.cards });
    ensureDeckIds(state);
    switchDeck(state.decks.length - 1);
    toast(t("shareDone", { name: parsed.name,
                           count: parsed.cardCount }));
  }
  // ---- v3.7.0: typing sprint (pure game, no SM-2) ----
  let sprint = null, sprintTimer = null;
  function sprintBest() {
    return typeof state.sprintBest === "number" &&
      Number.isFinite(state.sprintBest) ? state.sprintBest : 0;
  }
  function recordSprintBest() {
    if (!sprint || sprint.score <= sprintBest()) return false;
    state.sprintBest = sprint.score;
    save();
    return true;
  }
  function renderSprint(feedback, kind) {
    if (!sprint) return;
    $("sprint-status").textContent = t("sprintStatus", {
      seconds: Math.max(0, Math.ceil(sprint.remaining)),
      score: sprint.score, combo: sprint.combo,
      correct: sprint.correct }) + " · " +
      t("sprintBest",
        { score: Math.max(sprintBest(), sprint.score) });
    $("sprint-prompt").textContent =
      speechText(sprint.prompt) || sprint.prompt;
    $("sprint-submit").textContent = t("sprintSubmit");
    $("sprint-skip").textContent = t("sprintSkip");
    $("sprint-restart").textContent = t("sprintRestart");
    $("sprint-input").placeholder = t("sprintPh");
    if (feedback != null) {
      const fb = $("sprint-feedback");
      fb.textContent = feedback;
      fb.className = "blocks-feedback " + (kind || "");
    }
  }
  function sprintTick() {
    if (!sprint) return;
    if (sprint.done) { finishSprint(); return; }
    renderSprint();
  }
  function openSprint() {
    recordSprintBest();
    if (!practiceCards().length) { scopeEmptyToast(); return; }
    sprint = createSprintGame(practiceCards());
    if (!sprint.pool.length) {
      sprint = null;
      toast(t("sprintNo"));
      return;
    }
    bumpSession();
    $("sprint-input").value = "";
    $("sprint-input").disabled = false;
    $("sprint-submit").disabled = false;
    $("sprint-skip").disabled = false;
    $("sprint-page").hidden = false;
    activateFocusTrap("sprint-page");  // capture opener pre-input-focus
    document.body.classList.add("stats-open");
    renderSprint(t("sprintHint"), "");
    if (sprintTimer) clearInterval(sprintTimer);
    sprintTimer = setInterval(sprintTick, 100);
    $("sprint-input").focus();
  }
  function closeSprint() {
    recordSprintBest();
    $("sprint-page").hidden = true;
    document.body.classList.remove("stats-open");
    if (sprintTimer) {
      clearInterval(sprintTimer); sprintTimer = null;
    }
    sprint = null;
  }
  function submitSprint() {
    if (!sprint || sprint.done) return;
    const input = $("sprint-input");
    const event = sprint.submit(input.value);
    if (event.result === "empty") {
      renderSprint(t("typedEmpty"), "near");
      return;
    }
    input.value = "";
    if (event.result === "correct") {
      renderSprint(t("sprintCorrect",
                     { points: event.points }), "good");
    } else if (event.result === "near") {
      renderSprint(t("sprintNear", { points: event.points,
                                     a: event.expected }),
                   "near");
    } else {
      renderSprint(t("sprintWrong", { a: event.expected }),
                   "bad");
    }
    input.focus();
  }
  function skipSprint() {
    if (!sprint || sprint.done) return;
    const event = sprint.skip();
    $("sprint-input").value = "";
    renderSprint(t("sprintSkipped", { a: event.expected }), "");
    $("sprint-input").focus();
  }
  function finishSprint() {
    if (sprintTimer) {
      clearInterval(sprintTimer); sprintTimer = null;
    }
    const report = sprint.report();
    const isRecord = recordSprintBest();
    renderSprint(t("sprintDone", { score: report.score,
      correct: report.correct, combo: report.bestCombo }) +
      "\n" + (isRecord ? t("sprintRecord") + " " : "") +
      t("sprintBest", { score: sprintBest() }), "good");
    $("sprint-input").disabled = true;
    $("sprint-submit").disabled = true;
    $("sprint-skip").disabled = true;
  }
  function startExam(count, minutes) {
    let cards = practiceCards();
    if (!cards.length) { scopeEmptyToast(); return; }
    bumpSession();
    resetAgain();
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
    bumpSession();
    doneScreen = {
      text: () =>
        (timeUp ? t("examTimeUp") + " " : "") +
        t("examDone", { score: report.score, c: report.correct,
          n: report.total,
          acc: Math.round(report.accuracy * 100) + "%",
          time: report.elapsedText }) +
        " · " + t("examMissed", { n: missed.length }) +
        (missed.length ? "\n" + missed.slice(0, 8).map((c) =>
          "• " + speechText(c.q).slice(0, 40) + " → " +
          speechText(c.a).slice(0, 40)).join("\n") : ""),
      againLabel: () => missed.length ? t("retryMissed")
                                       : t("again"),
      again: () => {
        if (missed.length) {
          bumpSession();
          doneScreen = null;
          queue = missed.slice();
          index = 0; revealed = false; reviewed = 0; correct = 0;
          practiceKind = "normal";
          render();
        } else start();
      },
    };
    render();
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
  // v3.7.4: More / Image sheets.  Any row tap closes its sheet
  // (the row's own handler runs first while bubbling, so sheets
  // it opens stack above; file-picker labels close too, incl.
  // the keyboard path where only the input click bubbles).
  $("more-open").addEventListener("click", openMoreSheet);
  $("more-close").addEventListener("click", closeMoreSheet);
  $("more-sheet").addEventListener("click", (e) => {
    if (e.target === $("more-sheet") ||
        e.target.closest(".more-row") ||
        e.target.matches('input[type="file"]')) closeMoreSheet();
  });
  $("image-open").addEventListener("click", openImageSheet);
  $("image-close").addEventListener("click", closeImageSheet);
  $("image-sheet").addEventListener("click", (e) => {
    if (e.target === $("image-sheet") ||
        e.target.closest(".more-row") ||
        e.target.matches('input[type="file"]')) closeImageSheet();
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
  $("mistakes-practice").addEventListener("click", () => {
    const summary = mistakeSummary(state.cards, state.stats);
    if (!summary.mistakes) { toast(t("mistakesEmpty")); return; }
    state.mode = "mistakes";
    closeModeSheet();
    start();
    toast(t("mistakesStarted", { n: summary.mistakes }));
  });
  $("shuffle").addEventListener("click", () => {
    state.shuffle = !state.shuffle; start();
  });
  // v3.7.2 (M4): render() re-applies doneScreen; the test
  // report sheet re-renders from lastTestReport when open.
  function refreshAfterLangTheme() {
    render();
    if (lastTestReport && !$("test-report-sheet").hidden) {
      renderTestReport(lastTestReport.report,
                       lastTestReport.config);
    }
  }
  $("lang").addEventListener("click", () => {
    state.lang = state.lang === "zh" ? "en" : "zh";
    refreshAfterLangTheme();
  });
  $("theme").addEventListener("click", () => {
    state.theme = state.theme === "night" ? "light" : "night";
    applyTheme();  // render() saves state (theme persists)
    refreshAfterLangTheme();
  });
  // v3.4.3: ONLY this button reveals the answer.  Tapping the
  // card body does nothing (no reveal/hide, no animation).
  function revealAnswer() {
    if (!current() || revealed) return;
    if (practiceKind !== "normal" && mcCurrent) return;
    if (TYPED_MODES.includes(practiceKind) ||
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
    mcCurrent = null; mcAnswered = false; mcFeedback = "";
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
    // v3.7.2 QA (M5): leaving an exam for MC must stop its
    // timer, or finishExam would hijack the MC session later.
    exam = null;
    if (examTimer) { clearInterval(examTimer); examTimer = null; }
    $("exam-bar").hidden = true;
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
  $("dictation-mode").addEventListener("click", () => {
    if (practiceKind === "dictation") { start(); return; }
    startTyped("dictation");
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
  // v3.7.0 plan / share / sprint controls
  $("sprint-mode").addEventListener("click", openSprint);
  $("sprint-close").addEventListener("click", closeSprint);
  $("sprint-restart").addEventListener("click", openSprint);
  $("sprint-submit").addEventListener("click", submitSprint);
  $("sprint-skip").addEventListener("click", skipSprint);
  $("sprint-input").addEventListener("keydown", (e) => {
    if (e.key === "Enter") submitSprint();
  });
  // ---- v3.7.2: today's picks + deck cover sheet ----
  function todayInfo() {
    return todayRecommendation(state.cards, state.stats,
                               state.daily, state.studyPlan);
  }
  function renderTodayCard() {
    const rec = todayInfo();
    const deck = state.decks[state.activeDeck] || {};
    ensureDeckIds(state);
    const cover = deckCoverFor(state.deckCovers, deck.id);
    const coverBtn = $("today-cover");
    coverBtn.textContent = cover.glyph;
    coverBtn.style.background = cover.colorHex;
    $("today-title").textContent =
      t("todayTitle") + (deck.name ? " · " + deck.name : "");
    $("today-mix").textContent = rec.total
      ? t("todayMix", { mistakes: rec.mistakes, due: rec.due,
                        new: rec.new })
      : t("todayEmpty");
    const startBtn = $("today-start");
    startBtn.textContent = t("todayStart", { count: rec.total });
    startBtn.disabled = !rec.total;
  }
  function startToday() {
    const rec = todayInfo();
    if (!rec.total) { toast(t("todayNone")); return; }
    closeModeSheet();
    start(null, false, rec.cards);
    toast(t("todayStarted", { count: rec.total,
      mistakes: rec.mistakes, due: rec.due, new: rec.new }));
  }
  let coverEditing = null;  // {deckId, name, color, icon}
  function paintCoverSheet() {
    if (!coverEditing) return;
    const hex = (DECK_COVER_COLORS.find(
      ([name]) => name === coverEditing.color) || [])[1];
    const preview = $("cover-preview");
    preview.textContent = DECK_COVER_GLYPHS[coverEditing.icon];
    preview.style.background = hex;
    $("cover-hint").textContent =
      t("coverHint", { name: coverEditing.name });
    document.querySelectorAll(".cover-swatch").forEach((btn) => {
      btn.textContent =
        btn.dataset.color === coverEditing.color ? "✓" : "";
      btn.setAttribute("aria-checked",
        String(btn.dataset.color === coverEditing.color));
    });
    document.querySelectorAll(".cover-icon-btn").forEach((btn) => {
      btn.classList.toggle("on",
        btn.dataset.icon === coverEditing.icon);
      btn.setAttribute("aria-checked",
        String(btn.dataset.icon === coverEditing.icon));
    });
  }
  function openCoverSheet(deckId, deckName) {
    ensureDeckIds(state);
    const cover = deckCoverFor(state.deckCovers, deckId);
    coverEditing = { deckId, name: deckName || "",
                     color: cover.color, icon: cover.icon };
    const colors = $("cover-colors");
    colors.innerHTML = "";
    for (const [name, hex] of DECK_COVER_COLORS) {
      const btn = document.createElement("button");
      btn.className = "cover-swatch";
      btn.dataset.color = name;
      btn.style.background = hex;
      btn.setAttribute("role", "radio");
      btn.setAttribute("aria-label", name);
      btn.addEventListener("click", () => {
        coverEditing.color = name;
        paintCoverSheet();
      });
      colors.appendChild(btn);
    }
    const icons = $("cover-icons");
    icons.innerHTML = "";
    for (const name of DECK_COVER_ICONS) {
      const btn = document.createElement("button");
      btn.className = "cover-icon-btn";
      btn.dataset.icon = name;
      btn.textContent = DECK_COVER_GLYPHS[name];
      btn.setAttribute("role", "radio");
      btn.setAttribute("aria-label", name);
      btn.addEventListener("click", () => {
        coverEditing.icon = name;
        paintCoverSheet();
      });
      icons.appendChild(btn);
    }
    paintCoverSheet();
    showSheet("cover-sheet");
  }
  function closeCoverSheet() { hideSheet("cover-sheet"); }
  $("today-start").addEventListener("click", startToday);
  $("today-cover").addEventListener("click", () => {
    const deck = state.decks[state.activeDeck] || {};
    ensureDeckIds(state);
    openCoverSheet(deck.id, deck.name);
  });
  $("cover-cancel").addEventListener("click", closeCoverSheet);
  $("cover-sheet").addEventListener("click", (e) => {
    if (e.target === $("cover-sheet")) closeCoverSheet();
  });
  $("cover-save").addEventListener("click", () => {
    if (!coverEditing) return;
    state.deckCovers = setDeckCover(state.deckCovers,
      coverEditing.deckId, coverEditing.color, coverEditing.icon);
    save(); closeCoverSheet(); render();
    toast(t("coverSaved"));
  });
  $("cover-reset").addEventListener("click", () => {
    if (!coverEditing) return;
    state.deckCovers = setDeckCover(state.deckCovers,
      coverEditing.deckId, null, null);
    save(); closeCoverSheet(); render();
    toast(t("coverSaved"));
  });
  $("plan-card").addEventListener("click", openPlanSheet);
  $("plan-open").addEventListener("click", openPlanSheet);
  $("plan-cancel").addEventListener("click", closePlanSheet);
  $("plan-sheet").addEventListener("click", (e) => {
    if (e.target === $("plan-sheet")) closePlanSheet();
  });
  for (const id of ["plan-target", "plan-daily-new",
                    "plan-daily-review"]) {
    $(id).addEventListener("input", refreshPlanPreview);
  }
  $("plan-reminder-switch").addEventListener("click", () => {
    planReminderOn = !planReminderOn;
    refreshPlanPreview();
  });
  $("plan-notify").addEventListener("click", async () => {
    // Permission is requested only from this user gesture;
    // without it (or without Notification support) the plan
    // reminder stays an in-app toast.
    if (!("Notification" in window)) {
      toast(t("planNotifyOff"));
      return;
    }
    try {
      const permission = await Notification.requestPermission();
      state.planNotify = permission === "granted";
      save();
      toast(t(state.planNotify ? "planNotifyOn"
                               : "planNotifyOff"));
      if (state.planNotify) {
        new Notification("CardMark",
                         { body: reminderText(planInfo()) });
      }
    } catch (e) {
      toast(t("planNotifyOff"));
    }
  });
  $("plan-save").addEventListener("click", () => {
    const target = $("plan-target").value.trim();
    if (target && !isIsoDay(target)) {
      toast(t("planBadDate"));
      return;
    }
    state.studyPlan = draftPlan();
    closePlanSheet();
    toast(t("planSaved"));
    render();
  });
  $("plan-clear").addEventListener("click", () => {
    state.studyPlan = null;
    closePlanSheet();
    toast(t("planCleared"));
    render();
  });
  $("share-open").addEventListener("click", openShareSheet);
  $("share-cancel").addEventListener("click", closeShareSheet);
  $("share-sheet").addEventListener("click", (e) => {
    if (e.target === $("share-sheet")) closeShareSheet();
  });
  $("share-export").addEventListener("click", () => {
    const pack = currentSharePack();
    if (!pack.card_count) { toast(t("shareEmpty")); return; }
    const blob = new Blob([JSON.stringify(pack, null, 2)],
      { type: "application/json;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = pack.name + ".cardmark.json";
    a.click();
    URL.revokeObjectURL(a.href);
    closeShareSheet();
    toast(t("shareExported"));
  });
  $("share-copy-text").addEventListener("click", () => {
    const pack = currentSharePack();
    if (!pack.card_count) { toast(t("shareEmpty")); return; }
    copyShareText(shareText(pack, state.lang),
                  "shareCopiedText");
  });
  $("share-copy-code").addEventListener("click", () => {
    const pack = currentSharePack();
    if (!pack.card_count) { toast(t("shareEmpty")); return; }
    const code = encodeShareCode(pack);
    if (code.length > 8000) {
      toast(t("shareCodeTooBig"));
      return;
    }
    copyShareText(code, "shareCopiedCode");
  });
  $("share-file").addEventListener("change", async (e) => {
    const file = e.target.files[0];
    e.target.value = "";
    if (!file) return;
    try {
      const parsed = parseSharePack(await file.text());
      closeShareSheet();
      openSharePreview(parsed);
    } catch (err) {
      toast(t("shareBad", { e: err.message || String(err) }));
    }
  });
  $("share-paste-import").addEventListener("click", () => {
    try {
      const parsed = decodeShareCode($("share-paste").value);
      closeShareSheet();
      openSharePreview(parsed);
    } catch (err) {
      toast(t("shareBad", { e: err.message || String(err) }));
    }
  });
  $("share-confirm").addEventListener("click",
    confirmShareImport);
  $("share-preview-cancel").addEventListener("click",
    closeSharePreview);
  $("share-preview-sheet").addEventListener("click", (e) => {
    if (e.target === $("share-preview-sheet")) {
      closeSharePreview();
    }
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
    if (!typed) return;
    if (practiceKind === "spell") speakRaw(typed.expected);
    if (practiceKind === "dictation") speakDictation();
  });
  $("typed-slow").addEventListener("click", () => {
    if (typed && practiceKind === "dictation") {
      speakDictation(DICTATION_SLOW_RATE);
    }
  });
  $("typed-hint").addEventListener("click", () => {
    if (!typed || practiceKind !== "dictation" || typedBusy) return;
    typed.requestHint();
    render();
    $("typed-input").focus();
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
    // v3.7.2 QA (M10): MAX_FOLDERS checked at creation + toast.
    if (cleanFolders(state.folders).length >= MAX_FOLDERS) {
      toast(t("folderLimit", { n: MAX_FOLDERS }));
      return;
    }
    const made = createFolder(state.folders, name);
    if (!made.folder) {
      toast(t("folderLimit", { n: MAX_FOLDERS }));
      return;
    }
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
    if (picked.length > MAX_FOLDER_DECKS) {
      toast(t("folderDeckLimit", { n: MAX_FOLDER_DECKS }));
    }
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
    if (TYPED_MODES.includes(practiceKind) ||
        practiceKind === "test") return;
    if (!revealed) return;              // swipe never reveals
    grade(gesture === "swipe-right" ? 3 : 1);
  };
  cardEl.addEventListener("pointerup", (e) => endPress(e, false));
  cardEl.addEventListener("pointercancel", (e) => endPress(e, true));
  // File-picker labels are keyboard reachable (v3.6.2 a11y).
  document.querySelectorAll('label[for][tabindex="0"]')
    .forEach((label) => {
      label.addEventListener("keydown", (e) => {
        if (e.key !== "Enter" && e.key !== " ") return;
        e.preventDefault();
        const input = $(label.getAttribute("for"));
        if (input) input.click();
      });
    });
  // search
  $("search").addEventListener("input", (e) => {
    if (!examLockGate(exam).showAnswers) {
      showExamLockResults();  // typed query never yields answers
      return;
    }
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
        if (isExamLocked(exam)) { showExamLockResults(); return; }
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
    const parsed = [], failures = [];
    for (const file of files) {
      try {
        const cards = parseDeck(await file.text());
        if (!cards.length) {
          failures.push(t("importNoCards", { name: file.name }));
          continue;
        }
        parsed.push({
          name: file.name.replace(/\.(md|markdown|txt)$/i, ""),
          cards });
      } catch (err) {
        failures.push(t("importFailed",
          { name: file.name, e: err.message || String(err) }));
      }
    }
    // v3.7.2 QA (H5): same-named imports are auto-renamed
    // ("name (2)") and kept alongside the existing deck —
    // never an overwrite.  Several same-named files in one
    // batch each land as their own deck, and the toast total
    // is exactly the cards added.
    const plan = planMdImport(
      state.decks.map((d) => d.name), parsed);
    if (plan.decks.length) {
      const firstNew = state.decks.length;
      for (const deck of plan.decks) state.decks.push(deck);
      ensureDeckIds(state);
      switchDeck(firstNew);
      toast(t("importedDeck",
              { n: plan.total, name: plan.decks[0].name }) +
        (plan.renamed.length
          ? "；" + t("importRenamed", {
              names: plan.renamed.map((r) => r.to).join("、") })
          : "") +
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
      localDayKey().replace(/-/g, "") + ".json";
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
      // mergeBackupData already healed decks/cards (v3.7.2);
      // cleanDecks again is cheap insurance at the boundary.
      const clean = cleanDecks(merged.decks);
      if (clean.length) {
        if (mode === "overwrite") {
          state.decks = clean;
          state.activeDeck = clampActiveDeck(merged.active_deck,
                                             clean.length);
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
    if ("study_plan" in settings) {
      state.studyPlan = cleanStudyPlan(settings.study_plan);
    }
    if ("deck_covers" in settings) {
      state.deckCovers = cleanDeckCovers(settings.deck_covers);
    }
    if (typeof settings.sprint_best === "number" &&
        Number.isFinite(settings.sprint_best)) {
      state.sprintBest = Math.max(state.sprintBest || 0,
                                   settings.sprint_best);
    }
    ensureDeckIds(state);
    folderPractice = null;
    state.activeDeck = clampActiveDeck(state.activeDeck,
                                       state.decks.length);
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
    showSheet("confirm-sheet");
  }
  function closeConfirm() {
    hideSheet("confirm-sheet");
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
    const locked = !examLockGate(exam).showAnswers;
    // Lock/unlock every browser control with the list itself;
    // the close button stays live so the sheet can be dismissed.
    for (const id of ["browser-search", "browser-tag",
                      "browser-fav", "browser-add-tag",
                      "browser-delete"]) $(id).disabled = locked;
    document.querySelectorAll("[data-sort], [data-mastery]")
      .forEach((b) => { b.disabled = locked; });
    if (locked) {
      browserCards = [];
      const list = $("browser-list");
      list.innerHTML = "";
      const row = document.createElement("p");
      row.className = "browser-item exam-locked";
      row.textContent = t("examLocked");
      list.appendChild(row);
      return;
    }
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
    if (isExamLocked(exam)) return;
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
    if (isExamLocked(exam)) return;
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
    if (isExamLocked(exam)) return;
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
  // ---- v3.6.2: keyboard shortcuts sheet + dispatch ----
  let shortcutsReturnFocus = null;
  function renderShortcuts() {
    const list = $("shortcuts-list");
    list.innerHTML = "";
    for (const [action, keys] of KEYBOARD_SHORTCUTS) {
      const row = document.createElement("div");
      row.className = "shortcut-row";
      const kbd = document.createElement("kbd");
      kbd.className = "shortcut-key";
      kbd.textContent = keys;
      const label = document.createElement("span");
      label.textContent = t("shortcut_" + action);
      row.append(kbd, label);
      list.appendChild(row);
    }
  }
  function openShortcuts() {
    if (!$("shortcuts-sheet").hidden) return;
    shortcutsReturnFocus = document.activeElement;
    renderShortcuts();
    showSheet("shortcuts-sheet");
    $("shortcuts-close").focus();
  }
  function closeShortcuts() {
    hideSheet("shortcuts-sheet");
    if (shortcutsReturnFocus &&
        document.contains(shortcutsReturnFocus)) {
      shortcutsReturnFocus.focus();
    }
    shortcutsReturnFocus = null;
  }
  $("shortcuts-close").addEventListener("click", closeShortcuts);
  $("shortcuts-sheet").addEventListener("click", (e) => {
    if (e.target === $("shortcuts-sheet")) closeShortcuts();
  });
  function anySheetOpen() {
    return [...document.querySelectorAll(
      '[id$="-sheet"], #sheet, #stats-page, #browser-page,' +
      ' #match-page, #blocks-page, #sprint-page')]
      .some((el) => !el.hidden);
  }
  function cycleScope(delta) {
    const modes = PRACTICE_SCOPES;
    const at = Math.max(0, modes.indexOf(state.mode));
    state.mode = modes[(at + delta + modes.length) % modes.length];
    start();
  }
  function dispatchShortcut(action) {
    if (!action) return false;
    if (action === "close") {
      // v3.7.2 QA (M9): every overlay is Esc-closable, topmost
      // first — confirm over folder, goal over stats, folder
      // edit over folder list, report over the home session.
      for (const [id, close] of [
          ["confirm-sheet", closeConfirm],
          ["shortcuts-sheet", closeShortcuts],
          ["share-preview-sheet", closeSharePreview],
          ["cover-sheet", closeCoverSheet],
          ["folder-edit-sheet", closeFolderEdit],
          ["test-report-sheet",
           () => hideSheet("test-report-sheet")],
          ["goal-sheet", () => { $("goal-sheet").hidden = true; }],
          ["browser-sheet",
           () => { $("browser-sheet").hidden = true; }],
          ["backup-sheet", () => {
            pendingBackup = null;
            $("backup-sheet").hidden = true;
          }],
          ["exam-sheet", () => { $("exam-sheet").hidden = true; }],
          ["mode-sheet", closeModeSheet],
          ["deck-sheet", closeDeckSheet],
          ["test-sheet", closeTestSheet],
          ["folder-sheet", closeFolders],
          ["quizlet-sheet", closeQuizletImport],
          ["plan-sheet", closePlanSheet],
          ["share-sheet", closeShareSheet],
          ["match-page", closeMatch],
          ["sprint-page", closeSprint],
          ["blocks-page", closeBlocks],
          ["stats-page", closeStats],
          // v3.7.4 launchers sit low: a sheet opened from More
          // (still fading out) must Esc-close before More does.
          ["image-sheet", closeImageSheet],
          ["more-sheet", closeMoreSheet],
          ["sheet", closeSheet]]) {
        if (!$(id).hidden) { close(); return true; }
      }
      if (document.activeElement) document.activeElement.blur();
      return true;
    }
    if (action === "shortcuts") { openShortcuts(); return true; }
    if (anySheetOpen()) return false;
    if (action.startsWith("grade_")) {
      if (revealed) grade(Number(action.slice(-1)));
      return true;
    }
    if (action.startsWith("option_")) {
      const btn = $("mc-options").querySelectorAll(
        ".mc-option")[Number(action.slice(-1))];
      if (btn && !btn.disabled) btn.click();
      return true;
    }
    const click = (id) => { const el = $(id);
      if (el && !el.disabled) el.click(); };
    const actions = {
      reveal: () => revealAnswer(),
      next: () => click("next"),
      hint: () => practiceKind === "dictation"
        ? click("typed-hint") : click("hint"),
      favorite: () => click("star"),
      read_aloud: () => practiceKind === "dictation"
        ? speakDictation() : speak(revealed ? "answer" : "question"),
      read_slow: () => practiceKind === "dictation"
        ? speakDictation(DICTATION_SLOW_RATE)
        : speakRaw(speechText(current()
            ? (revealed ? current().a : current().q) : ""),
            DICTATION_SLOW_RATE),
      scope_prev: () => cycleScope(-1),
      scope_next: () => cycleScope(1),
      mistakes: () => click("mistakes-practice"),
      starred: () => click("starred-practice"),
      learn: () => click("learn-mode"),
      write: () => click("write-mode"),
      spell: () => click("spell-mode"),
      dictation: () => click("dictation-mode"),
      choice: () => click("mc-mode"),
      test: () => click("test-mode"),
      exam: () => click("exam-mode"),
      match: () => click("match-mode"),
      blocks: () => click("blocks-mode"),
      sprint: () => click("sprint-mode"),
      today: () => startToday(),
      stats: () => openStats(),
      search: () => {
        $("search").focus();
        if (isExamLocked(exam)) showExamLockResults();
      },
      theme: () => click("theme"),
      language: () => click("lang"),
      undo: () => undoGrade(),
      new_card: () => click("add"),
    };
    if (actions[action]) { actions[action](); return true; }
    return false;
  }
  document.addEventListener("keydown", (e) => {
    const el = e.target;
    const typing = !!el && (el.tagName === "INPUT" ||
      el.tagName === "TEXTAREA" || el.tagName === "SELECT" ||
      el.isContentEditable);
    const action = shortcutAction(e.key, {
      ctrl: e.ctrlKey, meta: e.metaKey, shift: e.shiftKey,
      alt: e.altKey, typing,
      optionsVisible: !$("mc-options").hidden && !!mcCurrent });
    if (!action) return;
    // Space/Enter on a focused button keeps native activation.
    if (action === "reveal" && el && el.tagName === "BUTTON") return;
    if (dispatchShortcut(action)) e.preventDefault();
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
  // v3.7.2 QA (H6): another tab saved — reload its state and
  // re-render instead of letting this tab's next save()
  // overwrite the newer data with its stale copy.  The healed
  // JSON is marked as already-saved so render()'s save() does
  // not write it straight back (no cross-tab ping-pong).
  window.addEventListener("storage", (e) => {
    if (e.key !== KEY || e.newValue == null) return;
    if (e.newValue === lastSavedJson) return;
    let healed = null;
    try { healed = healState(JSON.parse(e.newValue)); }
    catch (err) { return; }  // damaged write: keep local state
    if (!healed) return;
    state = healed;
    folderPractice = null;
    bumpSession();  // undo/pending MC belonged to the old state
    applyTheme();
    lastSavedJson = JSON.stringify(healed);
    render();
    toast(t("storageSynced"));
  });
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
  if (!restoreSession()) start();
  if (stateRecovered) toast(t("stateRecovered"));
}
