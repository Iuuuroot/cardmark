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

const DISPLAY_UNSAFE_RE =
  /[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f-\u009f\u202a-\u202e\ufeff]/g;
const DISPLAY_UNSAFE_TEST_RE =
  /[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f-\u009f\u202a-\u202e\ufeff]/;
function displaySafe(text) {
  // v3.10.4: display-unsafe controls / bidi overrides become
  // U+FFFD (desktop _display_safe parity); tab/newline stay.
  const raw = String(text ?? "");
  if (!DISPLAY_UNSAFE_TEST_RE.test(raw)) return raw;
  return raw.replace(DISPLAY_UNSAFE_RE, "\ufffd");
}


function decodeTextBytes(buffer) {
  // Mirror desktop decode_text_bytes: BOM, BOM-less UTF-16
  // by NUL distribution, strict UTF-8, then Big5/GB18030.
  // Fixed UTF-8 reads turned Taiwan Excel Big5 CSVs
  // into silent mojibake cards.
  const bytes = buffer instanceof Uint8Array
    ? buffer : new Uint8Array(buffer || []);
  const starts = (...bom) => bom.every((b, i) => bytes[i] === b);
  const dec = (label, fatal = true) =>
    new TextDecoder(label, { fatal }).decode(bytes);
  if (starts(0xff, 0xfe, 0, 0) || starts(0, 0, 0xfe, 0xff)) {
    const le = bytes[0] === 0xff;
    let out = "";
    for (let i = 4; i + 3 < bytes.length + 1 && i + 4 <= bytes.length; i += 4) {
      const cp = le
        ? bytes[i] | (bytes[i + 1] << 8) | (bytes[i + 2] << 16) |
          (bytes[i + 3] << 24)
        : (bytes[i] << 24) | (bytes[i + 1] << 16) |
          (bytes[i + 2] << 8) | bytes[i + 3];
      if (cp > 0 && cp <= 0x10ffff &&
          !(cp >= 0xd800 && cp <= 0xdfff))
        out += String.fromCodePoint(cp >>> 0);
    }
    return { text: out, warning: null };
  }
  if (starts(0xff, 0xfe)) return { text: dec("utf-16le"), warning: null };
  if (starts(0xfe, 0xff)) return { text: dec("utf-16be"), warning: null };
  if (starts(0xef, 0xbb, 0xbf)) return { text: dec("utf-8"), warning: null };
  if (bytes.includes(0)) {
    const sample = bytes.slice(0, 4096);
    let even = 0, odd = 0;
    sample.forEach((b, i) => { if (!b) (i % 2 ? odd++ : even++); });
    const pairs = Math.max(1, Math.floor(sample.length / 2));
    if (odd > pairs * 0.3 && even < pairs * 0.05)
      return { text: dec("utf-16le"), warning: null };
    if (even > pairs * 0.3 && odd < pairs * 0.05)
      return { text: dec("utf-16be"), warning: null };
    // CJK-heavy BOM-less UTF-16/32: score strict decodings
    // by text-likeness, take a clear winner (v3.10.384).
    const score = (text) => {
      if (!text) return 0;
      let good = 0;
      for (const ch of text) {
        const cp = ch.codePointAt(0);
        // Expected scripts only: byte-swapped garbage lands
        // in random blocks and must not tie the real text.
        if (ch === "\n" || ch === "\r" || ch === "\t" ||
            (cp >= 0x20 && cp <= 0x24f) ||
            (cp >= 0x370 && cp <= 0x4ff) ||
            (cp >= 0x3000 && cp <= 0x30ff) ||
            (cp >= 0x3400 && cp <= 0x9fff) ||
            (cp >= 0xac00 && cp <= 0xd7af) ||
            (cp >= 0xff00 && cp <= 0xff65)) good++;
      }
      return good / [...text].length;
    };
    const candidates = [];
    const tryDec = (label, unit, decode) => {
      if (bytes.length % unit) return;
      try {
        const text = decode();
        if (!text.includes("\u0000")) {
          candidates.push({ score: score(text), text });
        }
      } catch (e) { /* not this encoding */ }
    };
    const dec32 = (le) => () => {
      let out = "";
      for (let i = 0; i + 4 <= bytes.length; i += 4) {
        const cp = le
          ? (bytes[i] | (bytes[i + 1] << 8) |
             (bytes[i + 2] << 16) | (bytes[i + 3] << 24)) >>> 0
          : ((bytes[i] << 24) | (bytes[i + 1] << 16) |
             (bytes[i + 2] << 8) | bytes[i + 3]) >>> 0;
        if (cp > 0x10ffff || (cp >= 0xd800 && cp <= 0xdfff)) {
          throw new Error("bad utf-32");
        }
        out += String.fromCodePoint(cp);
      }
      return out;
    };
    tryDec("utf-32le", 4, dec32(true));
    tryDec("utf-32be", 4, dec32(false));
    tryDec("utf-16le", 2, () => dec("utf-16le"));
    tryDec("utf-16be", 2, () => dec("utf-16be"));
    candidates.sort((a, b) => b.score - a.score);
    if (candidates.length && candidates[0].score >= 0.95 &&
        (candidates.length === 1 ||
         candidates[0].score > candidates[1].score + 0.05 ||
         candidates[0].text === candidates[1].text)) {
      return { text: candidates[0].text, warning: null };
    }
    throw new Error("NUL bytes: not plain text");
  }
  try { return { text: dec("utf-8"), warning: null }; }
  catch (e) { /* fall through to Big5/GB */ }
  let big5 = null, gb = null;
  try { big5 = dec("big5"); } catch (e) { /* not Big5 */ }
  try { gb = dec("gb18030"); } catch (e) { /* not GB */ }
  if (big5 !== null && gb !== null && big5 !== gb) {
    const simp = "学习汉语问题答案这国时个们为来对开关系现实发进过还远运达选适逻郑邓邮邻钟钱铁银铜铝钢镜长门问间阅队阳阴阵阶阻际陆陈险随隐难雾静韩页顶项顺须顾顿颁预领题颜风飞饭饮馆马鸟鱼龙龟";
    const trad = "學習漢語問題答案這國時個們為來對開關係現實發進過還遠運達選適邏鄭鄧郵鄰鐘錢鐵銀銅鋁鋼鏡長門問間閱隊陽陰陣階阻際陸陳險隨隱難霧靜韓頁頂項順須顧頓頒預領題顏風飛飯飲館馬鳥魚龍龜";
    const score = (text, marks, other) =>
      [...text].reduce((n, c) =>
        n + (marks.includes(c) ? 1 : 0) -
        (other.includes(c) ? 1 : 0), 0);
    const gbScore = score(gb, simp, trad);
    const cpScore = score(big5, trad, simp);
    if (gbScore >= 3 && gbScore > cpScore + 2)
      return { text: gb, warning: "gbk" };
    if (cpScore >= 3 && cpScore > gbScore + 2)
      return { text: big5, warning: null };
    return { text: big5, warning: "ambiguous-big5-gbk" };
  }
  if (big5 !== null) return { text: big5, warning: null };
  if (gb !== null) return { text: gb, warning: "gbk" };
  return { text: dec("big5"), warning: null };  // throws clearly
}
let lastEncodingWarning = null;
async function readImportFileText(file) {
  const decoded = decodeTextBytes(await file.arrayBuffer());
  // Surface ambiguous Big5/GB18030 decoding instead of
  // silently importing mojibake (v3.10.384); boot toasts it.
  lastEncodingWarning = decoded.warning || null;
  return decoded.text;
}
function stripBom(text) {
  // Windows editors/Excel write a UTF-8 BOM; left in place it
  // glued itself to the first line (\ufeffQ: / \ufeff## heading)
  // and the first card vanished.  Only the very start is touched.
  return String(text || "").replace(/^\uFEFF+/, "");
}

// v3.10.384: deck-line escaping mirrors desktop
// _escape_deck_line/_escaped_deck_content (v3.7.2 QA there):
// continuation lines that look like structure (blank, ---,
// Q:/A:/Hint:/Tags:, headings, fences, list-carried markers)
// are backslash-escaped by the writer, and only those forms
// unescape in the parser.  Mobile had neither half, so a
// mobile export truncated multiline answers at the first
// blank/marker line and a desktop-written deck showed
// literal backslashes on the phone.
// v3.10.492: full-width Ｑ／Ａ／Ｔａｇｓ markers are the
// same markers (IME left in full-width mode), like Ｈｉｎｔ.
const _DECK_Q_RE = new RegExp(
  "^(?:(?:\\*\\*|__)\\s*(?:q|ｑ|question|ｑｕｅｓｔｉｏｎ|front|ｆｒｏｎｔ|題目|問題|正面)" +
  "\\s*[:：]?\\s*(?:\\*\\*|__)\\s*[:：]?\\s*|" +
  "(?:q|ｑ|question|ｑｕｅｓｔｉｏｎ|front|ｆｒｏｎｔ|題目|問題|正面)\\s*[:：]\\s*)(.*)$", "i");
const _DECK_A_RE = new RegExp(
  "^(?:(?:\\*\\*|__)\\s*(?:a|ａ|answer|ａｎｓｗｅｒ|back|ｂａｃｋ|答案|背面)" +
  "\\s*[:：]?\\s*(?:\\*\\*|__)\\s*[:：]?\\s*|" +
  "(?:a|ａ|answer|ａｎｓｗｅｒ|back|ｂａｃｋ|答案|背面)\\s*[:：]\\s*)(.*)$", "i");
const _DECK_HINT_RE = new RegExp(
  "^(?:(?:\\*\\*|__)\\s*(?:hint|ｈｉｎｔ|提示)\\s*[:：]?\\s*(?:\\*\\*|__)" +
  "\\s*[:：]?\\s*|(?:hint|ｈｉｎｔ|提示)\\s*[:：]\\s*)(.*)$", "i");
const _DECK_TAGS_RE = new RegExp(
  "^(?:(?:\\*\\*|__)\\s*(?:tags?|ｔａｇｓ?|標籤)\\s*[:：]?\\s*(?:\\*\\*|__)" +
  "\\s*[:：]?\\s*|(?:tags?|ｔａｇｓ?|標籤)\\s*[:：]\\s*)(.*)$", "i");
/* v3.10.443: mirror of core parse_tag_input — full-width
   separators (數學，英文) split like spaces, and sentence
   punctuation after a tag (#數學。) is trimmed; inner
   dots/pluses (node.js, c++) stay.  Before, the glued
   tag matched no tag filter. */
/* v3.10.472: mirror of core _clean_tag_name — tags that
   look the same are the same tag: composed vs decomposed
   café, an invisible zero-width character, full-width
   ＭＡＴＨ and straße/STRASSE used to make two
   indistinguishable tags with split counts. */
function cleanTagName(tag) {
  return String(tag ?? "").trim().replace(/^[#＃]+/, "").trim()
    .replace(/[​-‍﻿]/g, "")
    .replace(/[！-～]/g,
             (ch) => String.fromCharCode(ch.charCodeAt(0) - 0xFEE0))
    .normalize("NFC").toLowerCase()
    .replace(/ß/g, "ss").replace(/ς/g, "σ")
    .replace(/^[-/]+|[-/]+$/g, "");
}
function parseTagInput(text) {
  const edge = /^[#＃\[\(（【「『"']+|[\]\)）】」』"'.。．!！?？:：]+$/g;
  const tags = new Set();
  for (const part of String(text ?? "").split(/[,;|\s，、；｜]+/)) {
    let tag = part.trim().replace(edge, "");
    tag = cleanTagName(tag.replace(edge, ""));
    if (tag) tags.add(tag);
  }
  return [...tags].sort();
}
function isSpecialDeckLine(line) {
  const stripped = String(line || "").trim();
  if (!stripped) return false;
  if (/^\s*(```|~~~)/.test(line) ||
      /^(-{3,}|\*{3,}|_{3,})$/.test(stripped) ||
      /^#{2,6}\s+(.+?)\s*#*\s*$/.test(stripped) ||
      /^#\s+/.test(stripped)) return true;
  const listItem = String(line)
    .match(/^(\s*)(?:[-*+]|\d+[.)])\s+(\S.*?)\s*$/);
  const markerText = listItem ? listItem[2] : stripped;
  return _DECK_Q_RE.test(markerText) ||
    _DECK_A_RE.test(markerText) ||
    _DECK_HINT_RE.test(markerText) ||
    _DECK_TAGS_RE.test(markerText);
}
function escapedDeckContent(line) {
  if (!String(line).startsWith("\\")) return null;
  const rest = line.slice(1);
  if (rest === "" || rest.startsWith("\\") ||
      isSpecialDeckLine(rest)) return rest;
  return null;
}
function escapeDeckLine(line) {
  if (line === "") return "\\";
  if (line.startsWith("\\") || isSpecialDeckLine(line)) {
    return "\\" + line;
  }
  return line;
}
function deckFieldLines(marker, text, escapeHash) {
  const lines = String(text || "").split("\n");
  let first = lines[0] || "";
  if (escapeHash) {
    // v3.10.384: Unicode lookahead — [^\W_] is ASCII-only
    // in JS, so "蘋果 #水果" was written unescaped and
    // desktop re-read it as question 蘋果 + tag 水果.
    first = first.replace(/(?<!\S)#(?=[\p{L}\p{N}])/gu, "\\#");
  }
  if (/^(```|~~~)/.test(first.trim())) {
    const rest = lines.slice(1);
    if (!rest.some((l) => /^(```|~~~)/.test(l.trim()))) {
      rest.push("```");
    }
    return [`${marker} ${first}`, ...rest];
  }
  return [`${marker} ${first}`,
    ...lines.slice(1).map(escapeDeckLine)];
}
function clozeSpans(text) {
  // Linear {{...}} scan (v3.10.384): the lazy regex was
  // quadratic on an unclosed-{{ flood and froze import.
  const s = String(text || "");
  const spans = [];
  let pos = 0;
  while (pos < s.length) {
    const start = s.indexOf("{{", pos);
    if (start < 0) break;
    const end = s.indexOf("}}", start + 2);
    if (end < 0) break;
    if (end === start + 2) { pos = start + 2; continue; }
    spans.push({ start, end: end + 2,
                 content: s.slice(start + 2, end) });
    pos = end + 2;
  }
  return spans;
}
function maskCloze(text) {
  const s = String(text || "");
  const spans = clozeSpans(s);
  if (!spans.length) return s;
  let out = "", pos = 0;
  for (const span of spans) {
    out += s.slice(pos, span.start);
    out += /^occ:/i.test(span.content.trim())
      ? s.slice(span.start, span.end) : "[...]";
    pos = span.end;
  }
  return out + s.slice(pos);
}
// v3.10.466 (mirrors flashdrill._cloze_answer_word /
// card_form_answer / card_form_too_long): {{c1::Paris::city}}
// carries the answer Paris, so the add/edit form derives it
// like import instead of making the user type it again, and
// a labelled cover does the same.  A field pasted over the
// import cap is refused in plain words before it can fill
// storage and fail every later save.
function clozeAnswerWord(content) {
  return String(content || "").trim()
    .replace(/^c\d+\s*::/i, "").split("::")[0].trim();
}
function clozeFormAnswer(question) {
  return clozeSpans(String(question || ""))
    .filter((m) => !/^occ:/i.test(m.content.trim()))
    .map((m) => clozeAnswerWord(m.content))
    .filter(Boolean).join("; ");
}
function cardFormAnswer(question, answer) {
  const typed = String(answer || "").trim();
  if (typed) return typed;
  return clozeFormAnswer(question) ||
    parseOcclusions(String(question || ""))
      .map((o) => o.label).filter(Boolean).join("; ");
}
const CARD_FIELD_MAX = 100000;
function cardFormTooLong(question, answer, hint) {
  for (const [name, value] of [["question", question],
      ["answer", answer], ["hint", hint]]) {
    if (String(value || "").length > CARD_FIELD_MAX) return name;
  }
  return null;
}
function unwrapCloze(text) {
  const s = String(text || "");
  const spans = clozeSpans(s);
  if (!spans.length) return s;
  let out = "", pos = 0;
  for (const span of spans) {
    out += s.slice(pos, span.start) + span.content;
    pos = span.end;
  }
  return out + s.slice(pos);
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
    "^(?:(?:\\*\\*|__)\\s*(?:q|ｑ|question|ｑｕｅｓｔｉｏｎ|front|ｆｒｏｎｔ|題目|問題|正面)" +
    "\\s*[:：]?\\s*(?:\\*\\*|__)\\s*[:：]?\\s*|" +
    "(?:q|ｑ|question|ｑｕｅｓｔｉｏｎ|front|ｆｒｏｎｔ|題目|問題|正面)\\s*[:：]\\s*)(.*)$", "i");
  const A_MARKER = new RegExp(
    "^(?:(?:\\*\\*|__)\\s*(?:a|ａ|answer|ａｎｓｗｅｒ|back|ｂａｃｋ|答案|背面)" +
    "\\s*[:：]?\\s*(?:\\*\\*|__)\\s*[:：]?\\s*|" +
    "(?:a|ａ|answer|ａｎｓｗｅｒ|back|ｂａｃｋ|答案|背面)\\s*[:：]\\s*)(.*)$", "i");
  const HINT_MARKER = new RegExp(
    "^(?:(?:\\*\\*|__)\\s*(?:hint|ｈｉｎｔ|提示)\\s*[:：]?\\s*(?:\\*\\*|__)" +
    "\\s*[:：]?\\s*|(?:hint|ｈｉｎｔ|提示)\\s*[:：]\\s*)(.*)$", "i");
  const TAGS_MARKER = new RegExp(
    "^(?:(?:\\*\\*|__)\\s*(?:tags?|ｔａｇｓ?|標籤)\\s*[:：]?\\s*(?:\\*\\*|__)" +
    "\\s*[:：]?\\s*|(?:tags?|ｔａｇｓ?|標籤)\\s*[:：]\\s*)(.*)$", "i");
  const extractTags = (first) => {
    // v3.10.384: mirror desktop _extract_tags — Unicode tag
    // names (Chinese #生物 harvests) and a purely numeric
    // #123 stays question text.  Mobile was ASCII-only and
    // ate issue numbers as tags, so a deck round-tripping
    // phone -> desktop changed its questions.
    // v3.10.472: full-width ＃ harvests, combining marks
    // stay with their letter, node.js / c++ harvest whole.
    const body = "[\\p{L}\\p{N}\\p{M}][\\p{L}\\p{N}\\p{M}_\\-/]*";
    const re = new RegExp(
      "(?<!\\S)[#＃](" + body +
      "(?:[.+]" + body + "|\\+\\+?(?![\\p{L}\\p{N}_+]))*)", "gu");
    let out = "", pos = 0;
    for (const m of first.matchAll(re)) {
      if (!/[\p{L}_]/u.test(m[1])) continue;
      const tag = cleanTagName(m[1]);
      if (tag && !tags.includes(tag)) tags.push(tag);
      out += first.slice(pos, m.index);
      pos = m.index + m[0].length;
    }
    out += first.slice(pos);
    return out.replace(/[ \t]{2,}/g, " ").trim();
  };
  const reset = () => {
    q = null; a = null; hint = null; tags = []; last = null; kind = null;
    sawBlank = false;
  };
  const flush = () => {
    if (q === null) return;
    let question = q.join("\n").trim();
    let answer = (a || []).join("\n").trim();
    const cloze = clozeSpans(question)
      .filter((m) => !/^occ:/i.test(m.content.trim()));
    if (cloze.length) {
      question = maskCloze(question);
      if (!answer) {
        // v3.10.466: {{c1::Paris::city}} derives Paris,
        // not the raw Anki syntax as the stored answer.
        answer = cloze.map((m) => clozeAnswerWord(m.content))
          .filter(Boolean).join("; ");
      }
    }
    if (!answer) {
      const labels = parseOcclusions(question)
        .map((o) => o.label).filter(Boolean);
      if (labels.length) answer = labels.join("; ");
    }
    if (question && answer) {
      // v3.10.4: Markdown decks clean like imported fields —
      // no control / bidi-override smuggling via parseDeck.
      cards.push({ q: displaySafe(question),
                   a: displaySafe(answer),
                   tags: [...new Set(tags.map(displaySafe))].sort(),
                   cloze: cloze.length > 0,
                   hint: displaySafe((hint || []).join("\n").trim()) });
    }
    reset();
  };
  const discardable = () => q !== null && !(a || []).join("\n").trim() &&
    !clozeSpans(q.join("\n")).length &&
    ["heading", "separator", "list"].includes(kind);
  const startQuestion = (first, cardKind) => {
    if (discardable()) reset(); else flush();
    pending = [];
    q = []; a = null; hint = null; tags = []; kind = cardKind; last = "q";
    const cleaned = extractTags(String(first || "").trim())
      .replace(/\\#/g, "#");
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

  const lines = stripBom(text).replace(/\r\n?/g, "\n").replace(/[\u2028\u2029]/g, " ").split("\n");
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
    // v3.10.384 backslash-escaped content line: content,
    // never structure (mirrors desktop parse_text).
    const escaped = raw.startsWith("\\")
      ? escapedDeckContent(raw) : null;
    if (escaped !== null) {
      sawBlank = false;
      if (q === null) {
        pending.push(escaped.replace(/\s+$/, ""));
      } else if (kind === "heading" &&
                 (last === "q" || last === "tags") &&
                 q.join("\n").trim()) {
        startAnswer(escaped);
      } else if (last === "tags") {
        last = "q";
        q.push(escaped.replace(/\s+$/, ""));
      } else {
        const target = last === "hint" ? hint
          : (a !== null ? a : q);
        if (target) target.push(escaped.replace(/\s+$/, ""));
      }
      continue;
    }
    // Front --- back separator (also a card separator after an answer).
    if (/^(-{3,}|\*{3,}|_{3,})$/.test(line)) {
      if (q !== null) {
        if (last === "a" || last === "hint") {
          flush();
        } else if (q.join("\n").trim() &&
                   !clozeSpans(q.join("\n")).length) {
          kind = "separator";
          startAnswer("");
        } else if (clozeSpans(q.join("\n")).length) {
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
      if (/^(?:a|ａ|answer|ａｎｓｗｅｒ|back|ｂａｃｋ|答案|背面)$/i.test(title) && q !== null) {
        startAnswer("");
      } else if (/^(?:q|ｑ|question|ｑｕｅｓｔｉｏｎ|front|ｆｒｏｎｔ|題目|問題|正面)$/i.test(title)) {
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
      if (/^(```|~~~)/.test(m[1].trim())) inFence = true;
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
          q.push(i === 0
            ? extractTags(l.trim()).replace(/\\#/g, "#") : l));
      }
      startAnswer(m[1]);
      if (/^(```|~~~)/.test(m[1].trim())) inFence = true;
      continue;
    }
    if ((m = markerText.match(HINT_MARKER)) && q !== null) {
      hint = hint || [];
      if (m[1].trim()) hint.push(m[1].trim());
      last = "hint";
      continue;
    }
    if ((m = markerText.match(TAGS_MARKER)) && q !== null) {
      tags.push(...parseTagInput(m[1]));
      // A Tags: line is metadata, not a content boundary:
      // following lines keep their previous home (heading
      // answer / question continuation), mirroring desktop.
      // Setting last="tags" silently dropped them.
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
      let listQa = false;
      if (indent < 2 && sawBlank) {
        if (splitPair(content)) listQa = true;
        else {
          for (let ni = li + 1; ni < lines.length; ni++) {
            if (!lines[ni].trim()) continue;
            listQa = /^\s{2,}\S/.test(lines[ni]);
            break;
          }
        }
      }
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
  // v3.10.475 perf: same id, faster hash — q and a are
  // hashed in place (no megabyte concatenation copy for a
  // photo card), the loop is unrolled, and the >>> 0
  // normalisation is deferred to the end (imul already
  // keeps the low 32 bits, so every id is unchanged).
  // A 500KB photo card hashed in ~6.5ms, now ~1.4ms.
  let h1 = 0x811c9dc5, h2 = 0x01000193;
  for (const s of [card.q, "\0", card.a]) {
    const n = s.length;
    let i = 0;
    for (; i + 3 < n; i += 4) {
      let c = s.charCodeAt(i);
      h1 = Math.imul(h1 ^ c, 0x01000193);
      h2 = Math.imul(h2 + c, 31);
      c = s.charCodeAt(i + 1);
      h1 = Math.imul(h1 ^ c, 0x01000193);
      h2 = Math.imul(h2 + c, 31);
      c = s.charCodeAt(i + 2);
      h1 = Math.imul(h1 ^ c, 0x01000193);
      h2 = Math.imul(h2 + c, 31);
      c = s.charCodeAt(i + 3);
      h1 = Math.imul(h1 ^ c, 0x01000193);
      h2 = Math.imul(h2 + c, 31);
    }
    for (; i < n; i++) {
      const c = s.charCodeAt(i);
      h1 = Math.imul(h1 ^ c, 0x01000193);
      h2 = Math.imul(h2 + c, 31);
    }
  }
  const id = (h1 >>> 0).toString(16).padStart(8, "0") +
    (h2 >>> 0).toString(16).padStart(8, "0");
  if (card && typeof card === "object") {
    _cardIdCache.set(card, { q: card.q, a: card.a, id });
  }
  return id;
}

/* v3.6.0: corrupt stored numbers heal instead of poisoning sums
   with NaN / string concatenation.  Mirrors flashdrill._safe_int
   / _clean_stats / _daily_entry on desktop. */
function parsePyNumber(value) {
  // Python float()/int() accept Unicode decimal digits and
  // reject hex; JS Number() does the opposite.  Normalise
  // Nd digits (fullwidth etc.) then validate Python grammar.
  if (typeof value === "number" || typeof value === "boolean") {
    return Number(value);
  }
  if (typeof value !== "string") return NaN;
  const text = value.trim().replace(/\p{Nd}/gu,
    (ch) => ch.normalize("NFKC"));
  if (!/^[+-]?(\d[\d_]*(\.\d*)?|\.\d+)([eE][+-]?\d+)?$/
        .test(text)) return NaN;
  return Number(text.replace(/_/g, ""));
}
function safeNum(value) {
  // Fast path: already-clean counts (the overwhelming
  // majority in aggregate scans) skip the heal pipeline.
  if (typeof value === "number" && Number.isInteger(value) &&
      value >= 0 && value <= 1000000000) return value;
  // v3.10.384: cap at desktop MAX_SAFE_COUNT — a corrupt
  // stored count (right=1e20) healed to 1e9 on desktop but
  // stayed 1e20 on the phone, dominating badge/accuracy/
  // merge-strength math and round-tripping through backup.
  // v3.10.384: desktop int() rejects "1e3"/"0x10"/[5]; JS
  // Number() accepted them, so a junk backup count could
  // outrank real progress in a merge on the phone only.
  if (typeof value === "string") {
    const text = value.trim().replace(/\p{Nd}/gu,
      (ch) => ch.normalize("NFKC"));
    if (!/^[+-]?\d[\d_]*$/.test(text)) return 0;
    value = Number(text.replace(/_/g, ""));
  } else if (typeof value !== "number" &&
             typeof value !== "boolean") {
    return 0;
  }
  const n = Number(value);
  return Number.isFinite(n)
    ? Math.min(1000000000, Math.max(0, Math.floor(n))) : 0;
}
function safeEase(value) {
  // v3.10.384: null/empty/non-numeric heals to the 2.5
  // default like desktop; Number(null) is 0, which used
  // to clamp to the hardest ease 1.3 on the phone only.
  if (value == null ||
      (typeof value === "string" && !value.trim())) return 2.5;
  if (typeof value !== "number" && typeof value !== "string" &&
      typeof value !== "boolean") return 2.5;
  const n = parsePyNumber(value);
  return Number.isFinite(n) ? Math.min(10, Math.max(1.3, n)) : 2.5;
}
// v3.10.384: stored-boolean heal mirroring desktop
// _clean_bool — the string "false" is not true.  JS
// truthiness starred favorite:"false" and suspended
// (vanished) suspended:"false" cards on the phone only.
function cleanBool(value) {
  if (typeof value === "boolean") return value;
  if (typeof value === "number") {
    return Number.isFinite(value) && value !== 0;
  }
  if (typeof value === "string") {
    // v3.10.490: look-alike spellings are the same boolean
    // (mirrors _clean_bool) — full-width "ｔｒｕｅ" / "１"
    // and zero-width copies used to heal to false and
    // silently un-star the card.
    const text = value
      .replace(/[\u200b-\u200d\ufeff]/g, "")
      .replace(/[！-～]/g,
               (ch) => String.fromCharCode(ch.charCodeAt(0) - 0xFEE0))
      .replace(/\p{Nd}/gu, (ch) => ch.normalize("NFKC"));
    return ["true", "1", "yes", "y", "on"]
      .includes(text.trim().toLowerCase());
  }
  return false;
}
// v3.10.490: the star under a look-alike key is the same
// star (mirrors _record_favorite) — favourite/starred/star,
// Favorite, or the full-width key used to sit as an unknown
// extra field while every starred surface read only
// "favorite", and un-starring left the alias to resurrect
// the star on the next clean.  Any spelling counts (OR);
// cleaning canonicalises to favorite: true-or-absent.
function isFavoriteKey(key) {
  if (typeof key !== "string") return false;
  const text = key.trim()
    .replace(/[\u200b-\u200d\ufeff]/g, "")
    .replace(/[！-～]/g,
             (ch) => String.fromCharCode(ch.charCodeAt(0) - 0xFEE0))
    .toLowerCase();
  return ["favorite", "favourite", "starred", "star"]
    .includes(text);
}
function recordFavorite(rec) {
  if (!rec || typeof rec !== "object" || Array.isArray(rec)) {
    return false;
  }
  return Object.entries(rec).some(
    ([key, value]) => isFavoriteKey(key) && cleanBool(value));
}
function popFavoriteKeys(rec) {
  for (const key of Object.keys(rec)) {
    if (isFavoriteKey(key)) delete rec[key];
  }
}
// v3.10.491: the hint under a look-alike key is the same
// hint (mirrors _card_hint) — question/answer already read
// their long spellings in share packs and backups, but the
// hint read only "hint", so 提示 / Hint / example /
// sentence / 例句 (the CSV header spellings) or the
// full-width key lost the hint on restore/import.  The
// canonical key wins when it carries text; a blank one
// falls through to the first alias that does.
const HINT_KEYS = ["hint", "提示", "example", "sentence", "例句"];
function isHintKey(key) {
  if (typeof key !== "string") return null;
  const text = key.trim()
    .replace(/[\u200b-\u200d\ufeff]/g, "")
    .replace(/[！-～]/g,
             (ch) => String.fromCharCode(ch.charCodeAt(0) - 0xFEE0))
    .toLowerCase();
  return HINT_KEYS.includes(text) ? text : null;
}
function cardHint(rec) {
  if (!rec || typeof rec !== "object" || Array.isArray(rec)) {
    return "";
  }
  const found = {};
  for (const [key, value] of Object.entries(rec)) {
    const canon = isHintKey(key);
    if (!canon || canon in found) continue;
    const text = (typeof value === "string" ||
      typeof value === "number" || typeof value === "boolean")
      ? String(value) : "";
    if (text.trim()) found[canon] = text;
  }
  for (const canon of HINT_KEYS) {
    if (canon in found) return found[canon];
  }
  return "";
}
// v3.10.470: one recent_results entry as 1/0, or null for
// junk (mirrors flashdrill._recent_entry).  String spellings
// heal like counters ("3" via safeNum) and boolean settings
// ("false"/"off" via cleanBool); a hand-edited backup's
// ["0"] used to drop wholesale and the just-missed card
// silently left the mistake book.
function recentEntry(item) {
  if (typeof item === "boolean") return item ? 1 : 0;
  if (typeof item === "number") {
    return Number.isFinite(item) ? (item ? 1 : 0) : null;
  }
  if (typeof item === "string") {
    const text = item.trim().toLowerCase();
    if (["true", "yes", "y", "on"].includes(text)) return 1;
    if (["false", "no", "n", "off"].includes(text)) return 0;
    const digits = text.replace(/\p{Nd}/gu,
      (ch) => ch.normalize("NFKC"));
    if (/^[+-]?\d[\d_]*$/.test(digits)) {
      return Number(digits.replace(/_/g, "")) ? 1 : 0;
    }
  }
  return null;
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
  const fav = recordFavorite(out);
  popFavoriteKeys(out);
  if (fav) out.favorite = true;
  if ("suspendedUntil" in out) {
    const until = Number(out.suspendedUntil);
    if (Number.isFinite(until) && until > 0 &&
        until < Date.now() + 10 * 365 * 86400000) {
      out.suspendedUntil = until;
    } else delete out.suspendedUntil;
  }
  if ("suspended" in out) {
    if (cleanBool(out.suspended)) out.suspended = true;
    else delete out.suspended;
  }
  for (const field of ["question", "answer"]) {
    if (field in out) {
      if (typeof out[field] === "string" ||
          typeof out[field] === "number") {
        out[field] = String(out[field]);
      } else delete out[field];
    }
  }
  for (const field of ["due", "last_reviewed", "last",
                       "last_wrong", "lapse_day"]) {
    if (field in out && out[field] != null) {
      // v3.10.384: junk shapes heal to null like desktop,
      // never "[object Object]".
      out[field] = typeof out[field] === "string" ||
        typeof out[field] === "number"
        ? String(out[field]) : null;
    }
  }
  if ("recent_results" in out) {
    // v3.6.1 mistake book: last answers, 1 = correct, 0 = wrong.
    const recent = Array.isArray(out.recent_results)
      ? out.recent_results.map(recentEntry)
          .filter((x) => x !== null)
          .slice(-RECENT_RESULTS_MAX)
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
  // v3.10.384: an array is not a stats map (desktop {}).
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) {
    return out;
  }
  for (const [key, rec] of Object.entries(raw)) {
    const healed = cleanRecord(rec);
    // Stronger record wins a key collision, never just the
    // later one (v3.7.6, mirrors _clean_stats).
    if (healed && String(key)) {
      keepStronger(out, String(key), healed);
    }
  }
  return out;
}
function cleanDaily(raw) {
  const out = {};
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) {
    return out;
  }
  for (const [day, entry] of Object.entries(raw)) {
    if (!entry || typeof entry !== "object" ||
        Array.isArray(entry)) continue;
    // v3.6.1: junk date keys no longer pollute streak/heatmap.
    // v3.10.384: normalize the key like desktop _clean_daily
    // ("20261227" / a week date used to be dropped here, so
    // the day's counts silently vanished); two spellings of
    // one day keep the stronger counts.
    const key = validDayKey(String(day));
    if (!key) continue;
    const reviewed = safeNum(entry.reviewed);
    const healed = { reviewed,
                     correct: Math.min(
                       reviewed, safeNum(entry.correct)) };
    const previous = Object.prototype.hasOwnProperty
      .call(out, key) ? out[key] : null;
    if (!previous) {
      setOwn(out, key, healed);
    } else {
      // v3.10.463: per-field stronger counts, like desktop
      // _clean_daily — picking by reviewed alone dropped
      // the correct count of the other spelling.
      const merged = Math.max(previous.reviewed, reviewed);
      setOwn(out, key, { reviewed: merged,
        correct: Math.min(merged, Math.max(
          previous.correct, healed.correct)) });
    }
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
  const reviewed = safeNum(entry.reviewed);
  // v3.10.463: correct never exceeds reviewed (the clamp
  // used to live only in backup merge, so reviewed 2 /
  // correct 99 flowed into week bars and the heatmap).
  return { reviewed,
           correct: Math.min(reviewed,
                             safeNum(entry.correct)) };
}

/* v3.7.2 QA: stored/imported content healing.  A deck whose
   cards carry numbers/objects instead of strings (hand-edited
   state, a damaged backup, another tab's older build) used to
   crash rendering (card.tags.length, esc(), cardId hashing).
   Every load / restore / cross-tab sync now passes through
   healState(), so the UI only ever sees well-typed cards. */
function cleanTextField(value) {
  // v3.10.4: stored/backup text cleans on the way in, so a
  // restored backup (parseBackup) cannot carry display-unsafe
  // controls / bidi overrides into rendered cards or names.
  if (typeof value === "string") return displaySafe(value);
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
    // v3.10.472: stored look-alike tags heal to the one
    // canonical tag on load (cleanTagName).
    const cleaned = cleanTagName(cleanTextField(tag));
    if (cleaned && !tags.includes(cleaned)) tags.push(cleaned);
  }
  const card = { ...raw, q, a, tags,
                 hint: cleanTextField(cardHint(raw)) };
  delete card.question;
  delete card.answer;
  for (const key of Object.keys(card)) {
    if (key !== "hint" && isHintKey(key)) delete card[key];
  }
  if ("cloze" in card) card.cloze = cleanBool(card.cloze);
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
  return { ...raw, name, favorite: recordFavorite(raw),
           id: typeof raw.id === "string" && raw.id.trim()
             ? raw.id.trim() : null,
           cards: cleanCards(raw.cards) };
}
// v3.10.384: a decks array cleanDecks itself produced is
// already healed; the backup-restore chain re-cleaned it
// four more times (parse -> merge -> apply -> plan), each a
// full card copy.  Identity memo skips the repeats.  The
// deck-level shape check keeps healState's legacy rescue
// honest: it pushes an id-less deck onto a cleaned array
// and re-cleans to get the id assigned.
const _cleanDecksMemo = new WeakSet();
function cleanDecks(raw, force) {
  if (!force && Array.isArray(raw) &&
      _cleanDecksMemo.has(raw) &&
      raw.every((d) => d && typeof d.id === "string" &&
                       Array.isArray(d.cards))) {
    return raw;
  }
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
  _cleanDecksMemo.add(decks);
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
// v3.10.25: identical q/a cards share a cardId; deleting
// "this card" removes exactly one occurrence, not every copy.
function removeOneCard(cards, id) {
  const list = Array.isArray(cards) ? cards.slice() : [];
  const at = list.findIndex((c) => cardId(c) === id);
  if (at < 0) return { cards: list, removed: 0 };
  list.splice(at, 1);
  return { cards: list, removed: 1 };
}
// v3.10.434: undo a delete — put each removed card back at
// the position it was taken from (entries: {index, card}),
// ascending so earlier inserts shift later ones home.
// Junk entries sit out; an index past the end (the deck
// shrank meanwhile) lands at the end, never throws.
function restoreRemovedCards(cards, entries) {
  const list = Array.isArray(cards) ? cards.slice() : [];
  const rows = (Array.isArray(entries) ? entries : [])
    .filter((e) => e && e.card &&
      Number.isFinite(Number(e.index)))
    .sort((a, b) => Number(a.index) - Number(b.index));
  for (const e of rows) {
    const at = Math.max(0,
      Math.min(list.length, Math.floor(Number(e.index))));
    list.splice(at, 0, e.card);
  }
  return list;
}
// Heal a parsed state object, or return null when it is not
// recognisably CardMark state at all (caller quarantines the
// raw text and falls back instead of silently discarding it).
const THEMES = [
  { id: "light", zh: "淺色", en: "Light", dark: false, bg: "#ffffff", panel: "#f7f7f8", accent: "#111111", accFg: "#ffffff" },
  { id: "night", zh: "夜晚", en: "Night", dark: true, bg: "#0b0b0f", panel: "#1a1a1f", accent: "#f5f5f7", accFg: "#111111" },
  { id: "sakura", zh: "櫻吹雪粉", en: "Sakura Pink", dark: false, bg: "#fff7f9", panel: "#fef2f6", accent: "#8a5868", accFg: "#ffffff" },
  { id: "matcha", zh: "宇治抹茶", en: "Uji Matcha", dark: false, bg: "#f6f8f0", panel: "#eff4e6", accent: "#4d5c40", accFg: "#ffffff" },
  { id: "apricot", zh: "杏桃晚霞", en: "Apricot Dusk", dark: false, bg: "#fff8f1", panel: "#fef0e6", accent: "#805740", accFg: "#ffffff" },
  { id: "lagoon", zh: "晴空潟湖", en: "Sky Lagoon", dark: false, bg: "#f2f9fb", panel: "#e8f4f7", accent: "#325b66", accFg: "#ffffff" },
  { id: "lavender", zh: "薰衣草雲", en: "Lavender Cloud", dark: false, bg: "#f8f6fd", panel: "#f1eefa", accent: "#6b628e", accFg: "#ffffff" },
  { id: "butter", zh: "香草奶油", en: "Vanilla Butter", dark: false, bg: "#fffaf0", panel: "#fbf2e1", accent: "#665632", accFg: "#ffffff" },
  { id: "aurora", zh: "極光午夜", en: "Aurora Midnight", dark: true, bg: "#0a1210", panel: "#101a17", accent: "#94c6ae", accFg: "#06251a" },
  { id: "peach", zh: "蜜桃汽水", en: "Peach Soda", dark: false, bg: "#fff6f3", panel: "#feede7", accent: "#87544a", accFg: "#ffffff" },
  { id: "mint", zh: "薄荷蘇打", en: "Mint Soda", dark: false, bg: "#f2fbf7", panel: "#e8f7ef", accent: "#355d4b", accFg: "#ffffff" },
  { id: "lemon", zh: "檸檬雪酪", en: "Lemon Sorbet", dark: false, bg: "#fffdf2", panel: "#faf5db", accent: "#5d532a", accFg: "#ffffff" },
  { id: "blueberry", zh: "藍莓優格", en: "Blueberry Yogurt", dark: false, bg: "#f5f7fe", panel: "#ebeffc", accent: "#58628a", accFg: "#ffffff" },
  { id: "rose", zh: "玫瑰拿鐵", en: "Rose Latte", dark: false, bg: "#fbf5f2", panel: "#f7ece6", accent: "#7b5951", accFg: "#ffffff" },
  { id: "ocean", zh: "深海藍調", en: "Deep Ocean", dark: true, bg: "#08131d", panel: "#0c1b29", accent: "#a4c6d8", accFg: "#06202f" },
  { id: "coral", zh: "落日珊瑚", en: "Sunset Coral", dark: true, bg: "#1d100e", panel: "#251612", accent: "#e5beb2", accFg: "#33150c" },
  { id: "nebula", zh: "霧紫星雲", en: "Nebula Violet", dark: true, bg: "#120e1f", panel: "#19142a", accent: "#cbc3ea", accFg: "#241547" },
  { id: "caramel", zh: "焦糖布丁", en: "Caramel Pudding", dark: false, bg: "#fbf6ec", panel: "#f5ecd8", accent: "#674c2f", accFg: "#ffffff" },
  { id: "mist", zh: "霧灰藍", en: "Mist Grey-Blue", dark: false, bg: "#f4f6f8", panel: "#eaeef2", accent: "#4e5d6a", accFg: "#ffffff" },
  { id: "sage", zh: "鼠尾草", en: "Sage", dark: false, bg: "#f5f7f2", panel: "#ecf0e4", accent: "#535f4c", accFg: "#ffffff" },
  { id: "sand", zh: "燕麥沙", en: "Oat Sand", dark: false, bg: "#faf7f0", panel: "#f4eee1", accent: "#6c5c44", accFg: "#ffffff" },
  { id: "plum", zh: "梅灰紫", en: "Plum Grey", dark: false, bg: "#f8f4f7", panel: "#f0e8ef", accent: "#665363", accFg: "#ffffff" },
  { id: "forest", zh: "松林夜", en: "Pine Night", dark: true, bg: "#0b1410", panel: "#111d17", accent: "#9cbea9", accFg: "#0a2417" },
  { id: "cocoa", zh: "可可夜", en: "Cocoa Night", dark: true, bg: "#171009", panel: "#1f160d", accent: "#d3bfaa", accFg: "#2e1c08" },
];
const THEME_IDS = THEMES.map((x) => x.id);
function cleanTheme(v) { return THEME_IDS.includes(v) ? v : "light"; }
function themeInfo(id) { return THEMES.find((x) => x.id === id) || THEMES[0]; }
// v3.10.414: the main button only flips light/night, but it
// used to throw away the colour theme picked in More —
// sakura -> night -> light, and the sakura choice was gone.
// Remember one pick per side; flipping back returns to it.
function cleanThemeSide(v, dark) {
  const t = themeInfo(cleanTheme(v));
  return t.dark === !!dark ? t.id : (dark ? "night" : "light");
}
function cleanThemeMemory(raw) {
  const src = raw && typeof raw === "object" ? raw : {};
  const theme = cleanTheme(src.theme);
  const dark = themeInfo(theme).dark;
  return {
    theme,
    themeLight: THEME_IDS.includes(src.themeLight) &&
        !themeInfo(src.themeLight).dark
      ? src.themeLight : (dark ? "light" : theme),
    themeDark: THEME_IDS.includes(src.themeDark) &&
        themeInfo(src.themeDark).dark
      ? src.themeDark : (dark ? theme : "night"),
  };
}
function toggleThemeChoice(raw) {
  const mem = cleanThemeMemory(raw);
  return themeInfo(mem.theme).dark
    ? { ...mem, theme: mem.themeLight }
    : { ...mem, theme: mem.themeDark };
}
function healState(raw) {
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) {
    return null;
  }
  if (!Array.isArray(raw.decks) && !Array.isArray(raw.cards)) {
    return null;
  }
  const state = { ...raw };
  state.lang = raw.lang === "en" ? "en" : "zh";
  Object.assign(state, cleanThemeMemory(raw));
  state.mode = cleanScope(raw.mode);
  // v3.10.464: stored "false"/0 is off — JS truthiness
  // turned shuffle:"false" on and haptics:0 stayed on.
  state.shuffle = cleanBool(raw.shuffle);
  state.haptics = cleanHaptics(raw.haptics);
  state.planNotify = cleanBool(raw.planNotify);
  state.decks = cleanDecks(raw.decks);
  // v3.9.1: total loss is damage, not a heal.  Decks that all
  // clean away (or card entries that all vanish) used to be
  // silently replaced by the sample deck and the next save
  // overwrote the original; return null so the loader
  // quarantines the raw text.  A valid legacy cards array
  // still rescues junk decks, and a legitimately empty deck
  // (no card entries at all) is untouched.
  const rawDeckCount = Array.isArray(raw.decks)
    ? raw.decks.length : 0;
  const rawCardCount =
    (Array.isArray(raw.decks) ? raw.decks : []).reduce(
      (sum, d) => sum + (d && Array.isArray(d.cards)
        ? d.cards.length : 0), 0) +
    (Array.isArray(raw.cards) ? raw.cards.length : 0);
  const legacyCards = cleanCards(raw.cards);
  const cleanCardCount = state.decks.reduce(
    (sum, d) => sum + d.cards.length, 0) + legacyCards.length;
  if ((rawDeckCount > 0 && !state.decks.length &&
       !legacyCards.length) ||
      (rawCardCount > 0 && cleanCardCount === 0)) {
    return null;
  }
  if (!state.decks.length) {
    // v3.10.13: rescued legacy cards are the user's deck, not
    // the sample — name it as recovered.
    state.decks = [{ id: "deck-1",
      name: state.lang === "en" ? "Recovered deck" : "復原牌組",
      favorite: false, cards: legacyCards }];
  } else if (legacyCards.length) {
    // v3.10.13: valid decks + different legacy cards used to
    // silently drop the legacy cards (and the next save made
    // it permanent).  Fill an empty deck, else append a
    // recovered deck — unless they already live in a deck.
    const legacySig = JSON.stringify(legacyCards);
    const already = state.decks.some((d) =>
      JSON.stringify(d.cards) === legacySig);
    if (!already) {
      const empty = state.decks.find((d) => !d.cards.length);
      if (empty) empty.cards = legacyCards;
      else state.decks.push({ id: null,
        name: state.lang === "en" ? "Recovered deck" : "復原牌組",
        favorite: false, cards: legacyCards });
      state.decks = cleanDecks(state.decks);
    }
  }
  state.activeDeck = clampActiveDeck(raw.activeDeck,
                                     state.decks.length);
  state.cards = state.decks[state.activeDeck].cards;
  state.folders = cleanFolders(raw.folders);
  state.stats = cleanStats(raw.stats);
  state.daily = cleanDaily(raw.daily);
  // v3.10.25: partial damage is counted, not silently
  // absorbed — the loader quarantines the original and
  // discloses the loss before the next save overwrites it.
  // Non-enumerable: never persisted back into the state.
  const countOf = (v) => Array.isArray(v) ? v.length
    : (v && typeof v === "object" ? Object.keys(v).length : 0);
  const healDropped = Math.max(0,
    rawDeckCount - Math.min(rawDeckCount,
      state.decks.length)) +
    Math.max(0, rawCardCount - cleanCardCount) +
    Math.max(0, countOf(raw.stats) -
      Object.keys(state.stats).length) +
    Math.max(0, countOf(raw.daily) -
      Object.keys(state.daily).length) +
    Math.max(0, countOf(raw.folders) - state.folders.length) +
    Math.max(0, countOf(raw.deckCovers) -
      Object.keys(cleanDeckCovers(raw.deckCovers)).length);
  Object.defineProperty(state, "healDropped",
    { value: healDropped, enumerable: false });
  state.dailyGoal = cleanDailyGoal(raw.dailyGoal);
  state.schedulerAlgorithm =
    cleanSchedulerAlgorithm(raw.schedulerAlgorithm);
  state.fsrsRetention = cleanRetention(raw.fsrsRetention);
  state.fsrsScale = cleanFsrsScale(raw.fsrsScale);
  state.studyPlan = cleanStudyPlan(raw.studyPlan);
  state.deckCovers = cleanDeckCovers(raw.deckCovers);
  for (const key of Object.keys(state)) {
    if (key === "sprintBest" || key === "blocksBest" ||
        key.startsWith("matchBest")) {
      if (typeof state[key] !== "number" ||
          !Number.isFinite(state[key]) ||
          // v3.10.480: a match best of 0 means never played
          // (backup merge writes it), not an unbeatable
          // 0:00.0 record; score bests may honestly be 0.
          (key.startsWith("matchBest")
            ? state[key] <= 0 : state[key] < 0)) {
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
// v3.10.465 (mirrors flashdrill.deck_name_key): names that
// look the same are the same name — case, composed vs
// decomposed accents, and invisible zero-width characters
// copied from a web page must not make a second,
// indistinguishable deck/folder.  Manual rename already
// refused case variants; imports and backup merge compared
// exact strings and happily made the twin.
function deckNameKey(name) {
  return displaySafe(String(name ?? ""))
    .replace(/[\u200b-\u200d\ufeff]/g, "")
    // v3.10.485: full-width letters (ＭＡＴＨ) fold like
    // tags already did — a full-width folder/deck twin
    // next to the half-width one is indistinguishable.
    .replace(/[！-～]/g,
             (ch) => String.fromCharCode(ch.charCodeAt(0) - 0xFEE0))
    .replace(/\s+/g, " ").trim()
    .normalize("NFC").toLowerCase()
    .replace(/ß/g, "ss").replace(/ς/g, "σ");
}
function uniqueDeckName(name, takenNames) {
  const base = cleanTextField(name).trim() || "Deck";
  const taken = new Set([...(takenNames || [])]
    .map((n) => deckNameKey(n)));
  if (!taken.has(deckNameKey(base))) return base;
  let n = 2;
  while (taken.has(deckNameKey(`${base} (${n})`))) n++;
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
// v3.10.484 (mirrors flashdrill._early_due): the due day
// when a review lands before it.  Practising ahead used
// to move the schedule on every passing grade — SM-2
// multiplied the interval daily (6 -> 15 -> 38 -> 95),
// vanishing the card for months after a week of early
// practice; FSRS pushed the due day out daily so the
// card never came due.  A passing grade before the due
// day counts as practice only now.  A missing/junk due
// heals from last review + interval.
function earlyDueKey(rec, todayKey) {
  let dueKey = parseDayValue(rec.due);
  if (!dueKey) {
    const lastKey = parseDayValue(rec.last_reviewed) ||
      parseDayValue(rec.last);
    const interval = Math.min(36500, safeNum(rec.interval));
    if (lastKey && interval > 0) {
      dueKey = localDayKey(addDays(parseDayKey(lastKey),
                                   interval));
    }
  }
  return dueKey && dueKey > todayKey ? dueKey : null;
}
// v3.10.484 (mirrors flashdrill.days_until_due): days
// until the card actually returns — interval 6 due
// tomorrow is tomorrow, not "6 天後".
function daysUntilDue(rec, today = new Date()) {
  const todayKey = localDayKey(today);
  const dueKey = rec && typeof rec === "object"
    ? parseDayValue(rec.due) : null;
  if (dueKey && dueKey > todayKey) {
    return Math.round((Date.parse(dueKey) -
      Date.parse(todayKey)) / 86400000);
  }
  return Math.max(1, safeNum(rec && rec.interval));
}
function sm2Update(rec, grade, today = new Date()) {
  // v3.7.6 (mirrors flashdrill.sm2_update): a junk grade throws
  // and leaves rec untouched — it never silently becomes Good.
  // Same-day repeats do not inflate the schedule: only the
  // day's first review moves reps/interval/ease.  A same-day
  // repeat still counts as practice (right/wrong,
  // recent_results), and a same-day Again still resets the
  // schedule, but repeated Again presses do not keep tanking
  // the ease either.
  if (typeof grade !== "number" || !Number.isInteger(grade) ||
      !(grade in GRADES)) {
    throw new Error("invalid grade: " + String(grade) +
      " (expected int 1-4: 1 Again, 2 Hard, 3 Good, 4 Easy)");
  }
  const quality = GRADES[grade];
  // v3.6.2: legacy mistake-book cards demote on first correct,
  // not graduate instantly (seed the historical miss below).
  const legacyInBook = !recentResults(rec).length &&
    mistakeScore(rec) > 0;
  const todayKey = localDayKey(today);
  // v3.10.384: parsed day, not raw string equality — a
  // last_reviewed stored as "20261230" is still today
  // (desktop _parse_day); string equality inflated the
  // interval on same-day repeats.
  const sameDay = parseDayValue(rec.last_reviewed) === todayKey ||
    parseDayValue(rec.last) === todayKey;
  const oldReps = safeNum(rec.reps);
  const oldInterval = safeNum(rec.interval);
  let ease = safeEase(rec.ease ?? 2.5);
  // Ease moves on the day's first review; a same-day Again that
  // resets a progressed schedule also moves it (once — after
  // the reset reps/interval are 0/1, so further presses do not).
  // v3.10.484: a passing grade before the due day is
  // practice only — ease/reps/interval/due wait.
  const earlyDue = quality >= 3 && !sameDay &&
      (oldReps > 0 || oldInterval > 0)
    ? earlyDueKey(rec, todayKey) : null;
  if (!earlyDue && (!sameDay || (quality < 3 &&
                    parseDayValue(rec.lapse_day) !== todayKey &&
                    (oldReps > 0 || oldInterval > 1)))) {
    ease = Math.min(10, Math.max(1.3, ease +
      (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))));
  }
  rec.ease = Math.round(ease * 1000) / 1000;
  const dueIn = (days) => {
    const due = new Date(today);
    due.setDate(due.getDate() + days);
    return localDayKey(due);
  };
  if (quality < 3) {
    rec.lapse_day = todayKey;
    rec.reps = 0; rec.interval = 1;
    rec.wrong = safeNum(rec.wrong) + 1;
    rec.due = dueIn(1);
  } else if (sameDay) {
    // Freeze the schedule: keep reps/interval/due as the day's
    // first review set them.  A record with no progression yet
    // (reps 0, e.g. after an Again earlier today) takes the
    // first step only, never more.
    rec.reps = oldReps > 0 ? oldReps : 1;
    rec.interval = Math.min(36500, Math.max(1, oldInterval));
    const dueKey = parseDayValue(rec.due);
    if (!(dueKey && dueKey > todayKey)) {
      rec.due = dueIn(rec.interval);
    }
    rec.right = safeNum(rec.right) + 1;
  } else if (earlyDue) {
    // Practised ahead: count it, keep the schedule and
    // the last_reviewed anchor (v3.10.484).
    rec.reps = oldReps;
    rec.interval = Math.min(36500, Math.max(1, oldInterval));
    rec.due = earlyDue;
    rec.right = safeNum(rec.right) + 1;
  } else {
    rec.reps = oldReps + 1;
    rec.interval = rec.reps === 1 ? 1
      : rec.reps === 2 ? 6
      : Math.min(36500, Math.max(1, Math.round(
          ("interval" in rec ? oldInterval : 6) * ease)));
    rec.right = safeNum(rec.right) + 1;
    rec.due = dueIn(rec.interval);
  }
  if (!earlyDue) {
    rec.last_reviewed = todayKey;
    rec.last = todayKey;
  }
  // v3.6.1: feed the mistake book (mirrors flashdrill.sm2_update).
  const recent = recentResults(rec);
  if (!recent.length && legacyInBook) recent.push(0);
  recent.push(quality < 3 ? 0 : 1);
  rec.recent_results = recent.slice(-RECENT_RESULTS_MAX);
  if (quality < 3) rec.last_wrong = rec.last;
  return rec;
}

// v3.10.35 FSRS-4.5 scheduler (mirrors flashdrill.fsrs_update):
// published default weights, desired retention 0.80-0.97.
// Additive record fields fsrs_stability/fsrs_difficulty;
// interval/ease/reps/due stay maintained so switching back to
// SM-2 never loses progress.  Old records seed stability from
// their SM-2 interval and difficulty from ease.
const FSRS_WEIGHTS = [0.4872, 1.4003, 3.7145, 13.8206, 5.1618,
  1.2298, 0.8975, 0.031, 1.6474, 0.1367, 1.0461, 2.1072,
  0.0793, 0.3246, 1.587, 0.2272, 2.8755];
const FSRS_DECAY = -0.5, FSRS_FACTOR = 19 / 81;
function cleanSchedulerAlgorithm(value) {
  return typeof value === "string" &&
    value.trim().toLowerCase() === "fsrs" ? "fsrs" : "sm2";
}
function cleanRetention(value) {
  // v3.10.384: null/blank/array heals to the 0.90 default
  // like desktop; Number(null) is 0, which used to clamp
  // to the 0.80 floor (longest intervals) on the phone.
  if (value == null || Array.isArray(value) ||
      (typeof value === "string" && !value.trim())) return 0.9;
  let n = parsePyNumber(value);
  if (!Number.isFinite(n)) return 0.9;
  if (n > 1) n /= 100;
  return Math.min(0.97, Math.max(0.8, n));
}
function typedIntProblem(value, low, high) {
  // v3.10.432: mirror of _typed_int_problem — typed
  // settings input must not silently heal to a default
  // or clamp; the sheet stays open and says so.
  if (typeof value === "boolean") return "invalid";
  // v3.10.487: full-width digits look like the number
  // they are; typing ３０ in the goal box was refused.
  const text = value == null ? "" : String(value).trim()
    .replace(/\p{Nd}/gu, (ch) => ch.normalize("NFKC"));
  if (!text) return "empty";
  if (!/^[+-]?\d+$/.test(text)) return "invalid";
  const number = parseInt(text, 10);
  if (String(number) !== text.replace(/^\+/, "")) {
    return "invalid";
  }
  return number >= low && number <= high ? null : "range";
}
function retentionInputProblem(value) {
  // Typed "how much to remember" percent (80-97); clearing
  // the box used to heal to 90, 10/999 clamped silently.
  return typedIntProblem(value, 80, 97);
}
const fsrsClampD = (d) => Math.min(10, Math.max(1, d));
const fsrsInitS = (g) => FSRS_WEIGHTS[g - 1];
// v3.10.384: FSRS-4.5 D0(G) = w4 - (G-3)*w5 (first Good =
// w4).  This read (g-1), making every new card 2.46 too easy
// and stretching intervals ~2.5x by the fifth Good review.
const fsrsInitD = (g) =>
  fsrsClampD(FSRS_WEIGHTS[4] - (g - 3) * FSRS_WEIGHTS[5]);
function fsrsRetrievability(elapsed, stability) {
  const s = Math.max(0.01, stability || 1);
  return Math.pow(1 + FSRS_FACTOR * Math.max(0, elapsed || 0) / s,
                  FSRS_DECAY);
}
function fsrsInterval(stability, retention) {
  const s = Math.max(0.01, stability || 1);
  const days = s / FSRS_FACTOR *
    (Math.pow(cleanRetention(retention), 1 / FSRS_DECAY) - 1);
  return Math.min(36500, Math.max(1, Math.round(days)));
}
function fsrsSeed(rec, grade) {
  const s = parsePyNumber(rec.fsrs_stability);
  const d = parsePyNumber(rec.fsrs_difficulty);
  if (s > 0 && d >= 1 && d <= 10) return [Math.min(36500, s), d];
  const interval = safeNum(rec.interval), reps = safeNum(rec.reps);
  if (interval > 0 || reps > 0) {
    return [Math.max(0.1, interval || 1),
            fsrsClampD((3.2 - safeEase(rec.ease ?? 2.5)) / 0.18)];
  }
  return [fsrsInitS(grade), fsrsInitD(grade)];
}
function cleanFsrsScale(value) {
  // v3.10.384: same null/blank/array healing as retention
  // (desktop default 1.0; Number(null)=0 clamped to the
  // 0.5 floor and halved intervals on the phone).
  if (value == null || Array.isArray(value) ||
      (typeof value === "string" && !value.trim())) return 1;
  const n = parsePyNumber(value);
  return Number.isFinite(n) ? Math.min(2, Math.max(0.5, n)) : 1;
}
// v3.10.50 FSRS optimizer: grid-search a personal stability
// scale over the review log (mirrors flashdrill.fsrs_optimize).
function fsrsOptimize(records) {
  let samples = [], totalSamples = 0, stride = 1;
  for (const rec of Object.values(records || {})) {
    if (!rec || !Array.isArray(rec.fsrs_log)) continue;
    for (const e of rec.fsrs_log) {
      // v3.10.384: exactly 3 fields and int-truncated
      // grade like desktop — a fractional grade 1.5 counted
      // as recall here but lapse on desktop, adopting the
      // opposite stability scale (2.0 vs 0.5).
      if (!Array.isArray(e) || e.length !== 3) continue;
      const [elapsed, rawGrade, stability] = e.map(Number);
      const grade = Math.trunc(rawGrade);
      if (elapsed > 0 && grade >= 1 && grade <= 4 && stability > 0) {
        totalSamples++;
        if (totalSamples % stride) continue;
        samples.push([elapsed, grade, stability]);
        if (samples.length > 20000) {
          samples = samples.filter((_, i) => i % 2 === 0);
          stride *= 2;
        }
      }
    }
  }
  const used = samples;
  const result = { samples: used.length, scale: 1,
                   adopted: false, logLoss: null, baseline: null,
                   totalSamples };
  if (totalSamples < 50) { result.samples = totalSamples; return result; }
  const loss = (scale) => used.reduce((sum, [el, g, s]) => {
    const r = Math.min(0.999, Math.max(0.001,
      fsrsRetrievability(el, s * scale)));
    return sum + (g > 1 ? -Math.log(r) : -Math.log(1 - r));
  }, 0) / used.length;
  const baseline = loss(1);
  let bestScale = 1, bestLoss = baseline;
  for (let s = 0.5; s <= 2.001; s += 0.05) {
    const l = loss(s);
    if (l < bestLoss) { bestScale = Math.round(s * 100) / 100; bestLoss = l; }
  }
  result.baseline = Math.round(baseline * 10000) / 10000;
  result.logLoss = Math.round(bestLoss * 10000) / 10000;
  if (baseline - bestLoss > 0.001) {
    result.scale = bestScale; result.adopted = true;
  }
  return result;
}
function fsrsUpdate(rec, grade, today = new Date(), retention = 0.9,
                    scale = 1) {
  if (typeof grade !== "number" || !Number.isInteger(grade) ||
      !(grade in GRADES)) {
    throw new Error("invalid grade: " + String(grade) +
      " (expected int 1-4: 1 Again, 2 Hard, 3 Good, 4 Easy)");
  }
  const w = FSRS_WEIGHTS;
  const legacyInBook = !recentResults(rec).length &&
    mistakeScore(rec) > 0;
  const todayKey = localDayKey(today);
  // v3.10.384: tolerant day parse like desktop — a basic/
  // datetime last day still yields the real elapsed days
  // instead of 0 (stability froze on the phone).
  const lastKey = parseDayValue(rec.last_reviewed) ||
    parseDayValue(rec.last);
  const sameDay = lastKey === todayKey;
  const oldReps = safeNum(rec.reps), oldInterval = safeNum(rec.interval);
  let [stability, difficulty] = fsrsSeed(rec, grade);
  const isNew = !(oldReps || oldInterval ||
                  parsePyNumber(rec.fsrs_stability) > 0);
  const elapsed = lastKey
    ? Math.max(0, Math.round((Date.parse(todayKey) -
        Date.parse(lastKey)) / 86400000)) : 0;
  const dueIn = (days) => {
    const due = new Date(today);
    due.setDate(due.getDate() + days);
    return localDayKey(due);
  };
  // v3.10.484: practised ahead — passing grade counts
  // as practice only, no optimizer sample (mirrors SM-2).
  const earlyDue = grade > 1 && !sameDay && !isNew
    ? earlyDueKey(rec, todayKey) : null;
  if (!isNew && elapsed > 0 && !earlyDue) {
    if (!Array.isArray(rec.fsrs_log)) rec.fsrs_log = [];
    rec.fsrs_log.push([elapsed, grade,
      Math.round(stability * 10000) / 10000]);
    rec.fsrs_log = rec.fsrs_log.slice(-200);
  }
  // Mean reversion targets D0(3) = w4 in FSRS-4.5 (v3.10.384).
  const nextDifficulty = () => fsrsClampD(
    w[7] * fsrsInitD(3) + (1 - w[7]) *
    (difficulty - w[6] * (grade - 3)));
  if (grade === 1) {
    // Same-day repeated Again moves forget/difficulty once.
    if (!isNew && parseDayValue(rec.lapse_day) !== todayKey &&
        (!sameDay || oldReps > 0 || oldInterval > 1)) {
      const r = fsrsRetrievability(elapsed, stability);
      difficulty = nextDifficulty();
      stability = Math.min(stability, w[11] *
        Math.pow(difficulty, -w[12]) *
        (Math.pow(stability + 1, w[13]) - 1) *
        Math.exp(w[14] * (1 - r)));
    }
    rec.lapse_day = todayKey;
    rec.reps = 0; rec.interval = 1;
    rec.wrong = safeNum(rec.wrong) + 1;
    rec.due = dueIn(1);
  } else if (sameDay && !isNew) {
    rec.reps = oldReps > 0 ? oldReps : 1;
    rec.interval = Math.min(36500, Math.max(1, oldInterval));
    const dueKey = parseDayValue(rec.due);
    if (!(dueKey && dueKey > todayKey)) {
      rec.due = dueIn(rec.interval);
    }
    rec.right = safeNum(rec.right) + 1;
  } else if (earlyDue) {
    rec.reps = oldReps;
    rec.interval = Math.min(36500, Math.max(1, oldInterval));
    rec.due = earlyDue;
    rec.right = safeNum(rec.right) + 1;
  } else {
    if (!isNew) {
      const r = fsrsRetrievability(elapsed, stability);
      difficulty = nextDifficulty();
      stability = stability * (Math.exp(w[8]) * (11 - difficulty) *
        Math.pow(stability, -w[9]) *
        (Math.exp(w[10] * (1 - r)) - 1) *
        (grade === 2 ? w[15] : 1) * (grade === 4 ? w[16] : 1) + 1);
    }
    stability = Math.min(36500, Math.max(0.01, stability));
    rec.reps = oldReps + 1;
    rec.interval = fsrsInterval(stability * cleanFsrsScale(scale),
                                retention);
    rec.right = safeNum(rec.right) + 1;
    rec.due = dueIn(rec.interval);
  }
  rec.fsrs_stability =
    Math.round(Math.min(36500, Math.max(0.01, stability)) * 10000) / 10000;
  rec.fsrs_difficulty = Math.round(fsrsClampD(difficulty) * 10000) / 10000;
  rec.ease = Math.round(Math.min(10, Math.max(1.3,
    3.2 - 0.18 * rec.fsrs_difficulty)) * 1000) / 1000;
  if (!earlyDue) {
    rec.last_reviewed = todayKey;
    rec.last = todayKey;
  }
  const recent = recentResults(rec);
  if (!recent.length && legacyInBook) recent.push(0);
  recent.push(grade === 1 ? 0 : 1);
  rec.recent_results = recent.slice(-RECENT_RESULTS_MAX);
  if (grade === 1) rec.last_wrong = rec.last;
  return rec;
}
  // v3.10.412: plain words for when a card comes back, and a
  // no-touch preview so grade buttons can say 明天 / 6 天後 /
  // 約 2 個月後 before you pick (mirrors flashdrill).
  function nextReviewLabel(days, lang) {
    const n = Math.max(1, Math.trunc(Number(days)) || 1);
    const en = String(lang || "").toLowerCase().startsWith("en");
    if (n === 1) return en ? "tomorrow" : "明天";
    if (n < 30) return en ? `in ${n} days` : `${n} 天後`;
    if (n < 365) {
      const m = Math.max(1, Math.round(n / 30));
      return en ? `in about ${m} month${m > 1 ? "s" : ""}`
        : `約 ${m} 個月後`;
    }
    const y = Math.max(1, Math.round(n / 365));
    return en ? `in about ${y} year${y > 1 ? "s" : ""}`
      : `約 ${y} 年後`;
  }
  function previewInterval(rec, grade, algorithm, retention,
                           scale) {
    const probe = rec && typeof rec === "object"
      ? JSON.parse(JSON.stringify(rec)) : {};
    scheduleUpdate(probe, grade, new Date(), algorithm,
                   retention, scale);
    // Days until it returns, not the interval field: a
    // card practised ahead keeps its due day (v3.10.484).
    return daysUntilDue(probe);
  }
  function scheduleUpdate(rec, grade, today, algorithm, retention,
                        scale) {
  return cleanSchedulerAlgorithm(algorithm) === "fsrs"
    ? fsrsUpdate(rec, grade, today, retention, scale)
    : sm2Update(rec, grade, today);
}

function isDue(rec, today = new Date()) {
  // v3.7.2: junk due values heal to due (mirrors desktop
  // is_due); a shaped-but-impossible day (2026-13-99) is
  // junk too.  v3.8.5: string compare via dueDayKey, and
  // bulk callers use isDueOn with one shared today key.
  return isDueOn(rec, localDayKey(today));
}

// v3.10.384: search folding mirrors desktop _search_fold —
// NFC composes decomposed accents, full-width ASCII folds to
// half-width (IME left in full-width mode found nothing), and
// the casefold expansions toLowerCase lacks (ß->ss, final
// sigma, ligatures) match desktop casefold.  Deliberately not
// NFKC: "1" must not match ①, "m2" must not match ㎡.
// v3.10.384: the casefold expansions JS toLowerCase lacks
// but Python casefold() (desktop) performs. Shared by search
// and answer normalisation so both fold identically.
function caseFoldExtra(text) {
  return text
    .replace(/ß/g, "ss").replace(/ς/g, "σ")
    .replace(/ﬀ/g, "ff").replace(/ﬁ/g, "fi")
    .replace(/ﬂ/g, "fl").replace(/ﬃ/g, "ffi")
    .replace(/ﬄ/g, "ffl").replace(/ﬅ/g, "st")
    .replace(/ﬆ/g, "st")
    .replace(/µ/g, "μ").replace(/ſ/g, "s")
    .replace(/ϐ/g, "β").replace(/ϑ/g, "θ")
    .replace(/ϕ/g, "φ").replace(/ϖ/g, "π")
    .replace(/ϰ/g, "κ").replace(/ϱ/g, "ρ")
    .replace(/ϵ/g, "ε").replace(/ŉ/g, "ʼn")
    .replace(/ǰ/g, "ǰ").replace(/ΐ/g, "ΐ")
    .replace(/ΰ/g, "ΰ").replace(/և/g, "եւ");
}
function searchFold(text) {
  // v3.10.460: accents drop (cafe finds café), katakana
  // folds to hiragana, and apostrophes / hyphens /
  // underscores join instead of splitting (don't, don’t
  // and dont match; e-mail matches email).  Zero-width
  // characters copied from a web page drop too.  Only
  // combining diacritics U+0300–U+036F are stripped, so
  // other scripts' marks stay.  Mirrors desktop.
  let out = caseFoldExtra(String(text || "").normalize("NFC")
    .replace(/[！-～]/g,
      (c) => String.fromCharCode(c.charCodeAt(0) - 0xFEE0))
    .replace(/　/g, " ")
    .toLowerCase());
  out = out.normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "").normalize("NFC");
  return out
    .replace(/æ/g, "ae").replace(/œ/g, "oe")
    .replace(/ø/g, "o").replace(/đ/g, "d")
    .replace(/ł/g, "l").replace(/þ/g, "th")
    .replace(/ð/g, "d")
    .replace(/[ァ-ヶ]/g,
      (c) => String.fromCharCode(c.charCodeAt(0) - 0x60))
    .replace(/ヷ/g, "わ").replace(/ヸ/g, "ゐ")
    .replace(/ヹ/g, "ゑ").replace(/ヺ/g, "を")
    .replace(/['‘’ʼ\-‐‑‒–—―−_\u00ad\u200b-\u200d\ufeff]/g, "");
}
// v3.10.428: punctuation people wrap a word in when copying
// it from a sentence ("apple,", "「蘋果」", "#body,") is
// trimmed from token edges so the word still finds its card;
// internal punctuation ("3.14", "12:30") and "#" / "+" stay
// (apostrophes and hyphens join in searchFold, v3.10.460).
// Mirrors desktop _search_tokens.
const SEARCH_TOKEN_TRIM_RE =
  /^[,.;:!?，。；：！？、·…"'"“”‘’「」『』《》〈〉()[\]{}<>|/\\\-–—_~`]+|[,.;:!?，。；：！？、·…"'"“”‘’「」『』《》〈〉()[\]{}<>|/\\\-–—_~`]+$/g;
function searchTokens(query) {
  return searchFold(query).split(/\s+/)
    .map((t) => t.replace(SEARCH_TOKEN_TRIM_RE, ""))
    .filter(Boolean);
}
// v3.10.428: card text as a person sees it, for searching —
// invisible syntax used to match ("occ" or the cover
// coordinates found every photo-cover card, "c1" every cloze
// card, a link's URL though only its label shows).  A cover
// keeps only its label, a cloze its answer and hint words, a
// link only its label.  Mirrors desktop _search_text.
function searchText(text) {
  let out = String(text || "");
  if (!out.includes("{{") && !out.includes("![") &&
      !out.includes("](")) return out;
  out = stripImages(out);
  out = out.replace(OCCLUSION_RE,
    (_m, _x, _y, _w, _h, label) => " " + (label || "") + " ");
  const spans = clozeSpans(out);
  if (spans.length) {
    let joined = "", pos = 0;
    for (const span of spans) {
      joined += out.slice(pos, span.start);
      const content = span.content.trim();
      joined += /^occ:/i.test(content) ? " "
        : " " + content.replace(/^c\d+\s*::/i, "")
            .replace(/::/g, " ") + " ";
      pos = span.end;
    }
    out = joined + out.slice(pos);
  }
  return subMdLinks(out);
}
function searchMatcher(query) {
  const tokens = searchTokens(query);
  if (!tokens.length)
    return String(query || "").trim() ? () => false : null;
  return (c) => {
    const tags = c.tags || [];
    const tagsKey = tags.length ? tags.join("\0") : "";
    let hit = _searchCache.get(c);
    if (!hit || hit.q !== c.q || hit.a !== c.a ||
        hit.hint !== (c.hint || "") || hit.tags !== tagsKey ||
        !hit.tagSet) {
      let hay = searchText(c.q) + " " + searchText(c.a) +
        " " + searchText(c.hint || "") + " " +
        tags.map((t) => "#" + t).join(" ") + " " +
        tags.join(" ");
      hay = searchFold(hay);
      // v3.10.460: space-free copy too (well-known finds
      // "well known"); #tag matches that exact tag only
      // (#body no longer matches #bodybuilding), a lone
      // # matches cards that have any tag.  Mirrors desktop.
      hay += " " + hay.replace(/\s+/g, "");
      const tagSet = new Set();
      for (const t of tags) {
        const folded = searchFold(String(t ?? ""))
          .replace(/^#+/, "");
        if (folded) tagSet.add("#" + folded);
      }
      hit = { q: c.q, a: c.a, hint: c.hint || "",
              tags: tagsKey, hay, tagSet };
      _searchCache.set(c, hit);
    }
    return tokens.every((t) => t === "#"
      ? hit.tagSet.size > 0
      : t.startsWith("#") ? hit.tagSet.has(t)
      : hit.hay.includes(t));
  };
}
function searchCards(cards, query) {
  const match = searchMatcher(query);
  if (!match) return cards.slice();
  return cards.filter(match);
}
// v3.8.5: the search box shows 30 rows but must announce the
// true total; counting matches in the same single scan
// avoids materialising a 20,000-row result array per query.
function searchCardsLimited(cards, query, limit) {
  const cap = Number.isFinite(limit) && limit > 0
    ? Math.floor(limit) : Infinity;
  const match = searchMatcher(query);
  const shown = [];
  let total = 0;
  for (const card of cards || []) {
    if (match && !match(card)) continue;
    total++;
    if (shown.length < cap) shown.push(card);
  }
  return { shown, total, hidden: total - shown.length };
}

function filterCards(cards, stats, mode) {
  const todayKey = mode === "due" ? localDayKey() : "";
  return cards.filter((c) => {
    const rec = stats[cardId(c)];
    if (rec && cleanBool(rec.suspended)) return false;  // v3.10.58
    if (mode === "due") return isDueOn(rec, todayKey);
    if (mode === "missed") {
      // safeNum: junk string counters must not string-compare.
      return !!rec && safeNum(rec.wrong) > 0 &&
        safeNum(rec.wrong) >= safeNum(rec.right);
    }
    if (mode === "favorites") return recordFavorite(rec);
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
    if (seen.has(id) || !recordFavorite(rec)) continue;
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
    if (recordFavorite(rec)) starred++;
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
  const raw = rec.recent_results;
  // Fast path: already-clean 0/1 tail (the stored shape)
  // skips filter+map allocations in aggregate scans.
  if (raw.length <= RECENT_RESULTS_MAX &&
      raw.every((x) => x === 0 || x === 1)) return raw;
  return raw.map(recentEntry)
    .filter((x) => x !== null).slice(-RECENT_RESULTS_MAX);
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
// v3.10.470: a future last_wrong (clock skew, a backup from
// another timezone) used to sort ahead of every real miss —
// stamped 2999-01-01 it jumped the whole queue on a score
// tie.  Future days do not count yet (v3.10.463), so the
// stamp caps at today.  Junk dates stay "" (sort last).
// Mirrors flashdrill._neg_date_key.
function lastWrongKey(rec, todayKey) {
  const key = validDayKey(
    String((rec || {}).last_wrong || "")) || "";
  if (!key) return "";
  const cap = todayKey || localDayKey();
  return key > cap ? cap : key;
}
function scanMistakes(cards, stats, limit, wantIds, todayKey) {
  const seen = new Set(), ranked = [];
  let total = 0;
  (cards || []).forEach((card, index) => {
    const id = cardId(card);
    if (seen.has(id)) return;
    seen.add(id);
    const rec = (stats || {})[id];
    if (rec && cleanBool(rec.suspended)) return;
    const score = mistakeScore(rec);
    if (score <= 0) return;
    total++;
    ranked.push({ card, index, score,
      // Junk last_wrong dates sort last, never first
      // (v3.6.2).  v3.8.5: validated once per card here —
      // the comparator used to Date.parse + toISOString
      // on every one of O(n log n) comparisons.
      lastWrong: lastWrongKey(rec, todayKey) });
  });
  const cmp = (a, b) => b.score - a.score ||
    (b.lastWrong < a.lastWrong ? -1 :
     b.lastWrong > a.lastWrong ? 1 : 0) ||
    a.index - b.index;
  const picked = Number.isFinite(limit)
    ? topK(ranked, limit, cmp)
    : ranked.sort(cmp);
  return { cards: picked.map((r) => r.card), total,
           ids: wantIds ? new Set(ranked.map((r) => cardId(r.card)))
                        : null };
}
function mistakeCards(cards, stats, limit, todayKey) {
  return scanMistakes(cards, stats, limit, false, todayKey).cards;
}
function mistakeTop(cards, stats, limit, todayKey) {
  const { cards: top, total } =
    scanMistakes(cards, stats, limit, false, todayKey);
  return { cards: top, total };
}
function mistakeSummary(cards, stats) {
  const unique = new Map();
  for (const card of cards || []) unique.set(cardId(card), card);
  let mistakes = 0;
  for (const card of unique.values()) {
    const rec = (stats || {})[cardId(card)];
    // v3.10.384: suspended mistakes are not in the book
    // (scanMistakes/scopeCounts exclude them; this summary
    // gated the button into an empty queue).
    if (rec && cleanBool(rec.suspended)) continue;
    if (inMistakeBook(rec)) mistakes++;
  }
  const total = unique.size;
  return { total, mistakes,
           fraction: total ? mistakes / total : 0 };
}
// Static shell the service worker must precache for full offline
// use; tests cross-check this list against mobile/ on disk and
// sw.js so a new asset can never silently miss the cache.
const OFFLINE_SHELL = ["./", "index.html", "style.css", "app.js",
  "manifest.json", "icon-180.png", "icon-192.png",
  "icon-512.png", "icon-maskable-512.png", "icon.svg",
  "fonts/jf-openhuninn-2.1.woff2",
  "fonts/OFL-openhuninn.txt"];
// v3.10.415: a resumed PWA may not navigate for days, and
// browsers only re-check sw.js on navigation (or ~daily), so
// a long-lived app never learned about new versions.  Ask
// for an update check when the app comes back to the front
// or back online — throttled, and never while offline.
const UPDATE_CHECK_MS = 60 * 60 * 1000;
function updateCheckDue(last, now, online) {
  if (online === false) return false;
  const prev = Number(last), at = Number(now);
  if (!Number.isFinite(at)) return false;
  if (!Number.isFinite(prev) || prev <= 0) return true;
  return at - prev >= UPDATE_CHECK_MS;
}
// v3.10.422: a failed save (storage full) used to sit
// unsaved until the next edit happened to trigger save() —
// freeing space in another app and coming back never
// retried, so closing then lost the change.  Retry when
// the app returns to the front or the network returns.
function saveRetryDue(failed, hidden) {
  return !!failed && !hidden;
}

// v3.10.16: tags/hints must not leak the expected answer
// before reveal (a #PARIS tag answered the card, exam
// included; desktop filtered this in v3.10.14).
// v3.10.25: punctuation is ignored too, so "#paris" cannot
// leak "Paris." and a custom hint spelling the answer out
// with punctuation/spacing still counts as a leak.
function tagLeaksAnswer(tag, expected) {
  // v3.10.491: look-alike spellings fold the same way — a
  // hint spelling the answer full-width (Ｐａｒｉｓ), with a
  // decomposed accent, or straße as STRASSE printed
  // verbatim before reveal.  Mirrors desktop _alnum_fold.
  const squash = (v) => caseFoldExtra(String(v || "")
    .normalize("NFC")
    .replace(/[！-～]/g,
      (c) => String.fromCharCode(c.charCodeAt(0) - 0xFEE0))
    .toLowerCase())
    .replace(/[^\p{L}\p{N}]/gu, "");
  const want = squash(expected);
  if (!want) return false;
  const got = squash(tag);
  return !!got && (got.includes(want) || want.includes(got) &&
                   (got.length >= 2 || /[\u3400-\u9fff]/.test(got)));
}
function visibleTags(card, expected) {
  return (Array.isArray(card && card.tags) ? card.tags : [])
    .filter((tag) => !tagLeaksAnswer(tag, expected));
}
function hintFor(card, lang = "zh", reverse = false) {
  // Reverse (Learn): expected is the question; the custom
  // hint describes the answer side, so skip it (desktop
  // hint_for parity).  v3.10.25: a custom hint that contains
  // the expected answer is not shown verbatim (MC/exam
  // included) — fall through to the auto hint instead.
  if (!reverse && typeof card.hint === "string" &&
      card.hint.replace(/[\u200b-\u200d\ufeff]/g, "").trim() &&
      !tagLeaksAnswer(card.hint, card.a)) {
    return card.hint;
  }
  const text = String((reverse ? card.q : card.a) || "")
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
  const safeTags = visibleTags(card, reverse ? card.q : card.a);
  if (safeTags.length) {
    parts.push(safeTags.map((t) => "#" + t).join(" "));
  }
  return parts.length ? parts.join(" · ")
    : (lang === "zh" ? "想想看，答案就在題目附近。"
                     : "Think about the prompt once more.");
}

function restoreCloze(question, answer) {
  // Mirror desktop _restore_cloze: [...] placeholders back
  // to {{...}}; ambiguous part counts stay as given.
  const q = String(question || "");
  const count = q.split("[...]").length - 1;
  if (!count || q.includes("{{")) return q;
  const parts = count === 1
    ? [String(answer || "").trim()]
    : String(answer || "").split(";").map((s) => s.trim());
  if (parts.length !== count || parts.some((part) =>
      !part || part.includes("{{") || part.includes("}}")))
    return q;
  let i = 0;
  return q.replace(/\[\.\.\.\]/g, () => "{{" + parts[i++] + "}}");
}
function formatDeck(cards) {
  // v3.10.384: field lines escape like the desktop writer,
  // so multiline answers with blank/marker lines round-trip.
  return cards.map((c) => {
    // Flag only (v3.10.384): a literal [...] in a plain
    // question must not be rewritten as cloze on export.
    const question = c.cloze ? restoreCloze(c.q, c.a) : c.q;
    const lines = deckFieldLines("Q:", question, true);
    lines.push(...deckFieldLines("A:", c.a));
    if (c.hint && String(c.hint).trim())
      lines.push(...deckFieldLines("Hint:", c.hint));
    const cleanTags = [...new Set((Array.isArray(c.tags)
      ? c.tags : (typeof c.tags === "string" && c.tags.trim()
        ? [c.tags] : []))
      .map((t) => cleanTagName(
        String(t).trim().replace(/[\s,]+/g, "-")))
      .filter(Boolean))].sort();
    if (cleanTags.length) {
      lines.push("Tags: " + cleanTags.join(" "));
    }
    return lines.join("\n") + "\n";
  }).join("\n");
}

function longestStreakDays(daily, today) {
  // Longest run of study days ever; streak badges key off this so
  // they never re-lock when a current streak breaks (v3.6.1).
  // v3.10.463: with today given, future-dated entries do
  // not count yet (badges unlocked for days that have not
  // happened; totalReviewed excluded them since v431).
  const limitKey = today ? localDayKey(today) : null;
  const days = new Set();
  for (const day of Object.keys(daily || {})) {
    if (dailyEntry(daily, day).reviewed <= 0) continue;
    const normalized = validDayKey(day);
    if (limitKey && normalized && normalized > limitKey) {
      continue;
    }
    // Strict day -> civil ordinal (Howard Hinnant's
    // algorithm), no Date.parse per key; junk keys that
    // Date.parse used to roll over (2026-02-31) no longer
    // invent a study day.
    const key = validDayKey(day);
    if (!key) continue;
    let year = Number(key.slice(0, 4));
    const month = Number(key.slice(5, 7));
    const dom = Number(key.slice(8, 10));
    year -= month <= 2 ? 1 : 0;
    const era = Math.floor(year / 400);
    const yoe = year - era * 400;
    const mp = (month + 9) % 12;
    const doy = Math.floor((153 * mp + 2) / 5) + dom - 1;
    const doe = yoe * 365 + Math.floor(yoe / 4) -
      Math.floor(yoe / 100) + doy;
    days.add(era * 146097 + doe);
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
  // v3.10.489: look-alike day spellings ("20261231", a
  // datetime key) are the same day — the ISO lookup
  // below missed them and read the streak as broken.
  daily = cleanDaily(daily);
  const key = (d) => localDayKey(d);
  const studied = (d) => dailyEntry(daily, key(d)).reviewed > 0;
  const cursor = new Date(today);
  if (!studied(cursor)) cursor.setDate(cursor.getDate() - 1);
  let streak = 0;
  while (studied(cursor)) { streak++; cursor.setDate(cursor.getDate() - 1); }
  return streak;
}


/* ---- v3.4.0 pure helpers: TTS, multiple choice, exam, backup ---- */
// v3.10.475 perf: a bare destination is scanned by jumping
// between the only characters that can end or nest it
// (whitespace / parentheses), never char by char — an
// embedded photo is a megabyte-long data: path, and the old
// /\s/.test-per-char loop cost ~70ms per photo card in
// search / speech / duplicate scans and again at render.
// Same grammar and budget charging as before; mirrors
// desktop _IMAGE_DEST_SPECIAL_RE.
const DEST_SPECIAL_RE = /[()\s]/g;
const NON_SPACE_RE = /\S/g;
function skipDestSpace(text, i) {
  NON_SPACE_RE.lastIndex = i;
  const m = NON_SPACE_RE.exec(text);
  return m ? m.index : text.length;
}
function scanBareDest(text, i) {
  let depth = 0;
  DEST_SPECIAL_RE.lastIndex = i;
  let m;
  while ((m = DEST_SPECIAL_RE.exec(text))) {
    const c = m[0];
    if (c === "(") depth++;
    else if (c === ")") {
      if (depth === 0) return { end: m.index, depth };
      depth--;
    } else return { end: m.index, depth };
  }
  return { end: text.length, depth };
}
// Markdown image spans, mirroring desktop _image_spans:
// ![alt](path), ![alt](<path with spaces> "title"), balanced
// parentheses in bare paths (assets/photo(1).jpg).  The old
// speech regex stopped at the first ")", so a parenthesised
// filename leaked ".png)" into TTS / MC options / typed
// answers, and a spaced bare path (not an image in the
// renderer) was silently stripped instead of staying literal.
function imageSpans(text) {
  const spans = [];
  const n = text.length;
  let budget = 4 * n + 65536, pos = 0;
  while (pos < n) {
    const start = text.indexOf("![", pos);
    if (start < 0) break;
    const bracket = text.indexOf("]", start + 2);
    if (bracket < 0) break;
    budget -= bracket - start;
    if (budget < 0) break;
    if (bracket + 1 >= n || text[bracket + 1] !== "(") {
      pos = bracket + 1; continue;
    }
    let i = skipDestSpace(text, bracket + 2);
    let path = null;
    if (i < n && text[i] === "<") {
      const close = text.indexOf(">", i + 1);
      budget -= (close < 0 ? n : close) - bracket;
      if (budget < 0) break;
      if (close > i + 1) { path = text.slice(i + 1, close); i = close + 1; }
    } else {
      const scanned = scanBareDest(text, i);
      const j = scanned.end, depth = scanned.depth;
      // The path scan itself is budgeted: "![a](" repeated
      // rescanned to end-of-text per opener (quadratic freeze
      // on a pathological card) because only the bracket
      // distance was charged.
      budget -= j - bracket;
      if (budget < 0) break;
      if (j > i && depth === 0) { path = text.slice(i, j); i = j; }
    }
    if (path === null) { pos = bracket + 1; continue; }
    let k = skipDestSpace(text, i);
    if (k > i && k < n && (text[k] === '"' || text[k] === "'")) {
      const quote = text.indexOf(text[k], k + 1);
      budget -= (quote < 0 ? n : quote) - k;
      if (budget < 0) break;
      if (quote >= 0) k = skipDestSpace(text, quote + 1);
    }
    budget -= k - bracket;
    if (budget < 0) break;
    if (k < n && text[k] === ")") {
      spans.push({ start, end: k + 1,
                   alt: text.slice(start + 2, bracket), path });
      pos = k + 1;
    } else pos = bracket + 1;
  }
  return spans;
}
function stripImages(text) {
  const raw = String(text || "");
  if (!raw.includes("![")) return raw;
  const spans = imageSpans(raw);
  if (!spans.length) return raw;
  let out = "", pos = 0;
  for (const span of spans) {
    out += raw.slice(pos, span.start) + " ";
    pos = span.end;
  }
  return out + raw.slice(pos);
}
// [label](url) -> label, linear time (mirrors desktop
// _sub_md_links).  The regex was quadratic on "[" * 50000
// and "[a](" * 20000, freezing render/TTS on a pathological
// card; a missing ] or ) ends the scan, and a ] not followed
// by ( disqualifies nested openers sharing that bracket.
function subMdLinks(text) {
  if (!text.includes("[")) return text;
  let out = "", pos = 0;
  const n = text.length;
  while (pos < n) {
    const start = text.indexOf("[", pos);
    if (start < 0) break;
    const bracket = text.indexOf("]", start + 1);
    if (bracket < 0) break;
    if (bracket === start + 1 || bracket + 1 >= n ||
        text[bracket + 1] !== "(") {
      out += text.slice(pos, bracket + 1); pos = bracket + 1;
      continue;
    }
    const close = text.indexOf(")", bracket + 2);
    if (close < 0) break;
    out += text.slice(pos, start) + text.slice(start + 1, bracket);
    pos = close + 1;
  }
  return out + text.slice(pos);
}
const _speechTextCache = new Map();
function speechText(text) {
  // Game ticks re-clean the same prompt every 50-100ms;
  // memoise short strings (bounded, cleared when full).
  const raw = String(text || "");
  if (raw.length <= 200) {
    const hit = _speechTextCache.get(raw);
    if (hit !== undefined) return hit;
  }
  // v3.10.2: controls / bidi overrides are not speakable
  // (desktop parity) — they become spaces so a control-only
  // card stays empty instead of reading replacement glyphs.
  const cleaned = subMdLinks(stripImages(
      stripOcclusions(raw.replace(DISPLAY_UNSAFE_RE, " ")))
    .replace(/```[a-zA-Z0-9_-]*/g, " ").replace(/```/g, " ")
    .replace(/\{\{|\}\}/g, ""))
    .replace(/[#>*_`~|]+/g, " ")
    .replace(/\s+/g, " ").trim();
  if (raw.length <= 200) {
    if (_speechTextCache.size >= 512) _speechTextCache.clear();
    _speechTextCache.set(raw, cleaned);
  }
  return cleaned;
}

// v3.10.478: script -> BCP-47, mirroring desktop
// _SPEECH_SCRIPT_RANGES.  Only Han/kana/Hangul syllables
// used to be recognised, so Bopomofo, halfwidth kana,
// Hangul jamo, extension Han and every other script fell
// through to en-US — garbled by the English voice, and the
// no-voice note never fired because an English voice exists.
const SPEECH_SCRIPT_RANGES = [
  [[0x3100, 0x312F], [0x31A0, 0x31BF], [0x3400, 0x4DBF],
   [0x4E00, 0x9FFF], [0xF900, 0xFAFF], [0x20000, 0x2FA1F],
   "zh-TW"],
  [[0x3040, 0x30FF], [0x31F0, 0x31FF], [0xFF66, 0xFF9D],
   "ja-JP"],
  [[0x1100, 0x11FF], [0x3130, 0x318F], [0xA960, 0xA97F],
   [0xAC00, 0xD7A3], [0xD7B0, 0xD7FF], "ko-KR"],
  [[0x0400, 0x04FF], [0x0500, 0x052F], "ru-RU"],
  [[0x0370, 0x03FF], [0x1F00, 0x1FFF], "el-GR"],
  [[0x0590, 0x05FF], "he-IL"],
  [[0x0600, 0x06FF], [0x0750, 0x077F], [0x08A0, 0x08FF],
   [0xFB50, 0xFDFF], [0xFE70, 0xFEFF], "ar-SA"],
  [[0x0900, 0x097F], "hi-IN"],
  [[0x0980, 0x09FF], "bn-IN"],
  [[0x0A00, 0x0A7F], "pa-IN"],
  [[0x0A80, 0x0AFF], "gu-IN"],
  [[0x0B00, 0x0B7F], "or-IN"],
  [[0x0B80, 0x0BFF], "ta-IN"],
  [[0x0C00, 0x0C7F], "te-IN"],
  [[0x0C80, 0x0CFF], "kn-IN"],
  [[0x0D00, 0x0D7F], "ml-IN"],
  [[0x0D80, 0x0DFF], "si-LK"],
  [[0x0E00, 0x0E7F], "th-TH"],
  [[0x0E80, 0x0EFF], "lo-LA"],
  [[0x1000, 0x109F], "my-MM"],
  [[0x10A0, 0x10FF], "ka-GE"],
  [[0x1200, 0x137F], "am-ET"],
  [[0x1780, 0x17FF], "km-KH"],
  [[0x1800, 0x18AF], "mn-MN"],
  [[0x0530, 0x058F], "hy-AM"],
];
const SPEECH_SCRIPT_MARKERS = [
  ["ru-RU", "uk-UA", "іїєґІЇЄҐ"],
  ["ar-SA", "fa-IR", "پچگژ"],
];
const SPEECH_LATIN_MARKERS = [
  ["es-ES", "ñÑ¡¿"], ["de-DE", "ßẞ"], ["tr-TR", "ğĞışİ"],
  ["pl-PL", "ąćęłńśźżĄĆĘŁŃŚŹŻ"], ["hu-HU", "őűŐŰ"],
  ["cs-CZ", "řůěŘŮĚ"], ["ro-RO", "ășțĂȘȚ"],
  ["pt-PT", "ãõÃÕ"], ["vi-VN", "đơưĐƠƯ"], ["fr-FR", "œŒ"],
];
function detectSpeechLanguage(text) {
  const clean = speechText(text);
  const counts = {};
  for (const ch of clean) {
    const code = ch.codePointAt(0);
    if (code < 0x300) continue;
    for (const entry of SPEECH_SCRIPT_RANGES) {
      if (entry.slice(0, -1).some(
            ([lo, hi]) => code >= lo && code <= hi)) {
        const tag = entry[entry.length - 1];
        counts[tag] = (counts[tag] || 0) + 1;
        break;
      }
    }
  }
  const kana = counts["ja-JP"] || 0;
  const han = counts["zh-TW"] || 0;
  if (kana && kana >= Math.floor(han / 4)) return "ja-JP";
  const tags = Object.keys(counts);
  if (tags.length) {
    let best = null, bestN = -1;
    for (const entry of SPEECH_SCRIPT_RANGES) {
      const tag = entry[entry.length - 1];
      const n = counts[tag] || 0;
      if (n > bestN) { best = tag; bestN = n; }
    }
    for (const [base, marked, letters]
         of SPEECH_SCRIPT_MARKERS) {
      if (best === base &&
          [...clean].some((ch) => letters.includes(ch))) {
        return marked;
      }
    }
    return best;
  }
  let bestTag = "en-US", bestN = 0;
  for (const [tag, letters] of SPEECH_LATIN_MARKERS) {
    const n = [...clean].filter(
      (ch) => letters.includes(ch)).length;
    if (n > bestN) { bestTag = tag; bestN = n; }
  }
  return bestTag;
}

function normalizeChoice(text) {
  // v3.10.384: caseFoldExtra — straße/strasse are the same
  // answer (desktop casefold), so MC never offers both.
  // v3.10.482: options that look the same are the same
  // option — a decomposed café used to normalise to
  // "cafe" (the combining mark was stripped as
  // punctuation) while the composed spelling stayed
  // "café", so both could appear as options, and
  // Ｐａｒｉｓ sat next to Paris.  NFC-compose, fold
  // full-width and drop invisible joiners first; accents
  // themselves still distinguish (café is not cafe).
  // Mirrors flashdrill.normalize_answer.
  return caseFoldExtra(speechText(text)
    .replace(/[\u00ad\u200b-\u200d\ufeff]/g, "")
    .replace(/[！-～]/g,
      (ch) => String.fromCharCode(ch.charCodeAt(0) - 0xFEE0))
    .replace(/　/g, " ")
    .replace(/\u2212/g, "-").replace(/\u2044/g, "/")
    .normalize("NFC").toLowerCase())
    .replace(/[^\p{L}\p{N}\s+\-*/#%=<>]/gu, " ").replace(/\s+/g, " ").trim();
}
// v3.8.5: per-card speech/normalised text, cached in a
// WeakMap verified against current q/a (edits never serve
// stale text).  Pool scans (MC distractors, Learn ranking,
// Match/Blocks/Test eligibility, browser sort) used to run
// 6+ regex passes over every card's q and a on every call;
// at 20,000 cards that was the dominant scan cost.  Typed
// normalisation and the browser question key fill lazily.
const _cardSpeechCache = new WeakMap();
function cardSpeech(card) {
  const hit = card && typeof card === "object"
    ? _cardSpeechCache.get(card) : null;
  if (hit && hit.q === card.q && hit.a === card.a) return hit;
  const qSpeech = speechText(card && card.q);
  const aSpeech = speechText(card && card.a);
  const entry = {
    q: card && card.q, a: card && card.a,
    qSpeech, aSpeech,
    typedQ: null, typedA: null, questionKey: null,
  };
  // v3.10.384: qKey/aKey normalisation is lazy — learnQueue
  // only needs qSpeech/aSpeech non-empty, but building the
  // cache entry normalised every card's q and a up front
  // (cold Learn entry ~315ms at 20,000 cards).
  // Self-replacing getters: first read normalises and
  // installs a plain data property, so pool scans over
  // 20,000 cards stop paying a closure call per card.
  Object.defineProperties(entry, {
    qKey: { enumerable: true, configurable: true,
      get() {
        const value = normalizeChoice(entry.q);
        Object.defineProperty(entry, "qKey",
          { value, enumerable: true });
        return value;
      } },
    aKey: { enumerable: true, configurable: true,
      get() {
        const value = normalizeChoice(entry.a);
        Object.defineProperty(entry, "aKey",
          { value, enumerable: true });
        return value;
      } },
  });
  if (card && typeof card === "object") {
    _cardSpeechCache.set(card, entry);
  }
  return entry;
}
function cardTypedKeys(card) {
  const entry = cardSpeech(card);
  if (entry.typedQ === null) {
    entry.typedQ = normalizeTypedAnswer(card.q);
    entry.typedA = normalizeTypedAnswer(card.a);
  }
  return entry;
}
function cardQuestionKey(card) {
  const entry = cardSpeech(card);
  if (entry.questionKey === null) {
    // v3.10.384: null-safe — duplicate scan crashed on a
    // junk entry; desktop filters junk cards instead.
    entry.questionKey = normalizeQuestion(card && card.q);
  }
  return entry.questionKey;
}

function mcEquivKey(text) {
  // v3.10.426: canonical key for plain numeric options —
  // "2", "2.0" and "4/2" are the same answer, "1,000" is
  // "1000"; one must not distract for the other.  Percent
  // keeps its own lane.  Mirrors flashdrill.mc_equiv_key.
  const raw = String(text == null ? "" : text).trim()
    .replace(/\u2212/g, "-").replace(/\u2044/g, "/");
  const gcd = (a, b) => {
    a = a < 0n ? -a : a; b = b < 0n ? -b : b;
    while (b) { const t = a % b; a = b; b = t; }
    return a || 1n;
  };
  const canon = (num, den, pct) => {
    if (den < 0n) { num = -num; den = -den; }
    const g = gcd(num, den);
    return "num:" + (num / g) + "/" + (den / g) + ":" + pct;
  };
  // v3.10.482: mixed numbers and vulgar fractions key as
  // their plain fraction — "1 1/2" used to lose its space
  // and key as 11/2, and "½" / "1½" keyed as nothing.
  let m = /^([+-]?)(\d+)\s+(\d+)\/(\d+)(%?)$/.exec(raw);
  if (m) {
    if (BigInt(m[4]) === 0n) return null;
    let num = BigInt(m[2]) * BigInt(m[4]) + BigInt(m[3]);
    if (m[1] === "-") num = -num;
    return canon(num, BigInt(m[4]), m[5]);
  }
  const vulgar = { "¼": [1n, 4n], "½": [1n, 2n], "¾": [3n, 4n],
    "⅐": [1n, 7n], "⅑": [1n, 9n], "⅒": [1n, 10n],
    "⅓": [1n, 3n], "⅔": [2n, 3n], "⅕": [1n, 5n],
    "⅖": [2n, 5n], "⅗": [3n, 5n], "⅘": [4n, 5n],
    "⅙": [1n, 6n], "⅚": [5n, 6n], "⅛": [1n, 8n],
    "⅜": [3n, 8n], "⅝": [5n, 8n], "⅞": [7n, 8n],
    "↉": [0n, 3n] };
  m = /^([+-]?)(\d*)\s*([¼½¾⅐⅑⅒⅓⅔⅕⅖⅗⅘⅙⅚⅛⅜⅝⅞↉])(%?)$/
    .exec(raw);
  if (m) {
    const [vn, vd] = vulgar[m[3]];
    let num = BigInt(m[2] || "0") * vd + vn;
    if (m[1] === "-") num = -num;
    return canon(num, vd, m[4]);
  }
  const clean = raw.normalize("NFKC").trim()
    .replace(/ /g, "").replace(/\u2044/g, "/");
  m = /^([+-]?\d+)\/(\d+)(%?)$/.exec(clean);
  if (m) {
    if (BigInt(m[2]) === 0n) return null;
    return canon(BigInt(m[1]), BigInt(m[2]), m[3]);
  }
  m = /^([+-]?)(\d[\d,]*(?:\.\d*)?|\.\d+)(%?)$/.exec(clean);
  if (!m) return null;
  const digits = m[2].replace(/,/g, "");
  const dot = digits.indexOf(".");
  const whole = dot < 0 ? digits : digits.slice(0, dot);
  const frac = dot < 0 ? "" : digits.slice(dot + 1);
  let num = BigInt(whole || "0") * 10n ** BigInt(frac.length) +
    BigInt(frac || "0");
  if (m[1] === "-") num = -num;
  return canon(num, 10n ** BigInt(frac.length), m[3]);
}
function mcContainsAnswer(correctNorm, candidateNorm) {
  // v3.10.426: "Paris" vs "Paris, France" are both right,
  // so neither distracts for the other.  Token containment
  // for spaced text ("apple" is not inside "pineapple");
  // substring for CJK.  Mirrors flashdrill.
  if (!correctNorm || !candidateNorm ||
      correctNorm === candidateNorm) return false;
  const [short, long] = correctNorm.length <=
    candidateNorm.length
    ? [correctNorm, candidateNorm]
    : [candidateNorm, correctNorm];
  if (short.replace(/ /g, "").length < 2) return false;
  const st = short.split(" "), lt = long.split(" ");
  if (st.length < lt.length) {
    for (let i = 0; i + st.length <= lt.length; i++) {
      if (st.every((t, j) => lt[i + j] === t)) return true;
    }
    return false;
  }
  if (!short.includes(" ") && !long.includes(" ") &&
      /[\u4e00-\u9fff]/.test(short)) {
    return long.includes(short);
  }
  return false;
}
function makeMultipleChoice(card, pool, rng = Math.random,
                            reverse = false, options = 4) {
  // reverse: prompt is the answer, options are questions (Learn
  // level 1+).  Mirrors flashdrill.make_multiple_choice,
  // including its options edges (v3.7.9): options counts the
  // correct answer too; fewer than 2 is not a choice at all,
  // so it returns null immediately (the no-distractor fallback)
  // instead of a one-option question; junk (bool / null /
  // non-numeric) heals to the default 4, floats truncate, and
  // the count caps at 10.
  if (typeof options === "boolean" || options == null ||
      (typeof options !== "number" &&
       typeof options !== "string") ||
      (typeof options === "string" && !options.trim())) {
    options = 4;
  } else {
    options = Math.trunc(Number(options));
    if (!Number.isFinite(options)) options = 4;
  }
  if (options < 2) return null;
  options = Math.min(options, 10);
  const correctSpeech = cardSpeech(card);
  // v3.10.426: the correct option must be plain text — a
  // photo-only / occlusion-only / empty side used to fall
  // back to raw markup ("![cat](data:...)", "{{occ:...}}")
  // on the option button.  No plain text, no MC question.
  const correct = reverse ? correctSpeech.qSpeech
                          : correctSpeech.aSpeech;
  if (!correct) return null;
  const correctNorm = reverse ? correctSpeech.qKey
                              : correctSpeech.aKey;
  const seen = new Set([correctNorm]);
  const correctEquiv = mcEquivKey(correct);
  if (correctEquiv) seen.add(correctEquiv);
  const cardTags = new Set(card.tags || []);
  const selfId = cardId(card);
  const need = options - 1;
  // Only options-1 distractors are ever shown, ranked by
  // (length distance, random tie-break), same-tag first.
  // Keep each group as a bounded sorted list (<= need rows)
  // instead of allocating an entry object per pool card and
  // heap-selecting afterwards — at 20,000 cards that was
  // 20,000 objects plus a closure per card per question.
  // rng() is drawn for every eligible candidate scanned
  // (the sampled batch on a big deck, v3.10.438).
  const sameTag = [], other = [];
  const offer = (list, clean, diff, tie) => {
    if (list.length >= need) {
      const worst = list[list.length - 1];
      if (diff > worst.diff ||
          (diff === worst.diff && tie >= worst.tie)) return;
    }
    let at = list.length;
    while (at > 0 && (list[at - 1].diff > diff ||
        (list[at - 1].diff === diff &&
         list[at - 1].tie > tie))) at--;
    list.splice(at, 0, { clean, diff, tie });
    if (list.length > need) list.length = need;
  };
  const promptKey = reverse ? correctSpeech.aKey
                            : correctSpeech.qKey;
  const collect = (candidates) => {
    for (const c of candidates) {
      if (cardId(c) === selfId) continue;
      const speech = cardSpeech(c);
      const otherPromptKey = reverse ? speech.aKey
                                     : speech.qKey;
      if (promptKey && otherPromptKey === promptKey) continue;
      const clean = reverse ? speech.qSpeech : speech.aSpeech;
      const key = reverse ? speech.qKey : speech.aKey;
      // No plain text: raw markup is never an option.
      if (!clean || !key || seen.has(key)) continue;
      const equiv = mcEquivKey(clean);
      if (equiv && seen.has(equiv)) continue;
      if (mcContainsAnswer(correctNorm,
                           normalizeChoice(clean))) {
        continue;
      }
      seen.add(key);
      if (equiv) seen.add(equiv);
      const diff = Math.abs(clean.length - correct.length);
      const tie = rng();
      let shared = false;
      if (cardTags.size && c.tags) {
        for (const t of c.tags) {
          if (cardTags.has(t)) { shared = true; break; }
        }
      }
      offer(shared ? sameTag : other, clean, diff, tie);
    }
  };
  // v3.10.438: sample a small batch first, like desktop
  // (v3.7.5) — the phone missed it and scanned all 20,000
  // cards for every question (~100ms a question in Node,
  // more on a phone, so MC/exam/Learn stuttered between
  // questions although only a handful of distractors are
  // ever shown).  A batch a few dozen times the slots
  // still gives same-tag / similar-length ranking plenty
  // to choose from; only when it cannot fill the slots
  // (small decks, mostly-duplicate answers) does the rest
  // of the pool get scanned, so "no distractor" and
  // small-deck behaviour stay exact.
  const entries = pool || [];
  const batchSize = Math.min(entries.length,
                             Math.max(64, need * 16));
  if (batchSize < entries.length) {
    // Partial Fisher-Yates over indices (a constant rng in
    // tests still yields distinct picks, unlike rejection
    // sampling which would spin forever).
    const order = Array.from({ length: entries.length },
                             (_, i) => i);
    for (let i = 0; i < batchSize; i++) {
      const j = i + Math.min(entries.length - 1 - i,
        Math.floor(rng() * (entries.length - i)));
      [order[i], order[j]] = [order[j], order[i]];
    }
    const picked = new Set(order.slice(0, batchSize));
    collect([...picked].map((i) => entries[i]));
    if (sameTag.length + other.length < Math.max(need, 1)) {
      collect(entries.filter((_, i) => !picked.has(i)));
    }
  } else {
    collect(entries);
  }
  if (!sameTag.length && !other.length) return null;
  const choices = sameTag.map((e) => e.clean);
  if (choices.length < need) {
    choices.push(...other.slice(0, need - choices.length)
      .map((e) => e.clean));
  }
  choices.push(correct);
  for (let i = choices.length - 1; i > 0; i--) {
    const j = Math.floor(rng() * (i + 1));
    [choices[i], choices[j]] = [choices[j], choices[i]];
  }
  return { options: choices,
           correctIndex: choices.indexOf(correct), correct };
}
// v3.10.384: cards MC can actually ask (a distractor exists).
// Entering MC with an unbuildable card used to degrade
// silently to flip+grade under a "Multiple choice" label.
// v3.10.384: this used to call makeMultipleChoice per card,
// rescanning the whole pool each time — quadratic, measured
// 2.9s at 4,000 cards and ~70s at 20,000, freezing the tap
// that enters MC mode.  makeMultipleChoice returns non-null
// iff some pool entry has a different card id, non-empty
// cleaned answer and non-empty answer key different from
// the card's own key, so one counting pass over the pool
// (total / per-id / per-key / per-(id,key)) answers every
// card in O(1): buildable iff valid entries remain after
// removing same-id and same-key ones.  v3.10.426: the own
// answer must have plain text too (a photo-only answer
// used to build with the raw markup as the correct
// option); numeric-equivalent / containing distractors
// are filtered at build time, and the render path
// explains if they were the only candidates.
function mcBuildableCards(cards, pool) {
  const entries = pool || cards || [];
  // v3.10.438 witness fast path: four valid entries that
  // pairwise differ in id and answer key (and in question
  // key, empty aside) prove every askable card buildable —
  // a card can block at most one witness per field (same
  // id / same answer / same question), so at least one of
  // the four always remains as its distractor.  A typical
  // deck finds them in its first few cards, skipping the
  // seven 20,000-entry counters below (~150ms on the tap
  // that enters MC/exam); constrained pools (mostly
  // duplicates) fall through to exact counting.
  const witnesses = [];
  for (const c of entries) {
    const speech = cardSpeech(c);
    if (!speech.aSpeech || !speech.aKey) continue;
    const w = { id: cardId(c), aKey: speech.aKey,
                qKey: speech.qKey };
    if (witnesses.every((x) => x.id !== w.id &&
        x.aKey !== w.aKey &&
        (!x.qKey || !w.qKey || x.qKey !== w.qKey))) {
      witnesses.push(w);
      if (witnesses.length === 4) break;
    }
  }
  if (witnesses.length === 4) {
    return (cards || []).filter(
      (card) => !!cardSpeech(card).aSpeech);
  }
  // Buildable iff a valid entry differs in id, answer key
  // AND question key (same-question cards are also correct).
  // Counting by inclusion-exclusion keeps this O(n).
  // v3.10.438: one pass fills every counter — this used to
  // build a 20,000-object valid list, then re-walk it seven
  // times with a closure per entry per counter, on the tap
  // that enters MC / exam.
  const byId = new Map(), byA = new Map(), byQ = new Map(),
        byIdA = new Map(), byIdQ = new Map(),
        byAQ = new Map(), byAll = new Map();
  const bump = (m, k) => m.set(k, (m.get(k) || 0) + 1);
  let total = 0;
  for (const c of entries) {
    const speech = cardSpeech(c);
    // v3.10.426: plain text only — a photo-only answer is
    // not a distractor and not an askable correct option.
    if (!speech.aSpeech || !speech.aKey) continue;
    const id = cardId(c), aKey = speech.aKey,
          qKey = speech.qKey;
    total++;
    bump(byId, id);
    bump(byA, aKey);
    bump(byIdA, id + "\0" + aKey);
    if (qKey) {
      bump(byQ, qKey);
      bump(byIdQ, id + "\0" + qKey);
      bump(byAQ, aKey + "\0" + qKey);
      bump(byAll, id + "\0" + aKey + "\0" + qKey);
    }
  }
  return (cards || []).filter((card) => {
    const id = cardId(card);
    const speech = cardSpeech(card);
    if (!speech.aSpeech) return false;
    const aKey = speech.aKey, qKey = speech.qKey;
    let remain = total - (byId.get(id) || 0) -
      (byA.get(aKey) || 0) +
      (byIdA.get(id + "\0" + aKey) || 0);
    if (qKey) {
      remain += -(byQ.get(qKey) || 0) +
        (byIdQ.get(id + "\0" + qKey) || 0) +
        (byAQ.get(aKey + "\0" + qKey) || 0) -
        (byAll.get(id + "\0" + aKey + "\0" + qKey) || 0);
    }
    return remain > 0;
  });
}

function examElapsedLabel(seconds, lang) {
  // v3.10.424: plain-words time used ("2 分 5 秒" / "2 min
  // 5 sec"); mirrors flashdrill.exam_elapsed_label.  The
  // compact elapsedText stays for compatibility.
  const total = Math.floor(Math.max(0, Number(seconds) || 0));
  const hours = Math.floor(total / 3600);
  const minutes = Math.floor((total % 3600) / 60);
  const secs = total % 60;
  if (lang === "en") {
    const parts = [];
    if (hours) parts.push(hours + " hr");
    if (minutes || hours) parts.push(minutes + " min");
    parts.push(secs + " sec");
    return parts.join(" ");
  }
  const parts = [];
  if (hours) parts.push(hours + " 小時");
  if (minutes || hours) parts.push(minutes + " 分");
  parts.push(secs + " 秒");
  return parts.join(" ");
}
function examReport(total, results, elapsedSeconds, limitSeconds) {
  const correct = Object.values(results || {}).filter(Boolean).length;
  // v3.10.481: mirror the core report — time used never
  // passes the limit (a delayed tick / slept phone used to
  // report the whole overshoot), and whole seconds floor
  // like desktop instead of rounding 59.6s up to a minute
  // the exam had not reached yet.
  const raw = Math.max(0, Number(elapsedSeconds) || 0);
  const limit = limitSeconds == null ? null
    : Math.max(0, Number(limitSeconds) || 0);
  const elapsed = Math.floor(limit == null ? raw
    : Math.min(raw, limit));
  return {
    total, answered: Object.keys(results || {}).length, correct,
    accuracy: total ? correct / total : 0,
    score: total ? Math.round(100 * correct / total) : 0,
    elapsedSeconds: elapsed,
    elapsedText: `${Math.floor(elapsed / 60)}m ` +
      `${String(elapsed % 60).padStart(2, "0")}s`,
    expired: limit != null && raw >= limit,
  };
}
function examTimeUp(exam, nowMs) {
  // v3.10.481: desktop checks expiry at tap time; the phone
  // only checked on its 250ms tick, so an answer tapped
  // after the limit (timer throttled in the background)
  // still counted when the tick finally handed the exam in.
  if (!exam || typeof exam !== "object") return false;
  const limit = Number(exam.limitSeconds) || 0;
  const started = Number(exam.startedAt) || 0;
  const now = nowMs == null ? Date.now() : Number(nowMs) || 0;
  return limit > 0 && now - started >= limit * 1000;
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

function learnSideUsable(text, speech) {
  // v3.10.483 (mirrors flashdrill._has_usable_text): Learn
  // is flip + self-grade, so a photo side is learnable
  // with or without words — the speech-only check sat
  // every photo card out.  A cover with no photo under it
  // still sits out: the prompt would be blank.
  if (speech) return true;
  const raw = String(text || "");
  return raw.includes("![") && imageSpans(raw).length > 0;
}
function learnSideLabel(text) {
  // Plain label for a Learn side: its words, or a photo
  // placeholder — never the raw image markup.
  const label = speechText(text);
  if (label) return label;
  const raw = String(text || "");
  if (raw.includes("![") && imageSpans(raw).length) {
    return "（照片 / photo）";
  }
  return raw.trim();
}
function learnQueue(cards, stats, limit = LEARN_ROUND_SIZE,
                    today = new Date()) {
  const seen = new Set();
  const ranked = [];
  const todayKey = localDayKey(today);
  const list = cards || [];
  for (let index = 0; index < list.length; index++) {
    const card = list[index];
    const id = cardId(card);
    if (seen.has(id)) continue;
    seen.add(id);
    const speech = cardSpeech(card);
    if (!learnSideUsable(card.q, speech.qSpeech) ||
        !learnSideUsable(card.a, speech.aSpeech)) continue;
    const rec = (stats || {})[id];
    const accuracy = cardAccuracy(rec);
    // Flat fields, not a key array per card (20,000 arrays
    // per Learn entry); wrong heals via safeNum so a junk
    // string counter cannot NaN the ranking.
    ranked.push({ card, index,
      level: masteryLevel(rec),
      due: isDueOn(rec, todayKey) ? 0 : 1,
      acc: accuracy === null ? -1 : accuracy,
      negWrong: -safeNum(rec && rec.wrong) });
  }
  // A 20-card round keeps a 20-row heap, not a 20,000-row
  // sort; the prefix is identical (index ties).
  const cmp = (a, b) => a.level - b.level || a.due - b.due ||
    a.acc - b.acc || a.negWrong - b.negWrong ||
    a.index - b.index;
  const cap = Math.max(0, limit);
  const picked = Number.isFinite(cap) && cap < ranked.length
    ? topK(ranked, cap, cmp)
    : ranked.sort(cmp).slice(0, cap);
  return picked.map((r) => r.card);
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
      // v3.10.427: halfway credit (see flashdrill LearnSession)
      if (!state.size) return 1;
      let earned = 0;
      for (const s of state.values()) {
        earned += Math.min(s.level, session.target) / session.target;
      }
      return earned / state.size;
    },
    get current() {
      return queue.length ? state.get(queue[0]).card : null;
    },
    levelOf(card) {
      const s = state.get(cardId(card));
      return s ? s.level : 0;
    },
    refreshCards(byId) {
      // v3.10.2: like typed/test (v3.10.0) — cross-tab sync
      // replaces card objects; Learn's own copies and its
      // distractor pool must refresh or prompts/options keep
      // grading the other tab's old edit.
      if (!byId || typeof byId.get !== "function") return 0;
      let changed = 0;
      for (const [id, s] of state) {
        const fresh = byId.get(id);
        if (fresh && fresh !== s.card) {
          s.card = fresh; changed++;
        }
      }
      session.pool = (session.pool || []).map(
        (c) => byId.get(cardId(c)) || c);
      return changed;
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
      if (!built) {
        // v3.10.384: no distractor exists (single card / every
        // answer the same) — Learn is flip + self-grade, so a
        // one-option self-check keeps the round answerable
        // instead of question()=null wedging startLearn (the
        // desktop mirror has done this since v3.7.2 QA; the
        // mobile session was still hostage to MC options).
        reverse = level >= 1;
        const correctText = reverse ? card.q : card.a;
        // Plain text only (v3.10.426), never raw markup; a
        // photo side labels as a photo, not an empty option
        // (v3.10.483, photo cards learn now).
        const correct = learnSideLabel(correctText);
        return { card, level, reverse,
                 prompt: reverse ? card.a : card.q,
                 options: [correct], correctIndex: 0,
                 correct, selfGrade: true };
      }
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
      const levelBefore = s.level;
      attempts++;
      let masteredNow = false, grade = null;
      if (correct) {
        correctAttempts++;
        s.correct++; s.level++;
        if (s.level >= session.target) {
          s.mastered = true; masteredNow = true;
          // v3.7.8: two or more wrongs is a lapse (Again),
          // one wrong Hard, clean Good.
          grade = s.wrong >= 2 ? 1 : s.wrong === 1 ? 2 : 3;
        } else {
          queue.splice(Math.min(queue.length, 4), 0, id);
        }
      } else {
        s.wrong++; s.level = 0;
        queue.splice(Math.min(queue.length, 2), 0, id);
      }
      if (session.done && finishedAt === null) finishedAt = clock();
      // v3.7.8: expected (correct side for the prompt just
      // answered) is revealed only on the mastering event;
      // while the card is still in the round it stays "".
      const expected = masteredNow
        ? learnSideLabel(levelBefore >= 1 ? s.card.q : s.card.a)
        : "";
      return { card: s.card, correct: !!correct, level: s.level,
               masteredNow, grade, done: session.done, expected,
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
                 .filter((s) => !s.mastered).map((s) => s.card),
               // v3.10.392: see flashdrill LearnSession.report
               missedCards: [...state.values()]
                 .filter((s) => !s.mastered && s.wrong > 0)
                 .map((s) => s.card) };
    },
  };
  return session;
}

function matchTextFits(text) {
  // v3.10.480: count characters like desktop (Python len),
  // not UTF-16 units — a 42-character question with 40 emoji
  // is 82 UTF-16 units and used to sit out on the phone only.
  if (text.length <= MATCH_MAX_TEXT) return true;
  if (text.length > MATCH_MAX_TEXT * 2) return false;
  return [...text].length <= MATCH_MAX_TEXT;
}
function matchSelect(eligible, pairs) {
  // v3.10.480 (mirrors flashdrill._match_select): greedy in
  // shuffled order, then alternating augmenting paths flip a
  // blocking pair out of the way — x/y first used to block
  // y/p + r/x and the board refused to start at one pair.
  // Small eligible sets also get an exact branch-and-bound.
  const selected = new Set(), used = new Set();
  eligible.forEach((edge, index) => {
    if (selected.size >= pairs) return;
    if (!used.has(edge.qKey) && !used.has(edge.aKey)) {
      selected.add(index); used.add(edge.qKey);
      used.add(edge.aKey);
    }
  });
  const done = () => [...selected].sort((a, b) => a - b)
    .slice(0, pairs).map((i) => eligible[i]);
  if (selected.size >= pairs || !eligible.length) return done();
  const adjacency = new Map();
  eligible.forEach((edge, index) => {
    for (const key of [edge.qKey, edge.aKey]) {
      if (!adjacency.has(key)) adjacency.set(key, []);
      adjacency.get(key).push(index);
    }
  });
  const other = (index, key) => eligible[index].qKey === key
    ? eligible[index].aKey : eligible[index].qKey;
  function augmentOnce() {
    const matchedByKey = new Map();
    for (const index of selected) {
      matchedByKey.set(eligible[index].qKey, index);
      matchedByKey.set(eligible[index].aKey, index);
    }
    const dist = new Map(), parent = new Map(),
          root = new Map(), queue = [];
    for (const key of adjacency.keys()) {
      if (!matchedByKey.has(key)) {
        dist.set(key, 0); root.set(key, key); queue.push(key);
      }
    }
    const pathTo = (key) => {
      const edges = [], vertices = [key];
      while (parent.has(key)) {
        const [prev, index] = parent.get(key);
        edges.push(index); vertices.push(prev); key = prev;
      }
      return [edges, vertices];
    };
    const tryFlip = (u, v, index) => {
      const [edgesU, verticesU] = pathTo(u);
      const [edgesV, verticesV] = pathTo(v);
      if (verticesU.some((x) => verticesV.includes(x))) {
        return false;
      }
      for (const edge of [...edgesU, index, ...edgesV]) {
        if (selected.has(edge)) selected.delete(edge);
        else selected.add(edge);
      }
      return true;
    };
    for (let head = 0; head < queue.length; head++) {
      const key = queue[head];
      if (dist.get(key) % 2) {
        const index = matchedByKey.get(key);
        if (index === undefined) continue;
        const nxt = other(index, key);
        if (!dist.has(nxt)) {
          dist.set(nxt, dist.get(key) + 1);
          parent.set(nxt, [key, index]);
          root.set(nxt, root.get(key)); queue.push(nxt);
        } else if (root.get(nxt) !== root.get(key) &&
                   dist.get(nxt) % 2) {
          return tryFlip(key, nxt, index);
        }
      } else {
        for (const index of adjacency.get(key)) {
          if (selected.has(index)) continue;
          const nxt = other(index, key);
          if (!dist.has(nxt)) {
            dist.set(nxt, dist.get(key) + 1);
            parent.set(nxt, [key, index]);
            root.set(nxt, root.get(key)); queue.push(nxt);
          } else if (root.get(nxt) !== root.get(key) &&
                     !(dist.get(nxt) % 2)) {
            if (tryFlip(key, nxt, index)) return true;
          }
        }
      }
    }
    return false;
  }
  let attempts = 0;
  while (selected.size < pairs && attempts < 64 &&
         augmentOnce()) attempts++;
  if (selected.size < pairs && eligible.length <= 40) {
    let best = new Set(selected);
    const allKeys = new Set(adjacency.keys());
    let budget = 200000;
    const search = (pos, chosen, usedKeys) => {
      if (budget-- <= 0 || best.size >= pairs) return;
      if (chosen.size > best.size) best = new Set(chosen);
      if (pos >= eligible.length) return;
      const room = Math.min(eligible.length - pos,
        Math.floor((allKeys.size - usedKeys.size) / 2));
      if (chosen.size + room <= best.size) return;
      const edge = eligible[pos];
      if (!usedKeys.has(edge.qKey) &&
          !usedKeys.has(edge.aKey)) {
        chosen.add(pos); usedKeys.add(edge.qKey);
        usedKeys.add(edge.aKey);
        search(pos + 1, chosen, usedKeys);
        chosen.delete(pos); usedKeys.delete(edge.qKey);
        usedKeys.delete(edge.aKey);
      }
      search(pos + 1, chosen, usedKeys);
    };
    search(0, new Set(), new Set());
    selected.clear();
    for (const index of best) selected.add(index);
  }
  return done();
}

function matchBoard(cards, pairs = MATCH_PAIRS, rng = Math.random) {
  const want = Math.max(0, Math.floor(Number(pairs)) || 0);
  const seenIds = new Set(), eligible = [];
  for (const card of cards || []) {
    const id = cardId(card);
    if (seenIds.has(id)) continue;
    seenIds.add(id);
    const speech = cardSpeech(card);
    const question = speech.qSpeech;
    const answer = speech.aSpeech;
    if (!question || !answer) continue;
    if (!matchTextFits(question) ||
        !matchTextFits(answer)) continue;
    const qKey = speech.qKey;
    const aKey = speech.aKey;
    if (!qKey || !aKey || qKey === aKey) continue;
    // v3.10.480: keep every eligible card; matchSelect picks
    // a clean combination (no shared tile text, cross
    // ambiguity included) instead of the first card per text
    // in deck order blocking a better board.
    eligible.push({ card, question, answer, qKey, aKey });
  }
  for (let i = eligible.length - 1; i > 0; i--) {
    const j = Math.floor(rng() * (i + 1));
    [eligible[i], eligible[j]] = [eligible[j], eligible[i]];
  }
  const chosen = matchSelect(eligible, want);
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
      if (first.kind === tile.kind) {
        // v3.10.425: see flashdrill MatchGame.pick — same-kind
        // taps move the selection, never count as a mistake.
        selected = tileId;
        return { result: "same_kind", tileId,
                 otherTileId: first.tileId };
      }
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
      return { pairs: board.pairs, matched: matched.size, mistakes,
               attempts,
               accuracy: attempts ? matched.size / attempts : 0,
               elapsedSeconds: elapsed,
               elapsedText: formatClockTenths(elapsed),
               done: game.done,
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
  if (normalizeTypedAnswer(card.q) ===
      normalizeTypedAnswer(card.a)) return null;
  if (card.cloze && String(card.q).includes("[...]")) {
    const parts = answer.split(/[;；]/).map((x) => x.trim())
      .filter(Boolean);
    const blanks = String(card.q).split("[...]").length - 1;
    let spoken = String(card.q);
    if (blanks === parts.length) {
      let partIndex = 0;
      spoken = spoken.replaceAll("[...]",
        () => parts[partIndex++]);
    }
    spoken = speechText(blanks === parts.length ? spoken : spoken.replaceAll("[...]", " "));
    if (blanks === parts.length && spoken &&
        answer.length <= DICTATION_MAX_TEXT &&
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
  const display = typedSourceText(expected) ||
    String(expected || "").trim();
  const first = [...display].find(
    (ch) => /[\p{L}\p{N}]/u.test(ch)) || "";
  return { first,
           characters: [...normalizeTypedAnswer(display)
             .replace(/ /g, "")].length,
           words: display.split(/\s+/).filter(Boolean).length };
}

/* v3.7.6 (mirrors flashdrill.py): typed answers keep their
   math/code symbols.  The old normalizer turned every
   punctuation mark into a space, so "-5" matched "5", "C++"
   matched "c", "3.14" matched "3 14" and "1/2" matched "1 2"
   — wrong answers graded correct.  Symbols that carry meaning
   now survive canonicalization (spacing around them does not
   matter: "a + b" == "a+b"), while ordinary English tolerance
   is unchanged: case, apostrophes (don't == dont), hyphens
   between words (well-known == well known), sentence
   punctuation and markdown are still forgiven. */
const TYPED_KEEP_SYMBOLS = new Set(
  [..."+/%^=<>*#~|$€£¥°≤≥≠±√∞&@[]′"]);
const SUPERSCRIPT_MAP = { "⁰": "0", "¹": "1", "²": "2", "³": "3",
  "⁴": "4", "⁵": "5", "⁶": "6", "⁷": "7", "⁸": "8", "⁹": "9",
  "⁺": "+", "⁻": "-", "ⁿ": "n", "ⁱ": "i", "ˣ": "x" };
// Placeholders shielding math uses of Markdown characters from
// speechText (which strips # > * ~ | as markup): C#, a>b, 2*3.
const TYPED_SHIELD = { "#": "\ue100", ">": "\ue101",
  "*": "\ue102", "~": "\ue103", "|": "\ue104", "[": "\ue105",
  "]": "\ue106" };
const TYPED_UNSHIELD = Object.fromEntries(
  Object.entries(TYPED_SHIELD).map(([k, v]) => [v, k]));

function typedSourceText(text) {
  // speechText that keeps math symbols Markdown would eat.
  // C# / a>b / 2*3 / ~5 / |x| / [1,2] survive; headings,
  // quotes, emphasis, strikethrough and table pipes are still
  // stripped as markup.  A */>/~ only counts as math with math
  // on both sides (or a digit after ~), ** between operands is
  // a power, and # only when attached to a word/digit (C#, #1)
  // — never a heading.
  text = String(text || "");
  if (!/[#>*~|[\]]/.test(text)) return speechText(text);
  // UTF-16 units, not code points: every index below
  // (loop, interval spans, neighbours) is a UTF-16 index,
  // so a code-point array shifted every shield after an
  // astral character (emoji) and ate the next character
  // ("😀 a|b" normalised to "a|", desktop keeps "a|b").
  const shielded = text.split("");
  const intervalSpans = [...text.matchAll(
    /\[[0-9\s,.+\-/%^=<>]{1,64}\]/g)]
    .map((m) => [m.index, m.index + m[0].length]);
  const isAlnum = (ch) => !!ch && /[\p{L}\p{N}]/u.test(ch);
  const neighbour = (index, step) => {
    let pos = index + step;
    while (pos >= 0 && pos < text.length &&
           /\s/.test(text[pos])) pos += step;
    return pos >= 0 && pos < text.length ? text[pos] : "";
  };
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (ch === "[" || ch === "]") {
      if (intervalSpans.some(([s, e]) => s <= i && i < e)) {
        shielded[i] = TYPED_SHIELD[ch];
      }
      continue;
    }
    if (!"#>*~|".includes(ch)) continue;
    const prev = i ? text[i - 1] : "";
    const nxt = i + 1 < text.length ? text[i + 1] : "";
    const prevNs = neighbour(i, -1), nextNs = neighbour(i, 1);
    let math = false;
    if (ch === "#") {
      math = isAlnum(prev) || /[0-9]/.test(nxt);
    } else if (ch === ">") {
      math = !!prevNs && (isAlnum(prevNs) ||
        "=<>" .includes(prevNs)) &&
        (isAlnum(nextNs) || nextNs === "=");
    } else if (ch === "*") {
      if (prev === "*") continue;  // decided with the first
      if (nxt === "*") {
        // ** glued between operands is a power (2**3 ==
        // 2^3); spaced **bold** in a sentence is markup.
        const after = i + 2 < text.length ? text[i + 2] : "";
        if (isAlnum(prev) && isAlnum(after)) {
          shielded[i] = "^";
          shielded[i + 1] = "";
        }
        continue;
      }
      math = (isAlnum(prevNs) || prevNs === ")") &&
        (isAlnum(nextNs) || nextNs === "(");
    } else if (ch === "~") {
      math = prev !== "~" && nxt !== "~" &&
        ((/[0-9]/.test(nextNs) &&
          ["", "=", "(", "<", ">"].includes(prevNs)) ||
         (isAlnum(prevNs) && isAlnum(nextNs)));
    } else if (ch === "|") {
      math = isAlnum(prev) || isAlnum(nxt);
    }
    if (math) shielded[i] = TYPED_SHIELD[ch];
  }
  return speechText(shielded.join(""))
    .replace(/[\ue100-\ue106]/g, (c) => TYPED_UNSHIELD[c]);
}

function normalizeTypedAnswer(text) {
  // Canonical form for typed answers (v3.7.6): NFKC
  // (full-width folds to half-width), case-folded, images/
  // markdown dropped, whitespace collapsed — and math/code
  // symbols kept: -5 != 5, C++ != c, 3.14 != 314/3 14,
  // 1/2 != 12/1 2, 10% != 10, x^2 == x².  English tolerance
  // stays: don't == dont, well-known == well known,
  // Paris. == paris, 3,952 == 3952.
  let s = stripBom(text);
  if (/[^\x00-\x7F]/.test(s)) {
    // Superscripts become powers before NFKC flattens them
    // (x² -> x^2, not x2); subscripts flatten as before
    // (H₂O -> H2O).  ½ NFKC-folds to 1⁄2, then ⁄ -> /.
    s = s.replace(/[⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻ⁿⁱˣ]+/g,
      (m) => "^" + [...m].map((c) => SUPERSCRIPT_MAP[c])
        .join(""));
    s = s.normalize("NFKC")
      .replaceAll("\u2212", "-").replaceAll("×", "*")
      .replaceAll("÷", "/").replaceAll("⁄", "/")
      .replaceAll("∕", "/");
  }
  s = caseFoldExtra(typedSourceText(s).toLowerCase())
    .replace(/['\u2019]/g, "");
  const chars = [...s];
  const isAlnum = (ch) => /[\p{L}\p{N}]/u.test(ch);
  const isDigit = (ch) => !!ch && /\p{Nd}/u.test(ch);
  const isAlpha = (ch) => !!ch && /\p{L}/u.test(ch);
  const neighbour = (index, step) => {
    let pos = index + step;
    while (pos >= 0 && pos < chars.length &&
           /\s/.test(chars[pos])) pos += step;
    return pos >= 0 && pos < chars.length ? chars[pos] : "";
  };
  const tokenLen = (index, step) => {
    let pos = index + step;
    while (pos >= 0 && pos < chars.length &&
           /\s/.test(chars[pos])) pos += step;
    let length = 0;
    while (pos >= 0 && pos < chars.length &&
           isAlpha(chars[pos])) {
      length++;
      pos += step;
    }
    return length;
  };
  const out = [];
  for (let i = 0; i < chars.length; i++) {
    const ch = chars[i];
    if (isAlnum(ch) || TYPED_KEEP_SYMBOLS.has(ch)) {
      out.push(ch);
    } else if ("-–—".includes(ch)) {
      const prev = neighbour(i, -1), nxt = neighbour(i, 1);
      // Minus, not hyphen: -5, 3-5, x-1, a-b, -x.  A hyphen
      // inside a word (well-known, covid-19, e-mail) is a
      // space, as before.
      if ((isDigit(nxt) && (!prev || isDigit(prev) ||
             "=<>+-*/^([".includes(prev) ||
             tokenLen(i, -1) === 1 ||
             // "temperature -5": a spaced minus before a
             // digit is a sign.
             (i > 0 && /\s/.test(chars[i - 1])))) ||
          (tokenLen(i, 1) === 1 &&
           (!prev || isDigit(prev) ||
            "=<>+-*/^([".includes(prev) ||
            tokenLen(i, -1) === 1))) {
        out.push("-");
      } else out.push(" ");
    } else if (ch === ".") {
      // Decimal point / version dot only before a digit and
      // not glued to a word ("end. 5" is a sentence, ".5"
      // and "3.14" are numbers); other periods are spaces.
      const prev = neighbour(i, -1);
      out.push(isDigit(neighbour(i, 1)) &&
        (!prev || isDigit(prev) ||
         "=<>+-*/^([{".includes(prev) ||
         (i > 0 && /\s/.test(chars[i - 1]))) ? "." : " ");
    } else if (ch === ":") {
      const prev = neighbour(i, -1), nxt = neighbour(i, 1);
      const adjacent = chars[i - 1] === ":" ||
        chars[i + 1] === ":";
      out.push((isDigit(prev) && isDigit(nxt)) || adjacent
        ? ":" : " ");
    } else if (ch === "!") {
      // Factorial (5!, (3+2)!, n!) and != keep; a sentence
      // exclamation ("answer0!", "wow!") does not.
      let pos = i - 1;
      while (pos >= 0 && i - pos <= 64 &&
             (isDigit(chars[pos]) ||
              ".+-*/^()".includes(chars[pos]))) pos--;
      let factorial = isDigit(neighbour(i, -1)) &&
        (pos < 0 || /\s/.test(chars[pos]) ||
         "=<>".includes(chars[pos]) || i - pos > 64);
      factorial = factorial || (tokenLen(i, -1) === 1 &&
        (i < 2 || /\s/.test(chars[i - 2]) ||
         "=<>+-*/^(["
           .includes(chars[i - 2])));
      out.push(factorial || neighbour(i, 1) === "="
        ? "!" : " ");
    } else if (ch === ",") {
      // Thousands separator vanishes (3,952 == 3952); a list
      // comma ([1,2], "apples, oranges") is a space.  Only
      // the exact ,NNN group shape counts as thousands.
      const prev = i ? chars[i - 1] : "";
      const group = chars.slice(i + 1, i + 4);
      const after = i + 4 < chars.length ? chars[i + 4] : "";
      out.push(isDigit(prev) && group.length === 3 &&
        group.every(isDigit) && !isDigit(after) ? "" : " ");
    } else if (ch === "·") {
      out.push(isDigit(neighbour(i, -1)) &&
        isDigit(neighbour(i, 1)) ? "*" : " ");
    } else out.push(" ");
  }
  let result = out.join("").split(/\s+/).filter(Boolean)
    .join(" ");
  // Spacing around kept symbols is not meaning: a + b == a+b,
  // C ++ == c++, 1 / 2 == 1/2, $ 5 == $5, 10 % == 10%.
  result = result.replace(
    /\s*([+\/%^=<>*#~|$€£¥°≤≥≠±√∞&@[\]′.:!-])\s*/g, "$1");
  // .5 and 0.5 are the same number typed two ways.
  result = result.replace(/(^|[^0-9])\.([0-9])/g,
    (m, pre, digit) => pre + "0." + digit);
  return result;
}

function stripParentheticals(text) {
  // Remove (...) / （...） notes, linear time.
  if (!text.includes("(") && !text.includes("（")) return text;
  const out = [];
  let pos = 0;
  while (pos < text.length) {
    const starts = [text.indexOf("(", pos),
                    text.indexOf("（", pos)]
      .filter((i) => i >= 0);
    if (!starts.length) break;
    const start = Math.min(...starts);
    const ends = [text.indexOf(")", start + 1),
                  text.indexOf("）", start + 1)]
      .filter((i) => i >= 0);
    if (!ends.length) break;
    out.push(text.slice(pos, start), " ");
    pos = Math.min(...ends) + 1;
  }
  out.push(text.slice(pos));
  return out.join("");
}

function slashAlternatives(part) {
  // "/" alternatives, only when they really are alternatives:
  // every segment a pure text phrase (letters/spaces/hyphens/
  // apostrophes, at least two letters) — colour/color and
  // apple / 蘋果 qualify; fractions (1/2), dates, units
  // (km/h) and and/or do not.  Null means: not alternatives.
  if (!part.includes("/")) return null;
  const segments = part.split("/").map((s) => s.trim());
  if (segments.length < 2) return null;
  for (const seg of segments) {
    const letters = [...seg].filter(
      (ch) => /\p{L}/u.test(ch));
    if (letters.length < 2) return null;
    if ([...seg].some((ch) => !(/\p{L}/u.test(ch) ||
        /\s/.test(ch) || "-'’".includes(ch)))) return null;
    if (["and", "or"].includes(seg.toLowerCase())) return null;
  }
  return segments;
}

function typedVariants(expected) {
  // Acceptable normalized forms: the full text, the text
  // without parenthetical notes, each ";" alternative, and
  // each "/" alternative when the slash really separates
  // alternatives (see slashAlternatives).
  const display = typedSourceText(expected);
  const variants = [];
  const add = (raw) => {
    const key = normalizeTypedAnswer(raw);
    if (key && !variants.includes(key)) variants.push(key);
  };
  add(display);
  add(stripParentheticals(display));
  for (const part of display.split(/[;；]/)) {
    add(part);
    add(stripParentheticals(part));
    for (const alt of slashAlternatives(part) || []) {
      add(alt);
      add(stripParentheticals(alt));
    }
  }
  return variants;
}
function editDistance(a, b, limit = null) {
  // Levenshtein; adjacent transposition costs 1 (appel ~ apple).
  // With a limit the DP stays in a diagonal band and returns
  // limit + 1 once the distance is known to exceed it (v3.6.1:
  // a huge paste must not freeze Write/Spell).
  if (a === b) return 0;
  // v3.10.384: mirror desktop — trim common prefix/suffix,
  // shorter string across the row, full band without a
  // limit.  The old band=lb cut off the optimal path when
  // a was much longer than b: editDistance("a"*10,"aa")
  // returned 13 instead of 8 and disagreed with the
  // swapped call (desktop fixed this; mobile never did).
  // Judging verdicts were unaffected (callers pass a
  // limit); raw distance mismatched desktop in 164/1,673
  // fuzz pairs.
  let prefix = 0;
  let shortest = Math.min(a.length, b.length);
  while (prefix < shortest && a[prefix] === b[prefix]) prefix++;
  if (prefix) { a = a.slice(prefix); b = b.slice(prefix); }
  let suffix = 0;
  shortest = Math.min(a.length, b.length);
  while (suffix < shortest &&
         a[a.length - 1 - suffix] === b[b.length - 1 - suffix]) {
    suffix++;
  }
  if (suffix) {
    a = a.slice(0, a.length - suffix);
    b = b.slice(0, b.length - suffix);
  }
  if (a === b) return 0;
  let la = a.length, lb = b.length;
  if (limit !== null) {
    limit = Math.max(0, Math.floor(limit) || 0);
    if (Math.abs(la - lb) > limit) return limit + 1;
  }
  if (!la) return limit === null ? lb : Math.min(lb, limit + 1);
  if (!lb) return limit === null ? la : Math.min(la, limit + 1);
  if (lb > la) { const t = a; a = b; b = t;
                 const n = la; la = lb; lb = n; }
  const band = limit === null ? la : limit;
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
  const display = typedSourceText(expected) || String(expected || "").trim();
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
  let distance = null, nearDistance = null;
  for (const v of variants) {
    const threshold = nearThreshold(v.length);
    const d = editDistance(guess, v, threshold);
    if (distance === null || d < distance) distance = d;
    // Per-variant near (desktop v3.10.384): a short
    // variant's capped 1 must not mask a long variant
    // genuinely within its threshold.
    if (d > 0 && d <= threshold &&
        (nearDistance === null || d < nearDistance)) {
      nearDistance = d;
    }
  }
  const near = nearDistance !== null;
  if (near) distance = nearDistance;
  return { result: near ? "near" : "wrong", correct: false, near,
           distance, expected: display };
}
function spellHint(expected, typed = "", reveals = 0) {
  const display = typedSourceText(expected) || String(expected || "").trim();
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
  const speech = cardSpeech(card);
  const question = speech.qSpeech;
  const answer = speech.aSpeech;
  if (!question || !answer) return false;
  const typed = cardTypedKeys(card);
  if (typed.typedQ === typed.typedA) return false;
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
  // v3.8.5: eligibility first, then the bounded Learn
  // ranking over the eligible subset only (ranking keys are
  // per-card, so the relative order is unchanged) — was a
  // full 20,000-card sort to keep 20 rows.
  const eligible = (cards || []).filter(
    (c) => typedEligible(c, mode));
  return learnQueue(eligible, stats, Math.max(0, limit), today);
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
    refreshCards(byId) {
      // v3.10.0: cross-tab sync replaces card objects; the
      // session's own copies (and dictation plans derived
      // from them) must refresh too, or prompt/expected/
      // speech keep grading the other tab's old edit.
      if (!byId || typeof byId.get !== "function") return 0;
      let changed = 0;
      for (const [id, s] of state) {
        const fresh = byId.get(id);
        if (fresh && fresh !== s.card) {
          s.card = fresh;
          if (mode === "dictation") s.plan = dictationPlan(fresh);
          changed++;
        }
      }
      return changed;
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
        !!card.cloze);
      let result = checked.result, grade = null, finishedCard = false;
      const event = () => ({
        card, mode, result,
        correct: result === "correct" || result === "copy_correct",
        near: result === "near",
        phase: finishedCard ? "done" : s.phase,
        expected: (result === "copy_wrong" ||
                   result === "copy_correct" || result === "correct" ||
                   ((result === "wrong" || result === "near") &&
                    s.phase === "copying"))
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
        if (mode === "spell") {
          // v3.7.8: a near miss reveals a letter too — once
          // every letter is showing it becomes the copy step
          // (answer shown, graded Again), like the wrong path.
          const letters = spellHint(card.a).letters;
          if (s.wrong + s.near >= letters) s.phase = "copying";
        }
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
        grade = s.phase === "copying" ||
                (s.wrong && mode !== "dictation") ||
                s.wrong >= 2 ? 1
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
  ["learn", "L"], ["choice", "C"],
  ["exam", "X"], ["match", "G"], ["today", "Y"],
  ["stats", "I"], ["search", "/ / Ctrl+F"],
  ["theme", "Shift+T"], ["language", "Shift+L"],
  ["undo", "Ctrl+Z / U"], ["paste_photo", "Ctrl+V"],
  ["new_card", "Ctrl+N"], ["palette", "Ctrl+K"],
  ["close", "Esc"],
];
function shortcutAction(key, opts = {}) {
  const { ctrl = false, meta = false, shift = false, alt = false,
          typing = false, optionsVisible = false,
          composing = false, repeat = false } = opts;
  // v3.8.2 keyboard parity: an IME composition owns every key
  // (Esc cancels the composition, it must not close a sheet),
  // and one physical press is one action — holding a key down
  // never grades/skips/toggles repeatedly, exactly like one
  // swipe grades once and one tap clicks once.
  if (composing || repeat) return null;
  if (alt) return null;
  // Fullwidth keys (１-４, ａ-ｄ, ／, fullwidth space) from a
  // Chinese IME/keyboard resolve like their ASCII twins.
  const raw = String(key || "").replace(/[\u3000\uff01-\uff5e]/g,
    (c) => c === "\u3000" ? " "
      : String.fromCharCode(c.charCodeAt(0) - 0xfee0));
  const lowered = raw.toLowerCase();
  if ((ctrl || meta) && typing &&
      (lowered === "z" || lowered === "v")) return null;
  if (ctrl || meta) {
    // Ctrl+Shift+Z/N/F belong to the browser, not to undo /
    // new-card / search; Ctrl+Shift+/ is still the ? sheet
    // (v3.10.473: a real keyboard reports that press as
    // key "?", not "/", so Ctrl+? must resolve too).
    if (shift && lowered !== "/" && lowered !== "?")
      return null;
    return { z: "undo", f: "search", n: "new_card",
             k: "palette", v: "paste_photo",
             "/": "shortcuts", "?": "shortcuts" }[lowered] ||
      null;
  }
  if (lowered === "escape" || lowered === "esc") return "close";
  if (typing) return null;
  if (shift && { r: 1, t: 1, l: 1 }[lowered]) {
    return { r: "read_slow", t: "theme",
             l: "language" }[lowered];
  }
  // Shift+letter is not the plain shortcut the ? sheet lists
  // (Shift+N must not skip a card); Caps Lock still works,
  // since it reports shift=false.  Shift symbols that ARE the
  // listed keys (? and *) fall through below.
  if (shift && /^[a-z]$/.test(lowered)) return null;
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
           c: "choice", x: "exam", g: "match",
           y: "today", u: "undo", i: "stats",
           "/": "search" }[lowered] ||
    null;
}

/* ---- v3.10.52: command palette (cmdk principle, native
   reimplementation; Radix-style dialog/listbox semantics in
   the UI layer).  Pure filtering/navigation only: items are
   {id,label,hint,keywords}; matching is token-AND over the
   label+hint+keywords, prefix matches rank first, original
   order breaks ties.  No feature logic lives here. ---- */
function paletteFilter(items, query) {
  const list = Array.isArray(items) ? items : [];
  const tokens = searchTokens(String(query || ""));
  if (!tokens.length)
    return String(query || "").trim() ? [] : list.slice();
  const scored = [];
  list.forEach((item, at) => {
    const label = searchFold(item && item.label || "");
    const folded = searchFold(label + " " +
      String(item && item.hint || "") + " " +
      String(item && item.keywords || ""));
    // v3.10.460: space-free copy too, like card search, so
    // multiple-choice finds the multiple choice row.
    const hay = folded + " " + folded.replace(/\s+/g, "");
    if (!tokens.every((tok) => hay.includes(tok))) return;
    const rank = tokens.every((tok) => label.startsWith(tok))
      ? 0 : tokens.some((tok) => label.includes(tok)) ? 1 : 2;
    scored.push({ item, at, rank });
  });
  scored.sort((a, b) => a.rank - b.rank || a.at - b.at);
  return scored.map((s) => s.item);
}
function paletteNavIndex(key, at, count) {
  if (!count) return -1;
  if (key === "ArrowDown") return at < 0 ? 0 : (at + 1) % count;
  if (key === "ArrowUp")
    return at < 0 ? count - 1 : (at - 1 + count) % count;
  if (key === "Home") return 0;
  if (key === "End") return count - 1;
  return at;
}

/* ---- v3.10.54: drop-to-import routing (React Dropzone
   principle, native).  Pure: file name -> existing import
   input id, so dropped files reuse the exact same import
   flows (size guards, assessment lock, toasts). ---- */
function dropRoute(name, type) {
  // v3.10.493: a name typed with the IME left in full-width
  // (deck．ＭＤ, deck。csv), glued with invisible joiners, or
  // saved by Windows with a trailing dot/space is the same
  // file name; it used to route nowhere and toast
  // "unsupported" for a perfectly good deck.
  const lower = String(name || "")
    .replace(/[\u200b-\u200d\ufeff]/g, "")
    .replace(/[！-～]/g, (ch) =>
      String.fromCharCode(ch.charCodeAt(0) - 0xfee0))
    .replace(/。/g, ".")
    .replace(/[ .]+$/, "")
    .toLowerCase();
  if (lower.endsWith(".cardmark.json")) return "share-file";
  const dot = lower.lastIndexOf(".");
  const ext = dot >= 0 ? lower.slice(dot + 1) : "";
  if (["md", "markdown", "txt"].includes(ext))
    return "import-file";
  if (["csv", "tsv", "apkg", "xlsx", "xls", "ods",
       "numbers", "pdf", "doc", "docx", "ppt", "pptx",
       "zip", "rar", "7z"].includes(ext))
    return "import-csv-file";
  if (ext === "json") return "backup-file";
  if (["png", "jpg", "jpeg", "gif", "webp", "heic"]
      .includes(ext)) return "album-file";
  // No usable extension (dragged out of another app, saved
  // without one): the type the drag carries still says what
  // it is, so route by that instead of refusing the file.
  const mime = String(type || "").toLowerCase()
    .split(";")[0].trim();
  if (mime.startsWith("image/")) return "album-file";
  if (mime === "text/csv" ||
      mime === "text/tab-separated-values")
    return "import-csv-file";
  if (mime === "application/json") return "backup-file";
  if (mime === "text/markdown" || mime === "text/plain")
    return "import-file";
  return null;
}
/* v3.10.493: plan a multi-file drop honestly.  Deck files
   (md/txt and csv/tsv) import every file; a photo, a backup
   and a share pack each open an interactive sheet, so only
   the first of each can run -- the rest used to vanish
   silently because their handlers read files[0].  They are
   reported as skipped now, folders and unknown types too,
   instead of one misleading toast per file.  Pure:
   [{name, type, isDirectory}] -> {groups, unknown, folders,
   skipped}, groups as [route, [file, ...]] in drop order. */
const DROP_SINGLE_ROUTES = ["album-file", "backup-file",
                            "share-file"];
function planDrop(files) {
  const groups = [], byRoute = new Map();
  const unknown = [], folders = [], skipped = [];
  for (const file of files || []) {
    if (!file) continue;
    if (file.isDirectory) { folders.push(file.name); continue; }
    const route = dropRoute(file.name, file.type);
    if (!route) { unknown.push(file.name); continue; }
    if (!byRoute.has(route)) {
      byRoute.set(route, []);
      groups.push([route, byRoute.get(route)]);
    }
    const routed = byRoute.get(route);
    if (DROP_SINGLE_ROUTES.includes(route) && routed.length) {
      skipped.push(file.name);
      continue;
    }
    routed.push(file);
  }
  return { groups, unknown, folders, skipped };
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
// v3.8.5: one answer index per pool scan.  Eligibility used
// to call distinctAnswers() — a full pool scan with regex
// normalisation — for every card and every kind, which is
// O(n^2) (~400M card visits at 20,000 cards) when the test
// sheet opens.  The index holds each distinct normalised
// answer once; "a distractor exists" is then O(1).
function answerIndex(pool) {
  const keys = new Set(), answers = [];
  for (const other of pool || []) {
    const speech = cardSpeech(other);
    const clean = speech.aSpeech ||
      String(other.a || "").trim();
    const key = speech.aKey;
    if (clean && key && !keys.has(key)) {
      keys.add(key);
      answers.push({ key, clean });
    }
  }
  return { keys, answers };
}
function distinctCount(index, card) {
  const key = cardSpeech(card).aKey;
  return index.answers.length - (index.keys.has(key) ? 1 : 0);
}
function distinctAnswers(card, pool, index) {
  const idx = index || answerIndex(pool);
  const key = cardSpeech(card).aKey;
  return idx.answers
    .filter((a) => a.key !== key)
    .map((a) => a.clean);
}
// Pick up to `need` distinct answers outside seenKeys
// without copying/shuffling a 20,000-entry list: rejection
// sampling (at most seenKeys.size entries are excluded, by
// distinctness) with a scan fallback when few remain.
function sampleDistinctAnswers(index, seenKeys, need, rng) {
  const answers = index.answers;
  let excluded = 0;
  for (const key of seenKeys) {
    if (index.keys.has(key)) excluded++;
  }
  const available = answers.length - excluded;
  if (available <= 0 || need <= 0) return [];
  if (available <= need) {
    return answers.filter((a) => !seenKeys.has(a.key))
      .map((a) => a.clean);
  }
  const picked = [], pickedKeys = new Set();
  while (picked.length < need) {
    const entry = answers[Math.floor(rng() * answers.length)];
    if (seenKeys.has(entry.key) || pickedKeys.has(entry.key)) {
      continue;
    }
    pickedKeys.add(entry.key);
    picked.push(entry.clean);
  }
  return picked;
}
function testEligible(card, kind, pool, index) {
  const speech = cardSpeech(card);
  const question = speech.qSpeech;
  const answer = speech.aSpeech;
  if (!question || !answer) return false;
  const typed = cardTypedKeys(card);
  if (typed.typedQ === typed.typedA) return false;
  if (kind === "choice") {
    return distinctCount(index || answerIndex(pool), card) > 0;
  }
  if (kind === "matching") {
    return matchTextFits(question) &&
      matchTextFits(answer) &&
      distinctCount(index || answerIndex(pool), card) > 0;
  }
  if (kind === "written") return typedEligible(card, "write");
  // One card can still serve true/false, degraded: selection
  // treats it as a last resort and the false side negates the
  // answer (see buildTestPaper, v3.7.9).
  return kind === "truefalse";
}
function testKindCounts(cards, pool) {
  pool = pool || cards || [];
  const index = answerIndex(pool);
  const seen = new Set();
  const counts = { choice: 0, truefalse: 0,
                   matching: 0, written: 0 };
  // One pass over unique cards counting every kind (was one
  // filter pass per kind, each rescanning the pool).
  for (const card of cards || []) {
    const id = cardId(card);
    if (seen.has(id)) continue;
    seen.add(id);
    for (const kind of TEST_KINDS) {
      if (testEligible(card, kind, pool, index)) counts[kind]++;
    }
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
function falseStatement(correct) {
  // A false version of `correct` for a degraded true/false
  // (v3.7.9, mirrors flashdrill._false_statement): a number in
  // the answer is bumped by one (1945 -> 1946); anything else
  // is negated in its own language (not Paris / 不是巴黎).
  // String arithmetic: parseInt on a 5000-digit answer is
  // Infinity, which made a garbage statement.
  const _stripped = String(correct).trim();
  if (/^not /i.test(_stripped)) {
    const rest = _stripped.slice(4).trim();
    return /[\p{L}\p{N}]/u.test(rest) ? rest : "yes";
  }
  if (_stripped.startsWith("不是")) {
    const rest = _stripped.slice(2).trim();
    return /[\p{L}\p{N}]/u.test(rest) ? rest : "是";
  }
  const match = /\d+(?:\.\d+)?/.exec(correct);
  if (match) {
    const number = match[0];
    const dot = number.indexOf(".");
    const whole = dot < 0 ? number : number.slice(0, dot);
    const frac = dot < 0 ? "" : number.slice(dot);
    const digits = whole.split("");
    let carry = 1;
    for (let i = digits.length - 1; i >= 0 && carry; i--) {
      const total = Number(digits[i]) + carry;
      digits[i] = String(total % 10);
      carry = Math.floor(total / 10);
    }
    if (carry) digits.unshift("1");
    return correct.slice(0, match.index) + digits.join("") +
      frac + correct.slice(match.index + number.length);
  }
  const antonyms = {true:"false",false:"true",yes:"no",no:"yes",
    "是":"否","否":"是","對":"錯","錯":"對"};
  const stripped = String(correct).trim();
  if (Object.hasOwn(antonyms, stripped.toLowerCase())) {
    return antonyms[stripped.toLowerCase()];
  }
  if (Object.hasOwn(antonyms, stripped)) return antonyms[stripped];
  if (/^not /i.test(stripped)) return stripped.slice(4).trim() || stripped;
  if (stripped.startsWith("不是")) return stripped.slice(2).trim() || stripped;
  if (/[\u4e00-\u9fff]/.test(correct)) return "不是" + correct;
  return "not " + correct;
}
function buildTestPaper(cards, count = TEST_DEFAULT_COUNT, kinds = null,
                        pool = null, rng = Math.random) {
  const picked = cleanTestKinds(kinds);
  if (!picked.length) return [];
  pool = pool || cards || [];
  const index = answerIndex(pool);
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
    // A true/false with no distinct answer to pair against is
    // degraded (v3.7.9, mirrors flashdrill.build_test_paper):
    // its statement can only be the correct answer (or a
    // synthetic negation), so it is the last resort for a
    // card — any other picked kind the card can serve wins
    // first, whatever the cycle order.  A one-card deck
    // therefore tests as written, not as a coin that always
    // lands True.  It still serves when it is the only kind
    // picked/eligible, so testKindCounts keeps counting it.
    const degradedTf = cycle.includes("truefalse") &&
      distinctCount(index, card) === 0;
    for (const lastResort of [false, true]) {
      let pickedKind = false;
      for (let offset = 0; offset < cycle.length; offset++) {
        const kind = cycle[(cursor + offset) % cycle.length];
        if (degradedTf && kind === "truefalse" &&
            !lastResort) continue;
        if (testEligible(card, kind, pool, index)) {
          selected.push({ card, kind });
          cursor += offset + 1;
          pickedKind = true;
          break;
        }
      }
      if (pickedKind) break;
    }
  }
  const matchingAnswers = selected
    .filter((s) => s.kind === "matching")
    .map((s) => cardSpeech(s.card));
  const items = [];
  for (const { card, kind } of selected) {
    const correct = cardSpeech(card).aSpeech ||
      String(card.a || "").trim();
    const item = { kind, card, prompt: card.q, correct, options: [],
                   correctIndex: null, statement: "", isTrue: null };
    if (kind === "choice") {
      const built = makeMultipleChoice(card, pool, rng);
      if (!built) continue;
      item.options = built.options;
      item.correctIndex = built.correctIndex;
      item.correct = built.correct;
    } else if (kind === "matching") {
      const seenKeys = new Set([cardSpeech(card).aKey]);
      let distractors = [];
      for (const speech of matchingAnswers) {
        if (speech.aKey && !seenKeys.has(speech.aKey)) {
          seenKeys.add(speech.aKey);
          distractors.push(speech.aSpeech);
        }
      }
      distractors = shuffleInPlace(distractors, rng).slice(0, 3);
      // The sampled extras must not repeat a matching answer
      // already offered (seenKeys) or the correct answer.
      for (const d of distractors) {
        seenKeys.add(normalizeChoice(d));
      }
      if (distractors.length < 3) {
        distractors = distractors.concat(
          sampleDistinctAnswers(index, seenKeys,
            3 - distractors.length, rng));
      }
      item.options = shuffleInPlace(distractors.concat([correct]), rng);
      item.correctIndex = item.options.indexOf(correct);
    } else if (kind === "truefalse") {
      const others = distinctCount(index, card);
      // No distinct answer to pair against (one-card deck, or
      // every answer identical): the statement used to always
      // be the correct answer, so True always won (v3.7.9).
      // Flip the coin anyway and negate the answer for the
      // false side — judging "not Paris" still requires
      // recalling that Paris is right.
      const isTrue = rng() < 0.5;
      item.isTrue = isTrue;
      item.statement = isTrue ? correct
        : others > 0
          ? sampleDistinctAnswers(index,
              new Set([cardSpeech(card).aKey]), 1, rng)[0]
          : falseStatement(correct);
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
    refreshCards(byId) {
      // v3.10.0: refresh every not-yet-answered item's card
      // (answered records keep the card they were graded
      // on); options/expected derive from item.card.
      if (!byId || typeof byId.get !== "function") return 0;
      let changed = 0;
      for (let i = index; i < items.length; i++) {
        const item = items[i];
        if (!item || !item.card) continue;
        const fresh = byId.get(cardId(item.card));
        if (fresh && fresh !== item.card) {
          item.card = fresh;
          changed++;
        }
      }
      return changed;
    },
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
        correct = checkTypedForCard(text, item.card.a, !!item.card.cloze).result ===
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
  const speech = cardSpeech(card);
  const question = speech.qSpeech;
  const answer = speech.aSpeech;
  if (!question || !answer) return false;
  if (question.length > BLOCKS_MAX_QUESTION ||
      answer.length > BLOCKS_MAX_ANSWER) return false;
  const typed = cardTypedKeys(card);
  if (typed.typedQ === typed.typedA) return false;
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
        return event("game_over", card, 0, true);
      }
      spawn();
      return event("landed", card, 0, true);
    },
    submit(typed) {
      if (game.done || !game.current) return event("done", null);
      const card = game.current;
      const checked = checkTypedForCard(typed, card.a, !!card.cloze);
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
        return event("cleared", card, points, true);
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
  function event(result, card, points = 0, reveal = false) {
    // v3.7.8: expected only once settled (cleared / landed /
    // game over); falling / empty / near / wrong stay "".
    return { result, card, points, score: game.score,
             lives: game.lives, level: game.level,
             speed: game.speed, y: game.y, cleared: game.cleared,
             missed: game.missed, streak: game.streak,
             done: game.done,
             expected: card && reveal ? speechText(card.a) : "" };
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
  // Export always copies: the backup must not alias live
  // state decks (identity memo would share them).
  const decks = cleanDecks(state.decks && state.decks.length
    ? state.decks
    : (state.cards && state.cards.length
       ? [{ name: "Deck", favorite: false, cards: state.cards }]
       : []), true);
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
      // v3.10.12: always current card face — a stale question
      // from an earlier merge re-keyed progress to an orphan.
      entry.question = card.q;
      entry.answer = card.a;
    }
    if (key) keepStronger(stats, key, entry);
  }
  return {
    app: "cardmark", kind: BACKUP_KIND, backup_version: 1,
    app_version: "3.10.495",
    exported_at: exportedAt || new Date().toISOString(),
    stats, daily: state.daily || {},
    settings: { language: state.lang, theme: state.theme,
                theme_light: cleanThemeSide(state.themeLight, false),
                theme_dark: cleanThemeSide(state.themeDark, true),
                mode: state.mode, shuffle: !!state.shuffle,
                haptics: state.haptics !== false,
                daily_goal: cleanDailyGoal(state.dailyGoal),
                scheduler_algorithm:
                  cleanSchedulerAlgorithm(state.schedulerAlgorithm),
                fsrs_retention: cleanRetention(state.fsrsRetention),
                fsrs_scale: cleanFsrsScale(state.fsrsScale),
                folders: cleanFolders(state.folders),
                study_plan: cleanStudyPlan(state.studyPlan),
                deck_covers: cleanDeckCovers(state.deckCovers),
                sprint_best: typeof state.sprintBest === "number"
                  ? state.sprintBest : 0,
                // v3.10.16: blocks/match bests travel too
                blocks_best: typeof state.blocksBest === "number"
                  ? state.blocksBest : 0,
                match_best: Object.fromEntries(
                  Object.entries(state)
                    .filter(([k, v]) => k.startsWith("matchBest")
                      && typeof v === "number"
                      && Number.isFinite(v) && v > 0)) },
    decks: decks.map((d) => ({
      id: d.id || null, name: d.name, favorite: recordFavorite(d),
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
  // v3.10.462: whole-number versions only (desktop parity).
  // null used to read as absent, 1.9/"1.5" as "newer
  // version", and -3 passed — the same file then restored
  // on one side and failed on the other with a misleading
  // reason.  Absent still means 0; "1" stays legal.
  const rawVersion = "backup_version" in data
    ? data.backup_version : 0;
  let version = NaN;
  if (typeof rawVersion === "number" &&
      Number.isInteger(rawVersion)) {
    version = rawVersion;
  } else if (typeof rawVersion === "string" &&
             /^[+-]?\d+$/.test(rawVersion.trim())) {
    version = Number(rawVersion.trim());
  }
  if (!Number.isInteger(version) || version < 0) {
    throw new Error("backup file is damaged (bad version)");
  }
  if (version > 1) {
    throw new Error("backup was made by a newer CardMark version");
  }
  // v3.7.2 QA: decks/cards healed on the way in and
  // active_deck clamped to an in-range integer, so a damaged
  // backup can never address decks[1.5] / decks[-1] on restore.
  // v3.9.1: a field that is present but damaged rejects the
  // whole backup — healing stats/daily to {} and then choosing
  // overwrite used to silently erase all progress.  Absent
  // fields stay compatible (desktop backups carry no decks;
  // their overwrite keeps local decks), junk settings still
  // heal (settings loss is recoverable, progress is not).
  const plain = (v) => !!v && typeof v === "object" &&
    !Array.isArray(v);
  if ("stats" in data && !plain(data.stats)) {
    throw new Error("backup file is damaged (bad stats)");
  }
  if ("daily" in data && !plain(data.daily)) {
    throw new Error("backup file is damaged (bad daily)");
  }
  let decks = null;
  // v3.10.13: partial damage is reported, not hidden — the
  // confirm sheet says how many entries cleaning dropped, so
  // overwrite is never chosen believing the backup is whole.
  const dropped = { decks: 0, cards: 0, stats: 0, daily: 0,
                    folders: 0, covers: 0 };
  if ("decks" in data && data.decks != null) {
    // v3.10.399: an empty decks list is legal — a backup made
    // with no decks open (either app) carries decks: [] plus
    // real progress, and rejecting it made that progress
    // unrestorable.  Restore keeps local decks when the list
    // is empty; damaged/non-empty-but-lost decks still reject.
    if (!Array.isArray(data.decks)) {
      throw new Error("backup file is damaged (bad decks)");
    }
    // v3.10.462: a deck whose cards field is damaged or
    // missing used to survive as an EMPTY deck with
    // dropped=0 — overwrite restore then replaced real
    // decks with it and the confirm sheet never warned.
    // Desktop drops such a deck and counts it (and rejects
    // the backup when nothing usable remains); mirror that.
    // A legit empty deck carries cards: [] and stays.
    decks = cleanDecks(data.decks.filter((d) =>
      d && typeof d === "object" && !Array.isArray(d) &&
      Array.isArray(d.cards)));
    const rawCards = data.decks.reduce(
      (sum, d) => sum + (d && Array.isArray(d.cards)
        ? d.cards.length : 0), 0);
    const cleanCardsTotal = decks.reduce(
      (sum, d) => sum + d.cards.length, 0);
    if ((data.decks.length && !decks.length) ||
        (rawCards > 0 && !cleanCardsTotal)) {
      throw new Error("backup file is damaged (bad decks)");
    }
    dropped.decks = data.decks.length - decks.length;
    dropped.cards = rawCards - cleanCardsTotal;
  }
  // v3.9.2 C-G: clean everything before restore — junk
  // stats/daily entries, settings types, metadata strings.
  const rawSettings = plain(data.settings) ? data.settings : {};
  const settings = { ...rawSettings };
  // v3.10.16: a damaged settings field is dropped, not
  // coerced to a default that then overwrites the local
  // value on restore (language "xx" used to reset to zh,
  // folders "junk" cleared every folder).  Valid values
  // still clean; absent/junk keeps local via apply's
  // per-field checks.  study_plan null is a legal clear.
  if ("language" in settings &&
      settings.language !== "en" && settings.language !== "zh") {
    delete settings.language;
  }
  if ("theme" in settings && !THEME_IDS.includes(settings.theme)) {
    delete settings.theme;
  }
  // v3.10.414: remembered per-side picks; junk or a pick from
  // the wrong side is dropped, never coerced over local.
  for (const [key, dark] of [["theme_light", false],
                             ["theme_dark", true]]) {
    if (key in settings &&
        (!THEME_IDS.includes(settings[key]) ||
         themeInfo(settings[key]).dark !== dark)) {
      delete settings[key];
    }
  }
  if ("mode" in settings) {
    if (typeof settings.mode === "string" &&
        PRACTICE_SCOPES.includes(settings.mode)) {
      settings.mode = cleanScope(settings.mode);
    } else delete settings.mode;
  }
  if ("shuffle" in settings &&
      typeof settings.shuffle !== "boolean") {
    delete settings.shuffle;
  }
  if ("haptics" in settings) {
    if (typeof settings.haptics === "boolean") {
      settings.haptics = cleanHaptics(settings.haptics);
    } else delete settings.haptics;
  }
  if ("daily_goal" in settings) {
    // v3.10.487: a plain integer spelling (full-width
    // included) restores like desktop; every text goal
    // used to drop here while desktop adopted "30.5"
    // and healed it to 20 over the local goal.
    if (dailyGoalSettingOk(settings.daily_goal)) {
      settings.daily_goal = cleanDailyGoal(settings.daily_goal);
    } else delete settings.daily_goal;
  }
  // Corrupt scheduler/FSRS values drop like other damaged
  // settings instead of healing to defaults that overwrite
  // the local FSRS setup on restore (v3.10.384).
  if ("scheduler_algorithm" in settings) {
    if (typeof settings.scheduler_algorithm === "string" &&
        ["sm2", "fsrs"].includes(
          settings.scheduler_algorithm.trim().toLowerCase())) {
      settings.scheduler_algorithm =
        cleanSchedulerAlgorithm(settings.scheduler_algorithm);
    } else delete settings.scheduler_algorithm;
  }
  for (const [key, clean] of [["fsrs_retention", cleanRetention],
                              ["fsrs_scale", cleanFsrsScale]]) {
    if (key in settings) {
      const raw = settings[key];
      if ((typeof raw === "number" && Number.isFinite(raw)) ||
          (typeof raw === "string" && raw.trim() &&
           Number.isFinite(parsePyNumber(raw)))) {
        settings[key] = clean(raw);
      } else delete settings[key];
    }
  }
  if ("folders" in settings) {
    if (Array.isArray(settings.folders)) {
      const rawFolders = settings.folders.length;
      settings.folders = cleanFolders(settings.folders);
      dropped.folders = rawFolders - settings.folders.length;
    } else delete settings.folders;
  }
  if ("study_plan" in settings &&
      settings.study_plan !== null &&
      !plain(settings.study_plan)) {
    delete settings.study_plan;
  } else if ("study_plan" in settings) {
    settings.study_plan = cleanStudyPlan(settings.study_plan);
  }
  if ("deck_covers" in settings) {
    if (plain(settings.deck_covers)) {
      const rawCovers = Object.keys(settings.deck_covers).length;
      settings.deck_covers = cleanDeckCovers(settings.deck_covers);
      dropped.covers = rawCovers -
        Object.keys(settings.deck_covers).length;
    } else delete settings.deck_covers;
  }
  if ("sprint_best" in settings) {
    if (typeof settings.sprint_best === "number" &&
        Number.isFinite(settings.sprint_best) &&
        settings.sprint_best > 0) {
      // keep as-is
    } else delete settings.sprint_best;
  }
  // v3.9.4: total-loss rejection — stats/daily present and
  // non-empty but cleaning away to nothing is a damaged
  // backup; restoring it (overwrite) would erase progress.
  const cleanedStats = cleanStats(plain(data.stats) ? data.stats : {});
  if (plain(data.stats) && Object.keys(data.stats).length &&
      !Object.keys(cleanedStats).length) {
    throw new Error("backup file is damaged (bad stats)");
  }
  const cleanedDaily = clampDaily(cleanDaily(
    plain(data.daily) ? data.daily : {}));
  if (plain(data.daily) && Object.keys(data.daily).length &&
      !Object.keys(cleanedDaily).length) {
    throw new Error("backup file is damaged (bad daily)");
  }
  if (plain(data.stats)) {
    dropped.stats = Object.keys(data.stats).length -
      Object.keys(cleanedStats).length;
  }
  if (plain(data.daily)) {
    dropped.daily = Object.keys(data.daily).length -
      Object.keys(cleanedDaily).length;
  }
  delete settings.__proto__;
  delete settings.constructor;
  delete settings.prototype;
  // v3.10.462: the Gemini key is device-local only — a
  // hand-edited backup smuggling one in settings must not
  // carry it through restore (desktop strips it too).
  for (const key of ["gemini_api_key", "gemini_key",
                     "api_key", "geminiApiKey",
                     "geminiKey", "apiKey"]) {
    delete settings[key];
  }
  return { stats: cleanedStats,
           daily: cleanedDaily,
           // v3.10.16: absent is not empty — overwrite keeps
           // local progress for fields the backup lacks.
           hasStats: "stats" in data && plain(data.stats),
           hasDaily: "daily" in data && plain(data.daily),
           settings,
           decks,
           dropped,
           active_deck: clampActiveDeck(data.active_deck,
                                        decks ? decks.length : 0),
           exported_at: typeof data.exported_at === "string"
             ? displaySafe(data.exported_at) : "",
           app_version: typeof data.app_version === "string"
             ? displaySafe(data.app_version) : "" };
}

function recordStrength(rec) {
  // v3.7.6 (mirrors flashdrill._record_strength): more reviews
  // wins, then more recent; interval/reps/right/ease break
  // remaining ties so two records with the same count and day
  // still keep the more progressed schedule.
  if (!rec || typeof rec !== "object") {
    return [-1, "", 0, 0, 0, 0];
  }
  const last = parseDayValue(rec.last_reviewed) ||
    parseDayValue(rec.last) || "";
  return [safeNum(rec.right) + safeNum(rec.wrong), last,
          safeNum(rec.interval), safeNum(rec.reps),
          safeNum(rec.right), safeEase(rec.ease ?? 2.5)];
}
function compareStrength(a, b) {
  const sa = recordStrength(a), sb = recordStrength(b);
  for (let i = 0; i < sa.length; i++) {
    if (sa[i] < sb[i]) return -1;
    if (sa[i] > sb[i]) return 1;
  }
  return 0;
}
function keepStronger(store, key, entry) {
  // Store entry under key unless a stronger record is already
  // there; the favourite star is ORed either way.  Used
  // wherever two records can land on the same key (backup
  // re-keying collisions) so the weaker duplicate never
  // silently overwrites the stronger (v3.7.6).
  const old = Object.prototype.hasOwnProperty.call(store, key)
    ? store[key] : null;
  const mergeFlags = (dst, src) => {
    if (recordFavorite(src)) {
      popFavoriteKeys(dst);
      dst.favorite = true;
    }
    if (cleanBool(src.suspended)) dst.suspended = true;
    // suspendedUntil is a timestamp, not a flag: keep the
    // later expiry, never booleanise it (v3.10.384).
    const until = Number(src.suspendedUntil);
    if (dst.suspended && Number.isFinite(until) && until > 0)
      dst.suspendedUntil = Math.max(Number(dst.suspendedUntil) || 0, until);
  };
  const cmp = old ? compareStrength(entry, old) : 1;
  if (!old || cmp > 0) {
    if (old) mergeFlags(entry, old);
    setOwn(store, key, entry);
  } else if (cmp === 0) {
    // Exact tie: keep the existing record, fill only fields
    // it lacks — an older backup with equal counters used to
    // drop FSRS state and pull due earlier (desktop parity).
    for (const [field, value] of Object.entries(entry)) {
      const cur = old[field];
      if (!(field in old) || cur == null || cur === "" ||
          (Array.isArray(cur) && !cur.length)) {
        setOwn(old, field, value);
      }
    }
    mergeFlags(old, entry);
  } else {
    mergeFlags(old, entry);
  }
}
function formatClockTenths(seconds) {
  // Round to tenths before splitting so 59.97s reads 1:00.0,
  // never 0:60.0 (v3.10.384).
  const tenths = Math.max(0, Math.round(Number(seconds) * 10) || 0);
  const mm = Math.floor(tenths / 600);
  const ss = ((tenths - mm * 600) / 10).toFixed(1).padStart(4, "0");
  return `${mm}:${ss}`;
}
function suspendedCards(decks, stats, now) {
  // Suspended list for the More sheet: every parked card
  // with its deck, so restoring is one tap per card.
  // No expiry (v3.10.384); legacy suspendedUntil ignored.
  const out = [];
  const seen = new Set();
  for (const deck of decks || []) {
    for (const card of (deck && deck.cards) || []) {
      const id = cardId(card);
      if (seen.has(id)) continue;
      const rec = (stats || {})[id];
      if (!rec || !cleanBool(rec.suspended)) continue;
      seen.add(id);
      out.push({ id, q: card.q, a: card.a,
                 deck: (deck && deck.name) || "" });
    }
  }
  out.sort((x, y) => String(x.deck).localeCompare(String(y.deck)) || String(x.q).localeCompare(String(y.q)));
  return out;
}
function clampDaily(daily) {
  // Daily counts with correct <= reviewed, always: per-field
  // maxima of two daily maps (or a hand-edited backup) could
  // otherwise read as >100% accuracy everywhere (v3.7.6).
  const out = {};
  for (const [day, entry] of Object.entries(daily || {})) {
    setOwn(out, day, { reviewed: entry.reviewed,
      correct: Math.min(entry.correct, entry.reviewed) });
  }
  return out;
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
    // v3.10.384: re-key only on a real question+answer pair
    // (desktop `if question and answer`); an empty question
    // used to re-key to an orphan id no card can match. The
    // q/a stay on the entry like desktop, so an orphan record
    // re-exported in a backup can still reconnect when its
    // deck returns (makeBackup refreshes matched faces).
    const id = (entry.question && entry.answer)
      ? cardId({ q: String(entry.question), a: String(entry.answer) })
      : key;
    // v3.7.6: two incoming records re-keying to the same card
    // keep the stronger one, never just the later one.
    if (id) keepStronger(incoming, id, entry);
  }
  let stats, daily;
  if (mode === "overwrite") {
    // v3.10.16: empty-shell backup must not erase progress
    if (!Object.keys(incoming).length
        && !Object.keys(cleanDaily(backup.daily)).length
        && !(Array.isArray(backup.decks) && backup.decks.length)
        && (Object.keys(current.stats || {}).length
            || Object.keys(current.daily || {}).length)) {
      throw new Error("backup is empty; overwrite blocked");
    }
    // v3.10.16: absent stats/daily keep local progress;
    // only a present field (even empty) replaces it.  A
    // decks-only backup used to erase all progress here.
    stats = backup.hasStats === false
      ? cleanStats(JSON.parse(JSON.stringify(current.stats || {})))
      : incoming;
    daily = backup.hasDaily === false
      ? clampDaily(cleanDaily(
          JSON.parse(JSON.stringify(current.daily || {}))))
      : clampDaily(cleanDaily(backup.daily));
  } else {
    stats = cleanStats(
      JSON.parse(JSON.stringify(current.stats || {})));
    for (const [id, entry] of Object.entries(incoming)) {
      keepStronger(stats, id, entry);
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
    daily = clampDaily(daily);
  }
  const decks = Array.isArray(backup.decks)
    ? cleanDecks(backup.decks) : null;
  const cleanSettings = (backup.settings &&
      typeof backup.settings === "object" &&
      !Array.isArray(backup.settings))
    ? { ...backup.settings } : {};
  for (const key of ["gemini_api_key", "gemini_key",
                     "api_key", "geminiApiKey",
                     "geminiKey", "apiKey"]) {
    delete cleanSettings[key];
  }
  return { stats, daily,
           settings: cleanSettings,
           decks,
           active_deck: clampActiveDeck(backup.active_deck,
                                        decks ? decks.length : 0) };
}

// v3.9.1: backup merge never drops a same-named deck whole —
// it is auto-renamed ("name (2)") like .md imports, so new
// cards in a same-named backup deck survive alongside the
// local one.  Returns the decks to append plus the renames.
function planBackupDeckMerge(existingNames, incomingDecks,
                             existingDecks) {
  const taken = [...(existingNames || [])];
  const decks = [], renamed = [], skipped = [];
  // v3.9.4: an exact duplicate (same name, same cards) is
  // skipped instead of renamed into a second copy — merging
  // the same backup twice no longer doubles every deck.
  // Same name with different cards still renames and keeps.
  const signature = (d) => deckNameKey(d.name) + "\u0000" +
    JSON.stringify(d.cards || []);
  const existing = cleanDecks(existingDecks || []);
  const seen = new Map(existing.map((d) => [signature(d), d]));
  // v3.10.13: folder membership and covers key off deck ids.
  // An incoming id that collides with a local deck (or an
  // earlier appended one) gets a fresh id here, and idMap
  // (incoming id -> final id, skipped duplicates -> the
  // existing deck) lets folders/covers follow their deck
  // instead of landing on the local deck with the same id.
  const usedIds = new Set(existing.map((d) => d.id));
  const idMap = {};
  let nextId = 1;
  const freshId = () => {
    while (usedIds.has("deck-" + nextId)) nextId++;
    const id = "deck-" + nextId;
    usedIds.add(id);
    return id;
  };
  for (const deck of cleanDecks(incomingDecks)) {
    const deckSig = signature(deck);
    const duplicate = seen.get(deckSig);
    if (duplicate) {
      skipped.push(deck.name);
      if (deck.id && !(deck.id in idMap)) {
        idMap[deck.id] = duplicate.id;
      }
      continue;
    }
    const name = uniqueDeckName(deck.name, taken);
    if (name !== deck.name) {
      renamed.push({ from: deck.name, to: name });
    }
    taken.push(name);
    const finalId = deck.id && !usedIds.has(deck.id)
      ? deck.id : freshId();
    usedIds.add(finalId);
    if (deck.id && !(deck.id in idMap)) idMap[deck.id] = finalId;
    const appended = { ...deck, name, id: finalId };
    // Same cards, only name/id changed: reuse the cards
    // stringify instead of re-serialising the whole deck.
    seen.set(deckNameKey(name) + "\u0000" +
             deckSig.slice(deckNameKey(deck.name).length + 1),
             appended);
    decks.push(appended);
  }
  return { decks, renamed, skipped, idMap };
}
// Counts shown on the restore confirm sheet, so overwrite is
// never chosen blind (v3.9.1).
function backupSummary(backup) {
  const b = backup && typeof backup === "object" ? backup : {};
  const decks = Array.isArray(b.decks) ? b.decks : [];
  const settings = b.settings && typeof b.settings === "object"
    ? b.settings : {};
  const dropped = b.dropped && typeof b.dropped === "object"
    ? b.dropped : {};
  return {
    decks: decks.length,
    cards: decks.reduce((sum, d) => sum +
      (d && Array.isArray(d.cards) ? d.cards.length : 0), 0),
    stats: b.stats && typeof b.stats === "object"
      ? Object.keys(b.stats).length : 0,
    daily: b.daily && typeof b.daily === "object"
      ? Object.keys(b.daily).length : 0,
    folders: Array.isArray(settings.folders)
      ? settings.folders.length : 0,
    covers: settings.deck_covers &&
      typeof settings.deck_covers === "object"
      ? Object.keys(settings.deck_covers).length : 0,
    // v3.10.13: entries cleaning dropped from a partial backup.
    dropped: ["decks", "cards", "stats", "daily", "folders",
              "covers"].reduce((sum, k) =>
      sum + (Number(dropped[k]) > 0 ? Number(dropped[k]) : 0), 0),
    // v3.10.399: decks: [] carries no decks — say so on the
    // confirm sheet instead of implying decks will restore.
    hasDecks: Array.isArray(b.decks) && b.decks.length > 0,
  };
}
// v3.10.13: point incoming folder membership / covers at the
// final deck ids (see planBackupDeckMerge idMap).  References
// with no mapping are dropped rather than left dangling or
// landing on an unrelated local deck.
function remapDeckRefs(folders, covers, idMap) {
  const map = idMap && typeof idMap === "object" ? idMap : {};
  const remappedFolders = cleanFolders(folders).map((folder) => ({
    ...folder,
    decks: folder.decks.map((id) => map[id]).filter(Boolean),
  })).filter((folder) => folder.decks.length);
  const remappedCovers = {};
  for (const [id, cover] of
       Object.entries(cleanDeckCovers(covers))) {
    if (map[id]) setOwn(remappedCovers, map[id], cover);
  }
  return { folders: remappedFolders, covers: remappedCovers };
}
// Merge-mode union: local folders/covers win; incoming folders
// merge into a same-named local folder or append (fresh folder
// id on collision), incoming covers fill only decks that have
// no local cover yet.
function mergeFoldersCovers(localFolders, localCovers,
                            incomingFolders, incomingCovers) {
  const folders = cleanFolders(localFolders);
  const usedIds = new Set(folders.map((f) => f.id));
  for (const incoming of cleanFolders(incomingFolders)) {
    const same = folders.find((f) =>
      deckNameKey(f.name) === deckNameKey(incoming.name));
    if (same) {
      for (const id of incoming.decks) {
        if (!same.decks.includes(id)) same.decks.push(id);
      }
    } else {
      let id = incoming.id;
      if (usedIds.has(id)) {
        let n = 1;
        while (usedIds.has("folder-" + n)) n++;
        id = "folder-" + n;
      }
      usedIds.add(id);
      folders.push({ ...incoming, id });
    }
  }
  const covers = cleanDeckCovers(localCovers);
  for (const [id, cover] of
       Object.entries(cleanDeckCovers(incomingCovers))) {
    if (!(id in covers)) setOwn(covers, id, cover);
  }
  return { folders: cleanFolders(folders),
           covers: cleanDeckCovers(covers) };
}

/* ---- v3.4.3: only the Show-answer button reveals ----
   Tapping/clicking the card body does nothing at all (no reveal,
   no hide, no press/flip animation — v3.4.2's tap-to-flip and its
   wobble are fully reverted).  A decisive horizontal swipe grades
   (right = Good, left = Again) only after the answer is already
   showing; swiping before revealing does nothing.  Scrolls,
   drags, taps and long presses are all inert. */
// v3.8.2: one threshold everywhere.  With a card width the
// distance bar scales with the card (clamped so small phones
// and tablets feel the same); without one the historic 48px
// bar applies.  A fast flick grades on velocity instead of
// distance, and a slow deliberate drag past the bar grades
// however long it took — the card follows the finger and the
// badge arms at the bar, so release is never a surprise.
// Vertical-dominant movement is always a scroll, never a grade.
const SWIPE_FLICK_MIN_PX = 28;
const SWIPE_FLICK_MIN_VELOCITY = 0.45;  // px per ms
function swipeThreshold(cardWidth) {
  const width = Number(cardWidth);
  if (!Number.isFinite(width) || width <= 0) return 48;
  return Math.round(Math.min(96, Math.max(56, width * 0.18)));
}
function classifyCardGesture(dx, dy, durationMs, opts = {}) {
  const x = Number(dx), y = Number(dy);
  const duration = Number(durationMs);
  if (!Number.isFinite(x) || !Number.isFinite(y) ||
      !Number.isFinite(duration) || duration < 0) return null;
  // v3.10.479: same 1.2 dominance as the drag-follow (and
  // sheet/edge drags).  At 1.5 a diagonal drag could arm
  // the Good/Again stamp (80px across, 60px down) yet
  // classify as nothing on release — the badge promised a
  // grade the release refused.
  if (Math.abs(x) <= Math.abs(y) * 1.2) return null;
  const direction = x > 0 ? "swipe-right" : "swipe-left";
  if (Math.abs(x) >= swipeThreshold(opts && opts.width)) {
    return direction;
  }
  // Flick: short but fast, and the recent velocity must agree
  // with the travel direction (a drag back toward centre at
  // release is a change of mind, not a grade).  v3.10.384:
  // the 350ms cap only bounds the average-velocity fallback;
  // a measured recent velocity grades however long the press
  // was held before the flick (hold, then flick is a flick).
  // v3.10.479: a reported velocity of exactly 0 is a
  // measurement (finger held still before release), not
  // "unmeasured" — treating it as unmeasured fell back to
  // the whole-press average, so flick-pause-release inside
  // 350ms still graded as a flick.  Only an absent/null/
  // junk velocityX uses the average fallback.
  const reported = opts && opts.velocityX !== undefined &&
    opts.velocityX !== null ? Number(opts.velocityX) : NaN;
  const measured = Number.isFinite(reported);
  const velocity = measured
    ? reported : (duration > 0 ? x / duration : 0);
  if (Math.abs(x) >= SWIPE_FLICK_MIN_PX &&
      (measured || duration <= 350) &&
      Math.sign(velocity) === Math.sign(x) &&
      Math.abs(velocity) >= SWIPE_FLICK_MIN_VELOCITY) {
    return direction;
  }
  return null;
}
// Drag-follow geometry for the revealed card: an 8px dead zone
// (taps stay perfectly still), 1:1 tracking up to the bar,
// rubber-band resistance past it, and a hard cap so the card
// never leaves the column.  Returns null while the movement
// is still a scroll/tap, so the card does not move at all.
// v3.10.384 (measured v113): the dead zone is subtracted from
// the visual offset — the card used to jump 0 -> 8px the frame
// the drag locked (and 8 -> 0 -> -8 back through centre), so
// it never truly followed the finger.  Past the bar the old
// linear 0.35 factor kinked the derivative 1 -> 0.35 in one
// frame; the asymptotic band below starts at derivative 1 and
// eases toward the cap, iOS rubber-band style.  Armed/progress
// stay keyed to the raw travel, so the grade bar is unchanged.
const SWIPE_DEAD_ZONE_PX = 8;
function swipeDragOffset(dx, dy, cardWidth) {
  const x = Number(dx), y = Number(dy);
  if (!Number.isFinite(x) || !Number.isFinite(y)) return null;
  if (Math.abs(x) < SWIPE_DEAD_ZONE_PX ||
      Math.abs(x) <= Math.abs(y) * 1.2) {
    return null;
  }
  const width = Number(cardWidth);
  const threshold = swipeThreshold(cardWidth);
  const cap = Number.isFinite(width) && width > 0
    ? Math.min(180, width * 0.42) : 140;
  const follow = Math.abs(x) - SWIPE_DEAD_ZONE_PX;
  const bar = threshold - SWIPE_DEAD_ZONE_PX;
  const past = follow - bar;
  const room = Math.max(1, cap - bar);
  const travelled = past <= 0 ? follow
    : bar + past / (1 + past / room);
  const offset = Math.sign(x) * Math.min(cap, travelled);
  return { x: offset,
           rotation: Math.max(-3, Math.min(3,
             offset / (Number.isFinite(width) && width > 0
               ? width : 360) * 4)),
           progress: Math.min(1, follow / bar),
           armed: Math.abs(x) >= threshold,
           direction: x > 0 ? "right" : "left" };
}
// v3.10.384 release velocity from finger samples [{pos, at}]:
// the last ~90ms, anchored on the earliest sample at least
// 40ms old when one exists (a bare 100ms average diluted a
// fast flick after a slow start; a bare last-two-samples
// quotient spikes on 60Hz jitter).  No sample inside the
// window means the finger was held still: velocity 0, so a
// pause-then-release never flicks.  Junk settles to 0.
function gestureVelocity(samples, now, endPos) {
  const t = Number(now), end = Number(endPos);
  if (!Number.isFinite(t) || !Number.isFinite(end) ||
      !Array.isArray(samples)) return 0;
  const recent = samples.filter((sample) => sample &&
    Number.isFinite(Number(sample.pos)) &&
    Number.isFinite(Number(sample.at)) &&
    t - Number(sample.at) <= 90 &&
    t - Number(sample.at) >= 0);
  if (!recent.length) return 0;
  // Anchor on the newest sample that is still >=40ms old:
  // span lands in 40-90ms however the moves were spaced.
  let first = recent[recent.length - 1];
  for (const sample of recent) {
    if (t - Number(sample.at) >= 40) first = sample;
    else break;
  }
  const dt = t - Number(first.at);
  if (dt < 8) return 0;
  return (end - Number(first.pos)) / dt;
}
// v3.10.454: only the primary contact starts a gesture —
// touch, pen tip or left mouse button.  The surfaces used
// to disagree: the card only excluded right/middle mouse
// (a pen barrel/eraser swipe could grade), the sheet never
// checked isPrimary (a second finger alone could drag it
// while the first was busy elsewhere), and the photo
// canvas checked nothing (right-click drew).  Chorded
// buttons (buttons beyond the primary bit) never start,
// and a move that no longer reports exactly the primary
// button held means the release was missed or a chord
// landed — cancel instead of grading/closing/drawing.
function primaryGesturePointer(e) {
  if (!e || e.isPrimary === false) return false;
  const button = Number(e.button);
  if (Number.isFinite(button) && button !== 0) return false;
  const buttons = Number(e.buttons);
  if (Number.isFinite(buttons) && buttons !== 0 &&
      buttons !== 1) return false;
  return true;
}
function gesturePointerHeld(e) {
  if (!e) return false;
  const buttons = Number(e.buttons);
  // Older engines may omit buttons on move; the pointerId
  // match already happened, so only a reported mask that
  // is not exactly the primary button cancels.
  return !Number.isFinite(buttons) || buttons === 1;
}

/* ---- v3.8.2: adaptive card typography ----
   Long questions/answers step down through len-md/lg/xl
   instead of shouting at display size; short cards keep the
   editorial size.  The measure is visible text only: image
   syntax and fenced code (which has its own size/scroll) do
   not shrink the prose, link labels count but URLs do not,
   CJK glyphs weigh a full unit and Latin about half, and a
   long unbroken token (URL, identifier) or many short lines
   bump the tier even when the total is small. */
function cardTextTier(text, kind = "question") {
  const raw = String(text || "");
  let images = 0, hasCode = false;
  const visible = raw
    .replace(/```[\s\S]*?(?:```|$)|~~~[\s\S]*?(?:~~~|$)/g,
      () => { hasCode = true; return "\n"; })
    .replace(/!\[[^\]]*\]\([^)]*\)/g,
      () => { images++; return " "; })
    .replace(/\[([^\]]+)\]\([^)]*\)/g, "$1")
    .replace(/\{\{([^}]*)\}\}/g, "$1")
    .replace(/[*_`~#>]/g, "")
    .replace(/^\s*(?:[-+]|\d+[.)])\s+/gm, "");
  let units = 0, longest = 0, token = 0;
  for (const ch of visible) {
    const code = ch.codePointAt(0);
    const weight = ch === "\n" ? 0
      : /\s/.test(ch) ? 0.3
      : (code >= 0x2e80 || (code >= 0xff00 && code <= 0xff65))
        ? 1 : 0.55;
    units += weight;
    // Only non-CJK runs count as an unbroken token: CJK text
    // wraps between glyphs, a URL/identifier does not.
    if (/\s/.test(ch) || weight === 1) {
      longest = Math.max(longest, token);
      token = 0;
    } else token += weight;
  }
  longest = Math.max(longest, token);
  const lines = visible.split("\n")
    .filter((line) => line.trim()).length;
  const score = units + Math.max(0, lines - 1) * 6;
  const bars = kind === "answer" || kind === "hint"
    ? [36, 90, 200] : [28, 60, 120];
  let tier = score <= bars[0] ? 0
    : score <= bars[1] ? 1 : score <= bars[2] ? 2 : 3;
  if (lines > 12) tier = Math.max(tier, 3);
  else if (lines > 6) tier = Math.max(tier, 2);
  if (longest > 40) tier = Math.max(tier, 2);
  else if (longest > 24) tier = Math.max(tier, 1);
  return { tier,
           className: ["", "len-md", "len-lg", "len-xl"][tier],
           units: Math.round(units * 10) / 10,
           lines, longest: Math.round(longest * 10) / 10,
           images, hasCode };
}

// v3.10.421: big counts shrink to fit their column instead
// of spilling out of it.  Dashboard/stats numbers are
// nowrap tabular digits in half-width cells: five digits
// already overflow the stats cell at 320px, six overflow
// the dashboard.  Tier = effective digit width (letters
// and CJK units count ~0.6 digit), capped at 9; CSS
// steps the font down per tier on narrow screens only.
function numberTier(value) {
  let width = 0;
  for (const ch of String(value == null ? "" : value)) {
    if (/[0-9]/.test(ch)) width += 1;
    else if (!/\s/.test(ch)) width += 0.6;
  }
  return Math.min(9, Math.round(width));
}

// v3.10.394: which plain-words deck/folder line to show —
// empty guides the next step, nothing due says so, and
// "review 0" never appears.
function deckMetaKind(cards, due) {
  if (!(cards > 0)) return "empty";
  return due > 0 ? "due" : "none";
}
function deckSummary(deck, stats) {
  const cards = (deck && deck.cards) || [];
  // v3.8.5: one pass for due + mastery (was a due filter
  // plus a mastery pass, each re-hashing every card, on
  // every render's deck header).  Due counts duplicate ids
  // per occurrence; mastery dedupes — both as before.
  const todayKey = localDayKey();
  const counts = { unseen: 0, learning: 0, mastered: 0 };
  const seen = new Set();
  let due = 0;
  for (const card of cards) {
    const id = cardId(card);
    const rec = (stats || {})[id];
    if (!(rec && cleanBool(rec.suspended)) && isDueOn(rec, todayKey)) due++;
    if (seen.has(id)) continue;
    seen.add(id);
    counts[masteryBucket(rec)]++;
  }
  const total = counts.unseen + counts.learning + counts.mastered;
  const fractions = {};
  for (const bucket of MASTERY_BUCKETS) {
    fractions[bucket] = total ? counts[bucket] / total : 0;
  }
  return { name: (deck && deck.name) || "—",
           cards: cards.length, due,
           favorite: recordFavorite(deck),
           mastery: { total, unseen: counts.unseen,
             learning: counts.learning,
             mastered: counts.mastered, fractions,
             masteredFraction: fractions.mastered,
             progress: total
               ? (counts.mastered + 0.5 * counts.learning) / total
               : 0 } };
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

/* ---- v3.10.10: unified SVG icons (viewBox 24, stroke 1.9,
   round caps, currentColor) replacing colour-emoji icons.
   Decorative only: every host keeps its aria label. ---- */
const SVG_ICON_PATHS = {
  speaker: '<path d="M4 9.5v5h3.5L12 18.5v-13L7.5 9.5z"/><path d="M15 9.5a4 4 0 0 1 0 5M17.5 7a7.5 7.5 0 0 1 0 10"/>',
  speakerLow: '<path d="M4 9.5v5h3.5L12 18.5v-13L7.5 9.5z"/><path d="M15 9.5a4 4 0 0 1 0 5"/>',
  turtle: '<path d="M5 16.5a7 5.5 0 0 1 14 0z"/><path d="M12 11v5.5M7.5 13l3 3.5M16.5 13l-3 3.5"/><circle cx="20" cy="14.5" r="1.6"/><path d="M6 19.5h.01M17 19.5h.01"/>',
  bulb: '<path d="M12 3.8a6 6 0 0 1 3.4 10.9c-.8.7-1.4 1.4-1.4 2.3H10c0-.9-.6-1.6-1.4-2.3A6 6 0 0 1 12 3.8z"/><path d="M9.8 19.5h4.4M10.6 21.8h2.8"/>',
  book: '<path d="M12 6c-1.8-1.4-4-2-7.5-2v14c3.5 0 5.7.6 7.5 2 1.8-1.4 4-2 7.5-2V4C16 4 13.8 4.6 12 6z"/><path d="M12 6v14"/>',
  star: '<path d="M12 3.6l2.6 5.4 5.9.8-4.3 4.1 1 5.8L12 17l-5.2 2.7 1-5.8L3.5 9.8l5.9-.8z"/>',
  flame: '<path d="M12 3.5c.8 3.2-.6 4.8-2 6.4-1.2 1.4-2.5 2.9-2.5 5.1a4.5 4.5 0 0 0 9 0c0-1.6-.7-2.8-1.5-4-.6 1-1.3 1.7-2.3 2.2.6-3.2.2-6.7-.7-9.7z"/>',
  globe: '<circle cx="12" cy="12" r="8.5"/><path d="M3.5 12h17M12 3.5c2.4 2.4 3.6 5.2 3.6 8.5s-1.2 6.1-3.6 8.5c-2.4-2.4-3.6-5.2-3.6-8.5s1.2-6.1 3.6-8.5z"/>',
  target: '<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.4"/>',
  cards: '<rect x="7.5" y="4" width="12.5" height="15.5" rx="2.5"/><path d="M4 7v10.5A2.5 2.5 0 0 0 6.5 20H17"/>',
  moon: '<path d="M20 14.5A8.5 8.5 0 1 1 9.5 4a7 7 0 0 0 10.5 10.5z"/>',
  sprout: '<path d="M12 21v-8"/><path d="M12 13c0-3.5-2.6-5.5-6.5-5.5 0 4 2 6.5 6.5 5.5z"/><path d="M12 10.5c0-3.2 2.4-5 6-5 0 3.6-1.8 5.8-6 5z"/>',
  books: '<path d="M5 4.5A1.5 1.5 0 0 1 6.5 3H19v15H6.7A1.7 1.7 0 0 0 5 19.7z"/><path d="M5 18.5A1.5 1.5 0 0 1 6.5 17H19v3.5H6.5A1.5 1.5 0 0 1 5 19z"/>',
  trophy: '<path d="M7 4h10v5a5 5 0 0 1-10 0z"/><path d="M7 5.5H4.5a2.8 2.8 0 0 0 2.9 4.4M17 5.5h2.5a2.8 2.8 0 0 1-2.9 4.4"/><path d="M12 14v3.5M8.5 20.5h7M10 17.5h4l.7 3H9.3z"/>',
  crown: '<path d="M4 17.5L3 7l5.5 3.5L12 5l3.5 5.5L21 7l-1 10.5z"/><path d="M4.5 20.5h15"/>',
  brain: '<path d="M9.5 4.5A3.5 3.5 0 0 0 6 8a4 4 0 0 0-1.5 6.5A4 4 0 0 0 8 19.5c.9 0 1.5-.5 1.5-1.5V6c0-.8.3-1.3 1-1.5z"/><path d="M14.5 4.5A3.5 3.5 0 0 1 18 8a4 4 0 0 1 1.5 6.5A4 4 0 0 1 16 19.5c-.9 0-1.5-.5-1.5-1.5V6c0-.8-.3-1.3-1-1.5z"/>',
  gem: '<path d="M7 4h10l3.5 5L12 20.5 3.5 9z"/><path d="M3.5 9h17M12 20.5L8.5 9 12 4l3.5 5z"/>',
  cap: '<path d="M2.5 9.5L12 5l9.5 4.5L12 14z"/><path d="M6.5 11.5V16c0 1.4 2.5 2.5 5.5 2.5s5.5-1.1 5.5-2.5v-4.5"/><path d="M21.5 9.5V15"/>',
  bolt: '<path d="M13 2.8L4.8 13.5H11L9.8 21.2l8.4-10.7H12z"/>',
  rocket: '<path d="M12 3c3 2 4.5 5.6 4.5 9.5l-4.5 4.5-4.5-4.5C7.5 8.6 9 5 12 3z"/><circle cx="12" cy="9" r="1.8"/><path d="M7.5 13.5L4.5 17l3.2-.6M16.5 13.5l3 3.5-3.2-.6M10.5 19c.4 1 .9 1.7 1.5 2.2.6-.5 1.1-1.2 1.5-2.2"/>',
  folder: '<path d="M3 18.5V6.5A1.5 1.5 0 0 1 4.5 5H9l2.5 3H19.5A1.5 1.5 0 0 1 21 9.5v9A1.5 1.5 0 0 1 19.5 20h-15A1.5 1.5 0 0 1 3 18.5z"/>',
  pencil: '<path d="M4 20l1-4L16.5 4.5a2.1 2.1 0 0 1 3 3L8 19z"/><path d="M14.5 6.5l3 3"/>',
  headphones: '<path d="M4 15v-2a8 8 0 0 1 16 0v2"/><rect x="3" y="14" width="4" height="6" rx="1.5"/><rect x="17" y="14" width="4" height="6" rx="1.5"/>',
  search: '<circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5L21 21"/>',
  chart: '<path d="M4 20V10M10 20V4M16 20v-8M21 20H3"/>',
  check: '<path d="M4 12.5l5 5L20 6.5"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2.8v2.4M12 18.8v2.4M2.8 12h2.4M18.8 12h2.4M5.5 5.5l1.7 1.7M16.8 16.8l1.7 1.7M18.5 5.5l-1.7 1.7M7.2 16.8l-1.7 1.7"/>',
  arrowRight: '<path d="M4 12h15M13.5 5.5L20 12l-6.5 6.5"/>',
  arrowLeft: '<path d="M20 12H5M10.5 5.5L4 12l6.5 6.5"/>',
  chevronRight: '<path d="M9 5l7 7-7 7"/>',
  chevronDown: '<path d="M5 9l7 7 7-7"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  dots: '<circle cx="5" cy="12" r="1.4"/><circle cx="12" cy="12" r="1.4"/><circle cx="19" cy="12" r="1.4"/>',
  x: '<path d="M6 6l12 12M18 6L6 18"/>',
};
function svgIcon(name, cls) {
  const paths = SVG_ICON_PATHS[name];
  if (!paths) return "";
  return '<svg class="svg-icon' + (cls ? " " + cls : "") +
    '" viewBox="0 0 24 24" fill="none" stroke="currentColor" ' +
    'stroke-width="1.9" stroke-linecap="round" ' +
    'stroke-linejoin="round" aria-hidden="true" ' +
    'focusable="false">' + paths + "</svg>";
}
const BADGE_ICON_NAMES = {
  first_steps: "sprout", answers_100: "books",
  answers_500: "target", answers_1000: "trophy",
  streak_3: "flame", streak_7: "star", streak_30: "crown",
  mastered_10: "brain", mastered_50: "gem",
  mastered_100: "cap", match_60: "bolt", match_30: "rocket",
};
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
                           today = new Date(), precomputed) {
  stats = stats || {}; daily = daily || {};
  // v3.10.384: renderStats already scanned every card for
  // the summary; its right+wrong and mastered count are
  // exactly this scan's inputs.
  let cardAnswers = 0, mastered = 0;
  if (precomputed) {
    cardAnswers = precomputed.cardAnswers;
    mastered = precomputed.mastered;
  } else {
    const seen = new Set();
    for (const card of cards || []) {
      const id = cardId(card);
      if (seen.has(id)) continue;
      seen.add(id);
      const rec = stats[id] || {};
      cardAnswers += safeNum(rec.right) + safeNum(rec.wrong);
      if (masteryBucket(stats[id]) === "mastered") mastered++;
    }
  }
  // v3.6.2: junk date keys cannot unlock answer badges.
  // v3.10.463: future-dated entries have not happened
  // yet either (1000 future reviews unlocked every
  // answer badge while the total read 0).
  // v3.10.489: two spellings of one day are one day —
  // summing raw keys counted "2026-12-31" plus
  // "20261231" twice (600 reviews unlocked the
  // 1,000-answer badge) while the cleaned total
  // beside it read 600.  Count the cleaned map.
  const cleanedDaily = cleanDaily(daily);
  let dailyAnswers = 0;
  const todayKey = localDayKey(today);
  for (const day of Object.keys(cleanedDaily)) {
    if (day > todayKey) continue;
    dailyAnswers += cleanedDaily[day].reviewed;
  }
  const answers = Math.max(cardAnswers, dailyAnswers);
  const streak = Math.max(
    longestStreakDays(cleanedDaily, today),
    streakDays(cleanedDaily, today));
  // v3.10.489: heal the match best like desktop
  // _safe_float — full-width "２５" unlocked on
  // desktop only, while "0x10" / [25] unlocked here
  // only (Number() accepts both, float() neither).
  const bestNum = typeof matchBestSeconds === "boolean"
    ? NaN : parsePyNumber(matchBestSeconds);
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
    // v3.10.434: collapse whitespace like desktop
    // _single_line — a stored double-space name looked
    // identical yet slipped past the duplicate check.
    // v3.10.485: count characters, not UTF-16 units —
    // slice(0, 60) cut a 40-emoji name to 30 emoji and
    // could split an emoji at the limit, leaving a lone
    // surrogate; desktop counts code points.
    const name = [...displaySafe(String(entry.name || ""))
        .replace(/\s+/g, " ").trim()].slice(0, 60).join("")
        || "Folder";
    let id = displaySafe(String(entry.id || ""))
      .trim().slice(0, 64);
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
  // A bare string is ONE deck key, never split into characters.
  const decks = [];
  for (const key of typeof deckKeys === "string"
       ? [deckKeys] : deckKeys || []) {
    const k = String(key || "").trim();
    if (k && !decks.includes(k)) decks.push(k);
  }
  // v3.7.6 (mirrors flashdrill.create_folder): at the limit
  // (MAX_FOLDERS folders, or more than MAX_FOLDER_DECKS decks
  // for the new one) report failure as folder: null with the
  // list unchanged — never append/truncate and let the
  // overflow silently vanish on the next cleanFolders.
  // Callers must check for null and tell the user.
  if (cleaned.length >= MAX_FOLDERS ||
      decks.length > MAX_FOLDER_DECKS) {
    return { folders: cleaned, folder: null };
  }
  const used = new Set(cleaned.map((f) => f.id));
  let n = 1;
  while (used.has("folder-" + n)) n++;
  const folder = { id: "folder-" + n,
    name: [...displaySafe(String(name || ""))
      .replace(/\s+/g, " ").trim()].slice(0, 60).join("")
      || "Folder",
    decks };
  return { folders: cleaned.concat([folder]), folder };
}
// v3.10.402 (mirrors flashdrill.folder_name_problem): blank
// names used to silently become 資料夾/Folder and duplicates
// were allowed — same-named folders look identical in the
// list and backup-merge folds them into one.  Same rules as
// deck names; callers explain in plain words.
function folderNameProblem(folders, name, excludeId) {
  const next = displaySafe(String(name || ""))
    .replace(/\s+/g, " ").trim();
  if (!next) return "blank";
  // v3.10.434: over 60 chars used to be silently cut on
  // save; refuse and explain (desktop mirror).
  if ([...next].length > 60) return "too_long";
  return cleanFolders(folders).some((f) =>
    f.id !== excludeId &&
    deckNameKey(f.name) === deckNameKey(next))
    ? "duplicate" : null;
}
function renameFolder(folders, folderId, name) {
  const cleaned = cleanFolders(folders);
  for (const folder of cleaned) {
    if (folder.id === folderId) {
      folder.name = [...displaySafe(String(name || ""))
        .replace(/\s+/g, " ").trim()].slice(0, 60).join("") ||
        folder.name;
    }
  }
  return cleaned;
}
function deleteFolder(folders, folderId) {
  return cleanFolders(folders).filter((f) => f.id !== folderId);
}
// v3.10.250: deck rename/delete (mobile).  Rename keeps the
// deck id, so folder membership, covers and progress (keyed
// by card id) all follow; a blank or duplicate name is
// refused instead of silently merging two decks' identity.
function renameDeck(decks, deckId, name) {
  const cleaned = cleanDecks(decks);
  const next = displaySafe(String(name || ""))
    .replace(/\s+/g, " ").trim();
  const deck = cleaned.find((d) => d.id === deckId);
  if (!deck || !next) return { decks: cleaned, renamed: false };
  // v3.10.465: over 80 chars used to be silently cut, so
  // the deck appeared under a name never typed (folder
  // names got this in v3.10.434); refuse and explain.
  if ([...next].length > 80) {
    return { decks: cleaned, renamed: false, tooLong: true };
  }
  if (cleaned.some((d) => d !== deck &&
      deckNameKey(d.name) === deckNameKey(next))) {
    return { decks: cleaned, renamed: false, duplicate: true };
  }
  deck.name = next;
  return { decks: cleaned, renamed: true, name: next };
}
// v3.10.401: a brand-new user only had the sample deck and
// no way to make their own — their first cards landed inside
// the sample deck (desktop already separates own cards from
// the built-in examples).  Create an empty deck with the
// same name rules as rename (blank/duplicate refused).
function createDeck(decks, name) {
  const cleaned = cleanDecks(decks);
  const next = displaySafe(String(name || ""))
    .replace(/\s+/g, " ").trim();
  if (!next) return { decks: cleaned, created: false };
  if ([...next].length > 80) {
    return { decks: cleaned, created: false, tooLong: true };
  }
  if (cleaned.some((d) =>
      deckNameKey(d.name) === deckNameKey(next))) {
    return { decks: cleaned, created: false, duplicate: true };
  }
  cleaned.push({ id: null, name: next, favorite: false,
                 cards: [] });
  return { decks: cleanDecks(cleaned), created: true,
           name: next, index: cleaned.length - 1 };
}
// v3.10.401: untouched first run = only the sample deck,
// its original cards, and no study records yet.  Anything
// else (own deck, edited sample, any progress) is not a
// first run, so the guide never nags an existing user.
let sampleCardsCache = null;
function isFirstRunSample(state) {
  if (!state || !Array.isArray(state.decks) ||
      state.decks.length !== 1) return false;
  const deck = state.decks[0];
  if (!deck || (deck.name !== "範例牌組" &&
      deck.name !== "Sample deck")) return false;
  if (state.stats && Object.keys(state.stats).length) {
    return false;
  }
  if (state.daily && Object.keys(state.daily).length) {
    return false;
  }
  if (!sampleCardsCache) {
    sampleCardsCache = parseDeck(SAMPLE_DECK);
  }
  const cards = Array.isArray(deck.cards) ? deck.cards : [];
  // v3.10.445: compare the whole card, not just the
  // question — editing only an answer/hint/tag used to
  // keep the guide nagging an already-engaged user.
  return cards.length === sampleCardsCache.length &&
    cards.every((c, i) => {
      const want = sampleCardsCache[i];
      if (!c || c.q !== want.q || c.a !== want.a ||
          (c.hint || "") !== (want.hint || "") ||
          !!c.cloze !== !!want.cloze) return false;
      const tags = Array.isArray(c.tags) ? c.tags : [];
      return tags.length === want.tags.length &&
        tags.every((tag, j) => tag === want.tags[j]);
    });
}
// v3.10.251: deleting a deck removes it from folders and
// drops its cover, but learning-progress records stay (keyed
// by card id) so re-importing the same cards restores the
// schedule — same promise as deleting one card.  The last
// deck is never deleted: the app always has a deck.
function deleteDeck(decks, folders, covers, deckId) {
  const cleaned = cleanDecks(decks);
  const at = cleaned.findIndex((d) => d.id === deckId);
  if (at < 0 || cleaned.length <= 1) {
    return { decks: cleaned, folders: cleanFolders(folders),
             covers: cleanDeckCovers(covers), deleted: null };
  }
  const [deleted] = cleaned.splice(at, 1);
  const nextFolders = cleanFolders(folders).map((f) => ({
    ...f, decks: f.decks.filter((id) => id !== deckId) }));
  const nextCovers = cleanDeckCovers(covers);
  delete nextCovers[deckId];
  return { decks: cleaned, folders: nextFolders,
           covers: nextCovers, deleted, index: at };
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
// v3.10.448: an empty folder practice has two causes with
// different next steps — no member decks at all (add decks)
// vs member decks that hold no cards yet (add cards).  The
// old toast always said "no decks", sending users to edit
// membership when the decks were already there.
function folderEmptyKind(folder, decks) {
  const keys = new Set((decks || [])
    .filter((d) => d && d.key != null)
    .map((d) => String(d.key)));
  const members = (Array.isArray(folder && folder.decks)
    ? folder.decks : []).filter((k) => keys.has(String(k)));
  if (!members.length) return "noDecks";
  return folderCards(folder, decks).length ? null : "noCards";
}
// v3.10.448: today's picks empty on an empty deck is not a
// rest day — there is nothing to rest from; the next step
// is adding cards.  With cards present it really is rest.
function todayEmptyKind(cardCount, recTotal) {
  if (recTotal) return null;
  return cardCount ? "rest" : "deck";
}
// v3.10.449: a toast with a button (Undo delete, Update
// now) must not be erased by the next plain toast -- the
// plain one waits until the button toast expires or is
// tapped.  A newer button toast still wins (the latest
// undo is the one that matters).
function toastShouldQueue(showingAction, newAction) {
  return Boolean(showingAction && !newAction);
}
// Reading time grows with length (plain guidance can be
// long); an explicit hold (Undo: 8s) always wins.
function toastHoldMs(msg, holdMs) {
  if (holdMs) return holdMs;
  return Math.min(10000,
    2600 + String(msg == null ? "" : msg).length * 70);
}
function folderSummary(folder, decks, stats, deckIndex) {
  const keys = (Array.isArray(folder && folder.decks)
    ? folder.decks : []).map(String);
  const index = deckIndex || new Map((decks || [])
    .filter((d) => d && d.key != null)
    .map((d) => [String(d.key), d]));
  // v3.8.5: count in place over the member decks (deduped
  // by card id, folder order) instead of materialising the
  // merged 20,000-card array plus due/mastery passes for
  // every folder on every folder-sheet open.
  const todayKey = localDayKey();
  const counts = { unseen: 0, learning: 0, mastered: 0 };
  const seen = new Set();
  let due = 0, present = 0;
  for (const key of keys) {
    const deck = index.get(key);
    if (!deck) continue;
    present++;
    for (const card of deck.cards || []) {
      const id = cardId(card);
      if (seen.has(id)) continue;
      seen.add(id);
      const rec = (stats || {})[id];
      if (!(rec && cleanBool(rec.suspended)) && isDueOn(rec, todayKey)) due++;
      counts[masteryBucket(rec)]++;
    }
  }
  const total = seen.size;
  const fractions = {};
  for (const bucket of MASTERY_BUCKETS) {
    fractions[bucket] = total ? counts[bucket] / total : 0;
  }
  return { id: (folder && folder.id) || "",
           name: (folder && folder.name) || "Folder",
           deckCount: present,
           missing: keys.length - present,
           cards: total, due,
           mastery: { total, unseen: counts.unseen,
             learning: counts.learning,
             mastered: counts.mastered, fractions,
             masteredFraction: fractions.mastered,
             progress: total
               ? (counts.mastered + 0.5 * counts.learning) / total
               : 0 } };
}
function folderSummaries(folders, decks, stats) {
  const index = new Map((decks || [])
    .filter((d) => d && d.key != null)
    .map((d) => [String(d.key), d]));
  return cleanFolders(folders).map(
    (folder) => folderSummary(folder, decks, stats, index));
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
// v3.10.384: trailing inline #tags from the question's
// first line only (mirrors desktop _import_question):
// "#tag question" and "apple #fruit red" stay literal,
// purely numeric #123 stays text, Chinese tags harvest.
// Mobile used to harvest every #tag anywhere.
function importQuestion(question) {
  const lines = question.split("\n");
  let first = lines[0].replace(/\s+$/, "");
  const tags = [];
  for (;;) {
    const match = /\s#([\p{L}\p{N}][\p{L}\p{N}_\-/]*)\s*$/u.exec(first);
    if (!match || !/[\p{L}_]/u.test(match[1]) ||
        !first.slice(0, match.index).trim()) break;
    tags.push(match[1].toLowerCase());
    first = first.slice(0, match.index).replace(/\s+$/, "");
  }
  const cleaned = [first, ...lines.slice(1)].join("\n").trim();
  if (!cleaned) return [question.trim(), []];
  return [cleaned, tags.reverse()];
}
const IMPORT_MAX_CARDS = 10000;
function capImport(cards, warnings) {
  if (cards.length > IMPORT_MAX_CARDS) {
    warnings.push(`truncated: kept first ${IMPORT_MAX_CARDS} cards`);
    cards = cards.slice(0, IMPORT_MAX_CARDS);
  }
  if (warnings.length > 100) {
    const extra = warnings.length - 100;
    warnings = warnings.slice(0, 100);
    warnings.push(`...and ${extra} more warnings`);
  }
  return { cards, warnings };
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
    .map((c) => cardQuestionKey(c)).filter(Boolean));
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
    const [cleanedQ, inlineTags] = importQuestion(question);
    question = cleanedQ;
    if (!question) {
      warnings.push(`card ${number}: skipped (empty term)`);
      return;
    }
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
  return capImport(cards, warnings);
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
  if (lines.length === 1 && lines[0].includes(";")) {
    // Quizlet semicolon export is one line; detect before
    // the tabbed-line newline claim (v3.10.384, desktop).
    const segments = lines[0].split(";").filter((x) => x.trim());
    if (segments.length >= 2 &&
        segments.every((x) => x.includes("\t"))) {
      return { term: "tab", card: ";" };
    }
    if (segments.length >= 2 &&
        segments.every((x) => x.includes(","))) {
      return { term: "comma", card: ";" };
    }
  }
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
function dailyGoalValue(value, sentinel = 999) {
  // v3.10.487: mirror of _daily_goal_value — numbers
  // truncate; text must be a plain integer spelling
  // (full-width digits and 3_0 included).  parseInt
  // split the platforms: "３０" read 20 here and 30 on
  // desktop, "30abc" read 30 here and 20 on desktop.
  if (typeof value === "boolean") return value ? 1 : 0;
  if (typeof value === "number") {
    return Number.isFinite(value) ? Math.trunc(value) : null;
  }
  if (typeof value !== "string") return null;
  const text = value.trim().replace(/\p{Nd}/gu,
    (ch) => ch.normalize("NFKC"));
  if (!/^[+-]?\d(_?\d)*$/.test(text)) return null;
  const digits = text.replace(/^[+-]/, "").replace(/_/g, "")
    .replace(/^0+/, "");
  if (digits.length > String(sentinel).length)
    return text.startsWith("-") ? -sentinel : sentinel;
  return parseInt(text.replace(/_/g, ""), 10);
}
function cleanDailyGoal(value) {
  const goal = dailyGoalValue(value);
  return goal === null ? DEFAULT_DAILY_GOAL
    : Math.max(1, Math.min(500, goal));
}
function dailyGoalSettingOk(value) {
  // Mirror of daily_goal_setting_ok: a backup goal worth
  // adopting — plain integer spelling or finite number;
  // "30.5"/"1e2"/junk keep the local goal.
  return typeof value !== "boolean" &&
    dailyGoalValue(value) !== null;
}
function goalInputProblem(value) {
  // v3.10.404: mirror of daily_goal_input_problem — typed
  // input must not silently become 20/clamped on save.
  // v3.10.432: shares typedIntProblem, so a leading zero
  // ("020") is invalid here like desktop, not accepted.
  return typedIntProblem(value, 1, 500);
}

// v3.10.464: the goal sheet applies only fields the user
// changed, like the plan sheet.  Before, an untouched goal
// with a newer goal from another tab closed the sheet and
// silently dropped a scheduler change made in it, while an
// untouched scheduler/retention reverted the other tab's
// newer pick — and saving untouched rounded a stored
// 90.5% retention to the 91% the box displays.
function goalSheetMerge(base, draft, current) {
  const b = base || {}, d = draft || {}, c = current || {};
  return {
    dailyGoal: d.dailyGoal !== b.dailyGoal
      ? cleanDailyGoal(d.dailyGoal)
      : cleanDailyGoal(c.dailyGoal),
    schedulerAlgorithm: d.schedulerAlgorithm !== b.schedulerAlgorithm
      ? cleanSchedulerAlgorithm(d.schedulerAlgorithm)
      : cleanSchedulerAlgorithm(c.schedulerAlgorithm),
    fsrsRetention: d.retentionPercent !== b.retentionPercent
      ? cleanRetention(Number(d.retentionPercent) / 100)
      : cleanRetention(c.fsrsRetention),
  };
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
function dueForecast(cards, stats, days = 14, today = new Date()) {
  // v3.10.37: cards coming due over the next `days` days,
  // mirrors flashdrill.due_forecast.  Day 0 folds in overdue;
  // new cards (no due) and junk due values are excluded.
  days = Math.max(1, Math.min(60, Math.floor(days) || 14));
  const keys = [], counts = new Array(days).fill(0);
  for (let i = 0; i < days; i++) {
    const day = new Date(today);
    day.setDate(day.getDate() + i);
    keys.push(localDayKey(day));
  }
  const seen = new Set();
  for (const c of cards || []) {
    const id = cardId(c);
    if (seen.has(id)) continue;
    seen.add(id);
    if ((stats || {})[id] && cleanBool(stats[id].suspended)) continue;
    const due = dueDayKey((stats || {})[id]);
    if (!due) continue;
    let offset = keys.indexOf(due);
    if (offset < 0 && due < keys[0]) offset = 0;
    if (offset >= 0) counts[offset]++;
  }
  return keys.map((date, i) => {
    const day = new Date(today);
    day.setDate(day.getDate() + i);
    return { date, weekday: (day.getDay() + 6) % 7,
             due: counts[i], isToday: i === 0 };
  });
}
function statsChartState(week, forecast) {
  // v3.10.413: mirror of stats_chart_state — an all-zero
  // chart must explain itself instead of looking broken.
  const total = (rows, key) => (rows || []).reduce(
    (n, row) => n + (row && typeof row === "object"
      ? Math.max(0, safeNum(row[key])) : 0), 0);
  const weekTotal = total(week, "reviewed");
  const forecastTotal = total(forecast, "due");
  return { weekTotal, forecastTotal,
           weekEmpty: weekTotal === 0,
           forecastEmpty: forecastTotal === 0 };
}
function accuracyPercent(right, wrong) {
  // v3.10.431 mirror of flashdrill.accuracy_percent: mixed
  // results clamp to 1-99 so 199/200 never reads 100% and
  // 1/1000 never reads 0%; no answers is null (a dash).
  right = safeNum(right); wrong = safeNum(wrong);
  if (!(right + wrong)) return null;
  if (!wrong) return 100;
  if (!right) return 0;
  return Math.max(1, Math.min(99,
    Math.round(100 * right / (right + wrong))));
}
function statsSummary(cards, stats, daily, goal, today = new Date()) {
  // Dedicated Statistics page numbers (v3.5.1), mirrors desktop
  // flashdrill.statistics_page_data.
  stats = stats || {}; daily = daily || {};
  // v3.6.1: duplicate card ids count once (folder decks).
  // v3.8.5: right/wrong/due/total in that same single pass
  // (was a unique Map plus three more full passes).
  const seen = new Set();
  const todayKey = localDayKey(today);
  let right = 0, wrong = 0, due = 0, totalCards = 0, unseenCards = 0;
  let masteredCards = 0;
  // v3.10.384: forecast buckets fill in this same pass —
  // dueForecast() re-scanned all cards (~14ms at 20,000)
  // every stats render, on top of this loop and badges.
  const forecastKeys = [], forecastCounts = new Array(14).fill(0);
  for (let i = 0; i < 14; i++) {
    const day = new Date(today);
    day.setDate(day.getDate() + i);
    forecastKeys.push(localDayKey(day));
  }
  for (const c of cards || []) {
    const id = cardId(c);
    if (seen.has(id)) continue;
    seen.add(id);
    totalCards++;
    const rec = stats[id] || {};
    right += safeNum(rec.right);
    wrong += safeNum(rec.wrong);
    if (!safeNum(rec.right) && !safeNum(rec.wrong)) unseenCards++;
    if (masteryBucket(stats[id]) === "mastered") masteredCards++;
    if (cleanBool(rec.suspended)) continue;
    const dueKey = dueDayKey(stats[id]);
    if (dueKey === null || dueKey <= todayKey) due++;
    if (dueKey) {
      let offset = forecastKeys.indexOf(dueKey);
      if (offset < 0 && dueKey < forecastKeys[0]) offset = 0;
      if (offset >= 0) forecastCounts[offset]++;
    }
  }
  const forecast = forecastKeys.map((date, i) => {
    const day = new Date(today);
    day.setDate(day.getDate() + i);
    return { date, weekday: (day.getDay() + 6) % 7,
             due: forecastCounts[i], isToday: i === 0 };
  });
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
  // v3.10.489: count the cleaned daily map — a compact
  // ("20261231") or datetime day key sorted after the
  // ISO today string and dropped out of the total,
  // while badges counted it (twice when both spellings
  // of one day were stored).
  const cleanedDaily = cleanDaily(daily);
  const totalReviewed = Object.keys(cleanedDaily).reduce(
    (n, day) => n + (day <= todayKey
      ? cleanedDaily[day].reviewed : 0), 0);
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
    totalReviewed,
    totalCards,
    accuracy: (right + wrong) ? right / (right + wrong) : 0,
    accuracyPercent: accuracyPercent(right, wrong),
    // v3.10.431: imported progress can carry answers with
    // no daily entries; that is history, not an empty page.
    hasHistory: totalReviewed > 0 || (right + wrong) > 0,
    right, wrong, due, masteredCards, unseenCards,
    heatmap: heatmapData(daily, 12, today), week,
    forecast,
  };
}
function normalizeQuestion(text) {
  // Desktop parity: occlusions and images are not question
  // identity — two photo cards differing only in occlusion
  // label/rect, or a parenthesised filename, are duplicates
  // on desktop but were distinct here (the cloze unwrap
  // turned {{occ:...:lab}} into "occ ... lab" key text).
  return normalizeChoice(unwrapCloze(
    stripOcclusions(stripImages(String(text || "")))));
}
function duplicateQuestions(cards) {
  const groups = new Map();
  for (const card of cards || []) {
    const key = cardQuestionKey(card);
    if (!key) continue;
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(card);
  }
  return [...groups.values()].filter((g) => g.length > 1);
}
function removeCardOccurrences(cards, selected) {
  // Identical q+a cards share one cardId, so an id-set
  // filter deleted every copy when one was selected.
  // v3.10.64: remove the exact selected objects first
  // (duplicates can differ in tags/hint — selecting the
  // second copy must not delete the first); any selected
  // card not present by identity falls back to removing
  // that many occurrences per id.
  const list = cards || [];
  const dropId = new Map();
  const dropRef = new Map();
  for (const card of selected || []) {
    const id = cardId(card);
    dropId.set(id, (dropId.get(id) || 0) + 1);
    dropRef.set(card, (dropRef.get(card) || 0) + 1);
  }
  const marked = new Set();
  list.forEach((card, i) => {
    const n = dropRef.get(card) || 0;
    if (!n) return;
    dropRef.set(card, n - 1);
    dropId.set(cardId(card), dropId.get(cardId(card)) - 1);
    marked.add(i);
  });
  return list.filter((card, i) => {
    if (marked.has(i)) return false;
    const id = cardId(card);
    const n = dropId.get(id) || 0;
    if (!n) return true;
    dropId.set(id, n - 1);
    return false;
  });
}
function cardAccuracy(rec) {
  if (!rec || typeof rec !== "object") return null;
  // v3.10.398: right was healed twice per card in the
  // browser accuracy sort (20,000 cards per keystroke).
  const right = safeNum(rec.right);
  const total = right + safeNum(rec.wrong);
  return total ? right / total : null;
}
function sortCards(cards, stats, sort = "added", limit) {
  // v3.7.9: keys are computed once per card, never inside the
  // comparator — normalizeQuestion/cardId per comparison made
  // a 5000-card question sort take ~140ms.  Order (including
  // stable ties) is unchanged.  v3.8.5: an optional limit
  // keeps a bounded heap (the browser shows 100 rows), and
  // the question key is cached per card.
  const list = cards || [];
  const cap = Number.isFinite(limit) && limit > 0
    ? Math.floor(limit) : Infinity;
  if (sort !== "question" && sort !== "accuracy" &&
      sort !== "due") {
    // added: newest first — a reverse, never a sort.
    const out = [];
    for (let i = list.length - 1;
         i >= 0 && out.length < cap; i--) {
      out.push(list[i]);
    }
    return out;
  }
  const keyOf = sort === "question"
    ? (c) => cardQuestionKey(c)
    : sort === "accuracy"
      ? (c) => cardAccuracy((stats || {})[cardId(c)])
      // v3.10.384: parsed day, not the raw spelling — a due
      // stored as "20261228" / a datetime sorted by its
      // spelling, not its date (desktop v3.8.4).  New/junk
      // due sorts first, as on desktop.
      : (c) => dueDayKey((stats || {})[cardId(c)]) || "";
  const indexed = list.map((c, i) => [i, c, keyOf(c)]);
  const cmp = sort === "question"
    // v3.10.384: codepoint order like desktop sort_cards,
    // not locale collation — localeCompare filed Ära/éclair
    // under a/e on the phone while desktop puts them after
    // z, so the same deck browsed in different order.
    ? (a, b) => (a[2] < b[2] ? -1 : a[2] > b[2] ? 1 : 0) ||
        a[0] - b[0]
    : sort === "accuracy"
      ? (a, b) => {
          if (a[2] === null && b[2] === null) return a[0] - b[0];
          if (a[2] === null) return 1;
          if (b[2] === null) return -1;
          return a[2] - b[2] || a[0] - b[0];
        }
      : (a, b) => {
          if (!a[2] && !b[2]) return a[0] - b[0];
          if (!a[2]) return -1;
          if (!b[2]) return 1;
          return a[2].localeCompare(b[2]) || a[0] - b[0];
        };
  const picked = cap < indexed.length
    ? topK(indexed, cap, cmp)
    : indexed.sort(cmp);
  return picked.map(([, c]) => c);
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
const IMPORT_HEADERS = { question: "q", front: "q", q: "q", text: "q", "back extra": "a", "題目": "q",
  "問題": "q", word: "q", term: "q", vocabulary: "q", "單字": "q", "詞彙": "q",
  "正面": "q", "英文": "q", english: "q", "單詞": "q", "生字": "q",
  answer: "a", back: "a", a: "a", "答案": "a", meaning: "a",
  definition: "a", translation: "a", "意思": "a", "解釋": "a",
  "翻譯": "a", "定義": "a", "解答": "a", "背面": "a",
  "中文": "a", chinese: "a", "釋義": "a",
  tags: "tags", tag: "tags", "標籤": "tags", hint: "hint", "提示": "hint",
  example: "hint", sentence: "hint", "例句": "hint" };
function fillCustomColumns(columns) {
  // Mirrors desktop _fill_custom_columns (v3.10.384): custom
  // Anki field names in note order ask/answer/hint.
  const out = [...columns];
  const unknown = out.map((k, i) => k ? -1 : i).filter((i) => i >= 0);
  if (!out.includes("q") && !out.includes("a")) {
    for (const key of ["q", "a", "hint"])
      if (unknown.length && !out.includes(key))
        out[unknown.shift()] = key;
  } else if (!out.includes("q") && unknown.length) {
    out[unknown[0]] = "q";
  } else if (!out.includes("a") && unknown.length) {
    out[unknown[0]] = "a";
  }
  return out;
}
/* v3.7.6 CSV (mirrors flashdrill.py): hint column last on
   export, and formula-injection escaping on every cell.  A
   cell starting (after whitespace a spreadsheet trims) with
   =, +, - or @ would run as a formula in Excel/Sheets when a
   shared deck is opened — except a plain signed number (-5,
   +3.14), which is just a number and stays readable as one.
   The leading apostrophe is the spreadsheet text marker; our
   own import strips it back off, so export -> import
   round-trips exactly (a genuine leading apostrophe before a
   formula gets one more, and also round-trips). */
const PLAIN_NUMBER_RE =
  /^[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?%?$/;
function isFormulaCell(text) {
  const stripped = String(text || "").replace(/^[ \t\r\n]+/, "");
  if (!stripped || !"=+-@".includes(stripped[0])) return false;
  return !PLAIN_NUMBER_RE.test(stripped);
}
function csvEscapeCell(text) {
  text = typeof text === "string" ? text : String(text ?? "");
  // v3.10.384: any run of leading apostrophes before a
  // formula gets one more (desktop _csv_escape_cell);
  // mobile only looked one deep, so "''=SUM(A1)" exported
  // bare here and desktop's export re-imported with an
  // extra apostrophe on the phone.
  if (isFormulaCell(text.replace(/^'+/, ""))) {
    return "'" + text;
  }
  return text;
}
function csvUnescapeCell(text) {
  text = String(text || "");
  if (text.startsWith("'") &&
      isFormulaCell(text.slice(1).replace(/^'+/, ""))) {
    return text.slice(1);
  }
  return text;
}
// v3.10.253: export filenames follow the deck name
// (path-hostile characters and trailing dots/spaces that
// Windows rejects become "-"; empty falls back).
function safeFileName(name, fallback) {
  // Code-point truncation: slice(0, 80) split a surrogate
  // pair at the boundary, leaving a lone surrogate in the
  // download filename.  Leading dots make a hidden file on
  // Unix; CON/PRN/AUX/NUL/COM1-9/LPT1-9 (any extension) are
  // reserved device names Windows refuses to save.
  let cleaned = [...displaySafe(String(name || ""))
    .replace(/[\\/:*?"<>|\u0000-\u001f]/g, "-")
    .replace(/^[. ]+/, "").replace(/[. ]+$/, "").trim()]
    .slice(0, 80).join("").replace(/[. ]+$/, "");
  if (/^(con|prn|aux|nul|com[1-9]|lpt[1-9])(\.|$)/i
      .test(cleaned)) {
    cleaned = "_" + cleaned;
  }
  return cleaned || fallback || "cardmark";
}
function exportCardsCsv(cards) {
  const cell = (value) => {
    const escaped = csvEscapeCell(value);
    return /[",\r\n]/.test(escaped)
      ? '"' + escaped.replaceAll('"', '""') + '"' : escaped;
  };
  const rows = [["question", "answer", "tags", "source",
                 "hint"]];
  for (const card of cards || []) {
    // Export-shaped tags like desktop: a raw "my tag" or
    // "x;y" cell re-imported as two tags each.
    rows.push([card.q, card.a, exportTags(card.tags).join(";"),
               card.source || "", card.hint || ""]);
  }
  // v3.10.384: UTF-8 BOM like desktop, so Taiwan Windows
  // Excel opens the export as UTF-8; our import strips it.
  return "\ufeff" + rows.map((row) => row.map(cell).join(","))
    .join("\r\n") + "\r\n";
}
// Export tags in desktop _export_tags shape: whitespace and
// ;, runs become "_" (Anki tags are space-separated), a
// leading # drops, duplicates/empties go — so an exported
// tag re-imports as exactly itself.
function exportTags(tags) {
  const clean = [], seen = new Set();
  for (const tag of tags || []) {
    const text = String(tag ?? "").trim().replace(/^[;,]+|[;,]+$/g, "")
      .trim().replace(/^#+/, "").trim()
      .replace(/^[;,]+|[;,]+$/g, "").trim()
      .replace(/[\s;,]+/g, "_").replace(/^_+|_+$/g, "");
    if (text && !seen.has(text)) { seen.add(text); clean.push(text); }
  }
  return clean;
}
// One Anki field, mirroring desktop _anki_field: HTML-escaped
// (Anki fields are HTML), newlines as <br>, tabs as spaces,
// a leading quote entity-escaped so re-import keeps it, and
// a formula-leading apostrophe entity-escaped likewise.
function ankiField(text) {
  let out = String(text ?? "").replace(/\r\n?/g, "\n")
    .replace(/\t/g, " ");
  const lead = out.replace(/^ +/, "");
  // Desktop escapes & < > " but leaves apostrophes literal
  // (don't stays don't); only the formula-leading one below
  // becomes an entity.
  out = out.replace(/&/g, "&amp;").replace(/</g, "&lt;")
    .replace(/>/g, "&gt;").replace(/"/g, "&quot;")
    .replace(/\n/g, "<br>");
  if (lead.startsWith("'") &&
      isFormulaCell(lead.replace(/^'+/, ""))) {
    const at = out.indexOf("'");
    out = out.slice(0, at) + "&#39;" + out.slice(at + 1);
  }
  return out;
}
// Anki plain-text export (desktop parity): question, answer,
// space-joined tags, tab-separated, one card per line.
// Re-importable here and in Anki; hint/source have no Anki
// column, exactly like desktop.
function exportCardsAnki(cards) {
  const lines = (cards || []).map((card) => [
    ankiField(card.q), ankiField(card.a),
    exportTags(card.tags).join(" ")].join("\t"));
  return lines.length ? lines.join("\n") + "\n" : "";
}
// v3.10.384: port of desktop _strip_import_html — a bare
// opening tag flanked by alphanumerics with no closing
// counterpart is math ("a<b>c"), not markup, and stays
// literal; comments/doctype strip; real Anki markup strips.
const IMPORT_VOID_TAGS = new Set(
  "br img hr meta link input col wbr source".split(" "));
const IMPORT_KNOWN_TAGS = new Set((
  "a abbr b blockquote body br code div em font h1 h2 h3 h4 " +
  "h5 h6 head html i img li ol p pre s small span strong sub " +
  "sup table tbody td th thead tr u ul hr meta link input " +
  "col wbr source ruby rt rp").split(" "));
function stripImportHtml(text) {
  if (!text.includes("<") || !text.includes(">")) return text;
  const candidates = [];
  let pos = 0, nextGt = text.indexOf(">", pos);
  for (;;) {
    const start = text.indexOf("<", pos);
    if (start < 0 || nextGt < 0) break;
    if (start > nextGt) {
      nextGt = text.indexOf(">", start);
      if (nextGt < 0) break;
    }
    if (text.startsWith("<!--", start)) {
      const end = text.indexOf("-->", start + 4);
      if (end < 0) break;
      candidates.push([start, end + 3, "", false, true, true]);
      pos = end + 3;
      continue;
    }
    if (text.startsWith("<!", start) ||
        text.startsWith("<?", start)) {
      candidates.push([start, nextGt + 1, "", false, true, true]);
      pos = nextGt + 1;
      continue;
    }
    const match = /^<\/?([A-Za-z][A-Za-z0-9-]*)/.exec(
      text.slice(start, nextGt + 1));
    if (!match) { pos = start + 1; continue; }
    const afterName = start + match[0].length;
    if (afterName < text.length &&
        !/[\s/>]/.test(text[afterName])) {
      pos = start + 1;
      continue;
    }
    const innerLt = text.indexOf("<", afterName);
    if (innerLt >= 0 && innerLt < nextGt) {
      pos = innerLt;
      continue;
    }
    const attrs = text.slice(afterName, nextGt).trim();
    candidates.push([start, nextGt + 1,
      match[1].toLowerCase(), text[start + 1] === "/",
      Boolean(attrs.replace(/\//g, "")), attrs.endsWith("/")]);
    pos = nextGt + 1;
  }
  if (!candidates.length) return text;
  const opening = new Set(), closingNames = new Set();
  for (const [, , name, closing] of candidates) {
    if (!name) continue;
    (closing ? closingNames : opening).add(name);
  }
  let out = "", last = 0;
  for (const [start, end, name, closing, hasAttrs, selfClose]
       of candidates) {
    out += text.slice(last, start);
    let replacement = null;
    if (!name) replacement = "";
    else if (name === "br" && !closing) replacement = "\n";
    else if (closing && ["div", "p", "li"].includes(name)) {
      replacement = "\n";
    } else if (closing) {
      if (IMPORT_KNOWN_TAGS.has(name) || opening.has(name)) {
        replacement = "";
      }
    } else if (selfClose || hasAttrs ||
               IMPORT_VOID_TAGS.has(name) ||
               closingNames.has(name)) {
      replacement = "";
    } else {
      const before = start > 0 ? text[start - 1] : "";
      const after = end < text.length ? text[end] : "";
      if (!(/[\p{L}\p{N}]/u.test(before) &&
            /[\p{L}\p{N}]/u.test(after))) {
        replacement = "";
      }
    }
    out += replacement === null
      ? text.slice(start, end) : replacement;
    last = end;
  }
  return out + text.slice(last);
}
// Named entities: Latin-1 set (160-255 in order) + the
// punctuation/symbol names Anki exports actually emit.
// Numeric (&#65; / &#x41;) decode fully, like html.unescape.
const IMPORT_ENTITIES = {};
("nbsp iexcl cent pound curren yen brvbar sect uml copy ordf " +
 "laquo not shy reg macr deg plusmn sup2 sup3 acute micro " +
 "para middot cedil sup1 ordm raquo frac14 frac12 frac34 " +
 "iquest Agrave Aacute Acirc Atilde Auml Aring AElig Ccedil " +
 "Egrave Eacute Ecirc Euml Igrave Iacute Icirc Iuml ETH " +
 "Ntilde Ograve Oacute Ocirc Otilde Ouml times Oslash Ugrave " +
 "Uacute Ucirc Uuml Yacute THORN szlig agrave aacute acirc " +
 "atilde auml aring aelig ccedil egrave eacute ecirc euml " +
 "igrave iacute icirc iuml eth ntilde ograve oacute ocirc " +
 "otilde ouml divide oslash ugrave uacute ucirc uuml yacute " +
 "thorn yuml").split(" ").forEach((name, i) => {
  IMPORT_ENTITIES[name] = String.fromCharCode(160 + i);
});
Object.assign(IMPORT_ENTITIES, {
  amp: "&", lt: "<", gt: ">", quot: '"', apos: "'",
  hellip: "…", mdash: "—", ndash: "–", lsquo: "‘",
  rsquo: "’", ldquo: "“", rdquo: "”", bull: "•",
  dagger: "†", Dagger: "‡", permil: "‰", prime: "′",
  Prime: "″", euro: "€", trade: "™", larr: "←", uarr: "↑",
  rarr: "→", darr: "↓", harr: "↔", minus: "−", lowast: "∗",
  radic: "√", infin: "∞", cap: "∩", cup: "∪", ne: "≠",
  equiv: "≡", le: "≤", ge: "≥", alpha: "α", beta: "β",
  gamma: "γ", delta: "δ", epsilon: "ε", theta: "θ",
  lambda: "λ", mu: "μ", pi: "π", sigma: "σ", phi: "φ",
  omega: "ω", Alpha: "Α", Beta: "Β", Gamma: "Γ",
  Delta: "Δ", Theta: "Θ", Lambda: "Λ", Pi: "Π",
  Sigma: "Σ", Phi: "Φ", Omega: "Ω",
});
function decodeImportEntities(text) {
  // Single-pass: "&amp;lt;" stays "&lt;".
  return text.replace(/&(#x[0-9a-fA-F]+|#\d+|[A-Za-z][A-Za-z0-9]+);/g,
    (m, e) => {
      if (e[0] === "#") {
        const n = e[1] === "x" || e[1] === "X"
          ? parseInt(e.slice(2), 16) : parseInt(e.slice(1), 10);
        return n > 0 && n <= 0x10FFFF &&
          !(n >= 0xD800 && n <= 0xDFFF)
          ? String.fromCodePoint(n) : m;
      }
      return Object.prototype.hasOwnProperty.call(
        IMPORT_ENTITIES, e) ? IMPORT_ENTITIES[e] : m;
    });
}
function cleanImportField(text, html = true) {
  if (!html) {
    return csvUnescapeCell(stripBom(text)
      .replace(DISPLAY_UNSAFE_RE, "\ufffd").trim()).trim();
  }
  // Also undoes the CSV formula-escape apostrophe our own
  // export adds ('=SUM(...) -> =SUM(...)); a genuine leading
  // apostrophe before anything else is untouched. Order
  // mirrors desktop: strip HTML, formula-unescape, then
  // entity-decode (&#39; must not be eaten as the escape).
  const cleaned = stripImportHtml(stripBom(text)
    .replace(DISPLAY_UNSAFE_RE, "\ufffd")).trim();
  return decodeImportEntities(csvUnescapeCell(cleaned)).trim();
}
// v3.10.429: mirror of desktop _sniff_import_separator —
// a semicolon/pipe file (Excel in many locales saves .csv
// with ";") used to import zero cards misreported as
// empty answers because the extension forced comma/tab.
function sniffImportSeparator(body, fallback) {
  const sample = body.filter((l) => l.trim()).slice(0, 5);
  if (!sample.length || sample.some((l) => l.includes(fallback)))
    return fallback;
  // v3.10.461: comma .txt / tab .csv (wrong extension)
  // too; among separators leading the sample, the one
  // appearing first in the first line is the real one —
  // punctuation inside an answer comes after it.
  let best = null;
  for (const candidate of ["\t", ",", ";", "|"]) {
    if (candidate === fallback) continue;
    const hits = sample.filter((l) => l.includes(candidate)).length;
    if (sample[0].includes(candidate) &&
        hits * 2 >= sample.length) {
      const at = sample[0].indexOf(candidate);
      if (!best || at < best[0]) best = [at, candidate];
    }
  }
  return best ? best[1] : fallback;
}
function parseImportText(text, fmt, existing) {
  let separator = null, columns = null, columnsExplicit = false;
  const specialColumns = {};
  let htmlFields = true, globalTags = [];
  const body = [];
  let headerBlock = true;  // v3.10.14: # headers only up top
  for (const line of stripBom(text).replace(/\r\n?/g, "\n").split("\n")) {
    const stripped = line.trim();
    if (headerBlock && stripped.startsWith("#")) {
      const low = stripped.toLowerCase();
      // v3.10.384: directive / data / comment precedence
      // (mirrors desktop): a real Anki directive is a
      // header, a # line carrying a tab/comma is a
      // #-initial card (was silently dropped), any other
      // # line is a comment.  Directive values must be
      // exact tokens so a directive-looking card stays data.
      const sepValue = low.startsWith("#separator:")
        ? low.split(":").slice(1).join(":").trim() : null;
      if (sepValue !== null &&
          ["tab", "comma", "semicolon", "pipe", "space", "colon"]
            .includes(sepValue)) {
        separator = { tab: "\t", comma: ",", semicolon: ";",
          pipe: "|", space: " ", colon: ":" }
          [sepValue] || separator;
        continue;
      }
      const colMatch = low.match(
        /^#(tags|notetype|deck|guid) column:(\d+)$/);
      if (colMatch) {
        if (Number(colMatch[2]) <= 64) specialColumns[Number(colMatch[2]) - 1] =
          colMatch[1] === "tags" ? "tags" : "";
        continue;
      }
      if (low === "#html:true" || low === "#html:false") {
        htmlFields = low.endsWith("true");
        continue;
      }
      if (low.startsWith("#tags:") && !stripped.includes("\t")) {
        globalTags = stripped.split(":").slice(1).join(":")
          .split(/[;,\s]+/).map((x) =>
            x.replace(/^#/, "").toLowerCase()).filter(Boolean);
        continue;
      }
      if (low.startsWith("#columns:")) {
        const mapped = fillCustomColumns(
          stripped.split(":").slice(1).join(":")
            .split(/[\t,;]/)
            .map((n) => IMPORT_HEADERS[n.trim().toLowerCase()] || ""));
        // Unknown column names (Deck/GUID/source in real Anki
        // exports) map to "" and are skipped, mirroring
        // desktop; requiring every name known turned the
        // directive into a fake card and shifted tags/hint.
        if (mapped.includes("q") && mapped.includes("a")) {
          columns = mapped;
          columnsExplicit = true;
          continue;
        }
      }
      if (stripped.includes("\t") || stripped.includes(",")) {
        headerBlock = false;
        body.push(line);
        continue;
      }
      continue;  // comment line
    }
    if (stripped) headerBlock = false;
    body.push(line);
  }
  fmt = String(fmt || "").toLowerCase().replace(/^\./, "");
  if (!separator) {
    if (["tsv", "anki", "txt"].includes(fmt)) separator = "\t";
    else if (fmt === "csv") separator = ",";
    else separator = (body.find((l) => l.trim()) || "").includes("\t")
      ? "\t" : ",";
    separator = sniffImportSeparator(body, separator);
  }
  let rows = parseCsvRows(body.join("\n"), separator);
  if (rows.length && !columns) {
    const header = rows[0].map(
      (c) => IMPORT_HEADERS[c.trim().toLowerCase()] || "");
    // v3.10.16: 2-column question,answer is a card, not header
    if (header.includes("q") && header.includes("a")
        && header.filter(Boolean).length >= 3) {
      columns = header; columnsExplicit = true;
      rows = rows.slice(1);
    }
  }
  if (Object.keys(specialColumns).length) {
    const width = Math.max(columns ? columns.length : 0,
      ...Object.keys(specialColumns).map((k) => Number(k) + 1),
      ...rows.map((r) => r.length));
    if (!columns) {
      columns = Array(width).fill("");
      const regular = ["q", "a", "hint"];
      for (let i = 0; i < width; i++) {
        columns[i] = i in specialColumns
          ? specialColumns[i] : (regular.shift() || "");
      }
    } else {
      while (columns.length < width) columns.push("");
      for (const [i, key] of Object.entries(specialColumns))
        columns[Number(i)] = key;
    }
    columnsExplicit = true;
  }
  if (!columns) columns = ["q", "a", "tags", "hint"];
  const seen = new Set((existing || [])
    .map((c) => cardQuestionKey(c)).filter(Boolean));
  const cards = [], warnings = [];
  const tagsColumn = columns.indexOf("tags");
  rows.forEach((row, index) => {
    // v3.10.384: mid-file # comment rows skip silently
    // (desktop); they used to warn empty-answer.
    if (row.length === 1 && row[0].trim().startsWith("#")) return;
    const fields = { q: "", a: "", tags: "", hint: "" };
    row.forEach((cell, i) => {
      const key = columns[i];
      if (key in fields && !fields[key]) fields[key] = cell;
    });
    const clozeConvert = (s) => s.replace(
      /\{\{c\d+::(.+?)(?:::[^}]*)?\}\}/g, "{{$1}}");
    let question = clozeConvert(cleanImportField(fields.q, htmlFields));
    let answer = clozeConvert(cleanImportField(fields.a, htmlFields));
    const clozeContents = clozeSpans(question)
      .filter((m) => !/^occ:/i.test(m.content.trim()))
      .map((m) => m.content.trim());
    if (clozeContents.length) {
      if (answer && answer !== question &&
          !answer.includes("{{") && !question.includes(answer) &&
          !fields.hint) {
        fields.hint = answer;
      }
      answer = clozeContents.join("; ");
      question = maskCloze(question);
    }
    if (!question || !answer) {
      warnings.push(`row ${index + 1}: skipped (empty ` +
        (!question ? "question" : "answer") + ")");
      return;
    }
    // v3.10.384: inline #tags harvest only when no tags
    // column carries them (desktop v3.7.8); with one, the
    // question is literal so "#fruit" round-trips.
    const hasTagsColumn = tagsColumn >= 0 &&
      (columnsExplicit || row.length > tagsColumn);
    let inlineTags = [];
    if (!hasTagsColumn) {
      [question, inlineTags] = importQuestion(question);
    }
    const tags = [...new Set([...inlineTags, ...globalTags,
      ...parseTagInput(csvUnescapeCell(fields.tags.trim()))])]
      .sort();
    const key = normalizeQuestion(question);
    if (key && seen.has(key)) {
      warnings.push(`row ${index + 1}: duplicate question skipped: ` +
        question.split("\n")[0].slice(0, 60));
      return;
    }
    if (key) seen.add(key);
    cards.push({ q: question, a: answer, tags,
                 cloze: clozeContents.length > 0,
                 hint: cleanImportField(fields.hint, htmlFields) });
  });
  return capImport(cards, warnings);
}
function escapeHtml(s) {
  const raw = String(s ?? "");
  if (!/[&<>"']/.test(raw)) return raw;
  return raw.replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;",
       "'": "&#39;" }[c]));
}
/* Safe Markdown subset -> HTML.  Everything is escaped first;
   only **bold**, *italic*, `code`, [link](http…), lists and
   images become markup.  javascript:/data:text hrefs stay text. */


// v3.10.35 paste-text auto-split (mirrors flashdrill.text_to_cards):
// Q:/A: blocks, "term - definition" / tab / colon lines, and
// **bold** spans becoming cloze cards.  Fully local, no API.
function textToCards(text) {
  const cards = [], seen = new Set();
  let skipped = 0;
  const add = (q, a, extra = {}) => {
    q = String(q || "").trim(); a = String(a || "").trim();
    if (!q || !a || q.length > 500) return false;
    const key = normalizeQuestion(q);
    if (!key || seen.has(key)) return false;
    seen.add(key);
    const card = { q, a, tags: [...(extra.tags || [])],
                   hint: String(extra.hint || "").trim() };
    if (extra.cloze) card.cloze = true;
    cards.push(card);
    return true;
  };
  const separators = ["\t", " — ", " – ", " - ", "：", ": ", "＝", " = "];
  const qMarker = /^(?:q|ｑ|question|ｑｕｅｓｔｉｏｎ|front|ｆｒｏｎｔ|題目|問題|正面)\s*[:：]/i;
  const fieldMarker =
    /^(?:a|answer|back|答案|背面|hint|ｈｉｎｔ|提示|tags?|ｔａｇｓ?|標籤)\s*[:：]/i;
  const answerMarker = /^(?:a|ａ|answer|ａｎｓｗｅｒ|back|ｂａｃｋ|答案|背面)\s*[:：]/i;
  // v3.10.492: bullet / enumeration prefixes copied with
  // the notes are list furniture, not the question.
  const prefixRe =
    /^(?:[-*+]\s+|[•・·▪◦]\s*|\d+[.)]\s+|\d+、\s*|\(\d+\)\s*|[①-⑳]\s*)/;
  const boldRe = /(?:\*\*([^*]{1,80})\*\*|＊＊([^＊]{1,80})＊＊)/g;
  const looksPlain = (line) => {
    const stripped = line.replace(prefixRe, "");
    return /(?:\*\*[^*]{1,80}\*\*|＊＊[^＊]{1,80}＊＊)/.test(stripped) ||
      separators.some((sep) => stripped.includes(sep));
  };
  // v3.10.492: look-alike spaces copied from a web page
  // (NBSP / thin / ideographic) are the same spaces, and
  // invisible BOM / zero-width space is not term text.
  const pasted = String(text || "")
    .replace(/[\u00a0\u2000-\u200a\u202f\u205f\u3000]/g, " ")
    .replace(/[\u200b\ufeff]/g, "");
  for (const block of pasted.split(/\n\s*\n/)) {
    let lines = block.split("\n").map((l) => l.trim()).filter(Boolean);
    if (!lines.length) continue;
    if (lines.some((l) => qMarker.test(l))) {
      let segment = [];
      const plain = [];
      const flush = () => {
        if (!segment.length) return;
        for (const card of parseDeck(segment.join("\n"))) {
          if (!add(card.q, card.a, card)) skipped++;
        }
        segment = [];
      };
      for (const line of lines) {
        if (qMarker.test(line)) { flush(); segment.push(line); }
        else if (segment.length && fieldMarker.test(line)) {
          segment.push(line);
        } else if (segment.length && !(
            segment.some((item) => answerMarker.test(item)) &&
            looksPlain(line))) {
          // Hint/Tags and continuation lines stay with the
          // card; "Tags: geo" used to become a fake card and
          // the hint was dropped (desktop parity).
          segment.push(line);
        } else if (segment.length) { flush(); plain.push(line); }
        else plain.push(line);
      }
      flush();
      lines = plain;
      if (!lines.length) continue;
    }
    for (let line of lines) {
      line = line.replace(prefixRe, "");
      const bold = [...line.matchAll(boldRe)]
        .map((m) => m[1] || m[2]);
      if (bold.length) {
        const q = line.replace(boldRe, () => "[...]");
        if (!add(q, bold.map((b) => b.trim()).join("; "),
                 { cloze: true })) skipped++;
        continue;
      }
      let done = false;
      for (const sep of separators) {
        const at = line.indexOf(sep);
        if (at >= 0) {
          done = add(line.slice(0, at), line.slice(at + sep.length));
          break;
        }
      }
      if (!done) skipped++;
    }
  }
  return { cards, skipped };
}
// v3.10.410: paste-split preview state in plain words.
// Empty box is not an error, the preview shows real sample
// cards (not just a count), and the 10,000-card save cap is
// said out loud instead of silently truncating on confirm.
const SPLIT_MAX_CARDS = 10000;
function splitPreviewState(text) {
  if (!String(text || "").trim()) {
    return { kind: "empty", cards: [], skipped: 0,
             samples: [], total: 0, truncated: false };
  }
  const { cards, skipped } = textToCards(text);
  return { kind: cards.length ? "ok" : "none", cards, skipped,
           samples: cards.slice(0, 3), total: cards.length,
           truncated: cards.length > SPLIT_MAX_CARDS };
}
// v3.10.35 image occlusion (mirrors flashdrill.parse_occlusions):
// {{occ:x,y,w,h:label}} percent rectangles hidden until reveal.
const OCCLUSION_RE =
  /\{\{occ:\s*(\d+(?:\.\d+)?)\s*,\s*(\d+(?:\.\d+)?)\s*,\s*(\d+(?:\.\d+)?)\s*,\s*(\d+(?:\.\d+)?)(?:\s*:\s*([^{}]*?))?\s*\}\}/g;
function parseOcclusions(text) {
  const out = [];
  for (const m of String(text || "").matchAll(OCCLUSION_RE)) {
    let [x, y, w, h] = m.slice(1, 5).map(Number);
    x = Math.min(99, Math.max(0, x)); y = Math.min(99, Math.max(0, y));
    w = Math.min(100 - x, Math.max(1, w));
    h = Math.min(100 - y, Math.max(1, h));
    out.push({ x, y, w, h, label: (m[5] || "").trim() });
  }
  return out;
}
function occlusionSyntax(x, y, w, h, label) {
  const r = (v) => Math.round(Math.min(100, Math.max(0, v)) * 10) / 10;
  // v3.10.467: the label rides inside the syntax — a
  // multi-line answer used as the label collapsed to one
  // line instead of breaking the cover across lines.
  const clean = String(label || "").replace(/[{}]/g, "")
    .replace(/\s+/g, " ").trim();
  return "{{occ:" + r(x) + "," + r(y) + "," + r(w) + "," + r(h) +
    (clean ? ":" + clean : "") + "}}";
}
// v3.10.467: remap covers into cropped-photo coordinates by
// intersecting with the crop.  A box crossing the crop's
// right/bottom edge used to keep its full width and overflow
// past 100%; boxes outside, or left as a sub-1% sliver, drop.
function cropOcclusionSyntax(syntax, crop) {
  if (!crop || !(crop.w > 0) || !(crop.h > 0)) return "";
  const out = [];
  for (const o of parseOcclusions(syntax)) {
    const x = (o.x - crop.x) / crop.w * 100;
    const y = (o.y - crop.y) / crop.h * 100;
    const w = o.w / crop.w * 100, h = o.h / crop.h * 100;
    const left = Math.max(0, x), top = Math.max(0, y);
    const width = Math.min(100, x + w) - left;
    const height = Math.min(100, y + h) - top;
    if (width < 1 || height < 1) continue;
    out.push(occlusionSyntax(left, top, width, height, o.label));
  }
  return out.join(" ");
}
// v3.10.467: every photo kept aside in the edit form, like
// desktop extract_card_images — the phone only extracted
// data: images, so an imported assets/... or web photo sat
// raw in the text box where deleting a character broke it.
// Images keep their original markdown (alt/title/spaced
// path) and their path for the preview.
function extractCardImages(text) {
  const raw = String(text || "");
  const spans = imageSpans(raw);
  if (!spans.length) return { text: raw, images: [] };
  let out = "", pos = 0;
  const images = [];
  for (const span of spans) {
    out += raw.slice(pos, span.start);
    images.push({ markdown: raw.slice(span.start, span.end),
                  path: span.path });
    pos = span.end;
  }
  out += raw.slice(pos);
  return { text: out.replace(/[ \t]{2,}/g, " ")
             .replace(/\n{3,}/g, "\n\n").trim(), images };
}
function stripOcclusions(text) {
  return String(text || "").replace(OCCLUSION_RE, "").trim();
}
// v3.10.411: editors keep occlusion syntax out of the
// question box (it read as gibberish and could be deleted
// by accident); covers are shown on the photo instead and
// the syntax is re-attached on save.
function extractOcclusions(text) {
  const syntax = [...String(text || "").matchAll(OCCLUSION_RE)]
    .map((m) => m[0]);
  return { text: stripOcclusions(text)
             .replace(/[ \t]{2,}/g, " ").trim(), syntax };
}
function withOcclusions(text, syntax) {
  let out = String(text || "").trim();
  for (const item of syntax || []) {
    if (item && !out.includes(item)) {
      out = (out + " " + item).trim();
    }
  }
  return out;
}
function occlusionHtml(html, occlusions) {
  if (!occlusions.length || !html.includes('class="card-img"')) {
    return html;
  }
  const covers = occlusions.map((o) =>
    `<span class="occ-cover" aria-hidden="true" style="left:${o.x}%;` +
    `top:${o.y}%;width:${o.w}%;height:${o.h}%"></span>`).join("");
  return html.replace(/(<img class="card-img"[^>]*>)/,
    `<span class="occ-wrap">$1${covers}</span>`);
}
// Image rendering on already-escaped HTML, same grammar as
// imageSpans (balanced parens at any depth, angle
// destinations, single/double-quoted titles — the regex
// version truncated x(y(z)).png at the second ")" and
// showed single-quoted-title images as literal text, while
// desktop renders both).  Entities stand in for < > " '.
function renderMarkdownImages(html) {
  if (!html.includes("![")) return html;
  let out = "", pos = 0;
  const n = html.length;
  let budget = 4 * n + 65536;
  while (pos < n) {
    const start = html.indexOf("![", pos);
    if (start < 0) break;
    const bracket = html.indexOf("]", start + 2);
    if (bracket < 0) break;
    budget -= bracket - start;
    if (budget < 0) break;
    if (bracket + 1 >= n || html[bracket + 1] !== "(") {
      out += html.slice(pos, bracket + 1); pos = bracket + 1;
      continue;
    }
    let i = skipDestSpace(html, bracket + 2);
    let src = null;
    if (html.startsWith("&lt;", i)) {
      const close = html.indexOf("&gt;", i + 4);
      budget -= (close < 0 ? n : close) - bracket;
      if (budget < 0) break;
      if (close > i + 4) {
        src = html.slice(i + 4, close); i = close + 4;
      }
    } else {
      const scanned = scanBareDest(html, i);
      const j = scanned.end, depth = scanned.depth;
      budget -= j - bracket;
      if (budget < 0) break;
      if (j > i && depth === 0) { src = html.slice(i, j); i = j; }
    }
    if (src === null) {
      out += html.slice(pos, bracket + 1); pos = bracket + 1;
      continue;
    }
    let k = skipDestSpace(html, i);
    const quote = html.startsWith("&quot;", k) ? "&quot;"
      : html.startsWith("&#39;", k) ? "&#39;" : null;
    if (k > i && quote) {
      const close = html.indexOf(quote, k + quote.length);
      budget -= (close < 0 ? n : close) - k;
      if (budget < 0) break;
      if (close >= 0) k = skipDestSpace(html, close + quote.length);
    }
    budget -= k - bracket;
    if (budget < 0) break;
    if (k < n && html[k] === ")") {
      const alt = html.slice(start + 2, bracket);
      const cleanSrc = src.replace(/ /g, "%20");
      const rawSrc = cleanSrc.replace(/&amp;/g, "&");
      out += html.slice(pos, start);
      out += (/^(?:https?:\/\/|data:image\/)/i.test(rawSrc) ||
          (!/^[a-z][a-z0-9+.-]*:/i.test(rawSrc) &&
           !rawSrc.startsWith("/") && !rawSrc.startsWith("\\") &&
           !(function(){try{return decodeURIComponent(rawSrc)}catch(e){return rawSrc}})().split(/[\\/]/).includes("..")))
        ? `<img class="card-img" alt="${alt}" src="${cleanSrc}"` +
          ` decoding="async" draggable="false">`
        : html.slice(start, k + 1);
      pos = k + 1;
    } else {
      out += html.slice(pos, bracket + 1); pos = bracket + 1;
    }
  }
  return out + html.slice(pos);
}
// Link rendering on escaped HTML, linear scanner (the regex
// was quadratic on bracket floods).  Href: balanced parens,
// no whitespace; only http(s)/mailto become anchors, other
// schemes degrade to the label text as before.
function renderMarkdownLinks(html) {
  if (!html.includes("[")) return html;
  let out = "", pos = 0;
  const n = html.length;
  let budget = 4 * n + 65536;
  while (pos < n) {
    const start = html.indexOf("[", pos);
    if (start < 0) break;
    const bracket = html.indexOf("]", start + 1);
    if (bracket < 0) break;
    budget -= bracket - start;
    if (budget < 0) break;
    if (bracket === start + 1 || bracket + 1 >= n ||
        html[bracket + 1] !== "(") {
      out += html.slice(pos, bracket + 1); pos = bracket + 1;
      continue;
    }
    const scanned = scanBareDest(html, bracket + 2);
    const j = scanned.end, depth = scanned.depth;
    budget -= j - bracket;
    if (budget < 0) break;
    if (j > bracket + 2 && depth === 0 && j < n &&
        html[j] === ")") {
      const label = html.slice(start + 1, bracket);
      const href = html.slice(bracket + 2, j);
      out += html.slice(pos, start);
      out += /^(?:https?:\/\/|mailto:)/i.test(href)
        ? `<a href="${href}" rel="noopener noreferrer" target="_blank">${label}</a>`
        : label;
      pos = j + 1;
    } else {
      out += html.slice(pos, bracket + 1); pos = bracket + 1;
    }
  }
  return out + html.slice(pos);
}
function markdownToHtml(text) {
  const lines = stripOcclusions(text).split("\n");
  const out = [];
  let inFence = false, inList = false;
  const inline = (raw) => {
    let html = escapeHtml(raw);
    const codes = [];
    html = html.replace(/`([^`]+)`/g, (m, code) => {
      codes.push(code);
      return "\u0001" + (codes.length - 1) + "\u0002";
    });
    html = renderMarkdownImages(html);
    html = renderMarkdownLinks(html);
    // Stash generated tags so emphasis cannot corrupt URLs
    // or src attributes (__main__.html, __init__.png);
    // link text between tags still emphasises (v3.10.384).
    const tags = [];
    html = html.replace(/<[^>]+>/g, (m) => {
      tags.push(m);
      return "\u0003" + (tags.length - 1) + "\u0004";
    });
    html = html.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
               .replace(/__(.+?)__/g, "<strong>$1</strong>")
               // Multiplication signs are not emphasis: the
               // opening * must not be followed by space and
               // the closing * must not be preceded by it.
               .replace(/\*(\S(?:[^*]*\S)?)\*/g, "<em>$1</em>")
               // Intraword underscores (snake_case) stay literal;
               // CJK-flanked _重點_ still emphasises.
               .replace(/(?<![A-Za-z0-9_])_([^_]+)_(?![A-Za-z0-9_])/g,
                 "<em>$1</em>");
    html = html.replace(/\u0003(\d+)\u0004/g,
      (m, i) => tags[Number(i)]);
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
function printText(text) {
  // v3.10.442: mirror of desktop _print_text — cloze
  // syntax printed verbatim ({{c1::Paris::city}}) and an
  // occlusion's label vanished with its syntax.  The
  // sheet shows Q and A side by side, so a cloze prints
  // its answer word (hint in plain words) and a cover
  // prints what it hid.  v3.10.471: syntax inside a code
  // span or fenced block is the lesson itself, so code
  // stays literal — only prose becomes words.
  const raw = String(text ?? "");
  if (!raw.includes("{{")) return raw;
  const words = (chunk) => {
    chunk = chunk.replace(OCCLUSION_RE, (m, x, y, w, h, label) => {
      const name = String(label || "").trim();
      return name ? `（遮住的是：${name} / covered: ${name}）`
                  : "（照片遮蓋 / photo cover）";
    });
    const spans = clozeSpans(chunk);
    if (!spans.length) return chunk;
    let out = "", pos = 0;
    for (const span of spans) {
      out += chunk.slice(pos, span.start);
      let content = span.content.trim();
      if (/^occ:/i.test(content)) {
        out += "（照片遮蓋 / photo cover）";
      } else {
        content = content.replace(/^c\d+\s*::/i, "");
        const cut = content.indexOf("::");
        const answer = (cut < 0 ? content
          : content.slice(0, cut)).trim() || "[...]";
        const hint = cut < 0 ? ""
          : content.slice(cut + 2).replace(/::/g, " ").trim();
        out += hint ? `${answer}（提示 / hint: ${hint}）` : answer;
      }
      pos = span.end;
    }
    return out + chunk.slice(pos);
  };
  let inFence = false;
  return raw.split("\n").map((line) => {
    const stripped = line.replace(/^\s+/, "");
    if (/^(```|~~~)/.test(stripped) &&
        !stripped.slice(3).includes(stripped.slice(0, 3))) {
      inFence = !inFence;
      return line;
    }
    if (inFence) return line;
    return line.split(/(`[^`]+`)/)
      .map((part, i) => i % 2 ? part : words(part)).join("");
  }).join("\n");
}
function printLinkedImages(cards) {
  // v3.10.471: mirror of desktop _print_linked_images —
  // embedded data: photos travel with the sheet; a
  // relative or web photo may not show once the file is
  // moved or offline, so the sheet says so.
  let count = 0;
  for (const c of cards) {
    for (const text of [c.q, c.a, c.hint]) {
      const raw = String(text ?? "");
      if (!raw.includes("![")) continue;
      for (const span of imageSpans(raw)) {
        const src = displaySafe(span.path);
        if (/^data:image\//i.test(src)) continue;
        if (/^(?:https?:\/\/|data:image\/)/i.test(src) ||
            (!/^[a-z][a-z0-9+.-]*:/i.test(src) &&
             !src.startsWith("/") && !src.startsWith("\\") &&
             !src.replace(/\\/g, "/").split("/")
               .includes(".."))) count++;
      }
    }
  }
  return count;
}
function printableHtml(cards, title = "CardMark", lang = "zh") {
  // v3.10.442: junk entries / a non-list used to crash the
  // export, a multi-line or bidi title rode into <title>
  // raw, "zh-Hant" read as English, list items printed a
  // double marker (browser bullet + the • prefix) and a
  // fenced code block's <pre> blew the page wide — the
  // desktop sheet had all of these fixed, the phone copy
  // had drifted.  Empty deck is blocked by the caller.
  const list = Array.isArray(cards)
    ? cards.filter((c) => c && typeof c === "object") : [];
  const cleanTitle = displaySafe(String(title ?? ""))
    .replace(/\s+/g, " ").trim().slice(0, 200) || "CardMark";
  const zh = String(lang || "").trim().toLowerCase()
    .replace(/_/g, "-").split("-")[0] === "zh";
  const rows = list.length ? list.map((c, i) => {
    const tags = (Array.isArray(c.tags) ? c.tags : [])
      .map((t) => displaySafe(String(t ?? ""))
        .replace(/\s+/g, " ").trim())
      .filter(Boolean).map((t) => "#" + t).join(" ");
    // v3.10.471: a whitespace-only hint printed an empty
    // "提示 / Hint:" line.
    const hintHtml = String(c.hint ?? "").trim()
      ? markdownToHtml(printText(c.hint)) : "";
    return `<tr><th scope="row" class="num" ` +
      `aria-label="第 ${i + 1} 張 / Card ${i + 1}">${i + 1}</th>` +
      `<td dir="auto">${markdownToHtml(printText(c.q))}` +
      (hintHtml.trim() ? `<div class="hint">提示 / Hint: ` +
        `${hintHtml}</div>` : "") +
      (tags ? `<div class="tags"><span class="sr-only">` +
        `標籤 / Tags: </span>${escapeHtml(tags)}</div>` : "") +
      `</td><td dir="auto">${markdownToHtml(printText(c.a))}</td></tr>`;
  }).join("") :
    `<tr><td colspan="3">尚無字卡 / No flashcards yet.</td></tr>`;
  const linked = printLinkedImages(list);
  const linkedNote = linked
    ? `<p class="linked">有 ${linked} 張圖片連到原檔案或網路，` +
      `沒有包在這個檔案裡 — 把列印檔搬走、或沒網路時，` +
      `那些圖片可能看不到。 / ${linked} image(s) link to ` +
      `the original file or the web and are not inside ` +
      `this file — they may not show if the file is moved ` +
      `or there is no network.</p>` : "";
  return `<!DOCTYPE html>\n<html lang="${zh ? "zh-Hant" : "en"}" dir="ltr">` +
    `<head><meta charset="utf-8">` +
    `<meta name="viewport" content="width=device-width, initial-scale=1">` +
    `<meta name="color-scheme" content="light">` +
    `<meta name="description" content="CardMark 字卡列印版 / Printable flashcards">` +
    `<title>${escapeHtml(cleanTitle)} — ` +
    `CardMark 字卡 / Flashcards</title><style>` +
    `:root{color-scheme:light}` +
    `body{font-family:"jf open huninn","PingFang TC","Microsoft JhengHei",sans-serif;` +
    `margin:32px;color:#111111;background:#ffffff}` +
    `h1{font-family:Georgia,serif;letter-spacing:.04em;break-after:avoid}` +
    `table{border-collapse:collapse;width:100%;table-layout:fixed}` +
    `.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;` +
    `overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;border:0}` +
    `th,td{border:1px solid #ddd;padding:10px 12px;vertical-align:top;` +
    `text-align:left;line-height:1.5;overflow-wrap:anywhere}` +
    `th{background:#f7f7f8}thead{display:table-header-group}` +
    `.num{background:#fff;color:#595959;width:2.5em;text-align:center;` +
    `font-weight:400}` +
    `.tags{color:#595959;font-size:12px;margin-top:6px}` +
    `.hint{color:#444444;font-size:13px;margin-top:6px}` +
    `.linked{color:#444444;font-size:13px}` +
    `ul{list-style:none;margin:4px 0;padding-left:2px}` +
    `li{margin:2px 0;overflow-wrap:anywhere}` +
    `code{background:#f0f0f2;padding:1px 5px;border-radius:5px;` +
    `overflow-wrap:anywhere}` +
    `pre{white-space:pre-wrap;overflow-wrap:anywhere;margin:4px 0}` +
    `a{color:#0645ad;overflow-wrap:anywhere}` +
    `a:visited{color:#5a3696}` +
    `a:focus-visible{outline:3px solid #0645ad;outline-offset:2px}` +
    `img{max-width:100%;max-height:240px;border-radius:12px;` +
    `break-inside:avoid}` +
    `@media (prefers-reduced-motion:reduce){*,*::before,*::after{` +
    `animation:none!important;transition:none!important;` +
    `scroll-behavior:auto!important}}` +
    `@media (forced-colors:active){th,td{border-color:CanvasText}` +
    `a:focus-visible{outline-color:Highlight}}` +
    `@media print{@page{margin:12mm}body{margin:0}` +
    `tr{break-inside:avoid}}` +
    `</style></head><body><main><h1>CARDMARK · ${escapeHtml(cleanTitle)}</h1>` +
    `<p>字卡列印版 / Printable flashcards · ${list.length} ` +
    `張 / cards</p>${linkedNote}<table><caption class="sr-only">字卡清單：題目與答案 / ` +
    `Flashcard list: questions and answers</caption>` +
    `<colgroup><col class="num"><col><col></colgroup>` +
    `<thead><tr><th scope="col" aria-label="編號 / Number">#</th>` +
    `<th scope="col">題目 / Question</th>` +
    `<th scope="col">答案 / Answer</th></tr></thead>` +
    `<tbody>${rows}</tbody></table></main></body></html>\n`;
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
  // v3.10.489: mirror of _plan_int — one stored spelling,
  // healed like the daily goal.  parseInt split the
  // platforms: "３０" read the default here and 30 on
  // desktop, "30abc" read 30 here and the default there,
  // "1e2" read 1.
  if (typeof value === "boolean") return fallback;
  const n = dailyGoalValue(value, 9999);
  return n === null ? fallback
                    : Math.max(0, Math.min(cap, n));
}
function planField(raw, snake, camel) {
  // Mirror of _plan_field: the first usable spelling
  // wins; a junk snake value no longer blocks a good
  // camel one (or the reverse).
  for (const key of [snake, camel]) {
    if (key in raw && raw[key] != null &&
        typeof raw[key] !== "boolean" &&
        dailyGoalValue(raw[key], 9999) !== null) {
      return raw[key];
    }
  }
  for (const key of [snake, camel]) {
    if (key in raw) return raw[key];
  }
  return null;
}
function planTarget(raw) {
  // Mirror of _plan_target: either spelling, full-width
  // digits heal, containers/bools are not dates (an
  // array used to stringify into a real target here).
  for (const key of ["target_date", "targetDate"]) {
    const value = raw[key];
    if (typeof value === "string" ||
        (typeof value === "number" &&
         Number.isInteger(value))) {
      const parsed = parseDayValue(String(value).replace(
        /\p{Nd}/gu, (ch) => ch.normalize("NFKC")));
      if (parsed) return parsed;
    }
  }
  return "";
}
function planQuotaInputProblem(value, cap) {
  // v3.10.432: mirror of plan_quota_input_problem —
  // clearing a quota box used to heal to the 10/50
  // defaults and over-cap values clamped silently.
  return typedIntProblem(value, 0, cap);
}
function cleanStudyPlan(raw) {
  if (!raw || typeof raw !== "object") return null;
  // v3.10.384: normalize like desktop clean_study_plan —
  // a basic/datetime/week-date target is kept, not dropped.
  // v3.10.489: either spelling, first usable wins —
  // a junk target_date used to block a good targetDate.
  let target = planTarget(raw);
  const hasQuota = "daily_new" in raw || "daily_review" in raw ||
    "dailyNew" in raw || "dailyReview" in raw;
  if (!target && !hasQuota) return null;
  return {
    target_date: target,
    daily_new: planInt(planField(raw, "daily_new", "dailyNew"),
                       PLAN_DEFAULT_NEW, PLAN_MAX_NEW),
    daily_review: planInt(
      planField(raw, "daily_review", "dailyReview"),
                          PLAN_DEFAULT_REVIEW, PLAN_MAX_REVIEW),
    // v3.10.384: missing defaults on, explicit 0/null/""
    // means off; !== false healed every explicit off back
    // to on.  v3.10.469: cleanBool, so a stored
    // "false"/"off" reminder is off too (truthiness turned
    // it back on), matching desktop _clean_bool.
    reminder: "reminder" in raw ? cleanBool(raw.reminder)
                                : true,
  };
}
function ceilDiv(total, per) {
  return per > 0 ? Math.ceil(Math.max(0, total) / per) : 0;
}
// v3.10.384: last day offset on which review work happens,
// simulating day by day (mirrors desktop
// _review_finish_offset): a review cannot be done before
// its due date, each day clears at most perDay of the
// arrived backlog, uncleared backlog carries over, and
// idle days are jumped, not iterated, so a due date years
// out stays O(buckets).  buckets is sorted
// [dayOffset >= 0, count]; -1 when no work.
function reviewFinishOffset(buckets, perDay) {
  let day = 0, backlog = 0, last = -1;
  for (const [offset, count] of buckets) {
    if (offset > day) {
      if (backlog) {
        const clearDays = ceilDiv(backlog, perDay);
        if (day + clearDays <= offset) {
          last = day + clearDays - 1;
          backlog = 0;
        } else {
          backlog -= (offset - day) * perDay;
        }
      }
      day = offset;
    }
    backlog += count;
  }
  if (backlog) last = day + ceilDiv(backlog, perDay) - 1;
  return last;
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
    } else if (info.status === "past") code = "past";
    // v3.10.440: mirror of _study_reminder — a passed target
    // gets its own gentle line (not the daily toast), behind
    // with nothing left today says nothing, and switched-off
    // quotas (0) are not nagged about due/new cards.
    else if (info.status === "behind" &&
             info.todayRemaining > 0) code = "behind";
    else if (info.dueToday && info.dailyReview > 0) {
      code = "due_today";
    } else if (info.unseen && info.dailyNew > 0) {
      code = "start_new";
    }
  } else if (info.streak > 0 && info.todayDone === 0) {
    code = "streak_risk";
  } else if (info.dueToday) code = "due_today";
  return { code, streak: info.streak,
           remaining: info.todayRemaining,
           dueToday: info.dueToday, daysLeft: info.daysLeft };
}
function studyPlanForecast(cards, stats, daily, plan,
                           today = new Date(), precomputed) {
  daily = daily || {}; stats = stats || {};
  const cleaned = cleanStudyPlan(plan);
  const todayDate = addDays(today, 0);
  const todayKey = localDayKey(todayDate);
  const targetKey = cleaned && cleaned.target_date
    ? cleaned.target_date : "";
  // v3.8.5: ISO day strings compare lexicographically, so
  // the per-card scan needs no Date construction/formatting
  // (parseDayKey built one per seen card, every render).
  const seen = new Set();
  let total = 0, unseen = 0, learning = 0, mastered = 0;
  let dueToday = 0, overdue = 0;
  let dueBeforeTarget = 0, beyondTarget = 0;
  const dueBuckets = new Map();
  // v3.10.384: aggregateCounts already scanned the deck this
  // frame; its plan raw inputs are identical to this loop's.
  if (precomputed) {
    ({ total, unseen, learning, mastered, dueToday, overdue,
       dueBeforeTarget, beyondTarget } = precomputed);
    for (const [k, v] of precomputed.dueBuckets) {
      dueBuckets.set(k, v);
    }
  }
  for (const c of precomputed ? [] : cards || []) {
    const cid = cardId(c);
    if (seen.has(cid)) continue;
    seen.add(cid);
    const rec = (stats[cid] &&
                 typeof stats[cid] === "object")
      ? stats[cid] : {};
    if (cleanBool(rec.suspended)) continue;
    total++;
    const right = safeNum(rec.right), wrong = safeNum(rec.wrong);
    if (right + wrong === 0) { unseen++; continue; }
    if (masteryBucket(rec) === "mastered") mastered++;
    else learning++;
    const dueKey = validDayKey(rec.due) || todayKey;
    if (targetKey) {
      if (dueKey <= targetKey) dueBeforeTarget++;
      else beyondTarget++;
    }
    if (dueKey <= todayKey) {
      dueToday++;
      if (dueKey < todayKey) overdue++;
      dueBuckets.set(todayKey,
        (dueBuckets.get(todayKey) || 0) + 1);
    } else {
      dueBuckets.set(dueKey,
        (dueBuckets.get(dueKey) || 0) + 1);
    }
  }
  const info = {
    active: cleaned !== null, plan: cleaned,
    targetDate: cleaned ? cleaned.target_date : "",
    daysLeft: null, studyDays: null,
    total, unseen, learning, mastered,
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
    info.dueBeforeTarget = dueBeforeTarget;
    info.beyondTarget = beyondTarget;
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
  // Explicit zero budget is a cap/disable: required pace
  // must not resurrect switched-off work (desktop parity).
  info.newQuota = cleaned.daily_new <= 0 ? 0 : Math.min(
    unseen, Math.max(cleaned.daily_new, info.requiredNew));
  info.reviewQuota = cleaned.daily_review <= 0 ? 0 : Math.min(
    dueToday, Math.max(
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
  // v3.10.384: projected finish at the user's own pace,
  // simulated day by day like desktop (v3.7.7 there): new
  // cards are taken in at daily_new per day from today, and
  // existing reviews are cleared at daily_review per day
  // but never before their due date.  The old mobile
  // ceil(load / quota) arithmetic claimed reviews due next
  // week were already cleared today — measured: 10 cards
  // due 2027-01-09 with a 2027-01-10 target read finish
  // 2026-12-30, slack 11, status done on the phone vs
  // finish 2027-01-09, slack 1, on_track on desktop.
  // Review scope is unchanged: due on/before the target,
  // or due today for a quota-only plan.  A zero budget
  // with work left never finishes.
  const reviewLoad = target ? info.dueBeforeTarget : dueToday;
  const never = Boolean(
    (unseen && cleaned.daily_new <= 0) ||
    (reviewLoad && cleaned.daily_review <= 0));
  let finish = null;
  if (!never) {
    let lastOffset = -1;
    if (unseen) {
      lastOffset = Math.max(lastOffset,
        ceilDiv(unseen, cleaned.daily_new) - 1);
    }
    if (reviewLoad) {
      const horizonKey = target ? targetKey : todayKey;
      const buckets = [];
      for (const [key, count] of dueBuckets) {
        if (key <= horizonKey) {
          buckets.push([Math.round(
            (parseDayKey(key) - todayDate) / 86400000), count]);
        }
      }
      buckets.sort((a, b) => a[0] - b[0]);
      lastOffset = Math.max(lastOffset,
        reviewFinishOffset(buckets, cleaned.daily_review));
    }
    finish = addDays(todayDate, Math.max(0, lastOffset));
    info.projectedFinish = localDayKey(finish);
  }
  // "Done" means nothing left to learn and nothing coming
  // due within the plan horizon (desktop v3.7.2 QA):
  // all-learned-but-not-yet-due is resting, not finished,
  // when a review falls before the target (or there is no
  // target).  Reviews due only after the target do finish
  // the plan, as before.
  if (unseen === 0 && dueToday === 0 &&
      (total === 0 ||
       (target && target >= todayDate &&
        info.dueBeforeTarget === 0))) {
    info.status = "done";
  }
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
  const plannedPerDay = cleaned.daily_new <= 0 ? 0 : Math.max(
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
// v3.10.458: pack/deck names ride inside line-structured
// share text; a name with newlines could inject a fake
// "分享碼：" line ahead of the real one (desktop _single_line
// already collapsed them, the phone kept them).
function shareSingleLine(v) {
  return displaySafe(shareScalar(v)).replace(/\s+/g, " ").trim();
}
function shareSliceField(text) {
  // Cap by code point like desktop, never splitting a
  // surrogate pair (an emoji field used to end in a lone
  // surrogate at the UTF-16 unit cap).
  return text.length <= SHARE_MAX_FIELD ? text
    : [...text].slice(0, SHARE_MAX_FIELD).join("");
}
function shareCardFieldsChecked(card) {
  const fields = shareCardFields(card);
  const src = card || {};
  const raw = [src.question ?? src.q ?? "", src.answer ?? src.a ?? "",
               cardHint(src)];
  const truncated = raw.some((v) => {
    const text = displaySafe(shareScalar(v));
    return text.length > SHARE_MAX_FIELD &&
      [...text].length > SHARE_MAX_FIELD;
  }) ||
    (Array.isArray(src.tags) && (src.tags.length > 32 ||
      src.tags.some((t) => [...String(t)].length > 64)));
  return [fields, truncated];
}
function shareScalar(v) {
  return (typeof v === "string" || typeof v === "number" ||
          typeof v === "boolean") ? String(v) : "";
}
function shareCardFields(card) {
  const src = card || {};
  const question = src.question ?? src.q ?? "";
  const answer = src.answer ?? src.a ?? "";
  const tags = [];
  for (const raw of (Array.isArray(src.tags)
      ? src.tags.slice(0, 1000) : [])) {
    if (tags.length >= 32) break;
    const tag = cleanTagName(displaySafe(shareScalar(raw)));
    const capped = [...tag].slice(0, 64).join("");
    if (capped && !tags.includes(capped)) tags.push(capped);
  }
  return {
    // v3.10.12: share packs are untrusted input — clean
    // bidi/control like every other import path.
    question: shareSliceField(
      displaySafe(shareScalar(question))),
    answer: shareSliceField(
      displaySafe(shareScalar(answer))),
    tags: tags.slice(0, 32),
    hint: shareSliceField(displaySafe(shareScalar(cardHint(src)))),
    cloze: cleanBool(src.cloze),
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
  let eligible = 0, truncatedCards = 0, totalCards = 0;
  for (const card of cards || []) {
    totalCards++;
    const [fields, wasTruncated] = shareCardFieldsChecked(card);
    if (wasTruncated) truncatedCards++;
    if (!fields.question.trim() || !fields.answer.trim()) {
      continue;
    }
    eligible++;
    if (entries.length >= SHARE_MAX_CARDS) continue;
    const index = entries.length;
    entries.push(fields);
    for (const side of ["question", "answer"]) {
      for (const img of extractImageRefs(fields[side])) {
        if (/^data:/i.test(img.reference)) continue;
        images.push({ card_index: index, side,
                      alt: img.alt,
                      reference: img.reference });
      }
    }
  }
  const cleanName = shareSingleLine(name);
  return {
    app: "cardmark", kind: SHARE_KIND,
    share_version: SHARE_VERSION, app_version: "3.10.495",
    name: [...cleanName].slice(0, 120).join("") ||
      "CardMark deck",
    exported_at: exportedAt || new Date().toISOString(),
    card_count: entries.length, cards: entries,
    // v3.10.25: truncation is disclosed, never silent.
    original_card_count: totalCards,
    dropped_cards: Math.max(0, totalCards - entries.length),
    truncated: truncatedCards > 0 ||
      totalCards > entries.length ||
      [...cleanName].length > 120,
    truncated_cards: truncatedCards,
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
  let truncatedCards = 0;
  for (const entry of data.cards) {
    if (cards.length >= SHARE_MAX_CARDS) break;
    if (!entry || typeof entry !== "object") continue;
    const [f, wasTruncated] = shareCardFieldsChecked(entry);
    if (!f.question.trim() || !f.answer.trim()) continue;
    if (wasTruncated) truncatedCards++;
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
    // v3.10.458: cap like desktop — a hostile pack listed
    // 50,000 image references and the preview repeated the
    // inflated count (and held them all in memory).
    if (images.length >= 2 * SHARE_MAX_CARDS) break;
    if (entry && typeof entry === "object" &&
        typeof entry.reference === "string" && entry.reference) {
      images.push({
        card_index: safeNum(entry.card_index),
        side: String(entry.side || "question"),
        alt: displaySafe(String(entry.alt || "")),
        reference: displaySafe(String(entry.reference)).slice(0, 2000),
      });
    }
  }
  if (!images.length) {
    cards.forEach((card, index) => {
      for (const [side, text] of
           [["question", card.q], ["answer", card.a]]) {
        for (const img of extractImageRefs(text)) {
          // Embedded photo cards travel inside the card text;
          // counting them as missing files made the preview
          // warn about a placeholder that never appears.
          if (/^data:/i.test(img.reference)) continue;
          if (images.length >= 2 * SHARE_MAX_CARDS) break;
          images.push({ card_index: index, side,
                        alt: img.alt,
                        reference: img.reference });
        }
      }
    });
  }
  return {
    name: [...shareSingleLine(data.name)]
      .slice(0, 120).join("") || "CardMark deck",
    cards, images, cardCount: cards.length,
    droppedCards: Math.max(0, data.cards.length - cards.length) +
      Math.max(safeNum(data.dropped_cards),
        Math.max(0, safeNum(data.original_card_count) -
          data.cards.length)),
    truncatedCards: truncatedCards +
      Math.max(0, safeNum(data.truncated_cards)),
    exportedAt: displaySafe(String(data.exported_at || "")),
    appVersion: displaySafe(String(data.app_version || "")),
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
           droppedCards: parsed.droppedCards,
           truncatedCards: parsed.truncatedCards,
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
function sharePackTextFloor(pack) {
  // Lower bound on the pack JSON size in bytes (each field
  // code unit is at least one UTF-8 byte once escaped), so
  // callers can refuse a copy-sized code without first
  // stringifying + base64-encoding a whole photo deck just
  // to throw the result away.
  let floor = 0;
  for (const card of (pack && pack.cards) || []) {
    floor += String(card.question ?? card.q ?? "").length +
      String(card.answer ?? card.a ?? "").length +
      String(card.hint || "").length;
    if (floor > SHARE_CODE_MAX_CHARS) break;
  }
  return floor;
}
function encodeShareCode(pack) {
  // v3.10.458: symmetric with decode like desktop — this
  // used to happily produce a 240k code decodeShareCode
  // then rejects as too large.
  const json = JSON.stringify(pack);
  if (json.length > SHARE_CODE_MAX_CHARS * 3 / 4) {
    throw new Error("share code is too large");
  }
  const token = utf8ToBase64Url(json);
  if (token.length > SHARE_CODE_MAX_CHARS) {
    throw new Error("share code is too large");
  }
  return SHARE_CODE_PREFIX + token;
}
function decodeShareCode(text) {
  // v3.10.424: try every CM1. candidate like desktop — a
  // stray/truncated code earlier in the paste used to hide
  // the real one after it.
  const re = new RegExp(
    SHARE_CODE_PREFIX.replace(".", "\\.") +
    "[A-Za-z0-9_\\-]+", "g");
  let match, lastError = null, found = false;
  while ((match = re.exec(String(text || ""))) !== null) {
    found = true;
    const token = match[0].slice(SHARE_CODE_PREFIX.length);
    if (token.length > SHARE_CODE_MAX_CHARS) {
      lastError = new Error("share code is too large");
      continue;
    }
    try {
      return parseSharePack(base64UrlToUtf8(token));
    } catch (e) {
      lastError = /share/.test(String(e && e.message || ""))
        ? e : new Error(
          "share code is damaged (" + e.message + ")");
    }
  }
  if (!found) {
    throw new Error("no CardMark share code found in text");
  }
  throw lastError || new Error("share code is damaged");
}
function shareText(pack, language = "zh", includeCode = true) {
  const name = shareSingleLine(pack.name) || "CardMark deck";
  // The actual card list outranks a hand-written card_count
  // (desktop parity): a lying count printed "999 cards".
  const count = Array.isArray(pack.cards)
    ? pack.cards.length
    : Math.max(0, safeNum(pack.card_count));
  const imageCount = (pack.images || []).length;
  let code = "";
  if (includeCode && sharePackTextFloor(pack) <= 6000) {
    try { code = encodeShareCode(pack); }
    catch (e) { code = ""; }  // too large: file instead
    if (code.length > 8000) code = "";
  }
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
  // v3.10.424: same truncation disclosure + code label as
  // desktop share_text (mobile silently omitted both).
  const dropped = Math.max(0, safeNum(pack.dropped_cards));
  const shortened = Math.max(0, safeNum(pack.truncated_cards));
  if (pack.truncated || dropped > 0 || shortened > 0) {
    // Say which limit bit: "0 cards left out" when only a
    // long card was shortened reads as a contradiction.
    const detail = dropped > 0 && shortened > 0
      ? (language === "en"
        ? `${dropped} card(s) left out, ${shortened} shortened`
        : `${dropped} 張卡未包含，${shortened} 張被截短`)
      : dropped > 0
        ? (language === "en" ? `${dropped} card(s) left out`
                             : `${dropped} 張卡未包含`)
        : shortened > 0
          ? (language === "en"
            ? `${shortened} long card(s) shortened`
            : `${shortened} 張太長的卡被截短`)
          : (language === "en" ? "some content was cut"
                               : "部分內容被截短");
    lines.push(language === "en"
      ? `Note: this pack was truncated at the share limits (${detail}).`
      : `注意：此分享包已達上限截斷（${detail}）。`);
  }
  if (code) {
    lines.push(language === "en" ? "Share code:" : "分享碼：");
    lines.push(code);
  }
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
      const checked = checkTypedForCard(typed, card.a, !!card.cloze);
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
      return event(result, card, points, true);
    },
    skip() {
      if (game.done || !game.current) return event("done", null);
      const card = game.current;
      game.skipped++; game.combo = 0;
      spawn();
      return event("skipped", card, 0, true);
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
  function event(result, card, points = 0, reveal = false) {
    // v3.7.8: expected only once settled (correct / near /
    // wrong / skipped); an empty attempt stays "".
    return { result, card, points, score: game.score,
             combo: game.combo, bestCombo: game.bestCombo,
             correct: game.correct, near: game.near,
             wrong: game.wrong, skipped: game.skipped,
             attempts: game.attempts,
             remaining: Math.round(game.remaining * 10) / 10,
             done: game.done,
             expected: card && reveal ? speechText(card.a) : "" };
  }
  spawn();
  return game;
}
function checkTypedForCard(typed, expected, cloze = false) {
  // v3.7.0 regression: multi-blank cloze ("France; Germany")
  // accepted just one part via the alternatives splitter.
  if (!cloze) return checkTypedAnswer(typed, expected);
  const parts = String(typedSourceText(expected) || "")
    .split(/[;；]/).map(normalizeTypedAnswer).filter(Boolean);
  if (parts.length < 2) return checkTypedAnswer(typed, expected);
  const display = typedSourceText(expected) ||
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
const DECK_COVER_GLYPHS = { book: "book", star: "star",
  flame: "flame", globe: "globe", target: "target",
  cards: "cards", bulb: "bulb", moon: "moon" };
const DECK_COVER_MAX = 200;
// v3.10.437: cover choices are colour/icon-only buttons, so
// the aria-label is the whole spoken name.  The stored ids
// ("ink", "book") are English code names; speak them in the
// UI language (mirrors flashdrill.deck_cover_label).
const DECK_COVER_COLOR_LABELS = {
  ink: ["墨黑", "Ink black"], coral: ["珊瑚紅", "Coral"],
  amber: ["琥珀黃", "Amber"], mint: ["薄荷綠", "Mint"],
  sky: ["天空藍", "Sky blue"], violet: ["紫羅蘭", "Violet"],
  rose: ["玫瑰粉", "Rose"], teal: ["藍綠色", "Teal"],
};
const DECK_COVER_ICON_LABELS = {
  book: ["書本", "Book"], star: ["星星", "Star"],
  flame: ["火焰", "Flame"], globe: ["地球", "Globe"],
  target: ["靶心", "Target"], cards: ["字卡", "Cards"],
  bulb: ["燈泡", "Light bulb"], moon: ["月亮", "Moon"],
};
function coverKey(value) {
  // v3.10.486: one key spelling everywhere, counted in
  // characters — slice(0, 512) counted UTF-16 units, so an
  // emoji path was cut at 256 emoji, possibly mid-character.
  return [...String(value ?? "").trim()].slice(0, 512).join("");
}
function coverId(value) {
  // Look-alike spellings of a known id are that id: a
  // hand-edited " Sky " / full-width "ＳＴＡＲ" used to drop
  // the whole custom cover back to the derived default.
  return String(value ?? "").trim()
    .replace(/[！-～]/g,
             (ch) => String.fromCharCode(ch.charCodeAt(0) - 0xFEE0))
    .toLowerCase();
}
function deckCoverGlyphColor(color) {
  // Readable icon ink on one cover colour: every glyph was
  // drawn white, 2.0-2.8:1 on amber/mint/teal/coral —
  // washed out next to the desktop's ink on light fills.
  // Ink wins on every cover colour except ink itself.
  return coverId(color) === "ink" ? "#ffffff" : "#111111";
}
function deckCoverLabel(kind, name, lang) {
  const table = kind === "color"
    ? DECK_COVER_COLOR_LABELS : DECK_COVER_ICON_LABELS;
  const pair = table[coverId(name)];
  if (!pair) return String(name || "");
  return lang === "en" ? pair[1] : pair[0];
}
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
           glyph: DECK_COVER_GLYPHS[icon],
           glyphColor: deckCoverGlyphColor(color[0]),
           custom: false };
}
function cleanDeckCover(raw, deckKey = "") {
  if (raw && typeof raw === "object" && !Array.isArray(raw)) {
    const color = DECK_COVER_COLORS.find(
      ([name]) => name === coverId(raw.color));
    const icon = coverId(raw.icon);
    if (color && DECK_COVER_ICONS.includes(icon)) {
      return { color: color[0], icon, colorHex: color[1],
               glyph: DECK_COVER_GLYPHS[icon],
               glyphColor: deckCoverGlyphColor(color[0]),
               custom: true };
    }
  }
  return coverDefault(coverKey(deckKey));
}
function cleanDeckCovers(raw) {
  const covers = {};
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) {
    return covers;
  }
  for (const [key, value] of Object.entries(raw)) {
    const deckKey = coverKey(key);
    if (!deckKey || !value || typeof value !== "object") continue;
    const color = coverId(value.color);
    const icon = coverId(value.icon);
    if (!DECK_COVER_COLORS.some(([name]) => name === color) ||
        !DECK_COVER_ICONS.includes(icon)) continue;
    // A repeat of an already-kept key (spelled with
    // different surrounding spaces) updates it instead of
    // eating a second slot at the cap — 200 spellings of
    // one deck used to fill the cap and drop every other
    // deck's cover.  Only a new key past the cap is
    // refused; later repeats of kept keys still land.
    if (!(deckKey in covers) &&
        Object.keys(covers).length >= DECK_COVER_MAX) continue;
    delete covers[deckKey];
    setOwn(covers, deckKey, { color, icon });
  }
  return covers;
}
function deckCoverFor(covers, deckKey) {
  // v3.8.5: look up the one cover (cleanDeckCover validates
  // it) instead of re-cleaning the whole covers map for
  // every deck row on every render.  The lookup key is the
  // cleaned spelling, like the stored one (v3.10.486).
  const key = coverKey(deckKey);
  const raw = covers && typeof covers === "object" &&
    !Array.isArray(covers)
    ? (covers[key] ?? covers[String(deckKey ?? "")])
    : null;
  return cleanDeckCover(raw, key);
}
function setDeckCover(covers, deckKey, color, icon) {
  const cleaned = cleanDeckCovers(covers);
  const key = coverKey(deckKey);
  if (!key) return cleaned;
  color = coverId(color);
  icon = coverId(icon);
  if (DECK_COVER_COLORS.some(([name]) => name === color) &&
      DECK_COVER_ICONS.includes(icon)) {
    // At the cap the newest choice must stick: a 201st
    // cover used to show until reload, then the next
    // clean cut the map back to the first 200 and the
    // cover just picked vanished.  Evict the oldest
    // entry (often an orphan from a deleted deck) and
    // mark the picked one most-recent.
    delete cleaned[key];
    while (Object.keys(cleaned).length >= DECK_COVER_MAX) {
      delete cleaned[Object.keys(cleaned)[0]];
    }
    setOwn(cleaned, key, { color, icon });
  } else {
    delete cleaned[key];
  }
  return cleaned;
}
const TODAY_DEFAULT_REVIEW = 40, TODAY_DEFAULT_NEW = 10;
const TODAY_MAX_SESSION = 200;
const _shuffleKeyCache = new WeakMap();
function smartShuffle(cards, seed = "", limit) {
  // Precompute hash keys once (a comparator re-hashing per
  // comparison made 5000-card shuffles crawl).  v3.8.5: an
  // optional limit keeps only that prefix in a bounded heap
  // (today's picks need <=200 of a 20,000-card shuffle);
  // the prefix is identical to the full shuffle's.
  // v3.10.384: the today seeds are date-scoped, so the same
  // keys were re-hashed on every aggregate frame; cache per
  // card (verified against its current id, like cardId).
  const entries = (cards || []).map((card) => {
    const id = cardId(card);
    let hit = card && typeof card === "object"
      ? _shuffleKeyCache.get(card) : null;
    if (!hit || hit.id !== id) {
      hit = { id, keys: new Map() };
      if (card && typeof card === "object") {
        _shuffleKeyCache.set(card, hit);
      }
    }
    let key = hit.keys.get(seed);
    if (key === undefined) {
      if (hit.keys.size >= 4) hit.keys.clear();
      key = coverHash(seed + "\0" + id);
      hit.keys.set(seed, key);
    }
    return { card, id, key };
  });
  const cmp = (a, b) => a.key - b.key ||
    (a.id < b.id ? -1 : a.id > b.id ? 1 : 0);
  const picked = Number.isFinite(limit) &&
      limit < entries.length
    ? topK(entries, Math.max(0, limit), cmp)
    : entries.sort(cmp);
  return picked.map((entry) => entry.card);
}
function todayRecommendation(cards, stats, daily, plan,
                             today = new Date(), precomputed,
                             pools) {
  stats = stats || {};
  // v3.10.384: dashboard already computed the forecast for
  // the plan card in the same aggregate pass; recomputing
  // it here doubled the scan (~30ms at 20,000 cards).
  const info = precomputed ||
    studyPlanForecast(cards, stats, daily, plan, today);
  let reviewQuota = info.active ? info.reviewQuota
    : TODAY_DEFAULT_REVIEW;
  let newQuota = info.active ? info.newQuota : TODAY_DEFAULT_NEW;
  reviewQuota = Math.max(0, Math.min(TODAY_MAX_SESSION,
                                     reviewQuota));
  newQuota = Math.max(0, Math.min(TODAY_MAX_SESSION - reviewQuota,
                                  newQuota));
  // v3.8.5: one classification pass over unique cards, then
  // bounded picks — this runs on every render (today card),
  // and used to build a unique Map, sort every mistake, and
  // fully shuffle the due and fresh pools (20,000 cards) to
  // show a count and pick at most 200.
  const mistakeCap = reviewQuota
    ? Math.max(1, Math.ceil(reviewQuota / 2)) : 0;
  // Backfill can draw review cards up to the whole target
  // when fresh cards run short, so bound pools by target.
  // Mistake ranking and due/fresh classification share this
  // one pass (a mistake card is never also due/fresh).
  const rankedMistakes = pools ? pools.rankedMistakes : [];
  let mistakeTotal = pools ? pools.mistakeTotal : 0;
  const due = pools ? pools.due : [];
  const fresh = pools ? pools.fresh : [];
  const seen = new Set();
  const todayKey = localDayKey(today);
  let uniqueIndex = 0;
  for (const card of pools ? [] : cards || []) {
    const id = cardId(card);
    if (seen.has(id)) continue;
    seen.add(id);
    const index = uniqueIndex++;
    const rec = stats[id];
    if (rec && cleanBool(rec.suspended)) continue;
    const score = mistakeScore(rec);
    if (score > 0) {
      mistakeTotal++;
      rankedMistakes.push({ card, index, score,
        lastWrong: lastWrongKey(rec, todayKey) });
      continue;
    }
    const seenCard = rec &&
      safeNum(rec.right) + safeNum(rec.wrong) > 0;
    if (!seenCard) fresh.push(card);
    else if (isDueOn(rec, todayKey)) due.push(card);
  }
  const mistakeCmp = (a, b) => b.score - a.score ||
    (b.lastWrong < a.lastWrong ? -1 :
     b.lastWrong > a.lastWrong ? 1 : 0) ||
    a.index - b.index;
  const mistakes = {
    cards: topK(rankedMistakes, reviewQuota + newQuota,
                mistakeCmp).map((r) => r.card),
    total: mistakeTotal,
  };
  const seed = todayKey;
  const dueShuffled = smartShuffle(due, seed + ":due",
                                   reviewQuota + newQuota);
  const newShuffled = smartShuffle(fresh, seed + ":new",
                                   newQuota);
  const pickedM = mistakes.cards.slice(0, mistakeCap);
  const pickedD = dueShuffled.slice(
    0, Math.max(0, reviewQuota - pickedM.length));
  const pickedN = newShuffled.slice(0, newQuota);
  const picked = [...pickedM, ...pickedD, ...pickedN];
  const target = reviewQuota + newQuota;
  if (picked.length < target) {
    const chosen = new Set(picked.map((c) => cardId(c)));
    // New cards never backfill past their quota (mirrors desktop).
    // mistakes.cards / dueShuffled hold the top `target`,
    // which bounds any backfill.
    for (const [pool, bucket] of [[mistakes.cards, pickedM],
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
           availableMistakes: mistakes.total,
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
const SESSION_MAX_QUEUE = 50000;  // v3.8.5: a 20k deck
// resumes its whole queue (was truncated at 10,000)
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
  const counts = clampSessionCounts(
    input.reviewed, input.correct, queueIds.length);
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
           reviewed: counts.reviewed,
           correct: counts.correct,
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
  // Cards deleted since saving shrink the queue; the counters
  // shrink with it instead of restoring impossible progress.
  const counts = clampSessionCounts(
    clean.reviewed, clean.correct, cards.length);
  return { deckIndex, deckId: deck.id || clean.deckId,
           deckName: deck.name || clean.deckName,
           mode: clean.mode, practiceKind: clean.practiceKind,
           queueIds, cards, index, revealed: false,
           reviewed: counts.reviewed, correct: counts.correct,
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
// Unified assessment lock: while an exam, a generated test, or
// a typed (write/spell/dictation) session is running, nothing
// outside the answer path may surface answer content — search,
// the card browser, edit, export, backup, share and print all
// gate on this one predicate instead of checking exam alone.
function assessmentLock(sessions) {
  const s = sessions && typeof sessions === "object" ? sessions : {};
  const kind = s.exam ? "exam" : s.test ? "test"
    : s.typed ? "typed" : s.learn ? "learn"
    : s.mc ? "mc" : null;
  return { locked: !!kind, kind, showAnswers: !kind };
}
function isExamLocked(exam) { return !!exam; }
// v3.10.13: the assessment lock is shared across tabs.  The
// owning tab publishes {kind, tabId, expiresAt} and heartbeats
// it; other tabs treat an unexpired foreign record as locked
// (no answer surfaces, no second assessment).  Expiry bounds
// a crashed tab's lock; pagehide removes it immediately.
// v3.10.16: background tabs throttle timers to ~60s, so a
// 15s TTL expired mid-exam and unlocked other tabs.
const ASSESSMENT_LOCK_TTL_MS = 90000;
function makeAssessmentLockRecord(kind, tabId, now = Date.now()) {
  if (!["exam", "test", "typed", "learn", "mc"].includes(kind)) return null;
  const at = Number(now);
  if (!Number.isFinite(at) || !tabId) return null;
  return { kind, tabId: String(tabId),
           expiresAt: at + ASSESSMENT_LOCK_TTL_MS };
}
function parseAssessmentLockRecord(raw, now = Date.now(),
                                   ownTabId = "") {
  let data = raw;
  if (typeof raw === "string") {
    if (!raw.trim()) return null;
    try { data = JSON.parse(raw); } catch (e) { return null; }
  }
  if (!data || typeof data !== "object" || Array.isArray(data)) {
    return null;
  }
  if (!["exam", "test", "typed", "learn", "mc"].includes(data.kind)) return null;
  if (!data.tabId || String(data.tabId) === String(ownTabId)) {
    return null;
  }
  const expiresAt = Number(data.expiresAt);
  if (!Number.isFinite(expiresAt) || expiresAt <= Number(now)) {
    return null;
  }
  return { kind: data.kind, tabId: String(data.tabId),
           expiresAt };
}
// v3.10.25: per-tab lock records — any unexpired foreign
// record locks; one tab finishing removes only its own.
function pickRemoteAssessmentLock(records, now = Date.now(),
                                  ownTabId = "") {
  let best = null;
  for (const raw of Array.isArray(records) ? records : []) {
    const rec = parseAssessmentLockRecord(raw, now, ownTabId);
    if (rec && (!best || rec.expiresAt > best.expiresAt)) {
      best = rec;
    }
  }
  return best;
}
// Radiogroup keyboard arithmetic (cover colour/icon pickers):
// arrows move+select with wrap, Home/End jump; anything else
// returns null so Tab/Enter/Space keep native behaviour.
function radioGroupTarget(count, current, key) {
  const n = Math.floor(Number(count));
  if (!Number.isFinite(n) || n <= 0) return null;
  const at = Math.floor(Number(current));
  const from = Number.isFinite(at) && at >= 0 && at < n ? at : 0;
  if (key === "ArrowRight" || key === "ArrowDown") {
    return (from + 1) % n;
  }
  if (key === "ArrowLeft" || key === "ArrowUp") {
    return (from - 1 + n) % n;
  }
  if (key === "Home") return 0;
  if (key === "End") return n - 1;
  return null;
}
// v3.9.1: answer-showing games (Match/Blocks/Sprint) may not
// open while any answer session is live — assessment
// (exam/test/typed) or Learn/MC, whose pending commit the
// game's bumpSession used to cancel and leave stuck.  Returns
// the blocking kind, or null when entry is safe.
function gameEntryBlockedKind(sessions) {
  const s = sessions && typeof sessions === "object" ? sessions : {};
  if (s.exam) return "exam";
  if (s.test) return "test";
  if (s.typed) return "typed";
  if (s.learn) return "learn";
  if (s.mc) return "mc";
  return null;
}
// v3.9.1: the one "what may be spoken now" resolver.  The
// answer side is speakable only once revealed; the question
// side is the Learn prompt when there is one (a reverse
// question's prompt is the definition, so slow replay can
// never speak the correct option).  "" means stay silent.
function speakableText(opts) {
  const o = opts && typeof opts === "object" ? opts : {};
  const card = o.card && typeof o.card === "object" ? o.card : null;
  if (!card) return "";
  if (o.which === "answer") {
    // Learn reverse: revealed side is the question, so speak
    // that, not the prompt already on screen (v3.10.384).
    return o.revealed
      ? speechText(o.reverse ? card.q : card.a) : "";
  }
  return speechText(o.learnPrompt != null ? o.learnPrompt : card.q);
}
// v3.10.403: speechSynthesis reports failures through
// utterance.onerror, which used to be unhandled — tapping
// the speaker on a device whose voice engine fails (no voice
// for the language, audio busy) did nothing at all.  Our own
// cancel() (new reading / card change) also fires an error
// on the previous utterance; that one must stay silent.
function ttsErrorKind(error) {
  const name = typeof error === "string" ? error
    : (error && typeof error.error === "string"
       ? error.error : "");
  return name === "canceled" || name === "cancelled" ||
    name === "interrupted" ? "cancelled" : "failed";
}
// v3.10.441: pick a voice that can actually read this
// language.  getVoices() is empty until the engine loads
// (first tap used to fall back to the default voice), and
// when the list is loaded but has no voice for the card's
// language, speaking anyway reads it with the wrong
// language's voice — garbled, with no explanation.  States:
// "match" (exact, else same primary language), "loading"
// (list not ready yet), "missing" (loaded, none fits).
function ttsVoicePick(voices, lang) {
  const list = (Array.isArray(voices) ? voices : [])
    .filter((v) => v && typeof v.lang === "string" && v.lang);
  if (!list.length) return { voice: null, state: "loading" };
  const want = String(lang || "").toLowerCase().replace("_", "-");
  const primary = want.split("-")[0];
  const norm = (v) => v.lang.toLowerCase().replace("_", "-");
  const voice = list.find((v) => norm(v) === want) ||
    list.find((v) => norm(v).split("-")[0] === primary) || null;
  return voice ? { voice, state: "match" }
    : { voice: null, state: "missing" };
}
// Plain name of the card's language for the no-voice note,
// in the UI language (never a BCP-47 code).
function ttsLanguageName(lang, uiLang) {
  const primary = String(lang || "").toLowerCase()
    .replace("_", "-").split("-")[0];
  const names = { zh: ["中文", "Chinese"], en: ["英文", "English"],
    ja: ["日文", "Japanese"], ko: ["韓文", "Korean"],
    ru: ["俄文", "Russian"], uk: ["烏克蘭文", "Ukrainian"],
    el: ["希臘文", "Greek"], he: ["希伯來文", "Hebrew"],
    ar: ["阿拉伯文", "Arabic"], fa: ["波斯文", "Persian"],
    th: ["泰文", "Thai"], hi: ["印地文", "Hindi"],
    bn: ["孟加拉文", "Bengali"], pa: ["旁遮普文", "Punjabi"],
    gu: ["古吉拉特文", "Gujarati"], or: ["奧里亞文", "Odia"],
    ta: ["泰米爾文", "Tamil"], te: ["泰盧固文", "Telugu"],
    kn: ["卡納達文", "Kannada"], ml: ["馬拉雅拉姆文", "Malayalam"],
    si: ["僧伽羅文", "Sinhala"], lo: ["寮文", "Lao"],
    my: ["緬甸文", "Burmese"], ka: ["喬治亞文", "Georgian"],
    am: ["阿姆哈拉文", "Amharic"], km: ["高棉文", "Khmer"],
    mn: ["蒙古文", "Mongolian"], hy: ["亞美尼亞文", "Armenian"],
    es: ["西班牙文", "Spanish"], de: ["德文", "German"],
    tr: ["土耳其文", "Turkish"], pl: ["波蘭文", "Polish"],
    hu: ["匈牙利文", "Hungarian"], cs: ["捷克文", "Czech"],
    ro: ["羅馬尼亞文", "Romanian"], pt: ["葡萄牙文", "Portuguese"],
    vi: ["越南文", "Vietnamese"], fr: ["法文", "French"] };
  const pair = names[primary];
  if (!pair) return uiLang === "en" ? "this language" : "這個語言";
  return uiLang === "en" ? pair[1] : pair[0];
}
// Session counters can never exceed the queue they describe:
// reviewed clamps to the queue length, correct to reviewed.
// Forged/shrunk session records (cards deleted since saving)
// would otherwise restore impossible progress like 99/2.
function clampSessionCounts(reviewed, correct, queueLength) {
  const cap = cleanSessionCount(queueLength);
  const done = Math.min(cap, cleanSessionCount(reviewed));
  return { reviewed: done,
           correct: Math.min(done, cleanSessionCount(correct)) };
}
// Cross-tab sync guard: does every queued card still belong to
// the (new) active deck?  An empty queue trivially belongs; the
// caller decides whether an empty queue should be rebuilt.
function queueBelongsToCards(queueCards, deckCards, byIdOut) {
  // Optional byIdOut Map is filled during the same walk so
  // the storage-sync path does not rebuild it right after.
  const ids = byIdOut || new Map();
  for (const c of Array.isArray(deckCards) ? deckCards : []) {
    if (c && typeof c === "object") ids.set(cardId(c), c);
  }
  return (Array.isArray(queueCards) ? queueCards : [])
    .every((c) => c && typeof c === "object" &&
                  ids.has(cardId(c)));
}
function examLockGate(exam) {
  const locked = isExamLocked(exam);
  return { locked, showAnswers: !locked };
}
// Motion polish: practice modes in mode-sheet order ("normal"
// is the home flashcard mode the tiles toggle back to), so a
// switch can slide in the direction of travel through the
// sheet instead of always sliding the same way.  Scope chips
// reuse PRACTICE_SCOPES order the same way.
const PRACTICE_MODE_ORDER = ["normal", "learn", "mc",
  "exam", "match"];
function modeSlideDirection(order, from, to) {
  const list = Array.isArray(order) ? order : [];
  const a = list.indexOf(from), b = list.indexOf(to);
  if (a < 0 || b < 0 || a === b) return 0;
  return b > a ? 1 : -1;
}
// Keyframes for the directional micro-slide.  A fresh switch
// enters from the side it is travelling towards (+1: from the
// right); an interrupted switch (currentX given) retargets
// from exactly where the previous slide had reached, so rapid
// mode hopping never snaps.  Transform/opacity only.
function modeSlideKeyframes(direction, currentX, currentOpacity) {
  const dir = direction > 0 ? 1 : direction < 0 ? -1 : 0;
  if (!dir) return null;
  const running = Number.isFinite(currentX);
  const fromX = running
    ? Math.max(-24, Math.min(24, currentX)) : dir * 16;
  const opacity = Number.isFinite(currentOpacity)
    ? Math.max(0, Math.min(1, currentOpacity)) : 1;
  return [
    { transform: "translate3d(" + fromX + "px,0,0)",
      opacity: Math.round(opacity * 45) / 100 },
    { transform: "translate3d(0,0,0)", opacity: 1 },
  ];
}
// Sheet height morph plan: content that grows/shrinks while a
// sheet is open animates the card height instead of jumping.
// Never morph on open (no real previous height), on close, on
// rotation/width change, or under reduced motion.
function sheetMorphPlan(plan) {
  const p = plan && typeof plan === "object" ? plan : {};
  if (!p.open || p.reducedMotion) return null;
  const from = Number(p.fromHeight), to = Number(p.toHeight);
  if (!Number.isFinite(from) || !Number.isFinite(to)) return null;
  if (from < 48 || to <= 0 || Math.abs(to - from) <= 1.5) {
    return null;
  }
  // v3.9.1: height morph is a layout animation; a scrollable
  // card (long list + frosted glass) or a huge jump snaps
  // instead of laying out every frame for 340ms.
  if (p.scrollable || Math.abs(to - from) > 180) return null;
  const fromW = Number(p.fromWidth), toW = Number(p.toWidth);
  if (Number.isFinite(fromW) && Number.isFinite(toW) &&
      Math.abs(toW - fromW) > 1) return null;
  return { from: Math.round(from), to: Math.round(to) };
}
// v3.10.453: the same layout-morph budget for the study
// card reveal and the MC feedback line.  Both animated
// height with no cap, so a photo/long answer (or a long
// correct answer in the feedback) laid out the whole
// column every frame for 300-340ms — the exact jank the
// sheet morph already refuses past 180px.  Small morphs
// still glide; huge ones snap and the answer/feedback
// rise (transform/opacity) carries the motion instead.
function heightMorphPlan(fromHeight, toHeight, reducedMotion) {
  if (reducedMotion) return null;
  const from = Number(fromHeight), to = Number(toHeight);
  if (!Number.isFinite(from) || !Number.isFinite(to)) return null;
  if (from < 0 || to <= 0 || Math.abs(to - from) <= 2) return null;
  if (Math.abs(to - from) > 180) return null;
  return { from: Math.round(from), to: Math.round(to) };
}
/* ---- v3.8.3: sheet drag physics ----
   Pure decisions first (Node-pinned); the DOM layer only
   paints transform + scrim.  Dragging down tracks 1:1,
   dragging up rubber-bands to a small cap so the sheet
   never lifts off the bottom edge.  Release closes on
   distance, on a downward flick, or on the projected
   landing point (offset + velocity carry); an upward
   flick is a change of mind and snaps back unless the
   sheet is already most of the way out. */
const SHEET_DRAG_FLICK_VELOCITY = 0.55;  // px per ms
function sheetDragOffset(dy) {
  const y = Number(dy);
  if (!Number.isFinite(y)) return 0;
  if (y >= 0) return y;
  return -26 * (1 - Math.exp(y / 72));
}
// Scrim strength while dragging: 1 at rest, 0 once the card
// has travelled most of its own height (min span so short
// sheets still fade gradually instead of blinking out).
function sheetScrimFactor(offset, cardHeight) {
  const y = Math.max(0, Number(offset) || 0);
  const h = Number(cardHeight);
  const span = Number.isFinite(h) && h > 0
    ? Math.max(220, h * 0.85) : 280;
  // v3.9.1: quantize to 0.05 steps — the scrim drives a
  // full-screen backdrop blur, so repainting it on every
  // pointermove at 120Hz drops drag frames; 20 steps is
  // visually identical.
  return Math.round(Math.max(0, Math.min(1, 1 - y / span))
    * 20) / 20;
}
function sheetDragRelease(input) {
  const o = input && typeof input === "object" ? input : {};
  const offset = Math.max(0, Number(o.offset) || 0);
  const velocity = Number.isFinite(Number(o.velocityY))
    ? Number(o.velocityY) : 0;
  const h = Number(o.cardHeight);
  const threshold = Number.isFinite(h) && h > 0
    ? Math.round(Math.min(260, Math.max(110, h * 0.34))) : 150;
  const projected = offset + Math.max(0, velocity) * 160;
  let close = offset >= threshold ||
    (velocity >= SHEET_DRAG_FLICK_VELOCITY && offset >= 18) ||
    (velocity > 0.25 && projected >= threshold);
  if (velocity <= -0.45 &&
      !(Number.isFinite(h) && h > 0 && offset >= h * 0.6)) {
    close = false;  // flicked back up: snap home
  }
  return { close, threshold,
           projected: Math.round(projected) };
}
// Gesture intent once the finger has moved: a downward,
// vertical-dominant move drags the sheet only from the
// grabber/header or when the card is scrolled to its top;
// anything else stays a scroll/tap and the sheet is still.
function sheetDragIntent(input) {
  const o = input && typeof input === "object" ? input : {};
  const dx = Number(o.dx), dy = Number(o.dy);
  if (!Number.isFinite(dx) || !Number.isFinite(dy)) return null;
  if (Math.abs(dx) < 6 && Math.abs(dy) < 6) return null;
  if (dy > 6 && dy > Math.abs(dx) * 1.2 &&
      (o.fromHandle || !(Number(o.scrollTop) > 0))) {
    return "drag";
  }
  return "scroll";
}
// One spring integration step (semi-implicit Euler, substeps
// capped at ~120Hz so 60Hz and 120Hz displays trace the
// same curve).  Velocity is px/s; the release velocity from
// the finger seeds it, so a flick carries through instead
// of restarting from rest.  Damping ratio < 1 overshoots a
// touch on snap-back (iOS rebound), 1 settles dead-on for
// the close travel.  Junk input settles immediately.
function sheetSpringStep(state, target, dtMs, opts) {
  const o = opts && typeof opts === "object" ? opts : {};
  let x = Number(state && state.x);
  let v = Number(state && state.v);
  const goal = Number(target);
  if (!Number.isFinite(x) || !Number.isFinite(goal)) {
    return { x: Number.isFinite(goal) ? goal : 0, v: 0,
             done: true };
  }
  if (!Number.isFinite(v)) v = 0;
  const stiffness = Number(o.stiffness) > 0
    ? Number(o.stiffness) : 210;
  const ratio = Number(o.dampingRatio) > 0
    ? Number(o.dampingRatio) : 0.86;
  const damping = 2 * ratio * Math.sqrt(stiffness);
  let dt = Number(dtMs);
  dt = Number.isFinite(dt) ? Math.min(50, Math.max(1, dt))
    : 16.7;
  const steps = Math.max(1, Math.ceil(dt / 8.34));
  const h = dt / steps / 1000;
  for (let i = 0; i < steps; i++) {
    v += (-stiffness * (x - goal) - damping * v) * h;
    x += v * h;
  }
  const done = Math.abs(x - goal) < 0.5 && Math.abs(v) < 14;
  return { x: done ? goal : x, v: done ? 0 : v, done };
}
/* ---- v3.10.384: edge-swipe-back for full pages ----
   Stats/match/blocks/sprint are pushed pages with a back
   pill; iOS pops them with a left-edge drag.  Pure
   decisions first: 24px edge zone, 10px slop subtracted
   from the follow offset (no lock jump, same rule as the
   swipe/sheet drags), rubber band left of rest, release
   closes past ~35% of the page or on a rightward flick,
   a leftward flick is a change of mind. */
const EDGE_BACK_ZONE_PX = 24;
const EDGE_BACK_SLOP_PX = 10;
function edgeBackOffset(dx) {
  const x = Number(dx);
  if (!Number.isFinite(x)) return 0;
  if (x >= 0) return Math.max(0, x - EDGE_BACK_SLOP_PX);
  return -18 * (1 - Math.exp(x / 64));
}
function edgeBackRelease(input) {
  const o = input && typeof input === "object" ? input : {};
  const offset = Math.max(0, Number(o.offset) || 0);
  const velocity = Number.isFinite(Number(o.velocityX))
    ? Number(o.velocityX) : 0;
  const w = Number(o.width);
  const threshold = Number.isFinite(w) && w > 0
    ? Math.round(Math.min(190, Math.max(90, w * 0.35))) : 130;
  const projected = offset + Math.max(0, velocity) * 160;
  let close = offset >= threshold ||
    (velocity >= 0.55 && offset >= 24) ||
    (velocity > 0.25 && projected >= threshold);
  if (velocity <= -0.45 && offset < threshold * 1.6) {
    close = false;  // flicked back left: stay
  }
  return { close, threshold,
           projected: Math.round(projected) };
}
// translateX twin of transformTranslateY, for re-grabbing
// a page mid edge-spring-back where it actually is.
function transformTranslateX(transform) {
  const text = String(transform || "");
  const match = text.match(/matrix(?:3d)?\(([^)]+)\)/);
  if (!match) return 0;
  const parts = match[1].split(",").map((x) => Number(x.trim()));
  const tx = text.startsWith("matrix3d") ? parts[12] : parts[4];
  return Number.isFinite(tx) ? tx : 0;
}
// WCAG contrast ratio for #rgb/#rrggbb pairs, so the theme
// tokens (secondary text, chips, status colours) stay
// verifiably readable in both light and night.
function contrastRatio(fg, bg) {
  const lum = (hex) => {
    const m = /^#([0-9a-f]{3}|[0-9a-f]{6})$/i
      .exec(String(hex || "").trim());
    if (!m) return null;
    let h = m[1];
    if (h.length === 3) h = h.split("").map((c) => c + c).join("");
    const chan = [0, 2, 4].map((i) => {
      const c = parseInt(h.slice(i, i + 2), 16) / 255;
      return c <= 0.03928 ? c / 12.92
        : Math.pow((c + 0.055) / 1.055, 2.4);
    });
    return 0.2126 * chan[0] + 0.7152 * chan[1] +
      0.0722 * chan[2];
  };
  const a = lum(fg), b = lum(bg);
  if (a === null || b === null) return NaN;
  return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
}

/* ---- v3.8.4 accessibility & motion completeness ----
   Pure reduced-motion decisions (Node-pinned); the DOM layer
   only applies them.  Reduced motion never changes a state
   machine: sheets still open/close, Blocks still lands on
   the same deadline, scrolling still lands on the card —
   only the travel between states is removed. */
function reducedMotionScrollBehavior(reduced) {
  return reduced ? "auto" : "smooth";
}
function sheetHideDelay(reduced) {
  // v3.10.110: covers the 280ms slide-down exit; the
  // closing layer blocks taps for the whole travel.
  return reduced ? 0 : 300;
}
// Blocks fall is continuous motion, so under reduced motion
// the block waits at the top (danger tint still warns as the
// deadline nears) and lands exactly when it always did.
function blocksDrawRatio(y, reduced) {
  const v = Number(y);
  if (reduced || !Number.isFinite(v)) return 0;
  return Math.max(0, Math.min(1, v));
}

/* ---- v3.8.5 speed & scale (20,000-card frame budget) ----
   Pure helpers the DOM layer and the big pure scans share:
   - due checks compare ISO day strings against ONE today key
     (was: a regex + localDayKey() Date format per card, in
     every summary pass of every render);
   - topK keeps only the k best rows in a bounded heap, so a
     20-card Learn round / 30 search rows / 100 browser rows
     never sort 20,000 entries (exact prefix of the full
     sort whenever the comparator breaks ties by index);
   - persist/frame schedulers coalesce bursts (rapid grading)
     into one write / one aggregate refresh, off the tap frame,
     with a bounded delay and a synchronous flush for
     pagehide, so nothing is lost on close;
   - the persisted state drops the top-level cards alias
     (healState re-derives it from the active deck), halving
     the JSON a photo/20k deck serialises, writes and parses. */
// v3.10.384: stored-day parser mirroring desktop
// _parse_day.  Desktop accepts the ISO shapes other ends /
// hand edits produce — "2027-01-09", "20270109", datetimes
// ("2027-01-09T00:30+08:00", calendar day as written, no
// timezone conversion), surrounding whitespace and ISO
// week dates ("2027-W01-5", "2027W015", "2027-W01") —
// while mobile only accepted strict YYYY-MM-DD and healed
// everything else to due-now, so the same synced deck
// showed different due counts per end (measured: due
// "20270109" not-due on desktop, due-now on the phone).
// Junk and impossible days (2027-02-31, week 53 of a
// 52-week year) still heal to null.  Returns the
// normalized YYYY-MM-DD key or null; civil-ordinal math,
// no Date.
function _daysFromCivil(year, month, day) {
  // Howard Hinnant's algorithm: days since 1970-01-01.
  const y = month <= 2 ? year - 1 : year;
  const era = Math.floor(y / 400);
  const yoe = y - era * 400;
  const mp = (month + 9) % 12;
  const doy = Math.floor((153 * mp + 2) / 5) + day - 1;
  const doe = yoe * 365 + Math.floor(yoe / 4) -
    Math.floor(yoe / 100) + doy;
  return era * 146097 + doe - 719468;
}
function _civilFromDays(days) {
  const z = days + 719468;
  const era = Math.floor(z / 146097);
  const doe = z - era * 146097;
  const yoe = Math.floor((doe - Math.floor(doe / 1460) +
    Math.floor(doe / 36524) - Math.floor(doe / 146096)) / 365);
  const y = yoe + era * 400;
  const doy = doe - (365 * yoe + Math.floor(yoe / 4) -
    Math.floor(yoe / 100));
  const mp = Math.floor((5 * doy + 2) / 153);
  const day = doy - Math.floor((153 * mp + 2) / 5) + 1;
  const month = mp + (mp < 10 ? 3 : -9);
  return [month <= 2 ? y + 1 : y, month, day];
}
function _dayKeyOf(year, month, day) {
  if (year < 1 || year > 9999 || month < 1 || month > 12 ||
      day < 1 || day > 31) return null;
  const leap = year % 4 === 0 &&
    (year % 100 !== 0 || year % 400 === 0);
  const days = [31, leap ? 29 : 28, 31, 30, 31, 30,
                31, 31, 30, 31, 30, 31][month - 1];
  if (day > days) return null;
  const pad = (n, w) => String(n).padStart(w, "0");
  return pad(year, 4) + "-" + pad(month, 2) + "-" + pad(day, 2);
}
const _dayValueCache = new Map();
function parseDayValue(value) {
  if (value == null) return null;
  // Aggregate scans parse every card's due day per frame;
  // due strings repeat heavily, memoise bounded.
  if (typeof value === "string" && value.length <= 32) {
    const hit = _dayValueCache.get(value);
    if (hit !== undefined) return hit;
    const parsed = _parseDayValue(value);
    if (_dayValueCache.size >= 1024) _dayValueCache.clear();
    _dayValueCache.set(value, parsed);
    return parsed;
  }
  return _parseDayValue(value);
}
function _parseDayValue(value) {
  const text = String(value).trim();
  if (!text) return null;
  let m = /^(\d{4})-(\d{2})-(\d{2})(?:[Tt ].*)?$/.exec(text) ||
          /^(\d{4})(\d{2})(\d{2})$/.exec(text);
  if (m) return _dayKeyOf(+m[1], +m[2], +m[3]);
  m = /^(\d{4})-W(\d{2})(?:-(\d))?$/.exec(text) ||
      /^(\d{4})W(\d{2})(\d)?$/.exec(text);
  if (!m) return null;
  const year = +m[1], week = +m[2];
  const dow = m[3] === undefined ? 1 : +m[3];
  if (week < 1 || week > 53 || dow < 1 || dow > 7) return null;
  // ISO weeks: week 1 contains Jan 4; a year has 53 weeks
  // iff Jan 1 is Thursday, or Wednesday in a leap year.
  const jan1Dow = ((_daysFromCivil(year, 1, 1) + 3) % 7 + 7) % 7 + 1;
  const leap = year % 4 === 0 &&
    (year % 100 !== 0 || year % 400 === 0);
  const weeks = jan1Dow === 4 || (leap && jan1Dow === 3) ? 53 : 52;
  if (week > weeks) return null;
  const jan4 = _daysFromCivil(year, 1, 4);
  const jan4Dow = ((jan4 + 3) % 7 + 7) % 7 + 1;
  const monday1 = jan4 - (jan4Dow - 1);
  const [y, mo, d] = _civilFromDays(
    monday1 + (week - 1) * 7 + (dow - 1));
  return _dayKeyOf(y, mo, d);
}
function dueDayKey(rec) {
  // The normalized due day, or null for junk (junk heals
  // to due, v3.7.2).
  return parseDayValue(rec && rec.due);
}
function isDueOn(rec, todayKey) {
  const due = dueDayKey(rec);
  return due === null || due <= todayKey;
}
function validDayKey(key) {
  // Normalized calendar day or null (2026-02-31 is junk);
  // parseDayValue carries the one calendar check.
  return parseDayValue(key);
}
function topK(items, limit, cmp) {
  const list = items || [];
  const cap = Math.floor(Number(limit));
  if (!Number.isFinite(cap) || cap <= 0) return [];
  if (cap >= list.length) return list.slice().sort(cmp);
  // Bounded max-heap (worst kept row at the root): each new
  // row costs one comparison unless it earns a heap slot,
  // so comparisons stay O(n + k log k), never O(n log n).
  const heap = [];
  const swap = (a, b) => {
    const t = heap[a]; heap[a] = heap[b]; heap[b] = t;
  };
  for (const item of list) {
    if (heap.length < cap) {
      heap.push(item);
      let at = heap.length - 1;
      while (at > 0) {
        const parent = (at - 1) >> 1;
        if (cmp(heap[at], heap[parent]) <= 0) break;
        swap(at, parent); at = parent;
      }
    } else if (cmp(item, heap[0]) < 0) {
      heap[0] = item;
      let at = 0;
      for (;;) {
        const left = at * 2 + 1, right = left + 1;
        let worst = at;
        if (left < heap.length &&
            cmp(heap[left], heap[worst]) > 0) worst = left;
        if (right < heap.length &&
            cmp(heap[right], heap[worst]) > 0) worst = right;
        if (worst === at) break;
        swap(at, worst); at = worst;
      }
    }
  }
  return heap.sort(cmp);
}
function persistedState(state) {
  // state.cards aliases decks[activeDeck].cards in memory;
  // writing both copies doubled the stored JSON (and the
  // boot parse).  healState rebuilds the alias from the
  // decks, so only a deck-less legacy state keeps cards.
  if (!state || typeof state !== "object" ||
      !Array.isArray(state.decks) || !state.decks.length ||
      !("cards" in state)) {
    return state;
  }
  const { cards, ...rest } = state;
  return rest;
}
function serializeState(state) {
  return JSON.stringify(persistedState(state));
}
// Coalescing scheduler: the FIRST schedule arms the timer
// (later calls only swap in the newest work, never extend
// the deadline, so continuous grading still writes within
// the bound); flush() runs pending work synchronously
// (pagehide), cancel() drops it (state adopted elsewhere).
function createCoalescingScheduler(wait, timers) {
  const setT = (timers && timers.setTimeout) || setTimeout;
  const clearT = (timers && timers.clearTimeout) || clearTimeout;
  let id = null, pendingFn = null;
  const run = () => {
    const fn = pendingFn;
    id = null; pendingFn = null;
    if (fn) fn();
  };
  return {
    schedule(fn) {
      pendingFn = fn;
      if (id === null) id = setT(run, wait);
    },
    flush() {
      if (id === null) return false;
      clearT(id);
      run();
      return true;
    },
    cancel() {
      if (id !== null) clearT(id);
      id = null; pendingFn = null;
    },
    get pending() { return id !== null; },
  };
}
// Frame scheduler: same coalescing, one animation frame out,
// so aggregate counts repaint after the card itself.  The
// latest arguments win; flush() runs now (sheet opens).
function createFrameScheduler(requestFrame, cancelFrame) {
  const request = requestFrame ||
    ((cb) => requestAnimationFrame(cb));
  const cancel = cancelFrame ||
    ((id) => cancelAnimationFrame(id));
  let id = null, pendingFn = null;
  const run = () => {
    const fn = pendingFn;
    id = null; pendingFn = null;
    if (fn) fn();
  };
  return {
    schedule(fn) {
      pendingFn = fn;
      if (id === null) id = request(run);
    },
    flush() {
      if (id === null) return false;
      cancel(id);
      run();
      return true;
    },
    cancel() {
      if (id !== null) cancel(id);
      id = null; pendingFn = null;
    },
    get pending() { return id !== null; },
  };
}

/* ---- v3.7.9 mobile polish: haptics, empty states, search
   pacing.  Pure decisions live here so Node tests pin them;
   the DOM layer only applies them. ---- */
// Light-touch patterns (ms): a correct answer is one short
// double-tick, a miss is a longer double buzz, grades scale
// with the button (Again strongest, Hard lightest).  Nothing
// here ever exceeds ~90ms of motor time.
const HAPTIC_PATTERNS = {
  tap: [8], gradeHard: [10], near: [8, 30, 8],
  correct: [12, 40, 18], gradeEasy: [12, 40, 24],
  wrong: [24, 40, 24], gradeAgain: [28, 40, 28],
};
function cleanHaptics(value) {
  // Default on, but an explicit off stays off in every
  // stored spelling ("false"/"off"/0), like cleanBool.
  if (typeof value === "boolean" || typeof value === "number" ||
      typeof value === "string") return cleanBool(value);
  return true;
}
// Returns a copy of the pattern, or null when haptics are off
// in settings, the OS asks for reduced motion, or the kind is
// unknown — the caller then simply does not vibrate.
function hapticPattern(kind, opts) {
  const o = opts || {};
  if (o.enabled === false || o.reducedMotion) return null;
  const pattern = HAPTIC_PATTERNS[kind];
  return pattern ? pattern.slice() : null;
}
function gradeHapticKind(grade) {
  return { 1: "gradeAgain", 2: "gradeHard",
           3: "correct", 4: "gradeEasy" }[grade] || null;
}
// Search pacing: keystrokes coalesce for SEARCH_DEBOUNCE_MS and
// only the first SEARCH_RESULT_LIMIT rows ever reach the DOM
// (the card browser gets a larger cap: it is a bulk-select
// list, and its rows are cheaper than search result buttons).
const SEARCH_DEBOUNCE_MS = 120;
const SEARCH_RESULT_LIMIT = 30;
const BROWSER_RESULT_LIMIT = 100;
function limitResults(results, limit) {
  const list = Array.isArray(results) ? results : [];
  const cap = Number.isFinite(limit) && limit > 0
    ? Math.floor(limit) : list.length;
  return { shown: list.slice(0, cap), total: list.length,
           hidden: Math.max(0, list.length - cap) };
}
// Debouncer with injectable timers for tests.  schedule()
// keeps only the latest arguments; flush() runs a pending
// call now (search Enter), cancel() drops it (query cleared).
function createDebouncer(fn, wait, timers) {
  const setT = (timers && timers.setTimeout) || setTimeout;
  const clearT = (timers && timers.clearTimeout) || clearTimeout;
  let id = null, pendingArgs = null;
  const run = () => {
    const args = pendingArgs;
    id = null; pendingArgs = null;
    if (args) fn(...args);
  };
  return {
    schedule(...args) {
      pendingArgs = args;
      if (id !== null) clearT(id);
      id = setT(run, wait);
    },
    flush() {
      if (id === null) return false;
      clearT(id);
      run();
      return true;
    },
    cancel() {
      if (id !== null) clearT(id);
      id = null; pendingArgs = null;
    },
    get pending() { return id !== null; },
  };
}
// v3.10.417: is this keydown owned by an IME composition?
// Chrome reports isComposing on the confirming Enter; some
// WebViews report only keyCode 229; Safari ends composition
// BEFORE that keydown, so it looks like a plain Enter and
// used to submit/rename/open while the user only confirmed
// a Chinese candidate.  An Enter landing within 50ms of
// compositionend is that confirming key, not a submit — a
// deliberate second Enter is slower than that.
function imeOwnsKey(e, compositionEndedAgoMs) {
  if (!e) return false;
  if (e.isComposing || e.keyCode === 229) return true;
  // v3.10.455: a held Enter repeats keydown; every field
  // handler treats this guard as "not a submit", so one
  // press acts once.  Before, holding Enter in the typed
  // answer submitted card after card (empty/wrong), and
  // holding it on a confirm field clicked save repeatedly;
  // only the global shortcuts had a repeat guard.  A fresh
  // deliberate press has repeat=false and is unaffected.
  if (e.key === "Enter" && e.repeat) return true;
  return e.key === "Enter" &&
    typeof compositionEndedAgoMs === "number" &&
    compositionEndedAgoMs >= 0 && compositionEndedAgoMs < 50;
}
// Keyboard flow for the search box.  IME composition never
// triggers an action (Enter confirms the candidate first).
function searchKeyAction(key, opts) {
  const o = opts || {};
  if (o.composing) return null;
  if (key === "Enter") return o.count > 0 ? "open-first" : null;
  if (key === "ArrowDown") {
    return o.count > 0 ? "focus-first" : null;
  }
  if (key === "Escape") return o.hasValue ? "clear" : "blur";
  return null;
}
// Arrow navigation inside the result list: returns the index
// to focus, -1 for "back to the search box", or null to leave
// the key alone.  Movement clamps at both ends (no wrap).
function resultNavIndex(key, index, count) {
  if (!count || count < 1) return null;
  if (key === "ArrowDown") {
    return Math.min(count - 1, Math.max(0, index) + 1);
  }
  if (key === "ArrowUp") return index <= 0 ? -1 : index - 1;
  return null;
}
// One empty-state design everywhere: icon chip + title + hint.
// Specs only name i18n keys; the DOM layer translates.
const EMPTY_STATE_SPECS = {
  deck: { icon: "cards", titleKey: "emptyDeckTitle",
          hintKey: "emptyDeckHint" },
  scope: { icon: "target", titleKey: "empty",
           hintKey: "emptyScopeHint" },
  due: { icon: "check", titleKey: "emptyDueTitle",
         hintKey: "emptyDueHint" },
  missed: { icon: "check", titleKey: "emptyMissedTitle",
            hintKey: "emptyMissedHint" },
  leeches: { icon: "check", titleKey: "emptyLeechesTitle",
             hintKey: "emptyLeechesHint" },
  favorites: { icon: "star", titleKey: "starredEmpty",
               hintKey: "emptyFavoritesHint" },
  mistakes: { icon: "check", titleKey: "mistakesEmpty",
              hintKey: "emptyMistakesHint" },
  search: { icon: "search", titleKey: "noResult",
            hintKey: "emptySearchHint" },
  browser: { icon: "cards", titleKey: "noResult",
             hintKey: "emptySearchHint" },
  browserFilter: { icon: "cards", titleKey: "noResult",
             hintKey: "emptyFilterHint" },
  stats: { icon: "chart", titleKey: "statsEmptyTitle",
           hintKey: "statsEmptyHint" },
  folder: { icon: "folder", titleKey: "folderEmpty",
            hintKey: null },
};
function emptyStateSpec(kind) {
  return EMPTY_STATE_SPECS[kind] || EMPTY_STATE_SPECS.scope;
}
// v3.10.388: which empty state the practice screen shows.
// No cards at all beats the scope (adding a card is the next
// step); a cleared due/missed scope is good news, not
// "add cards" — each scope names its own next step.
function emptyKindForScope(mode, cardCount) {
  if (!cardCount) return "deck";
  return EMPTY_STATE_SPECS[mode] ? mode : "scope";
}
// v3.10.389: browser empty result names its cause — an empty
// deck, a mastery filter with no cards, or a search with no
// hits each need a different next step, not "try a keyword".
function browserEmptyKind(totalCards, query, mastery, searchHits) {
  if (!totalCards) return "deck";
  if (mastery && searchHits > 0) return "browserFilter";
  if (mastery && !String(query || "").trim())
    return "browserFilter";
  return "browser";
}

/* ---- v3.8.1 mobile polish: stats / mode / exam / import /
   recovery decisions.  Pure helpers first (Node-pinned); the
   DOM layer only translates and paints.  Reveal rules, SM-2
   and every stored format are untouched. ---- */
// One-line stats insight: what the last 7 days actually look
// like, so the page answers "how am I doing?" at a glance
// instead of only showing raw counters.  Junk-proof: counts
// go through safeNum, a missing week reads as an empty week.
function statsInsight(summary) {
  const s = summary && typeof summary === "object" ? summary : {};
  const week = Array.isArray(s.week) ? s.week : [];
  let weekTotal = 0, activeDays = 0, best = null;
  for (const day of week) {
    const reviewed = safeNum(day && day.reviewed);
    weekTotal += reviewed;
    if (reviewed > 0) activeDays++;
    if (!best || reviewed > best.reviewed) {
      best = { reviewed,
               weekday: Number.isInteger(day && day.weekday)
                 ? day.weekday : null,
               date: typeof (day && day.date) === "string"
                 ? day.date : "" };
    }
  }
  const right = safeNum(s.right), wrong = safeNum(s.wrong);
  const totalReviewed = safeNum(s.totalReviewed);
  return {
    weekTotal, activeDays, bestDay: best,
    todayReviewed: safeNum(s.todayReviewed),
    goalRemaining: safeNum(s.goalRemaining),
    due: safeNum(s.due),
    accuracyPercent: accuracyPercent(right, wrong),
    state: !totalReviewed && !weekTotal && !(right + wrong)
      ? "empty"
      : s.goalReached ? "goal-reached" : "in-progress",
  };
}
// Every scope's card count in ONE pass (unique card ids, the
// same de-dupe starred/mistake summaries use), so the mode
// sheet can label each chip and dim empty scopes without six
// filterCards walks per render.  Mirrors filterCards exactly.
// v3.10.384: dashboard counts + scope counts in ONE pass.
// The aggregate refresh ran both loops back to back every
// grade (~35ms combined at 20,000 cards). Semantics differ
// per consumer and are preserved exactly: dashboard due
// excludes suspended (spec) and total counts every
// unique card; scope counts skip suspended entirely.
function aggregateCounts(cards, stats, today = new Date(),
                         targetKey = "") {
  const scope = { all: 0, due: 0, missed: 0, favorites: 0,
                  leeches: 0, mistakes: 0 };
  // v3.10.384: studyPlanForecast's raw inputs ride the same
  // pass — the aggregate frame used to scan the whole deck
  // twice per grade (counts, then forecast).
  const plan = { total: 0, unseen: 0, learning: 0,
                 mastered: 0, dueToday: 0, overdue: 0,
                 dueBeforeTarget: 0, beyondTarget: 0,
                 dueBuckets: new Map() };
  // v3.10.384: todayRecommendation's classification pools
  // ride the same pass too — it was a third full scan per
  // aggregate frame (~40ms at 20,000 cards).
  const todayPools = { rankedMistakes: [], mistakeTotal: 0,
                       due: [], fresh: [] };
  let right = 0, wrong = 0, due = 0, total = 0;
  const seen = new Set();
  const todayKey = localDayKey(today);
  for (const card of cards || []) {
    if (!card || typeof card !== "object") continue;
    const id = cardId(card);
    if (seen.has(id)) continue;
    seen.add(id);
    total++;
    const rawRec = (stats || {})[id];
    const rec = rawRec && typeof rawRec === "object"
      ? rawRec : {};
    const r = safeNum(rec.right), w = safeNum(rec.wrong);
    right += r;
    wrong += w;
    const dueKeyRaw = validDayKey(rec.due);
    const isDue = dueKeyRaw === null || dueKeyRaw <= todayKey;
    if (cleanBool(rec.suspended)) continue;
    if (isDue) due++;
    scope.all++;
    if (isDue) scope.due++;
    if (w > 0 && w >= r) scope.missed++;
    if (recordFavorite(rec)) scope.favorites++;
    if (isLeech(rec)) scope.leeches++;
    const score = mistakeScore(rec);
    if (score > 0) {
      scope.mistakes++;
      todayPools.mistakeTotal++;
      todayPools.rankedMistakes.push({ card,
        index: total - 1, score,
        lastWrong: lastWrongKey(rec, todayKey) });
    } else if (r + w === 0) {
      todayPools.fresh.push(card);
    } else if (isDue) {
      todayPools.due.push(card);
    }
    plan.total++;
    if (r + w === 0) { plan.unseen++; continue; }
    if (masteryBucket(rec) === "mastered") plan.mastered++;
    else plan.learning++;
    const dueKey = dueKeyRaw || todayKey;
    if (targetKey) {
      if (dueKey <= targetKey) plan.dueBeforeTarget++;
      else plan.beyondTarget++;
    }
    if (dueKey <= todayKey) {
      plan.dueToday++;
      if (dueKey < todayKey) plan.overdue++;
      plan.dueBuckets.set(todayKey,
        (plan.dueBuckets.get(todayKey) || 0) + 1);
    } else {
      plan.dueBuckets.set(dueKey,
        (plan.dueBuckets.get(dueKey) || 0) + 1);
    }
  }
  return { scope, dash: { due, total, right, wrong },
           plan, today: todayPools };
}
function scopeCounts(cards, stats, today = new Date()) {
  const counts = { all: 0, due: 0, missed: 0, favorites: 0,
                   leeches: 0, mistakes: 0 };
  const seen = new Set();
  const todayKey = localDayKey(today);
  for (const card of cards || []) {
    if (!card || typeof card !== "object") continue;
    const id = cardId(card);
    if (seen.has(id)) continue;
    seen.add(id);
    const rec = (stats || {})[id];
    if (rec && cleanBool(rec.suspended)) continue;
    counts.all++;
    if (isDueOn(rec, todayKey)) counts.due++;
    if (rec && safeNum(rec.wrong) > 0 &&
        safeNum(rec.wrong) >= safeNum(rec.right)) counts.missed++;
    if (recordFavorite(rec)) counts.favorites++;
    if (isLeech(rec)) counts.leeches++;
    if (inMistakeBook(rec)) counts.mistakes++;
  }
  return counts;
}
// Exam bar state: elapsed fraction for the progress track,
// question position, answered count and an urgency step the
// CSS colours (calm > 60s, warning <= 60s, critical <= 10s).
// All inputs clamp, so a forged/shrunk queue cannot paint a
// bar past 100% or a position past the last question.
function examProgress(input) {
  const o = input && typeof input === "object" ? input : {};
  const total = Math.max(0, Math.floor(safeNum(o.total)));
  const limit = Math.max(0, safeNum(o.limitSeconds));
  const remaining = Math.min(limit,
    Math.max(0, safeNum(o.remainingSeconds)));
  const answered = Math.min(total,
    Math.max(0, Math.floor(safeNum(o.answered))));
  const index = total
    ? Math.min(total - 1, Math.max(0, Math.floor(safeNum(o.index))))
    : 0;
  return {
    total, answered, unanswered: total - answered,
    position: total ? index + 1 : 0,
    remainingSeconds: remaining,
    elapsedRatio: limit ? 1 - remaining / limit : 1,
    answeredRatio: total ? answered / total : 0,
    urgency: remaining <= 10 ? "critical"
      : remaining <= 60 ? "warning" : "calm",
  };
}
// v3.10.474: the exam bar's urgency step is visual (colour +
// warning words) and the timer itself is aria-live="off" so
// it never spams assistive tech every second — but then a
// screen-reader user got no word at all that time was
// running out until the exam handed itself in.  Announce
// only the crossing into a more urgent step, once each:
// calm -> warning, warning -> critical, or straight to
// critical.  The opening state (prev null, e.g. a one-minute
// exam that starts at warning) is not a crossing.
function examUrgencyAnnouncement(prev, urgency) {
  const rank = { calm: 0, warning: 1, critical: 2 };
  if (!(prev in rank) || !(urgency in rank)) return null;
  return rank[urgency] > rank[prev] ? urgency : null;
}
// v3.10.474: match feedback was colour + haptics + a status
// line whose timer updates keep it aria-live="off", so a
// screen-reader player heard neither "matched" nor "wrong"
// (both tiles just un-pressed).  Announce those two results;
// the finish line is already a polite live region, and
// select/deselect already speak through aria-pressed.
function matchAnnounceKind(result, done) {
  if (done) return null;
  return result === "matched" || result === "wrong"
    ? result : null;
}
// Import feedback: progress fraction for multi-file reads,
// a classified warning tally (duplicate / blank / other) so
// the result summary can explain skips in the UI language
// instead of leaking raw English parser warnings, and an
// error kind the DOM maps to a friendly explanation.
function importProgress(done, total) {
  const cap = Math.max(0, Math.floor(safeNum(total)));
  const at = Math.min(cap, Math.max(0, Math.floor(safeNum(done))));
  return { done: at, total: cap,
           percent: cap ? Math.round(100 * at / cap) : 100,
           complete: at >= cap };
}
function summarizeImportWarnings(warnings) {
  const out = { total: 0, duplicates: 0, blanks: 0, other: 0 };
  for (const warning of warnings || []) {
    const text = String(warning || "").toLowerCase();
    out.total++;
    if (text.includes("duplicate")) out.duplicates++;
    else if (text.includes("empty") || text.includes("blank") ||
             text.includes("skipped")) out.blanks++;
    else out.other++;
  }
  return out;
}
function importErrorKind(error) {
  const name = String((error && error.name) || "");
  const message = String(
    (error && error.message) || error || "").toLowerCase();
  if (name === "NotReadableError" || name === "SecurityError" ||
      message.includes("could not be read") ||
      message.includes("permission")) return "read";
  if (message.includes("newer cardmark")) return "newer";
  if (message.includes("backup is empty")) return "empty";
  if (message.includes("share code is too large")) return "big";
  if (message.includes("no cardmark share code")) return "nocode";
  if (message.includes("json") || message.includes("unexpected") ||
      message.includes("parse") || message.includes("kind") ||
      message.includes("backup") || message.includes("share") ||
      message.includes("separator") ||
      message.includes("format")) return "format";
  if (message.includes("quota") || message.includes("storage") ||
      message.includes("full")) return "storage";
  return "unknown";
}
// v3.10.409: binary files picked/dropped into a text import
// used to be read as text and blamed on empty answers /
// missing columns.  Name the real problem + next step.
function importUnsupportedKind(name) {
  const ext = String(name || "").toLowerCase()
    .split(".").pop();
  if (ext === "apkg") return "apkg";
  if (["xlsx", "xls", "ods", "numbers"].includes(ext))
    return "sheet";
  if (["pdf", "doc", "docx", "ppt", "pptx", "zip", "rar",
       "7z"].includes(ext)) return "binary";
  return null;
}
// v3.9.1: quarantine write attempt.  Failure is reported,
// never swallowed: the caller holds the raw text in memory
// and blocks normal saves so the damaged original on the
// main key is not overwritten before the user can export it.
function attemptQuarantine(store, storageKey, raw,
                           suffix = ".corrupt") {
  try {
    store.setItem(storageKey + suffix, raw);
    return { ok: true, held: null };
  } catch (e) {
    return { ok: false, held: { key: storageKey, raw } };
  }
}
// v3.10.439: partial damage keeps the usable data, but the
// original still has to survive somewhere before the next
// save overwrites it.  The boot path swallowed a failed
// ".partial" write (quota) and the cross-tab path never
// quarantined at all, yet both told the user the original
// was quarantined — the dropped entries were then lost for
// good on the next save.  Callers hold the raw text and
// pause saves (the corrupt-held flow) when this fails.
function attemptPartialQuarantine(store, storageKey, raw) {
  return attemptQuarantine(store, storageKey, raw, ".partial");
}
// v3.9.1: reveal/grade share one slot; a fast double-tap must
// not grade the card it just revealed (or reveal the next
// card it just graded).  200ms input lock after each swap.
const SLOT_SWAP_LOCK_MS = 200;
function slotInputLocked(until, now) {
  return Number(now) < Number(until || 0);
}
// v3.9.1: translateY out of a computed transform, so grabbing
// a sheet mid-entrance starts the drag where the card
// actually is instead of jumping by the entrance offset.
function transformTranslateY(transform) {
  const text = String(transform || "");
  const match = text.match(
    /matrix(?:3d)?\(([^)]+)\)/);
  if (!match) return 0;
  const parts = match[1].split(",").map((x) => Number(x.trim()));
  const ty = text.startsWith("matrix3d") ? parts[13] : parts[5];
  return Number.isFinite(ty) ? ty : 0;
}
// v3.9.1: import size limits, checked before reading the file
// into memory.  Generous: backups/share packs may carry photo
// cards; plain-text decks never legitimately approach this.
const IMPORT_TEXT_MAX_BYTES = 32 * 1024 * 1024;
const IMPORT_BACKUP_MAX_BYTES = 64 * 1024 * 1024;
// v3.9.4 G: photo picks are capped before decode — a huge
// image decoded to canvas first can OOM the WebView even
// though it would be downscaled to 1024px afterwards.
const PHOTO_MAX_BYTES = 25 * 1024 * 1024;
// v3.10.5 G: validate decoded dimensions before canvas —
// a broken/zero-size image (naturalWidth 0) made scale
// Infinity and a 0x0 canvas; a pixel-bomb header can OOM
// the WebView on decode even under the byte cap.
const PHOTO_MAX_PIXELS = 50 * 1000 * 1000;
function photoDecodePlan(naturalWidth, naturalHeight) {
  const w = Number(naturalWidth), h = Number(naturalHeight);
  if (!Number.isFinite(w) || !Number.isFinite(h) ||
      w <= 0 || h <= 0 || w * h > PHOTO_MAX_PIXELS) return null;
  const scale = Math.min(1, 1024 / Math.max(w, h));
  return { width: Math.max(1, Math.round(w * scale)),
           height: Math.max(1, Math.round(h * scale)) };
}
function importFileTooLarge(size, maxBytes) {
  const n = Number(size), cap = Number(maxBytes);
  return Number.isFinite(n) && Number.isFinite(cap) &&
    cap > 0 && n > cap;
}
// Recovery notice decision: which banner (if any) a boot /
// runtime problem earns.  Corrupt data and storage-full are
// persistent-but-dismissible; a stray runtime error gets one
// calm notice with a reload path — never a white screen and
// never a notice storm (the DOM dedupes by kind).
// v3.9.4: runtime notices auto-dismiss; corrupt/storage
// banners carry an action the user must see, so they stay
// until dismissed by hand.
function recoveryAutoDismissMs(kind) {
  return kind === "runtime" ? 12000 : 0;
}
// v3.10.457: one banner, several problems — the most
// important one keeps it.  A stray runtime error used to
// replace the "damaged data is not backed up yet, saves
// paused" banner (or the storage-full one) and then
// auto-dismiss, so the warning that still needed action
// vanished; a storage warning likewise replaced the
// held-data banner and took its export/reset buttons
// with it.  Lower notices now wait behind a higher one
// (important ones queue and show next; a runtime hiccup
// does not pop up stale afterwards).
function recoveryNoticePriority(kind) {
  return { "corrupt-held": 4, corrupt: 3,
           storage: 2, runtime: 1 }[kind] || 0;
}
function recoveryNoticeWins(current, next) {
  return recoveryNoticePriority(next) > 0 &&
    recoveryNoticePriority(next) >=
      recoveryNoticePriority(current);
}
function recoveryNoticeQueued(current, next) {
  return next !== "runtime" &&
    recoveryNoticePriority(next) > 0 &&
    !recoveryNoticeWins(current, next);
}
// v3.9.6 (D, truly): the feedback pause after answering
// must not commit underneath a non-game overlay (mode
// sheet, statistics, shortcuts…).  The commit waits,
// polling, until no sheet is open; the caller's own
// session/token guards still run at commit time, so
// switching mode while deferred cancels the stale commit
// instead of grading the new session.
// v3.9.6: pure overlay-open decision (hidden or closing
// sheets do not block), so stacked-overlay and Esc /
// backdrop dismissal scenarios are unit-testable.
function anySheetOpenFrom(states) {
  // v3.10.0 fail-open: junk input (non-array, throwing
  // getters) must never throw into the commit path or
  // report a phantom overlay that defers forever.
  if (!Array.isArray(states)) return false;
  try {
    return states.some((el) => el && !el.hidden &&
                                       !el.closing);
  } catch (e) {
    return false;
  }
}
function afterFeedbackPause(ms, isBlocked, commit, timers) {
  const setT = (timers && timers.setTimeout) || setTimeout;
  // v3.9.9 once/throw guard: the commit runs exactly once.
  // A duplicate timer fire must not double-grade; a
  // throwing overlay check fails open (the caller's
  // session-token guard still runs inside commit) instead
  // of losing the commit and deadlocking the answered
  // screen; a throwing commit propagates but is never
  // retried, because done is set before it runs.
  let done = false;
  const tick = () => {
    if (done) return;
    let blocked = false;
    try { blocked = isBlocked(); } catch (e) { blocked = false; }
    if (blocked) { setT(tick, 120); return; }
    done = true;
    commit();
  };
  setT(tick, ms);
}
// v3.10.109 real-device feedback: MC feedback dwell is
// asymmetric (correct 900ms, wrong 1200ms so the correct
// answer can be read), then a 200ms exit slide and a
// 420ms spring entrance -- iOS push rhythm, transform/
// opacity only.  The dwell includes the exit slide.
const MC_FEEDBACK_OK_MS = 900;
const MC_FEEDBACK_WRONG_MS = 1200;
const CARD_ADVANCE_EXIT_MS = 200;
const CARD_ADVANCE_ENTER_MS = 420;
function mcFeedbackPauseMs(ok, reducedMotion) {
  // v3.10.419: mirror desktop mc_feedback_delay_ms — with
  // reduced motion the feedback dwell is a short 250ms on
  // both platforms (mobile used to keep 900/1200, then
  // still subtract the 200ms exit that never plays, so
  // the dwell was neither rhythm).  Normal rhythm is the
  // user-locked 900ms correct / 1200ms wrong.
  if (reducedMotion) return 250;
  return ok ? MC_FEEDBACK_OK_MS : MC_FEEDBACK_WRONG_MS;
}
function cardAdvancePlan(reducedMotion) {
  return reducedMotion
    ? { exitMs: 0, enterMs: 0 }
    : { exitMs: CARD_ADVANCE_EXIT_MS,
        enterMs: CARD_ADVANCE_ENTER_MS };
}
// v3.9.6 (B): the More-menu recovery entry exists exactly
// while damaged data is held — dismissing the banner must
// not strand export/reset for the rest of the session.
// v3.9.8: cross-tab sync during a feedback pause.  Adopting
// the other tab's state bumps the session token, which
// cancels the pending commit — but the answered/busy flags
// must not survive it, or the screen can never advance
// (options stay aria-disabled, submit stays busy-blocked).
// An uncommitted choice (MC/Learn/Test) resets so it can be
// answered again (nothing was graded yet); a written answer
// was already consumed by its session, so it settles by
// advancing to the next item instead of being re-asked.
function storageSyncPendingActions(pending) {
  const o = pending && typeof pending === "object" ? pending : {};
  const actions = [];
  if (o.mcAnswered) actions.push("reset-choice");
  if (o.typedBusy) actions.push("advance-typed");
  if (o.testBusy) actions.push("advance-test");
  return actions;
}
// v3.10.12: cross-tab sync inside the 900ms coalescing window
// cancelled this tab's pending write and adopted the other
// tab wholesale — a just-graded card vanished silently.  When
// a local write is pending, progress merges instead: per card
// the record with more answers wins, per day the larger
// reviewed count wins; decks/cards still adopt the other tab.
function mergePendingProgress(local, healed, base) {
  if (!local || !healed) return healed;
  const answers = (r) => safeNum(r && r.right) + safeNum(r && r.wrong);
  // Structural equality for JSON-shaped values: stringify
  // comparison re-serialised whole decks (20,000 cards)
  // several times per cross-tab merge (~150-200ms).
  // Key order is ignored (more correct than stringify);
  // undefined reads as null/missing like JSON does.
  const sameJson = (a, b) => {
    if (a === b) return true;
    if (a == null || b == null) return a == null && b == null;
    if (typeof a !== typeof b) return false;
    if (typeof a !== "object") {
      return Number.isNaN(a) && Number.isNaN(b);
    }
    if (Array.isArray(a) || Array.isArray(b)) {
      if (!Array.isArray(a) || !Array.isArray(b) ||
          a.length !== b.length) return false;
      for (let i = 0; i < a.length; i++) {
        if (!sameJson(a[i], b[i])) return false;
      }
      return true;
    }
    const aKeys = Object.keys(a).filter(
      (k) => a[k] !== undefined);
    const bKeys = Object.keys(b).filter(
      (k) => b[k] !== undefined);
    if (aKeys.length !== bKeys.length) return false;
    for (const k of aKeys) {
      if (!Object.prototype.hasOwnProperty.call(b, k) ||
          !sameJson(a[k], b[k])) return false;
    }
    return true;
  };
  const stats = { ...(healed.stats || {}) };
  // Snapshot before the pre-loop writes local values into
  // stats: the delta merge must read the healed side, not
  // a local value the pre-loop already adopted (v3.10.495).
  const healedStats = { ...stats };
  // v3.10.20: local deletions/reductions (undo, un-star)
  // are three-way too — remote untouched since base means
  // the pending local value (or its absence) wins.
  if (base && base.stats) {
    for (const id of Object.keys(base.stats)) {
      if (sameJson(stats[id], base.stats[id]) &&
          !sameJson((local.stats || {})[id], base.stats[id])) {
        if ((local.stats || {})[id]) stats[id] = local.stats[id];
        else delete stats[id];
      }
    }
  }
  for (const [id, rec] of Object.entries(local.stats || {})) {
    const baseRec0 = base && base.stats ? base.stats[id] : null;
    // v3.10.495: a record this tab never touched since base
    // adopts the other tab's version whole — including an
    // undo/reset that REDUCED it.  The old more-answers-wins
    // rule resurrected the pre-undo record whenever this tab
    // had any unrelated pending write.
    if (baseRec0 && sameJson(rec, baseRec0)) continue;
    if (baseRec0 && healedStats[id] &&
        sameJson(healedStats[id], baseRec0)) {
      stats[id] = rec; continue;
    }
    // v3.10.16: a record the other tab deleted/reset and
    // this tab never touched since base stays deleted —
    // a pending write must not resurrect reset progress.
    if (base && !stats[id] && baseRec0 &&
        sameJson(rec, baseRec0)) continue;
    // v3.10.495: both tabs graded the same card inside the
    // coalescing window — the schedule follows the record
    // with more answers, but right/wrong merge by delta
    // against base (healed + local - base), so neither
    // tab's grade vanishes from the counts.  Recent results
    // merge their appends the same way.
    const bothChanged = !!(base && healedStats[id] && rec &&
      !sameJson(healedStats[id], baseRec0 || {}));
    if ((!healedStats[id] ||
         answers(rec) > answers(healedStats[id])) &&
        !bothChanged) {
      stats[id] = rec;
    } else if (rec) {
      // Per-field three-way for star/suspend: a flag only
      // this tab changed since base (un-star, unsuspend)
      // wins over a remote record that merely graded more;
      // a pending star/suspend survives with its expiry
      // (v3.10.384).
      const baseRec = base && base.stats ? base.stats[id] : null;
      let merged = null;
      const winner = bothChanged &&
          answers(rec) > answers(healedStats[id])
          ? rec : healedStats[id];
      const ensure = () => merged || (merged = { ...winner });
      if (bothChanged) {
        const m = ensure();
        for (const field of ["right", "wrong"]) {
          m[field] = Math.max(0, safeNum(healedStats[id][field]) +
            safeNum(rec[field]) - safeNum(baseRec && baseRec[field]));
        }
        const baseRecent = Array.isArray(
          baseRec && baseRec.recent_results)
          ? baseRec.recent_results : [];
        const localRecent = Array.isArray(rec.recent_results)
          ? rec.recent_results : null;
        const healedRecent = Array.isArray(
          healedStats[id].recent_results)
          ? healedStats[id].recent_results : null;
        const extendsBase = (arr) => arr &&
          arr.length >= baseRecent.length &&
          baseRecent.every((v, i) => arr[i] === v);
        if (extendsBase(localRecent) &&
            extendsBase(healedRecent)) {
          m.recent_results = [...baseRecent,
            ...healedRecent.slice(baseRecent.length),
            ...localRecent.slice(baseRecent.length)]
            .slice(-RECENT_RESULTS_MAX);
        }
      }
      for (const flag of ["favorite", "suspended"]) {
        const flagValue = (r) => flag === "favorite"
          ? recordFavorite(r) : cleanBool(r && r[flag]);
        const localFlag = flagValue(rec);
        const remoteFlag = flagValue(healedStats[id]);
        if (baseRec && localFlag !== flagValue(baseRec) &&
            remoteFlag === flagValue(baseRec)) {
          if (flag === "favorite") popFavoriteKeys(ensure());
          if (localFlag) ensure()[flag] = true;
          else delete ensure()[flag];
          if (flag === "suspended" && !localFlag) {
            delete ensure().suspendedUntil;
          }
        } else if (localFlag && !remoteFlag) {
          if (flag === "favorite") popFavoriteKeys(ensure());
          ensure()[flag] = true;
        } else if (remoteFlag && !localFlag &&
            (!baseRec || flagValue(baseRec) !== remoteFlag)) {
          // The other tab starred/suspended a card this tab
          // only graded: the flag survives the count merge.
          if (flag === "favorite") popFavoriteKeys(ensure());
          ensure()[flag] = true;
        }
      }
      if (merged && merged.suspended) {
        merged.suspendedUntil = Math.max(
          Number(merged.suspendedUntil) || 0,
          Number(rec.suspendedUntil) || 0,
          Number(healedStats[id].suspendedUntil) || 0);
      }
      if (merged) stats[id] = merged;
    }
  }
  const daily = { ...(healed.daily || {}) };
  const healedDaily = { ...daily };
  // v3.10.495: daily counts merge by delta against base,
  // like the card counts above.  More-reviewed-wins lost
  // one tab's grades when both tabs practised the same
  // day, and resurrected a remote undo (a reduction) when
  // this tab had merely an unrelated pending write.
  const mergeDailyDelta = (day, entry) => {
    const cur = healedDaily[day] || {};
    const baseEntry = (base && base.daily && base.daily[day]) || {};
    const reviewed = Math.max(0, safeNum(cur.reviewed) +
      safeNum(entry && entry.reviewed) -
      safeNum(baseEntry.reviewed));
    if (!reviewed) { delete daily[day]; return; }
    daily[day] = { reviewed,
      correct: Math.min(reviewed, Math.max(0,
        safeNum(cur.correct) +
        safeNum(entry && entry.correct) -
        safeNum(baseEntry.correct))) };
  };
  if (base && base.daily) {
    for (const day of Object.keys(base.daily)) {
      const localEntry = (local.daily || {})[day];
      if (sameJson(localEntry, base.daily[day])) continue;
      if (sameJson(healedDaily[day], base.daily[day])) {
        if (localEntry) daily[day] = localEntry;
        else delete daily[day];
      } else if (!localEntry && healedDaily[day]) {
        // Local undo removed the day while the other tab
        // graded it: subtract only what base had.
        mergeDailyDelta(day, null);
      }
    }
  }
  for (const [day, entry] of Object.entries(local.daily || {})) {
    const baseEntry = base && base.daily ? base.daily[day] : null;
    if (baseEntry && sameJson(entry, baseEntry)) continue;
    if (baseEntry && healedDaily[day] &&
        sameJson(healedDaily[day], baseEntry)) {
      daily[day] = entry; continue;
    }
    if (base && healedDaily[day]) {
      mergeDailyDelta(day, entry); continue;
    }
    const cur = healedDaily[day];
    if (!cur || safeNum(entry && entry.reviewed) >
        safeNum(cur && cur.reviewed)) daily[day] = entry;
  }
  // v3.10.16: non-progress pending changes survive too —
  // local-only decks (just imported/added) are appended,
  // bests keep the better value.
  const healedIds = new Set((healed.decks || [])
    .map((d) => d && d.id).filter(Boolean));
  const baseDecks = new Map(((base && base.decks) || [])
    .filter((d) => d && d.id).map((d) => [d.id, d]));
  const localOnly = (local.decks || []).filter((d) => {
    if (!d || !d.id || healedIds.has(d.id)) return false;
    // v3.10.16: deleted in the other tab and untouched
    // here since base — deletion wins, no resurrection.
    // A deck this tab actually edited since base is kept.
    if (base && baseDecks.has(d.id) &&
        sameJson(d, baseDecks.get(d.id))) return false;
    return true;
  });
  // v3.10.17: pending edits to an EXISTING deck survive:
  // per deck id three-way against base; both sides changed
  // merges cards by id (local add/edit wins its card,
  // remote-only cards stay, deletions by either side of a
  // card the other side never touched stand).
  const localDecks = new Map((local.decks || [])
    .filter((d) => d && d.id).map((d) => [d.id, d]));
  const mergedDecks = (healed.decks || []).flatMap((deck) => {
    const loc = deck && localDecks.get(deck.id);
    const bas = deck && baseDecks.get(deck.id);
    // v3.10.25: deleted locally, untouched remotely — the
    // deletion stands (edited remotely keeps the deck).
    if (!loc && bas && sameJson(deck, bas)) return [];
    if (!loc || !bas || sameJson(loc, bas)) return [deck];
    if (sameJson(deck, bas)) return [loc];
    const baseCards = new Map((bas.cards || [])
      .map((c) => [cardId(c), c]));
    const localCards = new Map((loc.cards || [])
      .map((c) => [cardId(c), c]));
    const cards = [];
    for (const card of deck.cards || []) {
      const id = cardId(card);
      const l = localCards.get(id), b = baseCards.get(id);
      if (l && b && !sameJson(l, b) && sameJson(card, b)) {
        cards.push(l);
      } else if (!l && b && sameJson(card, b)) {
        continue;  // deleted locally, untouched remotely
      } else cards.push(card);
    }
    const healedIds2 = new Set((deck.cards || [])
      .map((c) => cardId(c)));
    for (const card of loc.cards || []) {
      const id = cardId(card);
      if (healedIds2.has(id)) continue;
      const b = baseCards.get(id);
      if (b && sameJson(card, b)) continue;  // remote delete
      // v3.10.20: same question edited on both sides (answer
      // here, hint/tags there) is one card, not two — the
      // remote-changed base card folds into the local edit.
      const twin = cards.findIndex((c) =>
        c.q === card.q && baseCards.has(cardId(c)) &&
        !localCards.has(cardId(c)));
      if (twin >= 0) {
        const remote = cards[twin];
        cards[twin] = { ...card,
          hint: card.hint || remote.hint || "",
          tags: (card.tags && card.tags.length)
            ? card.tags : (remote.tags || []) };
        continue;
      }
      cards.push(card);
    }
    return [{ ...deck, cards,
             name: loc.name !== bas.name ? loc.name : deck.name,
             favorite: recordFavorite(loc) !==
               recordFavorite(bas)
               ? recordFavorite(loc)
               : recordFavorite(deck) }];
  });
  const merged = { ...healed, stats, daily,
    decks: [...mergedDecks, ...localOnly] };
  // v3.10.16: settings three-way merge against the
  // last-saved base.  Local == base: adopt remote.
  // Remote == base: keep the pending local change (a
  // theme/language/goal switch inside the coalescing
  // window used to revert itself).  Both changed: the
  // pending local intent wins for scalars/plan/folders/
  // covers/active deck.
  if (base) {
    // v3.10.468: themeLight/themeDark ride along — picking
    // sakura in this tab while another tab saved kept the
    // theme but reverted the remembered light pick, so
    // flipping to night and back lost sakura.
    for (const key of ["lang", "theme", "themeLight",
                       "themeDark", "mode", "shuffle",
                       "haptics", "dailyGoal", "schedulerAlgorithm",
                       "fsrsRetention", "fsrsScale", "planNotify",
                       "planRemindedDate"]) {
      if (!sameJson(local[key], base[key])) {
        merged[key] = local[key];
      }
    }
    // v3.10.17: folders/covers/plan merge per id and per
    // field — a local change to one folder no longer
    // reverts (or resurrects) every other folder.
    const threeWay = (loc, bas, hea) =>
      sameJson(loc, bas) ? hea : loc;
    const byId = (list) => new Map((Array.isArray(list)
      ? list : []).filter((f) => f && f.id)
      .map((f) => [f.id, f]));
    const bF = byId(base.folders), lF = byId(local.folders);
    const folders = [];
    for (const folder of healed.folders || []) {
      const l = lF.get(folder.id), b = bF.get(folder.id);
      // v3.10.20: deleted locally, untouched remotely —
      // the deletion stands instead of resurrecting.
      if (!l && b && sameJson(folder, b)) continue;
      if (!l || !b) { folders.push(folder); continue; }
      if (sameJson(l, b)) { folders.push(folder); continue; }
      const baseSet = new Set(b.decks || []);
      const localSet = new Set(l.decks || []);
      const decks = (folder.decks || []).filter(
        (id) => !baseSet.has(id) || localSet.has(id));
      for (const id of localSet) {
        if (!baseSet.has(id) && !decks.includes(id)) {
          decks.push(id);
        }
      }
      folders.push({ ...folder,
        name: threeWay(l.name, b.name, folder.name),
        decks: decks.slice(0, MAX_FOLDER_DECKS) });
    }
    for (const folder of local.folders || []) {
      if (!folder || folders.some((f) => f.id === folder.id)) {
        continue;
      }
      const b = bF.get(folder.id);
      if (b && sameJson(folder, b)) continue;  // remote delete
      folders.push(folder);
    }
    merged.folders = folders;
    const covers = { ...(healed.deckCovers || {}) };
    for (const [id, cover] of Object.entries(
        local.deckCovers || {})) {
      const b = (base.deckCovers || {})[id];
      const h = covers[id];
      if (!b) { if (!h) setOwn(covers, id, cover); continue; }
      if (sameJson(cover, b)) continue;
      if (!h) { setOwn(covers, id, cover); continue; }
      setOwn(covers, id, {
        color: threeWay(cover.color, b.color, h.color),
        icon: threeWay(cover.icon, b.icon, h.icon) });
    }
    for (const id of Object.keys(base.deckCovers || {})) {
      if (!(id in (local.deckCovers || {})) &&
          sameJson(covers[id], base.deckCovers[id])) {
        delete covers[id];  // local reset, remote untouched
      }
    }
    merged.deckCovers = covers;
    const bP = base.studyPlan, lP = local.studyPlan,
          hP = healed.studyPlan;
    if (!sameJson(lP, bP)) {
      if (!lP) {
        if (sameJson(hP, bP)) merged.studyPlan = null;
      } else if (!hP || !bP) {
        merged.studyPlan = lP;
      } else {
        merged.studyPlan = { ...hP };
        for (const f of ["target_date", "daily_new",
                         "daily_review", "reminder"]) {
          merged.studyPlan[f] = threeWay(lP[f], bP[f], hP[f]);
        }
      }
    }
    // activeDeck is an index: map through the deck id.
    if (!sameJson(local.activeDeck, base.activeDeck)) {
      const want = (local.decks || [])[local.activeDeck];
      const at = want ? merged.decks.findIndex(
        (d) => d && d.id === want.id) : -1;
      if (at >= 0) merged.activeDeck = at;
    }
    if (merged.activeDeck != null) {
      merged.activeDeck = clampActiveDeck(
        merged.activeDeck, merged.decks.length);
    }
  }
  for (const key of Object.keys(local)) {
    if (key === "sprintBest" || key === "blocksBest") {
      merged[key] = Math.max(safeNum(local[key]),
                             safeNum(healed[key]));
    } else if (key.startsWith("matchBest")
               && safeNum(local[key]) > 0) {
      merged[key] = safeNum(healed[key]) > 0
        ? Math.min(local[key], healed[key]) : local[key];
    }
  }
  // v3.10.25: merged.decks is a new array (per-deck merges /
  // local-only appends) but merged.cards still aliased the
  // healed active deck's list.  The next save writes
  // state.cards back into decks[activeDeck], so a stale alias
  // overwrote the merged active deck with another deck's
  // cards (or resurrected a stale edit).  Rebind the alias
  // to the merged active deck, exactly like healState.
  // v3.10.25: prune folder/cover refs to deleted decks.
  const validDeckIds = new Set(merged.decks
    .map((d) => d && d.id).filter(Boolean));
  if (Array.isArray(merged.folders)) {
    merged.folders = merged.folders.map((f) => ({ ...f,
      decks: (f.decks || []).filter((id) =>
        validDeckIds.has(id)) }));
  }
  if (merged.deckCovers) {
    for (const id of Object.keys(merged.deckCovers)) {
      if (!validDeckIds.has(id)) delete merged.deckCovers[id];
    }
  }
  merged.activeDeck = clampActiveDeck(merged.activeDeck,
                                      merged.decks.length);
  merged.cards = merged.decks.length
    ? merged.decks[merged.activeDeck].cards : [];
  return merged;
}
function recoveryEntryVisible(heldCount) {
  return Number(heldCount) > 0;
}
function recoveryNoticeKind(input) {
  const o = input && typeof input === "object" ? input : {};
  if (o.stateRecovered) return "corrupt";
  if (o.storageFull) return "storage";
  if (o.runtimeError) return "runtime";
  return null;
}

// Auto photo cards: content bands from per-row dark-pixel
// fractions. Rows with ink group into bands; small gaps merge,
// tiny noise bands drop, count caps at 12.
function contentBands(rowDark, maxBands = 12) {
  let rows = Array.from(rowDark || []);
  const mean = rows.length
    ? rows.reduce((a, b) => a + b, 0) / rows.length : 0;
  if (mean > 0.6) rows = rows.map((v) => 1 - v);  // dark bg
  const bands = [];
  let start = -1, gap = 0;
  const minGap = Math.max(4, Math.round(rows.length * 0.012));
  for (let y = 0; y < rows.length; y++) {
    if (rows[y] > 0.004) {
      if (start < 0) start = y;
      gap = 0;
    } else if (start >= 0 && ++gap > minGap) {
      bands.push([start, y - gap]);
      start = -1; gap = 0;
    }
  }
  if (start >= 0) bands.push([start, rows.length - 1]);
  const minH = Math.max(6, rows.length * 0.015);
  return bands.filter(([a, b]) => b - a >= minH)
    .slice(0, maxBands)
    .map(([a, b]) => ({ y: a / rows.length * 100,
                        h: (b - a) / rows.length * 100 }));
}

// Gemini auto photo cards (v3.10.384): the photo goes to
// Gemini with the user's own key (stored only in this
// device's localStorage, never in state/backup/share).
// Quota exhaustion stops and notifies; no silent fallback
// to fake cards, no account switching, no payment.
function geminiScalar(v) {
  return (typeof v === "string" || typeof v === "number")
    ? String(v) : "";
}
function geminiCleanText(v, cap) {
  const text = geminiScalar(v)
    .replace(/!\[[^\]]*\]\([^)]*\)/g, " ")
    .replace(/\[([^\]]*)\]\([^)]*\)/g, "$1")
    .replace(/\{\{[^}]*\}\}/g, " ")
    .replace(/https?:\/\/\S+/g, " ")
    .replace(/[ \t]+/g, " ").trim();
  return [...text].slice(0, cap).join("");
}
function parseGeminiCards(text) {
  let data = null;
  try { data = JSON.parse(String(text || "")); } catch (e) {
    const m = String(text || "").match(/\[[\s\S]*\]/);
    if (m) { try { data = JSON.parse(m[0]); } catch (e2) {} }
  }
  const rows = Array.isArray(data) ? data
    : (data && Array.isArray(data.cards) ? data.cards : []);
  const out = [], seen = new Set();
  for (const r of rows.slice(0, 20)) {
    if (!r || typeof r !== "object") continue;
    const q = geminiCleanText(r.q || r.question, 500);
    const a = geminiCleanText(r.a || r.answer || r.meaning, 1000);
    if (!a) continue;
    const dedupe = q + "\n" + a;
    if (seen.has(dedupe)) continue;
    seen.add(dedupe);
    let occ = null;
    const o = r.occ || r.occlusion;
    if (o && typeof o === "object") {
      let x = Number(o.x), y = Number(o.y);
      let w = Number(o.w), h = Number(o.h);
      if ([x, y, w, h].every(Number.isFinite)) {
        // v3.10.435: Gemini sometimes answers in 0-1
        // fractions despite the percent prompt; those boxes
        // used to shrink under the 2% floor and vanish.
        if (Math.max(x, y, w, h) <= 1) {
          x *= 100; y *= 100; w *= 100; h *= 100;
        }
        // v3.10.467: intersect with the photo — a box
        // entirely outside used to be shifted back in
        // (x=-50,w=10 became a cover at 0..10).
        const left = Math.max(0, x), top = Math.max(0, y);
        w = Math.min(100, x + w) - left;
        h = Math.min(100, y + h) - top;
        x = left; y = top;
        if (w >= 2 && h >= 2) occ = { x, y, w, h };
      }
    }
    out.push({ q, a,
      hint: geminiCleanText(cardHint(r), 200),
      tags: (Array.isArray(r.tags) ? r.tags : [])
        .map((x) => geminiScalar(x).replace(/^#+/, "")
          .toLowerCase().replace(/[^\p{L}\p{N}_-]+/gu, "-")
          .replace(/^-+|-+$/g, ""))
        .map((x) => [...x].slice(0, 64).join(""))
        .filter(Boolean).slice(0, 5),
      occ });
  }
  return out;
}
function geminiErrorKind(status, bodyText) {
  const body = String(bodyText || "");
  if (status === 429 || /RESOURCE_EXHAUSTED/.test(body)) {
    return "quota";
  }
  if (status === 401 || status === 403 ||
      /API_KEY_INVALID|API key not valid/i.test(body)) {
    return "auth";
  }
  // v3.10.435: a busy/overloaded Gemini (503 is common on
  // the free tier) is not "made no cards" — say wait and
  // retry, or make it on this device.
  if ([500, 502, 503, 504].includes(status) ||
      /UNAVAILABLE|overloaded/i.test(body)) {
    return "busy";
  }
  return "other";
}
if (typeof module !== "undefined" && module.exports) {
  module.exports = { SAMPLE_DECK, parseDeck, cardId, sm2Update, isDue,
                     fsrsUpdate, scheduleUpdate, fsrsInterval,
                     nextReviewLabel, previewInterval, daysUntilDue,
                     fsrsRetrievability, cleanSchedulerAlgorithm,
                     cleanRetention, retentionInputProblem, parseOcclusions,
                     stripOcclusions, extractOcclusions, withOcclusions,
                     clozeAnswerWord, clozeFormAnswer, cardFormAnswer,
                     cardFormTooLong, CARD_FIELD_MAX,
                     occlusionHtml, occlusionSyntax, cropOcclusionSyntax,
                     extractCardImages,
                     fsrsOptimize, cleanFsrsScale, textToCards, splitPreviewState, SPLIT_MAX_CARDS,
                     searchCards, searchTokens, searchText,
                     filterCards, formatDeck, streakDays, hintFor,
                     visibleTags, tagLeaksAnswer, contentBands, parseGeminiCards, geminiErrorKind, THEMES,
                     speechText, detectSpeechLanguage, makeMultipleChoice,
                     mcEquivKey, mcContainsAnswer, normalizeChoice,
                     mcBuildableCards,
                     examReport, examElapsedLabel, examTimeUp, makeBackup, parseBackup, mergeBackupData, suspendedCards, THEME_IDS, cleanTheme, cleanThemeSide, cleanThemeMemory, toggleThemeChoice, formatClockTenths, clozeSpans,
                     deckSummary, deckMetaKind, classifyCardGesture, swipeThreshold,
                     swipeDragOffset, gestureVelocity,
                     primaryGesturePointer, gesturePointerHeld,
                     cardTextTier, numberTier, isLeech, cleanDailyGoal, dailyGoalSettingOk, goalInputProblem, goalSheetMerge,
                     dailyGoalProgress, heatmapData, statsSummary, statsChartState, updateCheckDue, UPDATE_CHECK_MS, dueForecast, normalizeQuestion,
                     duplicateQuestions, removeCardOccurrences,
                     cardAccuracy, sortCards,
                     parseImportText, sniffImportSeparator, exportCardsCsv, exportCardsAnki, decodeTextBytes,
                     exportTags,
                     isFormulaCell, csvEscapeCell,
                     csvUnescapeCell, escapeHtml, markdownToHtml,
                     printableHtml, printText, printLinkedImages, parseTagInput, masteryLevel, learnQueue, cleanTagName,
                     createLearnSession, matchBoard, createMatchGame,
                     LEARN_TARGET, LEARN_ROUND_SIZE, MATCH_PAIRS,
                     stripBom, normalizeTypedAnswer, editDistance,
                     checkTypedAnswer, spellHint, typedQueue,
                     createTypedSession, WRITE_ROUND_SIZE,
                     SPELL_ROUND_SIZE, DICTATION_ROUND_SIZE,
                     DICTATION_NORMAL_RATE, DICTATION_SLOW_RATE,
                     cleanSpeechRate, dictationPlan, dictationHint,
                     KEYBOARD_SHORTCUTS, shortcutAction,
                     paletteFilter, paletteNavIndex, dropRoute, planDrop,
                     BACKUP_KIND,
                     deckCoverLabel, cleanTestKinds, cleanTestCount, testKindCounts,
                     falseStatement,
                     buildTestPaper, createTestSession, blocksPool,
                     createBlocksGame, TEST_KINDS, BLOCKS_LIVES,
                     MASTERY_BUCKETS, masteryBucket, masterySummary,
                     filterByMastery, cleanFolders, createFolder,
                     renameFolder, deleteFolder, setFolderDecks, folderNameProblem,
                     renameDeck, deleteDeck, createDeck, isFirstRunSample,
                     safeFileName,
                     toggleDeckInFolder, folderCards, folderSummary,
                     folderSummaries, decodeSeparator,
                     parseQuizletText, quizletPreview,
                     detectQuizletSeparators,
                     PRACTICE_SCOPES, cleanScope, starredCards,
                     starredSummary, practiceScopeCards,
                     recordFavorite, cardHint,
                     RECENT_RESULTS_MAX, mistakeScore, inMistakeBook,
                     mistakeCards, mistakeSummary, recentEntry, lastWrongKey,
                     longestStreakDays,
                     ACHIEVEMENT_BADGES, achievementBadges,
                     achievementSummary,
                     OFFLINE_SHELL, safeNum, cleanBool,
                     cleanStats, cleanDaily,
                     dailyEntry, localDayKey, parseDayKey,
                     isIsoDay, cleanStudyPlan, planQuotaInputProblem,
                     studyPlanForecast, SHARE_KIND,
                     makeSharePack, parseSharePack,
                     sharePackPreview, encodeShareCode,
                     decodeShareCode, shareText, sharePackTextFloor,
                     cleanSprintSeconds, sprintPool,
                     createSprintGame, checkTypedForCard,
                     DECK_COVER_COLORS, DECK_COVER_ICONS,
                     DECK_COVER_GLYPHS, cleanDeckCover, deckCoverGlyphColor,
                     SVG_ICON_PATHS, svgIcon, BADGE_ICON_NAMES,
                     cleanDeckCovers, deckCoverFor, setDeckCover,
                     smartShuffle, todayRecommendation,
                     TODAY_DEFAULT_REVIEW, TODAY_DEFAULT_NEW,
                     setOwn, cleanCard, cleanCards, cleanDeck,
                     cleanDecks, clampActiveDeck, healState,
                     deckNameKey, uniqueDeckName, planMdImport,
                     MAX_FOLDERS, MAX_FOLDER_DECKS,
                     SESSION_PERSIST_VERSION, SESSION_MAX_AGE_MS,
                     SESSION_MAX_QUEUE, SESSION_PERSIST_KINDS,
                     makePersistedSession, parsePersistedSession,
                     validatePersistedSession, focusTrapTarget,
                     isExamLocked, examLockGate, assessmentLock,
                     clampSessionCounts, queueBelongsToCards,
                     PRACTICE_MODE_ORDER, modeSlideDirection,
                     modeSlideKeyframes, sheetMorphPlan,
                     heightMorphPlan,
                     SHEET_DRAG_FLICK_VELOCITY, sheetDragOffset,
                     sheetScrimFactor, sheetDragRelease,
                     sheetDragIntent, sheetSpringStep,
                     EDGE_BACK_ZONE_PX, edgeBackOffset,
                     edgeBackRelease, transformTranslateX,
                     contrastRatio, HAPTIC_PATTERNS, cleanHaptics,
                     hapticPattern, gradeHapticKind,
                     SEARCH_DEBOUNCE_MS, SEARCH_RESULT_LIMIT,
                     BROWSER_RESULT_LIMIT, limitResults,
                     createDebouncer, searchKeyAction, imeOwnsKey,
                     resultNavIndex, EMPTY_STATE_SPECS,
                     emptyStateSpec, emptyKindForScope, browserEmptyKind,
                     folderEmptyKind, todayEmptyKind,
                     toastShouldQueue, toastHoldMs,
                     statsInsight, accuracyPercent, scopeCounts, saveRetryDue,
                     aggregateCounts,
                     examProgress, examUrgencyAnnouncement,
                     matchAnnounceKind, importProgress,
                     summarizeImportWarnings, importErrorKind,
                     importUnsupportedKind,
                     recoveryNoticeKind, attemptQuarantine,
                     attemptPartialQuarantine,
                     SLOT_SWAP_LOCK_MS, slotInputLocked,
                     transformTranslateY,
                     IMPORT_TEXT_MAX_BYTES,
                     IMPORT_BACKUP_MAX_BYTES, importFileTooLarge,
                     PHOTO_MAX_BYTES, PHOTO_MAX_PIXELS, photoDecodePlan,
                     recoveryAutoDismissMs,
                     recoveryNoticePriority,
                     recoveryNoticeWins,
                     recoveryNoticeQueued,
                     afterFeedbackPause, anySheetOpenFrom,
                     MC_FEEDBACK_OK_MS, MC_FEEDBACK_WRONG_MS,
                     CARD_ADVANCE_EXIT_MS, CARD_ADVANCE_ENTER_MS,
                     mcFeedbackPauseMs, cardAdvancePlan,
                     recoveryEntryVisible, storageSyncPendingActions,
                     mergePendingProgress, removeOneCard, restoreRemovedCards,
                     pickRemoteAssessmentLock,
                     gameEntryBlockedKind, speakableText, ttsErrorKind,
                     ttsVoicePick, ttsLanguageName,
                     makeAssessmentLockRecord,
                     parseAssessmentLockRecord, radioGroupTarget,
                     planBackupDeckMerge, backupSummary,
                     remapDeckRefs, mergeFoldersCovers,
                     reducedMotionScrollBehavior,
                     sheetHideDelay, blocksDrawRatio,
                     dueDayKey, isDueOn, validDayKey, topK,
                     persistedState, serializeState,
                     createCoalescingScheduler,
                     createFrameScheduler, searchCardsLimited,
                     scanBareDest,
                     mistakeTop, cardSpeech, answerIndex,
                     distinctCount };
}

/* ---------------- browser UI ---------------- */
if (typeof document !== "undefined") {
  const $ = (id) => document.getElementById(id);
  const STR = {
    zh: { due: "今天要複習", total: "總卡數", acc: "正確率", streak: "連續學習",
      days: "天", all: "全部", dueM: "今天要複習", missed: "錯多於對", fav: "收藏",
      shuffle: "洗牌", search: "搜尋題目 / 答案 / #標籤", noResult: "找不到符合的卡片",
      haptics: "觸感回饋", hapticsHint: "答對／答錯時手機輕震一下；不支援震動的手機（例如 iPhone 瀏覽器）開了也沒效果。",
      emptyDeckTitle: "這個牌組還沒有卡片",
      emptyDeckHint: "點下方「新增卡」，或從「更多」匯入牌組。",
      emptyScopeHint: "換個練習範圍，或先新增幾張卡。",
      emptySearchHint: "換個關鍵字、用 #標籤搜尋，或清掉搜尋看全部。",
      emptyFilterHint: "這個掌握度還沒有卡，換「全部（不篩選）」看看，或先練習幾張。",
      statsEmptyTitle: "還沒有學習紀錄",
      statsEmptyHint: "回主畫面複習第一張卡，這裡就會開始記錄連續天數與正確率。",
      statsEmptyNoCardsHint: "先新增一張卡、匯入牌組，或拍照做卡，複習後這裡就會有紀錄。",
      emptyDueTitle: "今天要複習的都清完了 🎉",
      emptyDueHint: "可以換「全部」學新卡，或今天先休息，明天再來。",
      emptyMissedTitle: "沒有答錯比較多的卡，很好 🎉",
      emptyMissedHint: "這裡放歷來答錯次數不少於答對的卡；先換「全部」繼續練習，答對多了就會離開這裡。",
      emptyLeechesTitle: "沒有常答錯的卡 🎉",
      emptyLeechesHint: "一直答錯的卡會出現在這裡；先換「全部」繼續練習。",
      emptyFavoritesHint: "練習時點星星收藏，收藏的卡就能在這裡專練。",
      emptyMistakesHint: "先換「全部」練習，答錯的卡會自動收集到這裡；之後連續答對兩次，就會離開錯題本。配對配錯、考試沒作答不會進來。",
      searchMore: "還有 {n} 筆 — 輸入更精確的關鍵字縮小範圍",
      browserMore: "僅顯示前 {shown} 筆（共 {total} 筆）— 搜尋縮小範圍",
      reveal: "顯示答案", grades: ["1 不會", "2 有點難", "3 記得", "4 很熟"],
      question: "題目", answer: "答案", progress: "第 {i} / {n} 張",
      import: "匯入 .md", export: "匯出 .md", add: "新增卡", photo: "拍照",
      save: "儲存", cancel: "取消", qPh: "題目（必填）", aPh: "答案（必填）",
      tagsPh: "標籤（可留空，空格或逗號分隔；之後搜 #標籤 找卡）", added: "✓ 已加入卡片",
      imported: "✓ 已匯入 {n} 張卡",
      importedDeck: "✓ 已匯入 {n} 張卡到「{name}」",
      importNoCards: "⚠ 「{name}」沒有解析到卡片。最簡單的寫法：一行「Q: 題目」下一行「A: 答案」。也支援題目：/答案：、## 題目＋內容、--- 分隔正反面、- 條列問答；如果是表格，請改用「匯入 CSV／Anki」。",
      importFailed: "⚠ 「{name}」匯入失敗：{e}",
      photoBad: "⚠ 圖片讀取失敗，請換一張試試",
      photoTooLarge: "⚠ 照片太大了（上限 {mb} MB），請換一張", empty: "沒有符合條件的卡片，換個模式試試。",
      done: "練習完成！", again: "再練一次", revealHint: "按「顯示答案」看答案 · 顯示後左右滑評分",
      required: "題目和答案都要填",
      requiredQ: "還沒填題目 — 先寫題目再儲存",
      requiredA: "還沒填答案 — 先寫答案再儲存",
      cardTooLong: "內容太長了 — 一格最多 100,000 個字，刪掉一些再儲存",
      duplicateCard: "這個牌組已經有一張一樣的題目了。確定還要再加一張，就再按一次儲存；不想重複就改一下題目。", storage: "儲存空間約 {mb} MB（照片多時請留意）",
      sample: "範例", themeLight: "淺色", themeNight: "夜晚", themePick: "主題（點選即時預覽）",
      hint: "提示", next: "下一題", undoGrade: "復原評分", album: "選圖", camera: "拍照",
      more: "更多", moreTitle: "更多", image: "圖片",
      imageTitle: "圖片", moreGroupAdd: "新增卡片", moreGroupDeck: "牌組",
      moreGroupIo: "匯入匯出", moreGroupOther: "設定與外觀",
      speakQ: "朗讀題目", speakA: "朗讀答案",
      ttsNo: "這台裝置沒有語音朗讀功能。換一台裝置，或自己唸出聲練習也可以。",
      ttsEmpty: "這一面沒有文字可以唸（可能是照片卡）。翻面或換一張試試。",
      ttsFailed: "剛才唸不出來。先確認音量沒關，再按一次；還是不行，可能是這台裝置沒有裝這個語言的語音。",
      ttsNoVoice: "這台裝置沒有{lang}語音，硬唸會唸錯，所以先不唸。到裝置的語音設定加裝{lang}語音，或自己唸出聲練習也可以。",
      mcMode: "選擇題", examMode: "計時考試",
      learnMode: "學習模式", matchMode: "配對遊戲",
      learnModeSub: "翻卡自己評：不會／有點難／記得／很熟",
      mcModeSub: "四選一，立即判分",
      examModeSub: "限時作答，結束出成績",
      matchModeSub: "題目答案配成對",
      learnBar: "學習模式 · 已學會 {m}/{n} · 答對往前一格、答錯重來",
      learnExit: "結束學習", learnExited: "已結束學習",
      learnExitedMissed: "已結束學習，答錯的 {n} 張已收進錯題本",
      mcBar: "選擇題 · 第 {i}/{n} 題 · 已答對 {c}",
      mcExit: "結束選擇題", mcExited: "已結束選擇題",
      mcSkipped: "略過 {n} 張無法產生選項的卡",
      learnLevel: "這張答對 {level}/{target} 次，答對 {target} 次就學會",
      learnReverse: "答案 — 先想題目，翻面對答案",
      learnNo: "這些卡還不能學 — 題目和答案都要有文字或照片，或先新增幾張卡",
      learnDone: "學習完成！已學會 {m}/{n} · 答對率 {acc} · 用時 {time}",
      learnAgain: "再學一輪",
      matchRestart: "重玩",
      matchStatus: "⏱ {time} · 已配對 {m}/{n} · 配錯 {x} 次",
      matchNo: "能配對的只有 {n} 對，至少要 2 對（題目和答案都要在 80 字內）。先新增幾張短卡，再來玩配對。",
      matchDone: "🎉 配對完成！用時 {time} · 配錯 {x} 次",
      matchBest: "最佳成績 {time}",
      matchAnnounceMatched: "配對成功，已配對 {m}/{n}",
      matchAnnounceWrong: "配錯了，目前配錯 {x} 次",
      matchSameKind: "這兩張都是同一邊 — 要一張題目配一張答案，已經幫你改選這張",
      matchRecord: "🏆 新紀錄！",
      writeMode: "書寫模式", spellMode: "拼字模式",
      writeBar: "書寫模式 · 已完成 {m}/{n} · 看題目打字作答",
      spellBar: "拼字模式 · 已完成 {m}/{n} · 聽發音拼出答案",
      writeChip: "打出答案", spellChip: "聽發音，拼出答案",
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
      spellReplay: "重播",
      dictationMode: "聽寫模式",
      dictationBar: "聽寫模式 · 已完成 {m}/{n} · 聽語音寫下來",
      dictationChip: "聽語音，寫下聽到的內容",
      dictationPh: "寫下聽到的內容…",
      dictationWrong: "✗ 再聽一次（已給首字提示），或按慢速重播",
      dictationCopy: "✗ 正確內容：{a}\n請照著打對一次",
      dictationNo: "沒有適合聽寫的卡片（太長或只有圖片）",
      dictationDone: "聽寫完成！完成 {m}/{n} · 一次答對率 {acc} · 用時 {time}",
      dictationAgain: "再聽一輪",
      dictationReplay: "重播", dictationSlow: "慢速",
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
      mcNo: "湊不出選項：需要至少兩張答案不一樣的卡，照片答案要先補上文字意思。先新增幾張卡，或先用學習模式練習。",
      examTitle: "計時考試", examCount: "題數", examMinutes: "時間（分鐘）",
      examStart: "開始考試", examBar: "⏱ 剩 {time} · 第 {i}/{n} 題",
      examDone: "考試成績單：{score} 分（滿分 100）· 答對 {c}/{n} 題（{acc}）· 用了 {time}",
      examTimeUp: "時間到，自動交卷。", examMissed: "答錯或沒作答 {n} 張", examMissedMore: "…還有 {n} 張（重練會全部練到）",
      examLocked: "考試進行中，先不能搜尋、瀏覽、編輯或匯出；考完就會恢復",
      sessionRestored: "✓ 已恢復上次進度（第 {i} / {n} 張）",
      retryMissed: "重練答錯和沒答的",
      deckMeta: "{cards} 張 · 今天要複習 {due} 張", deckMetaNone: "{cards} 張 · 今天不用複習", deckMetaEmpty: "還沒有卡，先新增或匯入", sampleDeck: "範例牌組",
      myDeck: "我的牌組", deckStarred: "★ 已收藏牌組",
      backupExport: "匯出備份", backupImport: "匯入備份",
      backupTitle: "進度備份 / 還原",
      backupChoose: "備份來自 {when}，含 {decks} 副牌組、{cards} 張卡、{stats} 筆進度、{daily} 天紀錄、{folders} 個資料夾、{covers} 個封面。合併不會刪掉你現在的牌組與進度，只把較新的進度併進來，同名牌組自動改名保留；覆蓋會完全取代目前進度與牌組。不確定就選合併。",
      backupDropped: "⚠ 這份備份有 {n} 筆損壞資料已被略過，內容不完整；覆蓋會讓遺失變成永久的。",
      backupNoDecks: "這份備份沒有牌組（桌面版備份）：覆蓋只取代進度，目前牌組與資料夾保留。",
      backupRenamed: "同名牌組已改名保留：{names}",
      backupSkipped: "完全相同的牌組已跳過：{names}",
      gameLocked: "練習或測驗進行中，先結束目前這一輪再玩配對",
      importTooLarge: "⚠ 「{name}」太大了（上限 {mb} MB），沒有讀取",
      backupMerge: "合併還原", backupOverwrite: "覆蓋還原",
      backupDone: "✓ 已還原進度", backupBad: "無法還原：{e}",
      backupExported: "✓ 備份已匯出",
      leeches: "常答錯", leechBadge: "⚠ 常答錯",
      dailyGoal: "每日目標", dailyGoalTitle: "每日目標（張）",
      dailyGoalHint: "每天想複習幾張就填幾張（1–500）。達到了只會輕輕提示一次，不會催你。",
      dailyGoalBad: "每日目標還沒填好 — 請填 1 到 500 的整數，原本的目標沒有改。",
      schedulerTitle: "複習排程（決定下次何時複習）",
      schedulerClassic: "經典排程 SM-2", schedulerMemory: "依記憶調整 FSRS",
      schedulerHint: "經典排程（SM-2）不用調；依記憶調整（FSRS）會看你記得多少來決定下次複習，下面的設定只在選 FSRS 時有用。不確定就用經典排程。",
      retentionTitle: "想記住多少（80–97%，90 是一般建議）— 越高複習越勤",
      retentionBad: "「想記住多少」還沒填好 — 請填 80 到 97 的整數（90 是一般建議），原本的設定沒有改。",
      schedulerSaved: "✓ 排程已設為 {algorithm}",
      fsrsOptimize: "依我的紀錄調整複習間隔",
      occHint: "在照片上拖曳框住答案，測驗時會先蓋住，翻面才看得到。", drawCard: "繪製字卡", autoCard: "Gemini 自動做卡（需 Key）", geminiKey: "Gemini 的鑰匙（API Key，拍照自動做卡，只存這台裝置）", geminiKeyPh: "貼上你的 Gemini API Key", geminiEditCard: "這張卡已經做好了，Gemini 自動做卡是給新照片用的 — 這張直接改題目與意思就好；想自動做新卡，先取消編輯，再拍照新增", geminiNeedKey: "還沒貼 Gemini Key — 貼上才能自動做卡；不想用 Key 就回上一頁按「本機做卡」", geminiWorking: "Gemini 辨識中…", geminiKeySaveFail: "⚠ Key 沒存下來 — 這台裝置空間不足。先匯出備份、刪掉不用的牌組或照片卡清出空間，再貼一次 Key；不想清也可以改用「本機做卡」", geminiQuota: "Gemini 額度用完了，已停止，不會自動付費。換一支 Key，或改用下方「本機做卡」", geminiFail: "Gemini 沒做成卡，照片還在。可以再試一次，或改用下方「本機做卡」自己做", geminiBusy: "Gemini 現在忙不過來（不是你的照片或 Key 的問題），照片還在。等一下再試，或改用下方「本機做卡」", geminiTimeout: "等 Gemini 等太久了，照片還在。可以再試一次，或改用下方「本機做卡」自己做", geminiOffline: "現在沒有網路，Gemini 用不了。改用本機做卡（不用網路），或連上網路再試。", geminiAuth: "Gemini Key 不能用（打錯或沒權限），已停止。檢查 Key，或改用下方「本機做卡」", autoDone: "✓ 已自動做成 {n} 張卡，開始測驗", autoNone: "這張照片找不到可以切成卡的內容。換一張清楚一點的，或改用「本機做卡」自己遮", photoCardTitle: "照片卡", photoFront: "照片放題目面", photoBack: "照片放答案面", photoSideHintFront: "測驗時會先看到這張照片，再想答案。", photoSideHintBack: "測驗時先看題目，翻面才會看到這張照片。", localCard: "本機做卡（不用 Key、不用網路）", localCardHint: "照片不會傳出去。自己遮擋、繪製、裁切、標註；意思可以自己補，也可以先留空。", geminiCardHint: "照片會上傳給 Gemini（需要網路和 Key），自動填好題目與意思；不想上傳就用本機做卡。", toolOcc: "遮擋", toolDraw: "繪製", toolCrop: "裁切", cropApply: "套用裁切", undoDraw: "復原一筆", clearDraw: "清除繪製", drawHint: "在照片上直接畫（圈重點、寫字都可以），儲存後會跟照片一起存。", cropHint: "拖曳框出要保留的部分，再按「套用裁切」；框外會被切掉。", cropNone: "還沒框選範圍 — 先在照片上拖曳框出要保留的部分，再按套用裁切", drawNone: "還沒畫任何東西", drawColorRed: "紅色筆", drawColorBlack: "黑色筆", drawColorBlue: "藍色筆",
      occAdded: "✓ 已加入遮蓋，儲存後生效", occClear: "清除遮蓋", occNone: "還沒有遮蓋 — 在照片上拖曳框住答案", occCleared: "✓ 遮蓋已清除，儲存後生效", occCount: "已有 {n} 個遮蓋，測驗時會先蓋住、翻面才看得到", occTooSmall: "框太小了 — 在照片上拖大一點，框住要蓋住的答案", cropTooSmall: "框太小了 — 在照片上拖大一點，框出要保留的部分",
      fsrsOptimizeNeed: "需要至少 50 筆複習紀錄（目前 {samples} 筆），先複習一陣子再來。",
      fsrsOptimizeDone: "✓ 已依 {samples} 筆紀錄調整：之後複習間隔會{dir}一點，不用再設定。",
      fsrsOptimizeKeep: "已檢查 {samples} 筆紀錄，現在的複習間隔已經適合你，不用改。",
      goalProgress: "今日目標 {today}/{goal}",
      goalReached: "今日目標達成！{today}/{goal}",
      goalSaved: "✓ 每日目標已設為 {goal} 張", heatmap: "近 12 週每天複習多少",
      statsPage: "統計", statsBack: "返回", statsToday: "今天",
      statsDate: "{month} 月 {day} 日", statsWeekday: "星期{weekday}",
      weekdays: "一二三四五六日",
      statsGoalDone: "今日完成 {today} / {goal} 張",
      statsGoalRemaining: "還差 {count} 張就到今天的目標，不用急",
      statsStreak: "連續學習", statsTotalReviewed: "總複習數",
      heatmapLegend: "顏色越深 = 當天複習越多（0 / 1–4 / 5–9 / 10–19 / 20+ 張），黑框是今天",
      heatLess: "少", heatMore: "多", statsWeek: "近 7 天每天複習幾張",
      statsWeekHint: "柱子越高，那天複習越多；數字是那天複習的張數，最右邊是今天。",
      statsWeekEmpty: "近 7 天還沒有複習紀錄 — 今天複習幾張，這裡就會出現柱子。",
      statsForecast: "未來 14 天要複習幾張", forecastDayTitle: "{date} 要複習 {n} 張",
      statsForecastHint: "柱子是那天要複習的張數；最左邊是今天，之前沒複習完的也算在今天。",
      statsForecastEmpty: "未來 14 天沒有排定的複習 — 學新卡或複習之後，這裡會顯示之後要複習的日子。",
      deckTitle: "選擇牌組", deckCurrent: "目前牌組",
      browser: "瀏覽器", browserTitle: "卡片瀏覽器",
      editCard: "編輯卡", deleteCard: "刪除卡",
      renameDeck: "改名牌組", deleteDeck: "刪除牌組",
      newDeck: "新增牌組", newDeckTitle: "新增自己的牌組",
      deckCreated: "✓ 已建立「{name}」，點下方「新增卡」或拍照做卡",
      firstRunTitle: "第一次使用？先這樣開始",
      firstRunBody: "這副是範例牌組，可以先練看看。想做自己的：先新增一副自己的牌組，再新增卡、拍照做卡，或匯入現成的檔案，自己的卡就不會混進範例裡。",
      firstRunCreate: "新增自己的牌組",
      firstRunPractice: "先練範例",
      renameDeckTitle: "牌組改名", deckNamePh: "牌組名稱",
      renameDeckHint: "只改名字 — 卡片、學習進度和資料夾都不會變。",
      newDeckHint: "先取個名字，之後隨時可以改；卡片之後再加就好。",
      deckRenamed: "✓ 已改名為「{name}」",
      deckNameDuplicate: "⚠ 已有同名牌組，換一個名稱",
      deckNameEmpty: "⚠ 名稱不能空白",
      deckNameTooLong: "⚠ 牌組名稱太長 — 最多 80 個字，縮短一點再存，原本沒有改",
      deleteDeckConfirm: "刪除牌組「{name}」（{n} 張卡）？卡片會一起刪掉、不能復原（照片卡的照片也一樣）；學習進度紀錄保留，重新匯入相同卡片，複習時間會接著算。想救回卡片，先匯出備份再刪。",
      deckDeleted: "✓ 牌組已刪除（進度紀錄保留）",
      deleteDeckLast: "⚠ 只剩一副牌組，不能刪除 — 先到「更多」新增一副自己的牌組，再刪這副",
      exportCsv: "匯出 CSV", csvExported: "✓ CSV 已匯出", deckExported: "✓ 牌組已匯出（Markdown）", exportEmptyDeck: "這副牌組還沒有卡，先新增或匯入卡片再匯出",
      exportAnki: "匯出 Anki", ankiExported: "✓ Anki 已匯出",
      deleteConfirm: "確定刪除這張卡？刪掉後馬上可以按「復原」救回；過了就不能復原。學習進度紀錄會保留，重新加入同一張卡，複習時間會接著算。",
      deleteAction: "刪除",
      deleteManyConfirm: "確定刪除選取的 {n} 張卡？刪掉後馬上可以按「復原」全部救回；過了就不能復原。學習進度紀錄會保留，重新加入同一張卡，複習時間會接著算。",
      cardSaved: "✓ 卡片已更新", cardDeleted: "✓ 卡片已刪除",
      cardsDeleted: "✓ 已刪除 {n} 張卡", undoDelete: "復原",
      cardRestored: "✓ 已復原這張卡", cardsRestored: "✓ 已復原 {n} 張卡",
      importCsv: "匯入 CSV／Anki", printExport: "列印／存成 PDF", printExported: "✓ 已下載列印檔 — 用瀏覽器開啟它，按列印就能印出來，或選另存為 PDF",
      importNone: "⚠ 沒有可匯入的卡片：每一列要有題目和答案，中間用逗號、分號或 Tab 分隔，例如「apple,蘋果」（重複或空白列已跳過）。Anki 請匯出純文字 .txt 再匯入。",
      importApkgMobile: "⚠ 手機還不能直接匯入 .apkg：在 Anki 匯出純文字（.txt）再從這裡匯入，或用桌面版 CardMark 匯入 .apkg。原本的牌組沒有被改動。", importSheetFile: "⚠ 這是試算表檔案，不能直接匯入：先另存為 CSV，再從這裡匯入。原本的牌組沒有被改動。", importBinaryFile: "⚠ 這個檔案不是字卡文字檔：請匯入 .md、CSV/TSV，或 Anki 匯出的純文字 .txt。原本的牌組沒有被改動。",
      sortDue: "排序：先複習的在前", sortAccuracy: "排序：最弱的在前",
      sortAdded: "排序：最新加入在前", sortQuestion: "排序：題目 A→Z",
      bulkFavorite: "批量收藏", bulkDelete: "批量刪除",
      bulkTag: "加標籤", bulkTagHint: "標籤（空格或逗號分隔，之後搜 #標籤）",
      bulkDone: "✓ 已處理 {n} 張卡", bulkFavDone: "★ 已收藏 {n} 張 — 選「收藏」範圍就只練這些", bulkTagDone: "✓ 已幫 {n} 張加上標籤 — 搜尋 #標籤 就找得到", bulkFavAlready: "★ 選的卡都已經收藏了，不用再按", bulkTagAlready: "✓ 選的卡都已經有這些標籤了", selectFirst: "先勾選卡片，再按收藏或加標籤", tagFirst: "先輸入標籤，再按加標籤", hintPh: "提示 Hint（可留空）",
      folders: "資料夾", foldersTitle: "資料夾",
      folderNew: "新增資料夾", folderNamePh: "資料夾名稱",
      folderPractice: "用整個資料夾練習", folderEdit: "編輯",
      folderEditTitle: "編輯資料夾", folderDelete: "刪除",
      folderSave: "儲存資料夾",
      folderMeta: "{decks} 個牌組 · {cards} 張 · 今天要複習 {due} 張", folderMetaNone: "{decks} 個牌組 · {cards} 張 · 今天不用複習", folderMetaEmpty: "{decks} 個牌組 · 還沒有卡，先加入有卡的牌組",
      folderEmpty: "還沒有資料夾。建立一個，把多個牌組歸在一起，一鍵合併練習。",
      folderNoDecks: "這個資料夾還沒有牌組，先編輯加入牌組。", folderNoCards: "這個資料夾裡的牌組還沒有卡 — 先在牌組裡新增或匯入卡片，再回來合併練習。",
      folderSaved: "✓ 資料夾已儲存",
      folderDeleted: "✓ 資料夾已刪除（牌組與進度保留）",
      folderDeleteConfirm: "刪除資料夾「{name}」？裡面 {n} 副牌組只是不再歸在一起，牌組與學習進度會保留；資料夾本身刪掉不能復原（之後可重新建立）。",
      folderLimit: "⚠ 資料夾已達上限（{n} 個），先刪除一個再新增",
      folderDeckLimit: "⚠ 一個資料夾最多放 {n} 個牌組",
      folderNameEmpty: "⚠ 先幫資料夾取個名字",
      folderNameDuplicate: "⚠ 已有同名資料夾，換一個名稱",
      folderNameTooLong: "⚠ 資料夾名稱太長 — 最多 60 個字，縮短一點再存，原本沒有改",
      importRenamed: "同名牌組已保留，匯入的改名為「{names}」",
      storageSynced: "✓ 已同步其他分頁的更新",
      storageExamEnded: "⚠ 其他分頁更新了牌組，進行中的考試已結束，請重新開始",
      moreNoCard: "目前沒有可編輯或刪除的卡片 — 先新增卡或匯入牌組，再回來操作。",
      shuffleOn: "洗牌已開啟，順序已重新打亂",
      shuffleOff: "洗牌已關閉，依牌組順序練習",
      starOn: "★ 已收藏這張卡", starOff: "☆ 已取消收藏",
      deckSwitched: "✓ 已切換到「{name}」· {n} 張",
      scopeStarted: "{mode} · {n} 張",
      continueTitle: "繼續上次",
      continueMix: "第 {i} / {n} 張 · 已複習 {reviewed} 張，點這裡接著練",
      ariaContinue: "繼續上次進度",
      ariaTodayStart: "一鍵開始今日推薦",
      stateRecovered: "⚠ 這台裝置的資料損壞，已另外存好並重新開始（先用範例牌組）",
      recoveryCorruptTitle: "本機資料已損壞，已安全重置",
      recoveryCorruptBody: "損壞的原本資料已另外存好、沒有被蓋掉；目前先用範例牌組開啟，不會白屏。若你有備份檔，可從「更多 → 匯入備份」還原牌組與進度。",
      recoveryStorageTitle: "儲存空間不足",
      recoveryStorageBody: "這次變更可能沒有存下來。先從「更多」匯出備份，再刪掉不用的牌組或照片卡，釋出空間後繼續練習。",
      recoveryRuntimeTitle: "出了點小問題，資料還在",
      recoveryRuntimeBody: "畫面沒有消失，你的牌組與進度仍在本機。可以先繼續使用；若某個按鈕沒反應，重新整理一次通常就好。",
      recoveryDismiss: "知道了", recoveryReload: "重新整理",
      recoveryHeldTitle: "損壞資料還沒備份好，先不要覆寫",
      recoveryHeldBody: "儲存空間不足，損壞的原本資料還沒另外存好，所以先暫停存檔、不蓋掉它。請先匯出損壞資料留底，確認後再重置，之後就能正常存檔。",
      recoveryExport: "匯出損壞資料", recoveryExported: "✓ 損壞資料已下載 — 留著這份檔案，之後重置也不會弄丟原本的資料", recoveryReset: "重置並開始存檔",
      recoveryResetConfirm: "確定要重置嗎？損壞的原始資料將被目前畫面取代。建議先匯出留底。",
      recoveryOpen: "損壞資料救援",
      recoveryResolved: "✓ 損壞資料已另外存好，可以正常存檔了",
      statsInsightWeek: "近 7 天共複習 {total} 張 · 活躍 {days} 天 · 單日最佳 {best} 張",
      statsInsightEmpty: "完成第一張卡後，這裡會整理近 7 天的節奏與最佳一天。",
      statsInsightGoal: "今日目標已達成 🎉 近 7 天共 {total} 張，繼續保持這個節奏。",
      statsAccuracyDetail: "答對 {right} · 答錯 {wrong}",
      statsStreakDetail: "今天已複習 {today} 張，連續天數算到今天",
      statsStreakKeep: "今天還沒複習，複習一張就延續到今天",
      statsStreakStart: "今天複習一張，連續天數就從今天開始",
      statsTotalDetail: "目前範圍共 {total} 張卡",
      statsDueDetail: "目前範圍共 {total} 張卡",
      statsDueHint: "今天還有 {due} 張要複習，先複習這些最划算。",
      statsDueClear: "今天要複習的都清完了，還有 {n} 張新卡可以學。",
      statsAllClear: "今天的都完成了，也沒有新卡，明天再來複習就好。",
      ariaStatsGoal: "今日目標進度 {percent}%",
      heatCellTitle: "{date} · 複習 {n} 張",
      weekDayTitle: "{date} · 複習 {n} 張",
      modeSummary: "目前範圍「{scope}」有 {n} 張可練 · 牌組共 {total} 張",
      modeSummaryEmpty: "目前範圍「{scope}」沒有卡片，換個範圍就能開始。",
      modeScopeCount: "{label}（{n}）",
      examHint: "目前範圍有 {available} 張可出題；將抽 {count} 題、限時 {minutes} 分鐘，平均每題約 {seconds} 秒。考試中搜尋與編輯會鎖定。",
      examBarDetail: "⏱ 剩 {time} · 第 {i}/{n} 題 · 已答 {answered}",
      examUnanswered: "未答 {n} 張",
      examWarning: "剩不到 1 分鐘",
      examCritical: "最後 10 秒",
      examAnnounceWarning: "考試剩不到 1 分鐘",
      examAnnounceCritical: "考試最後 10 秒",
      importReading: "正在匯入 {done}/{total}（{percent}%）：{name}",
      importReadingOne: "正在讀取「{name}」…",
      encodingAmbiguous: "⚠ 這個檔案的文字格式不確定，已先用繁體中文常見格式讀取；若預覽出現亂碼，請把檔案另存為 UTF-8 再匯入",
      encodingGbk: "⚠ 這個檔案已用簡體中文常見格式讀取；若預覽出現亂碼，請把檔案另存為 UTF-8 再匯入",
      importSummaryDecks: "✓ 已匯入 {decks} 個牌組、共 {n} 張卡到「{name}」",
      importSummaryFailed: "{failed} 個檔案沒有匯入",
      importSkippedDetail: "跳過 {n} 列（重複 {duplicates} · 空白 {blanks} · 其他 {other}）",
      importErrorRead: "讀不到這個檔案，可能已被移動或權限不足；重新選一次檔案再試。",
      importErrorFormat: "檔案格式看不懂：請確認是 CardMark 匯出的備份／分享包，或題目與答案欄位正確。",
      importErrorStorage: "儲存空間不足，匯入可能沒有存下來；先匯出備份並清出空間再試。",
      importErrorUnknown: "匯入時出了問題，原本的牌組沒有被改動；換個檔案或重新選一次再試。",
      importErrorNewer: "這份備份是比較新的 CardMark 做的，這個版本讀不了；先更新 CardMark 再匯入，原本的資料沒有被改動。", importErrorEmpty: "這份備份裡沒有牌組，為了不把你現在的資料清掉，已停止還原；換一份有內容的備份再試。", importErrorBig: "這個分享碼太大了，貼上容易出錯；請改傳分享包檔案（.cardmark.json）再匯入。", importErrorNocode: "找不到分享碼：請確認整段分享碼都有複製到，再貼一次。",
      backupReading: "正在讀取備份「{name}」…",
      shareReading: "正在讀取分享包「{name}」…",
      quizletReading: "正在讀取「{name}」，讀完會自動預覽…",
      quizletReadDone: "✓ 已讀取「{name}」，預覽可匯入 {n} 張",
      folderStarted: "資料夾「{name}」· {cards} 張合併練習",
      folderPickDecks: "勾選要放入這個資料夾的牌組",
      folderReadonly: "資料夾合併練習中：先切回單一牌組再編輯卡片",
      masteryAll: "全部（不篩選）", masteryUnseen: "還沒學過",
      masteryLearning: "學習中", masteryMastered: "已學會",
      masteryLine: "還沒學 {unseen} · 學習中 {learning} · 已學會 {mastered} · 熟練度 {percent}%",
      importQuizlet: "匯入 Quizlet", importSplit: "貼上文字切卡",
      splitTitle: "貼上文字自動切卡",
      splitHint: "貼上筆記：每行「詞彙 - 定義」、Q:/A: 區塊，或 **粗體** 變填空卡。在這台裝置上切卡，不連網。",
      splitPreview: "可切出 {n} 張卡（跳過 {s} 行，可能是重複或看不懂的行）",
      splitEmpty: "先貼上筆記，這裡會先給你看切出來的卡。例如一行寫「apple - 蘋果」，或 Q: 題目／A: 答案。",
      splitNone: "切不出卡片。試試一行一張：「apple - 蘋果」，或 Q: 題目／A: 答案；原本的牌組沒有被改動。",
      splitSample: "先看幾張：{samples}",
      splitTruncated: "太多了，儲存時只會存前面 {n} 張；想全部留下就分幾次貼。",
      splitDone: "✓ 已切出 {n} 張卡到「{name}」",
      splitNamePh: "新牌組名稱", splitTextPh: "貼上筆記…",
      quizletTitle: "匯入 Quizlet 格式",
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
      modesScopeHint: "目前範圍會套用到所有模式；選「收藏」就只練收藏卡。「洗牌」開了，每次練習順序都打亂；關了就照牌組順序。",
      starredPractice: "收藏專練",
      starredCount: "只練收藏卡 · {n} 張",
      starredEmpty: "還沒有收藏卡。練習時點星星收藏幾張，再回來只練這些。",
      starredStarted: "★ 收藏專練 · {n} 張（所有模式都只出收藏卡）",
      scopeEmpty: "這個範圍沒有卡片，換個範圍試試。",
      mistakes: "錯題本",
      mistakesPractice: "錯題本專練",
      mistakesCount: "答錯自動收集 · {n} 張（答對一次還在，連續答對兩次離開）",
      mistakesEmpty: "錯題本是空的，答錯的卡會自動收集到這裡。",
      mistakesStarted: "\u2717 錯題本 · {n} 張（最弱的先練，連續答對兩次就離開錯題本）",
      mistakesStartedShuffled: "\u2717 錯題本 · {n} 張（洗牌開啟，順序已打亂；連續答對兩次就離開錯題本）",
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
      plan: "學習計畫", planTitle: "學習計畫（每天學幾張）",
      planHint: "設定目標日期（如考試日）與每天想學的新卡／複習量，CardMark 會自動算今天要做多少、預計何時完成。",
      planTarget: "目標日期（可留空）",
      planDailyNew: "每日新卡（張，0–500）",
      planDailyReview: "每日複習（張，0–1000）",
      planReminder: "提醒（開啟 App 時提示，一天最多一次）",
      planNotify: "開啟 App 時通知提醒",
      planNotifyOn: "✓ 開啟 App 時會通知提醒",
      planNotifyOff: "通知未授權或不支援，改用 App 內提醒",
      planNotifyDisabled: "通知提醒已關，只用 App 內提醒",
      planSave: "儲存計畫", planClear: "清除計畫",
      planSaved: "✓ 學習計畫已儲存", planCleared: "學習計畫已清除",
      planBadDate: "日期格式不對，請選一個日期，或留空只設定每天學幾張。",
      planQuotaBad: "每日張數還沒填好 — 新卡請填 0 到 500、複習請填 0 到 1000 的整數，原本的計畫沒有改。",
      planToday: "今日計畫 {done}/{target} 張 · 新卡 {new} · 複習 {review}",
      planNone: "尚未設定學習計畫 — 點這裡設定目標日期與每天學幾張",
      planStatusAhead: "超前進度", planStatusOnTrack: "進度正常",
      planStatusBehind: "比原計畫慢一點，照自己的步調就好",
      planStatusDone: "計畫完成",
      planStatusPast: "目標日期已過，重新設定一個吧",
      planForecast: "目標 {target}（剩 {days} 天）· 預計 {finish} 完成 · 還沒學 {unseen} · 今天要複習 {due}",
      planForecastNoTarget: "還沒學 {unseen} · 今天要複習 {due} · 預計 {finish} 完成",
      reminderStreakRisk: "已連續學習 {streak} 天。今天有空的話，複習幾張就好。",
      reminderBehind: "照自己的步調來就好 — 今日計畫還差 {remaining} 張，不用一次做完。",
      reminderPast: "目標日期過了也沒關係 — 有空再慢慢來，或重新設一個日期。",
      reminderDueToday: "今天有 {due} 張要複習，有空再慢慢來就好。",
      reminderTodayDone: "今日計畫完成！連續學習 {streak} 天。",
      reminderPlanDone: "學習計畫全部完成，太強了！",
      reminderStartNew: "今天有新卡可以學，有空再開始就好（今日計畫還差 {remaining} 張）。",
      reminderRest: "今天照自己的步調來就好。",
      share: "分享包", shareTitle: "分享包",
      shareHint: "把目前牌組傳給朋友：小牌組複製分享碼貼給對方就好；大牌組匯出分享包檔案再傳。照片檔案不會跟著走。匯入時會先預覽，確認後才加入，不會蓋掉你現在的牌組。",
      shareCurrent: "目前牌組：{name} · {count} 張卡 · {images} 個圖片引用",
      shareExportFile: "匯出分享包檔案",
      shareCopyText: "複製分享文字", shareCopyCode: "複製分享碼",
      shareImportFile: "匯入分享包檔案",
      sharePasteHint: "或貼上分享碼（CM1.…）",
      sharePasteImport: "用分享碼匯入",
      shareExported: "✓ 分享包已匯出",
      shareDropped: "⚠ 另有 {n} 張卡超過上限或損壞，未包含在分享包中",
      shareTruncated: "⚠ 有 {n} 張卡太長，內容被截短了",
      sharePreviewNote: "確認後會新增一副牌組，不會蓋掉你現在的牌組；同名會自動改成「名稱 (2)」。",
      healDropped: "⚠ 這台裝置的資料有 {n} 筆損壞已略過，原本的資料已另外存好",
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
      todayMix: "錯題 {mistakes} · 要複習 {due} · 新卡 {new}",
      todayStart: "▶ 一鍵開始 {count} 張",
      todayEmpty: "今天沒有要複習的，也沒有錯題和新卡，休息一下 🎉",
      todayStarted: "今日推薦 {count} 張 · 錯題 {mistakes} · 要複習 {due} · 新卡 {new}",
      todayNone: "今日推薦是空的 — 沒有要複習的、錯題或新卡。換「全部」學新卡，或今天先休息。", todayNoCards: "這個牌組還沒有卡 — 先新增卡、匯入牌組，或拍照做卡，今日推薦就會出現。",
      coverTitle: "牌組封面",
      coverHint: "為「{name}」選封面色與圖示（只記在這台裝置，不會改牌組內容）。",
      coverColor: "封面色", coverIcon: "圖示",
      coverReset: "恢復預設", coverDone: "完成",
      coverSaved: "✓ 封面已更新",
      changedElsewhere: "另一分頁已修改，已保留較新的內容",
      ariaToday: "今日推薦", ariaCover: "自訂牌組封面",
      shortcut_today: "今日推薦一鍵開始",
      ariaSprint: "打字競速答案",
      shortcutsTitle: "鍵盤快捷鍵",
      shortcutsHint: "不用背，忘了就按 ? 回來看。打字輸入時單鍵快捷鍵不會觸發，Ctrl+Z 是復原文字；其他 Ctrl 組合與 Esc 仍可用。",
      shortcut_shortcuts: "開啟快捷鍵一覽",
      shortcut_reveal: "顯示答案（只有此按鈕／空白鍵）",
      shortcut_grade: "評分：不會／有點難／記得／很熟",
      shortcut_option: "選擇題選項 A–D（或 1–4）",
      shortcut_next: "下一題（不評分）",
      shortcut_hint: "提示",
      shortcut_favorite: "收藏或取消收藏",
      shortcut_read_aloud: "朗讀／重播",
      shortcut_read_slow: "慢速重播",
      shortcut_scope_prev: "上一個練習範圍",
      shortcut_scope_next: "下一個練習範圍",
      shortcut_mistakes: "錯題本專練",
      shortcut_starred: "收藏專練",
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
      shortcut_paste_photo: "貼上複製好的圖片做卡（輸入欄外）",
      shortcut_new_card: "新增卡片",
      shortcut_palette: "開啟快速搜尋",
      examExit: "結束考試", examExited: "已結束考試：答過的照算，沒答的不計分",
      dropHint: "放開以匯入", dropUnknown: "不支援的檔案格式：請拖入 .md、CSV/TSV、Anki 純文字 .txt、照片、備份或分享包",
      dropFolder: "{n} 個資料夾沒有匯入 — 請把裡面的檔案拖進來",
      dropOnlyFirst: "照片、備份和分享包一次只能處理一份，其餘 {n} 份沒有匯入，請再拖一次",
      dropNotFile: "拖進來的是連結或文字，不是檔案，沒有匯入 — 請把檔案拖進來",
      shortcut_close: "關閉彈窗／返回",
      paletteTitle: "快速搜尋",
      palettePh: "搜尋牌組、模式或功能…",
      paletteEmpty: "沒有符合的 — 換個關鍵字，或清掉搜尋看全部",
      paletteDeckHint: "牌組 · {n} 張",
      paletteModeHint: "練習模式",
      paletteFeatureHint: "功能",
      ariaCard: "字卡", ariaProgress: "練習進度",
      ariaScope: "練習範圍", ariaDashboard: "學習總覽",
      ariaStar: "收藏這張卡", ariaStarDeck: "收藏這個牌組",
      ariaTheme: "切換淺色／夜晚主題",
      ariaLanguage: "切換語言", ariaSearch: "搜尋卡片",
      ariaTyped: "輸入你的答案", ariaHeatmap: "近 12 週學習熱力圖",
      ariaGrades: "評分", ariaMcOptions: "選擇題選項",
      ariaCardSheet: "卡片",
      ariaTermSepCustom: "自訂詞彙／定義分隔符",
      ariaCardSepCustom: "自訂卡片分隔符",
      gradeAnnounce: "已評分：{grade} · 下次複習 {when} · 第 {i} / {n} 張",
      gradeWhen: "下次複習 {when}",
      searchResultsAnnounce: "找到 {n} 張卡片",
      ariaBadges: "成就徽章列表", badgeUnlocked: "已解鎖",
      badgeLocked: "未解鎖",
      offlineReady: "✓ 沒網路也能練了",
      offlineNow: "現在沒網路 — 牌組和練習照常可用；只有 Gemini 自動做卡需要網路，可以先用本機做卡",
      onlineBack: "✓ 網路回來了",
      updateReady: "有新版本 — 練完這一張，點「現在更新」就會換新版，牌組和進度不會不見",
      updateNow: "現在更新" },
    en: { due: "Due today", total: "Total", acc: "Accuracy", streak: "Streak",
      days: "days", all: "All", dueM: "Due", missed: "More misses", fav: "Starred",
      shuffle: "Shuffle", search: "Search cards / #tag",
      haptics: "Haptic feedback", hapticsHint: "A light buzz on right/wrong answers; on phones without vibration (e.g. iPhone browsers) this does nothing.",
      emptyDeckTitle: "This deck has no cards yet",
      emptyDeckHint: "Tap \u201cNew card\u201d below, or import a deck from More.",
      emptyScopeHint: "Try another practice scope, or add a few cards first.",
      emptySearchHint: "Try another keyword, search by #tag, or clear the search to see everything.",
      emptyFilterHint: "No cards at this level yet — switch to All, or practice a few first.",
      statsEmptyTitle: "No study history yet",
      statsEmptyHint: "Review your first card on the main screen and your streak and accuracy will start here.",
      statsEmptyNoCardsHint: "Add a card, import a deck, or make one from a photo first — records appear after you review.",
      emptyDueTitle: "All caught up for today",
      emptyDueHint: "Switch to \u201cAll\u201d to learn new cards, or rest and come back tomorrow.",
      emptyMissedTitle: "No cards missed more than answered right",
      emptyMissedHint: "Cards missed at least as often as answered right live here; practise under \u201cAll\u201d and more right answers move them out.",
      emptyLeechesTitle: "No often-missed cards",
      emptyLeechesHint: "Cards you keep missing show up here; switch to \u201cAll\u201d to keep practising.",
      emptyFavoritesHint: "Tap the star while practising; starred cards can be drilled here.",
      emptyMistakesHint: "Practise under \u201cAll\u201d first — missed cards collect here automatically, and two correct in a row moves a card out. Match misses and unanswered exam cards do not enter.",
      searchMore: "{n} more \u2014 type a more specific keyword to narrow it down",
      browserMore: "Showing first {shown} of {total} \u2014 search to narrow it down",
      noResult: "No cards match", reveal: "Show answer",
      grades: ["1 Forgot", "2 Shaky", "3 Got it", "4 Easy"],
      question: "Question", answer: "Answer", progress: "Card {i} / {n}",
      import: "Import .md", export: "Export .md", add: "New card",
      photo: "Camera", save: "Save", cancel: "Cancel",
      qPh: "Question (required)", aPh: "Answer (required)",
      tagsPh: "Tags (optional, space- or comma-separated; search #tag later)", added: "✓ Card added",
      imported: "✓ Imported {n} cards",
      importedDeck: "✓ Imported {n} cards into \u201c{name}\u201d",
      importNoCards: "⚠ No cards parsed from \u201c{name}\u201d. Simplest form: one line \u201cQ: question\u201d, next line \u201cA: answer\u201d. Also supported: Question:/Answer:, ## heading + content, --- front/back, - bullet Q&A. For a table, use Import CSV / Anki instead.",
      importFailed: "⚠ Import failed for \u201c{name}\u201d: {e}",
      photoBad: "⚠ Could not read that image — try another one",
      photoTooLarge: "⚠ That photo is too large (limit {mb} MB) — try another one",
      empty: "No cards match — try another mode.",
      done: "Session complete!", again: "Practice again",
      revealHint: "Tap Show answer to reveal · swipe to grade once shown",
      required: "Fill in both fields",
      requiredQ: "Question is empty — write the question first",
      requiredA: "Answer is empty — write the answer first",
      cardTooLong: "Too long — one box holds at most 100,000 characters; delete some and save again",
      duplicateCard: "This deck already has a card with the same question. Tap Save again to add it anyway, or change the question.",
      storage: "Storage ≈ {mb} MB (watch photo cards)", sample: "Sample",
      themeLight: "Light", themeNight: "Night", themePick: "Theme (tap to preview)",
      hint: "Hint", next: "Next", undoGrade: "Undo grade", album: "Album", camera: "Camera",
      more: "More", moreTitle: "More", image: "Image",
      imageTitle: "Image", moreGroupAdd: "Add cards", moreGroupDeck: "Deck",
      moreGroupIo: "Import & export", moreGroupOther: "Settings & appearance",
      speakQ: "Read question", speakA: "Read answer",
      ttsNo: "This device has no read-aloud voice. Try another device, or say it out loud yourself.",
      ttsEmpty: "No words to read on this side (it may be a photo card). Flip the card or try the next one.",
      ttsFailed: "It could not read just now. Check the volume is on and tap again; if it still fails, this device may not have a voice for this language.",
      ttsNoVoice: "This device has no {lang} voice, so it would read it wrong — nothing was read. Add a {lang} voice in the device speech settings, or say it out loud yourself.",
      mcMode: "Multiple choice", examMode: "Timed exam",
      learnMode: "Learn", matchMode: "Match",
      learnModeSub: "Flip & self-grade",
      mcModeSub: "Four choices, instant score",
      examModeSub: "Timed, report at the end",
      matchModeSub: "Pair questions & answers",
      learnBar: "Learn · learned {m}/{n} · correct moves up, wrong restarts",
      learnExit: "End Learn", learnExited: "Learn ended",
      learnExitedMissed: "Learn ended — {n} missed card(s) saved to the mistake book",
      mcBar: "Multiple choice · Q {i}/{n} · {c} correct",
      mcExit: "End multiple choice", mcExited: "Multiple choice ended",
      mcSkipped: "Skipped {n} card(s) with no possible options",
      learnLevel: "This card: {level}/{target} right — {target} right means learned",
      learnReverse: "Answer — think of the question, then flip to check",
      learnNo: "These cards cannot be learned yet — question and answer both need words or a photo, or add a few cards first",
      learnDone: "Learn complete! Learned {m}/{n} · accuracy {acc} · {time}",
      learnAgain: "Learn again",
      matchRestart: "Restart",
      matchStatus: "⏱ {time} · matched {m}/{n} · mistakes {x}",
      matchNo: "Only {n} pairable pair(s) — need at least 2, with question and answer each within 80 characters. Add a few short cards, then play Match.",
      matchDone: "🎉 Matched! Time {time} · {x} mistakes",
      matchBest: "Best {time}",
      matchAnnounceMatched: "Matched — {m} of {n} pairs",
      matchAnnounceWrong: "Not a pair. Mistakes so far: {x}",
      matchSameKind: "Those are both on the same side — pair one question with one answer. Switched your pick to this tile.",
      matchRecord: "🏆 New record!",
      writeMode: "Write", spellMode: "Spell",
      writeBar: "Write · done {m}/{n} · type the answer",
      spellBar: "Spell · done {m}/{n} · listen and spell it",
      writeChip: "Type the answer",
      spellChip: "Listen, then spell it",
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
      spellReplay: "Replay",
      dictationMode: "Dictation",
      dictationBar: "Dictation · done {m}/{n} · type what you hear",
      dictationChip: "Listen, then type what you hear",
      dictationPh: "Type what you hear…",
      dictationWrong: "✗ Listen again (first letter shown), or use slow replay",
      dictationCopy: "✗ It was: {a}\nType it correctly once",
      dictationNo: "No cards suit Dictation (too long or photo-only)",
      dictationDone: "Dictation complete! {m}/{n} done · first-try {acc} · {time}",
      dictationAgain: "Dictate again",
      dictationReplay: "Replay", dictationSlow: "Slow",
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
      mcNo: "Cannot build options: you need at least two cards with different answers, and photo answers need a written meaning first. Add a few cards, or practise in Learn mode.",
      examTitle: "Timed exam", examCount: "Questions",
      examMinutes: "Time (minutes)", examStart: "Start exam",
      examBar: "⏱ {time} left · Q {i}/{n}",
      examDone: "Exam report: {score} points (out of 100) · {c}/{n} correct ({acc}) · took {time}",
      examTimeUp: "Time is up — handed in automatically.",
      examMissed: "{n} wrong or unanswered", examMissedMore: "…and {n} more (retry covers them all)", retryMissed: "Retry wrong & unanswered",
      examLocked: "Assessment in progress — search, browsing, editing and export are locked until it ends",
      sessionRestored: "✓ Resumed where you left off (card {i} / {n})",
      deckMeta: "{cards} cards · {due} to review today", deckMetaNone: "{cards} cards · nothing to review today", deckMetaEmpty: "No cards yet — add or import some", sampleDeck: "Sample deck",
      myDeck: "My deck", deckStarred: "★ Deck starred",
      backupExport: "Export backup", backupImport: "Import backup",
      backupTitle: "Progress backup / restore",
      backupChoose: "Backup from {when}: {decks} decks, {cards} cards, {stats} progress records, {daily} daily entries, {folders} folders, {covers} covers. Merge never deletes your current decks or progress — it folds in newer progress and renames same-named decks; overwrite replaces progress and decks. If unsure, choose merge.",
      backupDropped: "⚠ This backup had {n} damaged entries that were dropped — it is incomplete; overwriting makes the loss permanent.",
      backupNoDecks: "This backup has no decks (desktop backup): overwrite replaces progress only; your decks and folders stay.",
      backupRenamed: "Same-named decks kept as: {names}",
      backupSkipped: "Identical decks skipped: {names}",
      gameLocked: "A practice or assessment round is running — finish it before Match",
      importTooLarge: "⚠ \u201c{name}\u201d is too large (limit {mb} MB); not read",
      backupMerge: "Merge restore", backupOverwrite: "Overwrite restore",
      backupDone: "✓ Progress restored", backupBad: "Could not restore: {e}",
      backupExported: "✓ Backup exported",
      leeches: "Often missed", leechBadge: "⚠ Often missed",
      dailyGoal: "Daily goal", dailyGoalTitle: "Daily goal (cards)",
      dailyGoalHint: "How many cards a day feels right (1-500). Reaching it gets one gentle note, never nagging.",
      dailyGoalBad: "Daily goal not saved — enter a whole number from 1 to 500. Your current goal is unchanged.",
      schedulerTitle: "Review schedule (when cards come back)",
      schedulerClassic: "Classic SM-2", schedulerMemory: "Memory-based FSRS",
      schedulerHint: "Classic schedule (SM-2) needs no tuning; memory-based spacing (FSRS) decides the next review from how well you remember, and the settings below only apply with FSRS. Not sure? Stay with Classic.",
      retentionTitle: "How much you want to remember (80-97%, 90 is a good default) — higher means reviewing more often",
      retentionBad: "How much to remember is not saved — enter a whole number from 80 to 97 (90 is a good default). Your current setting is unchanged.",
      schedulerSaved: "✓ Scheduler set to {algorithm}",
      fsrsOptimize: "Tune review spacing from my history",
      occHint: "Drag on the photo to box the answer; it stays covered until you flip the card.", drawCard: "Draw a card", autoCard: "Gemini auto-make cards (key needed)", geminiKey: "Gemini API Key (photo auto-cards, this device only)", geminiKeyPh: "Paste your Gemini API Key", geminiEditCard: "This card is already made — Gemini auto-make is for a new photo. Edit the question and meaning here, or cancel and add a new photo card to auto-make more", geminiNeedKey: "No Gemini key yet — paste one for auto cards, or go back and tap Make on this device", geminiWorking: "Gemini is reading the photo…", geminiKeySaveFail: "⚠ The key was not saved — this device is out of storage. Export a backup and remove unused decks or photo cards to free space, then paste the key again; or use Make on this device instead", geminiQuota: "Gemini quota is used up — stopped, no auto payment. Use another key, or make the card on this device below", geminiFail: "Gemini made no cards; your photo is still here. Retry, or make it on this device below", geminiBusy: "Gemini is busy right now (not your photo or key); your photo is still here. Wait and retry, or make it on this device below", geminiTimeout: "Gemini took too long; your photo is still here. Retry, or make it on this device below", geminiOffline: "No network right now, so Gemini cannot run. Make the card on this device instead, or reconnect and retry.", geminiAuth: "That Gemini key does not work (typo or no permission) — stopped. Check the key, or make the card on this device below", autoDone: "✓ Made {n} cards — quiz starts now", autoNone: "Nothing in this photo could be split into cards. Try a clearer photo, or cover it yourself on this device", photoCardTitle: "Photo card", photoFront: "Photo on question side", photoBack: "Photo on answer side", photoSideHintFront: "You see this photo first, then recall the answer.", photoSideHintBack: "You see the question first; the photo appears on reveal.", localCard: "Make on this device (no key, no network)", localCardHint: "The photo never leaves this device. Cover, draw, crop and annotate yourself; add the meaning or leave it blank.", geminiCardHint: "The photo is uploaded to Gemini (network and key needed); it fills in question and meaning. Use on-device making if you do not want to upload.", toolOcc: "Cover", toolDraw: "Draw", toolCrop: "Crop", cropApply: "Apply crop", undoDraw: "Undo stroke", clearDraw: "Clear drawing", drawHint: "Draw right on the photo (circle, underline, write); it saves with the photo.", cropHint: "Drag to box the part to keep, then tap Apply crop; the rest is cut away.", cropNone: "Nothing boxed yet — drag on the photo to box the part to keep, then Apply crop", drawNone: "Nothing drawn yet", drawColorRed: "Red pen", drawColorBlack: "Black pen", drawColorBlue: "Blue pen",
      occAdded: "✓ Cover added; applies after saving", occClear: "Clear covers", occNone: "No covers yet — drag on the photo to box the answer", occCleared: "✓ Covers cleared; applies after saving", occCount: "You have {n} cover(s); hidden until you flip the card", occTooSmall: "That box is too small — drag a bigger box over the answer", cropTooSmall: "That box is too small — drag a bigger box over the part to keep",
      fsrsOptimizeNeed: "Needs at least 50 review records first (have {samples}); review for a while, then come back.",
      fsrsOptimizeDone: "✓ Adjusted from {samples} reviews: gaps between reviews will get a bit {dir}. Nothing else to set.",
      fsrsOptimizeKeep: "Checked {samples} reviews; your current review spacing already fits you, so nothing changed.",
      goalProgress: "Today {today}/{goal}",
      goalReached: "Daily goal reached! {today}/{goal}",
      goalSaved: "✓ Daily goal set to {goal} cards",
      heatmap: "Reviews per day, last 12 weeks",
      statsPage: "Statistics", statsBack: "Back", statsToday: "Today",
      statsDate: "{month}/{day}", statsWeekday: "{weekday}",
      weekdays: "Mon Tue Wed Thu Fri Sat Sun",
      statsGoalDone: "{today} / {goal} cards today",
      statsGoalRemaining: "{count} more to today's goal — no rush",
      statsStreak: "Study streak", statsTotalReviewed: "Total reviews",
      heatmapLegend: "Darker = more reviews that day (0 / 1-4 / 5-9 / 10-19 / 20+), outlined cell is today",
      heatLess: "Less", heatMore: "More", statsWeek: "Reviews per day, last 7 days",
      statsWeekHint: "Taller bar = more reviews that day; the number is how many cards, and the rightmost bar is today.",
      statsWeekEmpty: "No reviews in the last 7 days yet — review a few cards today and bars will appear here.",
      statsForecast: "Cards to review, next 14 days", forecastDayTitle: "{n} due on {date}",
      statsForecastHint: "Each bar is how many cards come back that day; the leftmost bar is today, including anything left over from before.",
      statsForecastEmpty: "Nothing scheduled in the next 14 days — after you learn or review cards, upcoming review days will show here.",
      deckTitle: "Choose deck", deckCurrent: "Current deck",
      browser: "Browser", browserTitle: "Card browser",
      editCard: "Edit card", deleteCard: "Delete card",
      renameDeck: "Rename deck", deleteDeck: "Delete deck",
      newDeck: "New deck", newDeckTitle: "Create your own deck",
      deckCreated: "\u2713 Created \u201c{name}\u201d — tap New card below, or make one from a photo",
      firstRunTitle: "First time here? Start like this",
      firstRunBody: "This is the sample deck — try practising with it. For your own cards, create your own deck first, then add cards, make them from photos, or import a file you already have, so they do not mix into the sample.",
      firstRunCreate: "Create my deck",
      firstRunPractice: "Practise the sample",
      renameDeckTitle: "Rename deck", deckNamePh: "Deck name",
      renameDeckHint: "Only the name changes — cards, progress and folders stay as they are.",
      newDeckHint: "Pick a name now, change it any time; add cards after.",
      deckRenamed: "\u2713 Renamed to \u201c{name}\u201d",
      deckNameDuplicate: "\u26a0 A deck with that name exists",
      deckNameEmpty: "\u26a0 Name cannot be empty",
      deckNameTooLong: "\u26a0 Deck name is too long \u2014 80 characters at most; shorten it and save again, nothing was changed",
      deleteDeckConfirm: "Delete deck \u201c{name}\u201d ({n} cards)? The cards go too and cannot be undone (photos on photo cards included); progress records are kept, so re-importing the same cards restores the schedule. Export a backup first if you may want the cards back.",
      deckDeleted: "\u2713 Deck deleted (progress kept)",
      deleteDeckLast: "\u26a0 The last deck cannot be deleted — create your own deck under More first, then delete this one",
      exportCsv: "Export CSV", csvExported: "\u2713 CSV exported", deckExported: "\u2713 Deck exported (Markdown)", exportEmptyDeck: "This deck has no cards yet — add or import cards before exporting",
      exportAnki: "Export Anki", ankiExported: "\u2713 Anki exported",
      deleteConfirm: "Delete this card? You can tap Undo right after to get it back; after that it cannot be undone. Its learning-progress record is kept, so re-adding the same card restores its schedule.",
      deleteAction: "Delete",
      deleteManyConfirm: "Delete the {n} selected cards? " +
        "You can tap Undo right after to get them all " +
        "back; after that it cannot be undone; " +
        "learning-progress records are kept, so re-adding " +
        "the same card restores its schedule.",
      cardSaved: "✓ Card updated", cardDeleted: "✓ Card deleted",
      cardsDeleted: "✓ {n} cards deleted", undoDelete: "Undo",
      cardRestored: "✓ Card restored", cardsRestored: "✓ {n} cards restored",
      importCsv: "Import CSV / Anki", printExport: "Print / save as PDF", printExported: "\u2713 Print file downloaded — open it in your browser, then Print, or Save as PDF",
      importNone: "⚠ No importable cards: each row needs a question and an answer separated by a comma, semicolon or tab, like \u201capple,\u82f9\u679c\u201d (duplicates/blanks skipped). From Anki, export plain text (.txt) and import that.",
      importApkgMobile: "⚠ This phone cannot import .apkg directly yet: in Anki export plain text (.txt) and import it here, or use desktop CardMark for .apkg. Your decks were not changed.", importSheetFile: "⚠ That is a spreadsheet file: save it as CSV first, then import it here. Your decks were not changed.", importBinaryFile: "⚠ That file is not a card text file: import .md, CSV/TSV, or an Anki plain-text .txt export. Your decks were not changed.",
      sortDue: "Sort: review first", sortAccuracy: "Sort: weakest first",
      sortAdded: "Sort: newest first", sortQuestion: "Sort: question A-Z",
      bulkFavorite: "Star selected", bulkDelete: "Delete selected",
      bulkTag: "Add tags", bulkTagHint: "Tags (space- or comma-separated; search #tag later)",
      bulkDone: "✓ {n} cards updated", bulkFavDone: "★ Starred {n} cards — pick the Starred scope to practise only these", bulkTagDone: "✓ Tags added to {n} cards — search #tag to find them", bulkFavAlready: "★ Those cards are already starred", bulkTagAlready: "✓ Those cards already have those tags", selectFirst: "Select cards first, then star or tag them", tagFirst: "Type a tag first, then tap Add tags", hintPh: "Hint (optional)",
      folders: "Folders", foldersTitle: "Folders",
      folderNew: "New folder", folderNamePh: "Folder name",
      folderPractice: "Practice whole folder", folderEdit: "Edit",
      folderEditTitle: "Edit folder", folderDelete: "Delete",
      folderSave: "Save folder",
      folderMeta: "{decks} decks · {cards} cards · {due} to review today", folderMetaNone: "{decks} decks · {cards} cards · nothing to review today", folderMetaEmpty: "{decks} decks · no cards yet — add a deck with cards",
      folderEmpty: "No folders yet. Create one to group decks and practise them together in one tap.",
      folderNoDecks: "This folder has no decks yet — edit it to add some.", folderNoCards: "The decks in this folder have no cards yet — add or import cards in a deck first, then come back to practise them together.",
      folderSaved: "✓ Folder saved",
      folderDeleted: "✓ Folder deleted (decks and progress kept)",
      folderDeleteConfirm: "Delete folder \u201c{name}\u201d? Its {n} decks just stop being grouped together — decks and progress are kept. The folder itself cannot be undone (you can create it again later).",
      folderLimit: "⚠ Folder limit reached ({n}); delete one first",
      folderDeckLimit: "⚠ A folder holds at most {n} decks",
      folderNameEmpty: "⚠ Give the folder a name first",
      folderNameDuplicate: "⚠ A folder with that name exists",
      folderNameTooLong: "⚠ Folder name is too long — 60 characters at most; shorten it and save again, nothing was changed",
      importRenamed: "Existing deck kept; import renamed to \u201c{names}\u201d",
      storageSynced: "✓ Synced changes from another tab",
      storageExamEnded: "⚠ Another tab changed the deck — the exam/assessment in progress has ended; please start again",
      moreNoCard: "No card to edit or delete right now — add a card or import a deck first.",
      shuffleOn: "Shuffle on — order reshuffled",
      shuffleOff: "Shuffle off — deck order",
      starOn: "★ Starred", starOff: "☆ Star removed",
      deckSwitched: "✓ Switched to \u201c{name}\u201d · {n} cards",
      scopeStarted: "{mode} · {n} cards",
      continueTitle: "Continue",
      continueMix: "Card {i} / {n} · {reviewed} reviewed — tap to pick up where you left off",
      ariaContinue: "Continue where you left off",
      ariaTodayStart: "Start today's picks in one tap",
      stateRecovered: "⚠ Saved data was damaged; it was set aside safely and reset",
      recoveryCorruptTitle: "Saved data was damaged and safely reset",
      recoveryCorruptBody: "The damaged original was set aside safely, not overwritten. CardMark opened with the sample deck instead of a blank screen. If you have a backup file, restore decks and progress from More → Import backup.",
      recoveryStorageTitle: "Storage is full",
      recoveryStorageBody: "This change may not have been saved. Export a backup from More first, then remove unused decks or photo cards to free space.",
      recoveryRuntimeTitle: "Something hiccuped — your data is still here",
      recoveryRuntimeBody: "The screen did not disappear and your decks and progress are still on this device. Keep going, or reload once if a button stops responding.",
      recoveryDismiss: "Got it", recoveryReload: "Reload",
      recoveryHeldTitle: "Damaged data is not backed up yet — saves paused",
      recoveryHeldBody: "Storage is full, so the damaged original could not be set aside yet. Saving is paused instead of overwriting it. Export the damaged data first, then reset to resume saving.",
      recoveryExport: "Export damaged data",
      recoveryExported: "\u2713 Damaged data downloaded — keep this file; resetting later will not lose the original",
      recoveryReset: "Reset and resume saving",
      recoveryResetConfirm: "Reset now? The damaged original will be replaced by what is on screen. Exporting it first is recommended.",
      recoveryOpen: "Damaged-data recovery",
      recoveryResolved: "✓ Damaged data set aside safely — saving works again",
      statsInsightWeek: "{total} reviews in the last 7 days · {days} active days · best day {best}",
      statsInsightEmpty: "Finish your first card and this will summarise your last 7 days and best day.",
      statsInsightGoal: "Today's goal reached 🎉 {total} reviews in the last 7 days — keep the rhythm.",
      statsAccuracyDetail: "{right} right · {wrong} wrong",
      statsStreakDetail: "{today} reviewed today — streak counts through today",
      statsStreakKeep: "Not reviewed yet today — one card keeps the streak going",
      statsStreakStart: "Review one card today to start a streak",
      statsTotalDetail: "{total} cards in current scope",
      statsDueDetail: "of {total} cards in current scope",
      statsDueHint: "{due} cards are due today — clearing due cards first pays off most.",
      statsDueClear: "Nothing due today \u2014 {n} new cards are ready to learn.",
      statsAllClear: "All done for today and no new cards left; come back tomorrow.",
      ariaStatsGoal: "Today's goal progress {percent}%",
      heatCellTitle: "{date} · {n} reviews",
      weekDayTitle: "{date} · {n} reviews",
      modeSummary: "{n} cards ready in \u201c{scope}\u201d · {total} in the deck",
      modeSummaryEmpty: "No cards in \u201c{scope}\u201d — pick another scope to start.",
      modeScopeCount: "{label} ({n})",
      examHint: "{available} cards are available in this scope. The exam draws {count} questions in {minutes} minutes (about {seconds}s each); search and editing lock during the exam.",
      examBarDetail: "⏱ {time} left · Q {i}/{n} · {answered} answered",
      examUnanswered: "{n} unanswered",
      examWarning: "Under a minute left",
      examCritical: "Last 10 seconds",
      examAnnounceWarning: "Exam: under a minute left",
      examAnnounceCritical: "Exam: last 10 seconds",
      importReading: "Importing {done}/{total} ({percent}%): {name}",
      importReadingOne: "Reading \u201c{name}\u201d…",
      encodingAmbiguous: "\u26a0 File encoding is ambiguous (Big5/GB18030); read as Big5. If text looks garbled, re-save as UTF-8 and import again",
      encodingGbk: "\u26a0 File read as GB18030. If text looks garbled, re-save as UTF-8 and import again",
      importSummaryDecks: "✓ Imported {decks} decks, {n} cards into \u201c{name}\u201d",
      importSummaryFailed: "{failed} file(s) were not imported",
      importSkippedDetail: "Skipped {n} rows ({duplicates} duplicates · {blanks} blank · {other} other)",
      importErrorRead: "That file could not be read — it may have moved or permission was denied. Pick it again and retry.",
      importErrorFormat: "That file format was not recognised: check it is a CardMark backup/share pack, or that question and answer columns are present.",
      importErrorStorage: "Storage is full, so the import may not have saved. Export a backup and free space, then retry.",
      importErrorUnknown: "Something went wrong while importing; your existing decks were not changed. Try another file or pick it again.",
      importErrorNewer: "This backup was made by a newer CardMark; update CardMark first, then import. Your current data was not changed.", importErrorEmpty: "This backup has no decks in it, so restore was stopped to protect your current data. Pick a backup that has content.", importErrorBig: "This share code is too large to paste reliably; send the share pack file (.cardmark.json) instead.", importErrorNocode: "No share code found — copy the whole code and paste it again.",
      backupReading: "Reading backup \u201c{name}\u201d…",
      shareReading: "Reading share pack \u201c{name}\u201d…",
      quizletReading: "Reading \u201c{name}\u201d — preview will update when done…",
      quizletReadDone: "✓ Read \u201c{name}\u201d — {n} cards ready to import",
      folderStarted: "Folder \u201c{name}\u201d · {cards} cards merged",
      folderPickDecks: "Tick the decks that belong in this folder",
      folderReadonly: "Folder practice: switch back to one deck to edit cards",
      masteryAll: "All (no filter)", masteryUnseen: "Not studied yet",
      masteryLearning: "Learning", masteryMastered: "Learned",
      masteryLine: "Not started {unseen} · Learning {learning} · Learned {mastered} · {percent}% there",
      importQuizlet: "Import Quizlet", importSplit: "Paste text to cards",
      splitTitle: "Paste text, auto-split cards",
      splitHint: "Paste notes: one \"term - definition\" per line, Q:/A: blocks, or **bold** for cloze. Parsed locally, no network.",
      splitPreview: "{n} card(s) found ({s} line(s) skipped — duplicates or lines we could not read)",
      splitEmpty: "Paste your notes first — you will see the cards here before saving. Try one per line, like \"apple - 蘋果\", or Q: question / A: answer.",
      splitNone: "No cards found. Try one per line, like \"apple - 蘋果\", or Q: question / A: answer. Your decks were not changed.",
      splitSample: "First few: {samples}",
      splitTruncated: "That is a lot — only the first {n} cards will be saved. Paste in parts to keep them all.",
      splitDone: "✓ Split {n} card(s) into \"{name}\"",
      splitNamePh: "New deck name", splitTextPh: "Paste your notes…",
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
      modesScopeHint: "The current scope applies to every mode; pick \u2605 Starred to practise starred cards only. Shuffle on mixes the order every session; off follows deck order.",
      starredPractice: "Starred only",
      starredCount: "Starred cards only \u00b7 {n}",
      starredEmpty: "No starred cards yet \u2014 tap the star to star a few first.",
      starredStarted: "\u2605 Starred only \u00b7 {n} cards (every mode uses starred cards)",
      scopeEmpty: "No cards in this scope \u2014 try another scope.",
      mistakes: "Mistakes",
      mistakesPractice: "Mistake book",
      mistakesCount: "Auto-collected misses \u00b7 {n} cards (one correct keeps it in; two in a row moves it out)",
      mistakesEmpty: "The mistake book is empty \u2014 missed cards collect here automatically.",
      mistakesStarted: "\u2717 Mistake book \u00b7 {n} cards (weakest first; two correct in a row moves a card out)",
      mistakesStartedShuffled: "\u2717 Mistake book \u00b7 {n} cards (Shuffle is on, so the order is shuffled; two correct in a row moves a card out)",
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
      planHint: "Set a target date (e.g. exam day) and how many new/review cards per day; CardMark works out today's amount and when you will finish.",
      planTarget: "Target date (optional)",
      planDailyNew: "New cards per day (0-500)",
      planDailyReview: "Reviews per day (0-1000)",
      planReminder: "Reminder (on app open, at most once a day)",
      planNotify: "Notify when opening the app",
      planNotifyOn: "✓ Will notify when you open the app",
      planNotifyOff: "Notifications not granted or unsupported; in-app reminder instead",
      planNotifyDisabled: "Notifications off; in-app reminder only",
      planSave: "Save plan", planClear: "Clear plan",
      planSaved: "✓ Study plan saved", planCleared: "Study plan cleared",
      planBadDate: "Pick a valid date, or leave it empty for quota-only.",
      planQuotaBad: "Daily amounts not saved — enter whole numbers: new cards 0 to 500, reviews 0 to 1000. Your current plan is unchanged.",
      planToday: "Today's plan {done}/{target} · new {new} · review {review}",
      planNone: "No study plan yet — tap to set a target date and daily quotas",
      planStatusAhead: "Ahead of schedule", planStatusOnTrack: "On track",
      planStatusBehind: "A little slower than planned — your own pace is fine",
      planStatusDone: "Plan complete",
      planStatusPast: "Target date passed — set a new one",
      planForecast: "Target {target} ({days} days left) · projected finish {finish} · not started {unseen} · to review today {due}",
      planForecastNoTarget: "Not started {unseen} · to review today {due} · projected finish {finish}",
      reminderStreakRisk: "{streak} days in a row. If you have a moment today, a few cards is plenty.",
      reminderBehind: "At your own pace — {remaining} cards left in today's plan, no need to finish them all at once.",
      reminderPast: "The target date has passed, and that is fine — carry on when you have time, or set a new date.",
      reminderDueToday: "{due} cards to review today — whenever you have a moment.",
      reminderTodayDone: "Today's plan complete! {streak}-day streak.",
      reminderPlanDone: "Study plan fully complete. Amazing!",
      reminderStartNew: "New cards are ready when you are ({remaining} left in today's plan).",
      reminderRest: "Take today at your own pace.",
      share: "Share pack", shareTitle: "Share pack",
      shareHint: "Send this deck to a friend: copy a share code for a small deck, or export the pack file for a big one. Photo files do not travel with it. Imports preview first and never replace your current decks.",
      shareCurrent: "Current deck: {name} · {count} cards · {images} image reference(s)",
      shareExportFile: "Export pack file",
      shareCopyText: "Copy share text", shareCopyCode: "Copy share code",
      shareImportFile: "Import pack file",
      sharePasteHint: "Or paste a share code (CM1.…)",
      sharePasteImport: "Import from code",
      shareExported: "✓ Share pack exported",
      shareDropped: "⚠ {n} more cards were over the limit or damaged and are not in this pack",
      shareTruncated: "⚠ {n} card(s) were too long and got shortened",
      sharePreviewNote: "Importing adds a new deck and never replaces yours; a same-name deck becomes \u201cname (2)\u201d.",
      healDropped: "⚠ {n} damaged entries in saved data were skipped; the original was set aside safely",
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
      todayMix: "Mistakes {mistakes} · to review {due} · new {new}",
      todayStart: "▶ Start {count} cards",
      todayEmpty: "Nothing to review, no mistakes or new cards today — rest day 🎉",
      todayStarted: "Today's picks: {count} cards · mistakes {mistakes} · to review {due} · new {new}",
      todayNone: "Today's picks are empty — nothing to review, no mistakes or new cards. Switch to All to learn new cards, or rest today.", todayNoCards: "This deck has no cards yet — add a card, import a deck, or make one from a photo and today's picks will appear.",
      coverTitle: "Deck cover",
      coverHint: "Pick a cover colour and icon for \u201c{name}\u201d (remembered on this device only; your cards do not change).",
      coverColor: "Colour", coverIcon: "Icon",
      coverReset: "Reset to default", coverDone: "Done",
      coverSaved: "\u2713 Cover updated",
      changedElsewhere: "Changed in another tab — kept the newer version",
      ariaToday: "Today's picks", ariaCover: "Customise deck cover",
      shortcut_today: "Start today's picks",
      ariaSprint: "Typing sprint answer",
      shortcutsTitle: "Keyboard shortcuts",
      shortcutsHint: "No need to memorise — press ? any time to check. Single-key shortcuts pause while you type and Ctrl+Z undoes text there; other Ctrl combos and Esc still work.",
      shortcut_shortcuts: "Open this shortcut sheet",
      shortcut_reveal: "Show answer (button / Space only)",
      shortcut_grade: "Grade Forgot / Shaky / Got it / Easy",
      shortcut_option: "Pick multiple-choice option A–D (or 1–4)",
      shortcut_next: "Next card (no grade)",
      shortcut_hint: "Hint",
      shortcut_favorite: "Star / unstar card",
      shortcut_read_aloud: "Read aloud / replay",
      shortcut_read_slow: "Slow replay",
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
      shortcut_paste_photo: "Paste a copied picture as a card (outside text fields)",
      shortcut_new_card: "New card",
      shortcut_palette: "Open quick search",
      examExit: "End exam",
      examExited: "Exam ended — answered cards count, unanswered ones do not",
      dropHint: "Release to import",
      dropUnknown: "Unsupported file type: drop .md, CSV/TSV, an Anki plain-text .txt, a photo, a backup or a share pack",
      dropFolder: "{n} folder(s) were not imported \u2014 drop the files inside instead",
      dropOnlyFirst: "Photos, backups and share packs open one at a time, so {n} more file(s) were not imported \u2014 drop them again",
      dropNotFile: "That was a link or text, not a file, so nothing was imported \u2014 drop a file instead",
      shortcut_close: "Close sheet / go back",
      paletteTitle: "Quick search",
      palettePh: "Search decks, modes or features…",
      paletteEmpty: "No match — try another word, or clear the search to see everything",
      paletteDeckHint: "Deck · {n} cards",
      paletteModeHint: "Practice mode",
      paletteFeatureHint: "Feature",
      ariaCard: "Flashcard", ariaProgress: "Practice progress",
      ariaScope: "Practice scope", ariaDashboard: "Study overview",
      ariaStar: "Star this card", ariaStarDeck: "Star this deck",
      ariaTheme: "Toggle light / night theme",
      ariaLanguage: "Switch language", ariaSearch: "Search cards",
      ariaTyped: "Type your answer",
      ariaHeatmap: "Study heatmap, last 12 weeks",
      ariaGrades: "Grade this card",
      ariaMcOptions: "Multiple-choice options",
      ariaCardSheet: "Card",
      ariaTermSepCustom: "Custom term/definition separator",
      ariaCardSepCustom: "Custom card separator",
      gradeAnnounce: "Graded {grade} \u00b7 next review {when} \u00b7 card {i} of {n}",
      gradeWhen: "Next review {when}",
      searchResultsAnnounce: "{n} cards found",
      ariaBadges: "Achievement badges",
      badgeUnlocked: "unlocked", badgeLocked: "locked",
      offlineReady: "\u2713 You can practise with no network now",
      offlineNow: "No network right now \u2014 your decks and practice still work; only Gemini auto cards need the network, so use on-device cards for now",
      onlineBack: "\u2713 Network is back",
      updateReady: "A new version is ready \u2014 finish this card, then tap Update now; your decks and progress stay",
      updateNow: "Update now" },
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
  let partialHealDropped = 0;
  // v3.9.1: when the quarantine copy cannot be written (near
  // quota), the damaged raw text is held here and normal
  // saves stay blocked — the sample deck's first save used to
  // overwrite the only copy of the original.  The recovery
  // banner exports the held text, then an explicit reset
  // (or a later successful quarantine retry) unblocks saving.
  const corruptHeld = new Map();  // v3.9.2: hold every damaged key
  function quarantineState(storageKey, raw) {
    const attempt = attemptQuarantine(localStorage, storageKey, raw);
    if (!attempt.ok) corruptHeld.set(attempt.held.key, attempt.held);
    stateRecovered = true;
  }
  function readStoredState(storageKey) {
    let raw = null;
    try { raw = localStorage.getItem(storageKey); }
    catch (e) { return null; }
    if (raw == null || raw === "") return null;
    try {
      const healed = healState(JSON.parse(raw));
      if (healed) {
        if (healed.healDropped > 0) {
          // v3.10.25: keep the usable data, quarantine the
          // original, disclose at boot — never silently
          // overwrite the only copy on the next save.
          partialHealDropped = healed.healDropped;
          // v3.10.439: a failed quarantine (quota) holds the
          // original and pauses saves like total damage —
          // disclosure alone let the next save overwrite the
          // only copy of the dropped entries.
          const attempt = attemptPartialQuarantine(
            localStorage, storageKey, raw);
          if (!attempt.ok) {
            corruptHeld.set(attempt.held.key, attempt.held);
            stateRecovered = true;
          }
        }
        return healed;
      }
    } catch (e) { /* fall through to quarantine */ }
    quarantineState(storageKey, raw);
    return null;
  }
  state = readStoredState(KEY);
  if (!state) {  // migrate pre-v3.2 data, keep the old key intact
    state = readStoredState(LEGACY_KEY);
    if (state && !corruptHeld.has(KEY)) {
      const migrated = state;
      try { localStorage.setItem(KEY, JSON.stringify(migrated)); }
      catch (e) { /* save() will retry on first render */ }
    }
  }
  if (!state) {
    state = healState({ decks: [{ name: "範例牌組",
        favorite: false, cards: parseDeck(SAMPLE_DECK) }],
      stats: {}, daily: {}, lang: "zh", mode: "all",
      shuffle: false, theme: "light" });
  }
  function applyTheme() {
    state.theme = cleanTheme(state.theme);
    document.documentElement.dataset.theme = state.theme;
    document.documentElement.style.colorScheme =
      themeInfo(state.theme).dark ? "dark" : "light";
    document.documentElement.style.background =
      themeInfo(state.theme).bg;
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.content = themeInfo(state.theme).bg;
    // Tiny side key for the head script: reading the theme on
    // the next boot must not JSON.parse megabytes of state.
    try { localStorage.setItem("cardmark.theme.v1", state.theme); }
    catch (e) { /* blocked storage: head falls back to state */ }
  }
  applyTheme();
  let queue = [], index = 0, revealed = false, reviewed = 0, correct = 0;
  let slotSwapLockUntil = 0;  // v3.9.1 reveal/grade slot lock
  let lastGradeUndo = null;  // v3.6.2 Ctrl+Z
  // v3.7.2 QA: every new session (start / deck / mode switch)
  // bumps the token and drops the undo snapshot, so a pending
  // MC timeout or Ctrl+Z can never grade into a later session
  // that happens to show the same card again.
  let sessionToken = 0;
  let ttsSpeakToken = 0;  // v3.10.441 pending voice-load retry
  function bumpSession() {
    sessionToken++;
    lastGradeUndo = null;
    // A long answer must not keep reading into the next
    // card/mode (cancel was only before the next speak).
    ttsSpeakToken++;  // a pending voice-load retry dies too
    try {
      if ("speechSynthesis" in window) speechSynthesis.cancel();
    } catch (e) { /* no TTS */ }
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
  let photoSide = "front", photoMode = "occ", editingPhoto = null;
  let drawStrokes = [], drawColor = "#e03131", cropRect = null;
  let pendingOcc = [];  // v3.10.411 occlusion syntax kept aside
  // v3.10.466: second-and-later photos on a side, kept aside
  // like the first instead of sitting raw in the text box.
  let editingExtraPhotos = { q: [], a: [] };
  // v3.10.467: original markdown of each side's first photo,
  // so a text-only edit keeps alt/title/spaced paths.
  let editingPhotoMarkdown = { front: null, back: null };
  let editingCard = null;
  let dupWarned = null;  // v3.10.390 duplicate-save guard
  let editingBase = null;  // v3.10.16 stale-form snapshot
  let addDeckId = null;    // deck the add form opened from
  let goalBase = null;
  // v3.4 practice kinds
  let practiceKind = "normal";  // normal | mc | exam | learn
  let mcCurrent = null, mcAnswered = false, mcFeedback = "";
  let mcAnsweredIndex = null;  // chosen option, survives re-render
  let exam = null, examTimer = null, pendingBackup = null;
  let pendingExamAnswer = null;  // v3.10.12
  let pendingMcAnswer = null;  // v3.10.393: flush on MC exit
  let pendingLearnAnswer = null;  // v3.10.427: flush on Learn exit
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
    if (!s.includes("{")) return s;  // most labels: no vars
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
  let baseHealCache = null;  // {json, base} merge base memo
  let saveToastShown = false;  // storage-full toast: once only
  let saveFailed = false;  // v3.10.422: retry on return/online
  let recoveryKindShown = null;  // v3.8.1 recovery banner
  let recoveryPendingKind = null;  // v3.10.457 queued notice
  let recoveryAutoTimer = null;  // v3.9.4 auto-dismiss
  const recoveryDismissed = new Set();
  let chromeSaveTimer = null;
  // v3.7.9 startup + v3.8.5 frame budget: serialising a
  // 20,000-card / photo deck and synchronously writing
  // megabytes to localStorage inside the grade tap was the
  // largest single frame cost.  save() now only schedules
  // the write (idle, bounded at 900ms, first deadline wins
  // so rapid grading coalesces into one write); pagehide /
  // tab-hide flush it synchronously, so closing or
  // backgrounding the app never loses the last grades.
  let deferBootSave = true;    // first save() not seen yet
  const persistScheduler = createCoalescingScheduler(900, {
    setTimeout: (cb) => typeof requestIdleCallback === "function"
      ? requestIdleCallback(cb, { timeout: 900 })
      : setTimeout(cb, 900),
    clearTimeout: (id) => {
      if (typeof cancelIdleCallback === "function") {
        cancelIdleCallback(id);
      }
      clearTimeout(id);
    },
  });
  function flushBootSave() {
    const neverSaved = deferBootSave;
    deferBootSave = false;
    if (persistScheduler.flush()) return;
    // No save was ever scheduled (pagehide during boot):
    // heal fixes still deserve their one write.
    if (neverSaved) writeStateNow();
  }
  // Only write text that actually changed: re-setting the same
  // textContent still replaces the node and dirties layout on
  // every render (language/theme switches touch every label).

  // v3.10.50 NumberFlow-style rolling digits (principle only,
  // native reimplementation): each digit is a 0-9 strip moved
  // with transform; tabular-nums keeps columns aligned.
  // Reduced motion / non-numeric text: plain text instantly.
  const reduceMotion = () => window.matchMedia &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  function rollNumber(el, text) {
    if (!el) return;
    const value = String(text);
    el.dataset.digits = String(numberTier(value));
    if (el.dataset.nfValue === value) return;
    // v3.10.384: roll from the previous digits (right-aligned)
    // so a decreasing count rolls down instead of always
    // spinning up from 0 through every intermediate value.
    const prevDigits = (el.dataset.nfValue || "")
      .replace(/[^0-9]/g, "");
    el.dataset.nfValue = value;
    el.setAttribute("aria-label", value);
    if (reduceMotion() || !/[0-9]/.test(value)) {
      el.textContent = value; return;
    }
    el.textContent = "";
    const frag = document.createDocumentFragment();
    // v3.10.74: group each non-digit run into one nf-char
    // span — dashboard/stats strong is flex with gap:4px,
    // so per-letter spans spaced "days" out as "d a y s".
    const parts = value.match(/[0-9]|[^0-9]+/g) || [];
    const digitTotal = parts.filter(
      p => p >= "0" && p <= "9").length;
    let digitIndex = 0;
    for (const ch of parts) {
      if (ch >= "0" && ch <= "9") {
        const col = document.createElement("span");
        col.className = "nf-digit"; col.setAttribute("aria-hidden","true");
        const strip = document.createElement("span");
        strip.className = "nf-strip";
        for (let d = 0; d <= 9; d++) {
          const s = document.createElement("span");
          s.textContent = String(d); strip.appendChild(s);
        }
        const prevAt = prevDigits.length - digitTotal + digitIndex;
        const from = prevAt >= 0 ? prevDigits[prevAt] : "0";
        digitIndex++;
        strip.style.transform = "translateY(-" + from + "em)";
        col.appendChild(strip); frag.appendChild(col);
        requestAnimationFrame(() => requestAnimationFrame(() => {
          strip.style.transform = "translateY(-" + ch + "em)";
          // Release the compositor layer once settled (.55s).
          setTimeout(() => { strip.style.willChange = "auto"; },
                     600);
        }));
      } else {
        const s = document.createElement("span");
        s.className = "nf-char"; s.textContent = ch;
        s.setAttribute("aria-hidden","true"); frag.appendChild(s);
      }
    }
    el.appendChild(frag);
  }

  // v3.10.50 Motion-style FLIP layout animation (principle
  // only): record positions, mutate DOM, invert with
  // transform, play to identity. Reduced motion: instant.
  function flipReorder(container, selector, mutate) {
    if (!container || reduceMotion()) { mutate(); return; }
    const els = [...container.querySelectorAll(selector)];
    const first = new Map(els.map(el => [el, el.getBoundingClientRect()]));
    mutate();
    for (const el of els) {
      if (!el.isConnected) continue;
      const a = first.get(el), b = el.getBoundingClientRect();
      const dx = a.left - b.left, dy = a.top - b.top;
      if (!dx && !dy) continue;
      el.style.transition = "none";
      el.style.transform = `translate(${dx}px,${dy}px)`;
      requestAnimationFrame(() => requestAnimationFrame(() => {
        el.style.transition = "transform .38s var(--ease-fluid)";
        el.style.transform = "";
        el.addEventListener("transitionend", () => {
          el.style.transition = ""; }, { once: true });
      }));
    }
  }
  function setText(el, text) {
    const value = String(text);
    if (el && el.textContent !== value) el.textContent = value;
  }
  function setAttr(el, name, value) {
    if (el && el.getAttribute(name) !== value) {
      el.setAttribute(name, value);
    }
  }
  function setPlaceholder(el, text) {
    if (el && el.placeholder !== text) el.placeholder = text;
  }
  function setDisabled(el, value) {
    const v = !!value;
    if (el && el.disabled !== v) el.disabled = v;
  }
  function setHidden(el, value) {
    const v = !!value;
    if (el && el.hidden !== v) el.hidden = v;
  }
  // v3.10.27: favourite star as inline SVG; filled when on,
  // outline when off (was ★/☆ text glyphs).
  // Guarded icon write: render() re-parsed the same empty-
  // state SVG on every tap (dataset remembers what is shown).
  function setIcon(el, name) {
    if (!el || el.dataset.icon === name) return;
    el.dataset.icon = name;
    el.innerHTML = svgIcon(name);
  }
  function setStarIcon(el, on) {
    if (!el) return;
    const html = svgIcon("star", on ? "filled" : "");
    if (el.innerHTML !== html) el.innerHTML = html;
  }
  function save(chromeOnly) {
    // Language/theme switch: only those two fields changed
    // since the last save, so serialising a photo deck (and
    // rewriting megabytes to localStorage) on every toggle is
    // pure waste.  Coalesce rapid toggles into one deferred
    // full save; any real save, pagehide, or tab hide flushes
    // it synchronously, so the choice still persists.
    if (chromeOnly && lastSavedJson !== null) {
      const mb = (lastSavedJson.length / 1048576).toFixed(2);
      setText($("storage"), t("storage", { mb }));
      if (!chromeSaveTimer) {
        chromeSaveTimer = setTimeout(() => {
          chromeSaveTimer = null;
          save();
        }, 600);
      }
      return;
    }
    deferBootSave = false;
    persistScheduler.schedule(writeStateNow);
  }
  function writeStateNow() {
    if (corruptHeld.size) {
      // Retry every quarantine first: space may have freed up.
      for (const held of [...corruptHeld.values()]) {
        const attempt = attemptQuarantine(
          localStorage, held.key, held.raw);
        if (attempt.ok) corruptHeld.delete(held.key);
      }
      if (!corruptHeld.size) {
        recoveryDismissed.delete("corrupt-held");
        // v3.9.6 (B): quarantine retry succeeded — the held
        // banner has done its job, dismiss it by itself
        // instead of leaving a stale warning up.
        if (recoveryKindShown === "corrupt-held") {
          clearTimeout(recoveryAutoTimer);
          recoveryKindShown = null;
          $("recovery-banner").hidden = true;
          toast(t("recoveryResolved"));
          // A queued storage warning waits for this very
          // write: success clears it below, failure shows
          // it then — never flash it stale here.
          if (recoveryPendingKind !== "storage") {
            showPendingRecoveryNotice();
          }
        }
        syncRecoveryEntry();
      } else {
        // Never overwrite the damaged original (v3.9.1).
        showRecoveryNotice("corrupt-held");
        return false;
      }
    }
    if (chromeSaveTimer) {
      clearTimeout(chromeSaveTimer);
      chromeSaveTimer = null;
    }
    deferBootSave = false;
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
    // Serialize once and skip the localStorage write when
    // nothing changed.  serializeState drops the top-level
    // cards alias (v3.8.5), halving a large deck's JSON.
    const json = serializeState(state);
    if (json !== lastSavedJson) {
      try {
        localStorage.setItem(KEY, json);
        lastSavedJson = json;
        saveFailed = false;
        saveToastShown = false;  // recovered: may warn again later
        recoveryDismissed.delete("storage");
        // v3.10.457: a queued storage warning is stale now.
        if (recoveryPendingKind === "storage") {
          recoveryPendingKind = null;
        }
      } catch (e) {
        saveFailed = true;
        // Warn once per failure episode instead of toasting
        // every tap (the write is coalesced now, but a full
        // disk would otherwise warn on every idle flush).
        if (!saveToastShown) {
          saveToastShown = true;
          toast("\u26a0 " + t("recoveryStorageTitle"));
          showRecoveryNotice("storage");
        }
      }
    }
    const mb = (json.length / 1048576).toFixed(2);
    setText($("storage"), t("storage", { mb }));
    return json === lastSavedJson;
  }
  // v3.10.16: imports flush synchronously and report a
  // persistence failure instead of a false success toast.
  function flushSaveChecked() {
    persistScheduler.cancel();
    return writeStateNow();
  }
  // v3.10.25: import/backup commit is all-or-nothing — a
  // failed write rolls memory back to the pre-import
  // snapshot instead of landing on the next save.
  function snapshotState() { return serializeState(state); }
  function rollbackState(snapshot) {
    try {
      const restored = healState(JSON.parse(snapshot));
      if (restored) { state = restored; deckListMemo = null; }
    } catch (e) { /* keep current state */ }
    folderPractice = null;
    applyTheme();
    start();
  }
  // v3.10.21: user-initiated saves/deletes flush first and
  // never toast success on a persistence failure; the
  // change stays in memory and a retry is scheduled.
  function flushOrWarn() {
    if (flushSaveChecked()) return true;
    save();
    toast("\u26a0 " + t("recoveryStorageTitle"));
    return false;
  }
  function flushChromeSave() {
    if (!chromeSaveTimer) {
      persistScheduler.flush();
      return;
    }
    clearTimeout(chromeSaveTimer);
    chromeSaveTimer = null;
    persistScheduler.cancel();
    writeStateNow();
  }
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden && localAssessmentLock().locked) {
      publishedLockKind = null;
      publishAssessmentLock();
    }
  });
  window.addEventListener("pagehide", () => {
    flushBootSave();
    flushChromeSave();
    flushPersistSession();
  });
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "hidden") {
      flushBootSave();
      flushChromeSave();
      flushPersistSession();
    } else if (saveRetryDue(saveFailed, document.hidden)) {
      save();  // space may have freed up while away
    }
  });
  window.addEventListener("online", () => {
    if (saveRetryDue(saveFailed, document.hidden)) save();
  });
  let toastTimer = null;
  let toastHasAction = false;
  let toastPending = null;
  function toast(msg, actionLabel, actionFn, holdMs) {
    // v3.10.449: never let a plain toast erase a button
    // toast (Undo / Update now) before it can be tapped;
    // the plain message shows right after it instead.
    if (toastShouldQueue(toastHasAction,
        Boolean(actionLabel && actionFn)) &&
        $("toast").classList.contains("show")) {
      toastPending = msg;
      return;
    }
    showToastNow(msg, actionLabel, actionFn, holdMs);
  }
  function showToastNow(msg, actionLabel, actionFn, holdMs) {
    const el = $("toast");
    toastHasAction = Boolean(actionLabel && actionFn);
    // v3.10.384: morph width/height when the message changes
    // while visible (import progress re-toasts repeatedly);
    // width:max-content snapped the pill and its centred
    // position every update.  Single small pill: the one
    // layout animation worth paying for.  Reduced motion:
    // instant swap.
    const wasShowing = el.classList.contains("show");
    const fromW = wasShowing ? el.offsetWidth : 0;
    const fromH = wasShowing ? el.offsetHeight : 0;
    el.textContent = msg;
    if (actionLabel && actionFn) {
      const btn = document.createElement("button");
      btn.className = "toast-action";
      btn.textContent = actionLabel;
      btn.addEventListener("click", () => {
        el.classList.remove("show");
        toastHasAction = false;
        clearTimeout(toastTimer);
        actionFn();
        // A message queued behind this button toast shows
        // now, unless the action already toasted its own.
        if (toastPending != null &&
            !el.classList.contains("show")) {
          const next = toastPending;
          toastPending = null;
          showToastNow(next);
        } else {
          toastPending = null;
        }
      });
      el.appendChild(btn);
    }
    el.classList.add("show");
    if (wasShowing && !reduceMotion() &&
        typeof el.animate === "function") {
      const toW = el.offsetWidth, toH = el.offsetHeight;
      if (Math.abs(toW - fromW) > 2 ||
          Math.abs(toH - fromH) > 2) {
        el.animate([
          { width: fromW + "px", height: fromH + "px" },
          { width: toW + "px", height: toH + "px" },
        ], { duration: 240,
             easing: "cubic-bezier(.32,.72,0,1)" });
      }
    }
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      $("toast").classList.remove("show");
      toastHasAction = false;
      if (toastPending != null) {
        const next = toastPending;
        toastPending = null;
        showToastNow(next);
      }
    }, toastHoldMs(msg, holdMs));
  }
  // Screen-reader-only announcements for results that have
  // no visual toast (grading, search counts).  Clearing first
  // makes a repeated identical message announce again.
  let announceToken = 0;
  function announce(msg) {
    const el = $("sr-announcer");
    if (!el || !msg) return;
    const token = ++announceToken;
    el.textContent = "";
    requestAnimationFrame(() => {
      if (token === announceToken) el.textContent = msg;
    });
  }
  // Reveal/grade swap the focused button for its counterpart;
  // without this the focus falls to <body> and keyboard/SR
  // users restart from the top of the page every card.
  function focusStudyFlow() {
    const reveal = $("reveal");
    if (reveal && !reveal.hidden) {
      reveal.focus({ preventScroll: true });
      return true;
    }
    const again = $("again");
    if (again && !$("done").hidden) {
      again.focus({ preventScroll: true });
      return true;
    }
    return false;
  }
  // v3.8.1 error-recovery UX: a dismissible banner (not just a
  // vanishing toast) explains what happened and the next step.
  // Corrupt boot data, storage-full and stray runtime errors
  // all land here; the app underneath stays usable, so a bad
  // record or a hiccup never becomes a white screen.  Each
  // kind shows once until dismissed (storage may re-warn after
  // a successful save clears the dismissal in save()).
  function showRecoveryNotice(kind) {
    if (!kind || recoveryDismissed.has(kind)) return false;
    const banner = $("recovery-banner");
    if (!banner) return false;
    const keys = { corrupt: ["recoveryCorruptTitle",
                             "recoveryCorruptBody"],
                   "corrupt-held": ["recoveryHeldTitle",
                                    "recoveryHeldBody"],
                   storage: ["recoveryStorageTitle",
                             "recoveryStorageBody"],
                   runtime: ["recoveryRuntimeTitle",
                             "recoveryRuntimeBody"] }[kind];
    if (!keys) return false;
    // v3.10.457: never let a lesser problem take the
    // banner from one that still needs action (above).
    if (recoveryKindShown && !banner.hidden &&
        recoveryKindShown !== kind) {
      if (!recoveryNoticeWins(recoveryKindShown, kind)) {
        if (recoveryNoticeQueued(recoveryKindShown, kind) &&
            recoveryNoticePriority(kind) >
              recoveryNoticePriority(recoveryPendingKind)) {
          recoveryPendingKind = kind;
        }
        return false;
      }
      // The displaced important notice waits its turn.
      if (recoveryKindShown !== "runtime" &&
          recoveryNoticePriority(recoveryKindShown) >
            recoveryNoticePriority(recoveryPendingKind)) {
        recoveryPendingKind = recoveryKindShown;
      }
    }
    if (recoveryPendingKind === kind) {
      recoveryPendingKind = null;
    }
    recoveryKindShown = kind;
    setText($("recovery-title"), t(keys[0]));
    setText($("recovery-body"), t(keys[1]));
    setText($("recovery-dismiss"), t("recoveryDismiss"));
    setText($("recovery-reload"), t("recoveryReload"));
    $("recovery-reload").hidden = kind !== "runtime";
    setText($("recovery-export"), t("recoveryExport"));
    setText($("recovery-reset"), t("recoveryReset"));
    $("recovery-export").hidden = kind !== "corrupt-held";
    $("recovery-reset").hidden = kind !== "corrupt-held";
    banner.hidden = false;
    // v3.9.4: fluid entrance (restart the animation on
    // re-show) + auto-dismiss for runtime notices only.
    banner.classList.remove("banner-in");
    void banner.offsetWidth;
    banner.classList.add("banner-in");
    clearTimeout(recoveryAutoTimer);
    const autoMs = recoveryAutoDismissMs(kind);
    if (autoMs > 0) {
      recoveryAutoTimer = setTimeout(() => {
        if (recoveryKindShown === kind) {
          recoveryDismissed.add(kind);
          recoveryKindShown = null;
          banner.hidden = true;
          showPendingRecoveryNotice();
        }
      }, autoMs);
    }
    return true;
  }
  function showPendingRecoveryNotice() {
    const next = recoveryPendingKind;
    recoveryPendingKind = null;
    if (next && !recoveryDismissed.has(next)) {
      showRecoveryNotice(next);
    }
  }
  function refreshRecoveryNotice() {
    // Language switch while the banner is up: re-translate it.
    if (recoveryKindShown && !$("recovery-banner").hidden) {
      const kind = recoveryKindShown;
      recoveryKindShown = null;
      showRecoveryNotice(kind);
    }
  }
  // v3.9.6 (B): dismissing the held banner keeps a way
  // back — More grows a recovery row while data is held.
  function syncRecoveryEntry() {
    const row = $("recovery-open");
    if (row) row.hidden = !recoveryEntryVisible(corruptHeld.size);
  }
  $("recovery-open").addEventListener("click", () => {
    closeMoreSheet();
    recoveryDismissed.delete("corrupt-held");
    showRecoveryNotice("corrupt-held");
  });
  $("recovery-dismiss").addEventListener("click", () => {
    clearTimeout(recoveryAutoTimer);
    if (recoveryKindShown) recoveryDismissed.add(recoveryKindShown);
    recoveryKindShown = null;
    $("recovery-banner").hidden = true;
    syncRecoveryEntry();
    showPendingRecoveryNotice();
  });
  $("recovery-reload").addEventListener("click", () => {
    try { location.reload(); } catch (e) { /* stay put */ }
  });
  // v3.9.1: export the held damaged original, then reset on
  // explicit confirmation — only then may saves overwrite it.
  $("recovery-export").addEventListener("click", () => {
    if (!corruptHeld.size) return;
    const blob = new Blob(
      [[...corruptHeld.values()]
        .map((h) => h.key + "\n" + h.raw).join("\n\n")],
      { type: "text/plain;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "cardmark-damaged-data.txt";
    a.click();
    URL.revokeObjectURL(a.href);
    // v3.10.457: this said the print-file message.
    toast(t("recoveryExported"));
  });
  $("recovery-reset").addEventListener("click", () => {
    if (!corruptHeld.size) return;
    askConfirm(t("recoveryResetConfirm"), () => {
      corruptHeld.clear();
      recoveryKindShown = null;
      $("recovery-banner").hidden = true;
      syncRecoveryEntry();
      save();
      showPendingRecoveryNotice();
    }, t("recoveryReset"));
  });
  // Last-resort net: an unexpected throw after boot surfaces
  // the calm runtime notice instead of silently dead buttons.
  // ResizeObserver loop noise is a browser quirk, not an app
  // failure, and never earns a banner.
  window.addEventListener("error", (event) => {
    const message = String((event && event.message) || "");
    if (message.includes("ResizeObserver loop")) return;
    showRecoveryNotice(recoveryNoticeKind({ runtimeError: true }));
  });
  window.addEventListener("unhandledrejection", () => {
    showRecoveryNotice(recoveryNoticeKind({ runtimeError: true }));
  });
  // v3.8.1 import feedback helpers: every import path reports
  // progress while reading, a result summary when done, and a
  // plain-language reason (UI language) when it cannot.
  // v3.9.1: reject oversize imports before reading them.
  function importFileRejected(file, maxBytes) {
    if (!file || !importFileTooLarge(file.size, maxBytes)) {
      return false;
    }
    toast(t("importTooLarge", { name: file.name,
      mb: Math.round(maxBytes / 1048576) }));
    return true;
  }
  function importErrorText(error) {
    const kind = importErrorKind(error);
    return t("importError" +
      kind[0].toUpperCase() + kind.slice(1));
  }
  function importSkippedText(warnings) {
    const skipped = summarizeImportWarnings(warnings);
    return skipped.total
      ? t("importSkippedDetail", { n: skipped.total,
          duplicates: skipped.duplicates, blanks: skipped.blanks,
          other: skipped.other })
      : "";
  }
  function toastImportProgress(done, total, name) {
    const progress = importProgress(done, total);
    toast(t("importReading", { done: progress.done,
      total: progress.total, percent: progress.percent, name }));
    return progress;
  }
  // v3.7.9 haptics: light navigator.vibrate ticks for grades
  // and right/wrong answers.  Off in settings (More sheet) or
  // under prefers-reduced-motion; unsupported devices (iOS
  // Safari has no vibrate) silently skip.
  function haptic(kind) {
    const pattern = hapticPattern(kind, {
      enabled: state.haptics !== false,
      reducedMotion: prefersReducedMotion() });
    if (!pattern || typeof navigator === "undefined" ||
        typeof navigator.vibrate !== "function") return false;
    try { return navigator.vibrate(pattern); }
    catch (e) { return false; }
  }
  function refreshHapticsRow() {
    const row = $("haptics-toggle");
    if (!row) return;
    const on = state.haptics !== false;
    row.classList.toggle("on", on);
    setAttr(row, "aria-checked", String(on));
    const html = esc(t("haptics")) +
      (on ? " " + svgIcon("check", "btn-icon") : "");
    if (row.innerHTML !== html) row.innerHTML = html;
  }
  // One empty-state design (icon chip + title + hint) for the
  // empty deck/scope, search, browser, stats and folders.
  function makeEmptyState(kind, compact) {
    const spec = emptyStateSpec(kind);
    const box = document.createElement("div");
    box.className = "empty-state" + (compact ? " compact" : "");
    const icon = document.createElement("span");
    icon.className = "empty-icon";
    icon.setAttribute("aria-hidden", "true");
    icon.innerHTML = svgIcon(spec.icon);  // v3.10.12 SVG
    const title = document.createElement("strong");
    title.className = "empty-title";
    title.textContent = t(spec.titleKey);
    box.append(icon, title);
    if (spec.hintKey) {
      const hint = document.createElement("p");
      hint.className = "empty-hint";
      hint.textContent = t(spec.hintKey);
      box.appendChild(hint);
    }
    return box;
  }
  function esc(s) {
    if (!/[&<>"']/.test(s)) return s;
    return s.replace(/[&<>"']/g, (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }
  // Markdown memo: photo cards carry a data-URI in q/a, so
  // re-rendering (theme/language, reveal, grade) must not
  // re-scan and re-escape megabytes of base64 every time.
  // Long strings only, bounded, oldest evicted first.
  const richCache = new Map();
  function renderRich(text) {
    const key = typeof text === "string" ? text : "";
    if (key.length < 120) return markdownToHtml(text);
    const hit = richCache.get(key);
    if (hit !== undefined) return hit;
    const html = markdownToHtml(text);  // escaped, safe subset
    if (richCache.size >= 48) {
      richCache.delete(richCache.keys().next().value);
    }
    richCache.set(key, html);
    return html;
  }
  let lastDashCounts = null;  // {cards, due, total, acc, streak}
  let lastPlanToday = null;  // {cards, day, info, rec}
  function dashboard(chromeOnly, agg) {
    // v3.6.0 perf: one pass, cardId hashed once per card
    // (was three passes / three hashes per render).
    // Language/theme cannot change the counts: reuse them and
    // only re-label (streak unit, plan/today text below).
    let counts = chromeOnly && lastDashCounts &&
      lastDashCounts.cards === state.cards &&
      lastDashCounts.day === localDayKey()
      ? lastDashCounts : null;
    if (!counts) {
      // v3.10.384: shared aggregate pass when available.
      const dash = agg ? agg.dash
        : aggregateCounts(state.cards, state.stats).dash;
      counts = { cards: state.cards, day: localDayKey(),
        due: dash.due, total: dash.total,
        acc: (dash.right + dash.wrong)
          ? Math.round(100 * dash.right /
              (dash.right + dash.wrong)) + "%" : "—",
        streak: streakDays(state.daily) };
      lastDashCounts = counts;
    }
    rollNumber($("m-due"), counts.due);
    rollNumber($("m-total"), counts.total);
    rollNumber($("m-acc"), counts.acc);
    rollNumber($("m-streak"), counts.streak + " " + t("days"));
    // Language/theme switches cannot change plan/today
    // numbers either: reuse the last computed pair instead
    // of two more full-deck scans per switch.
    const cached = chromeOnly && lastPlanToday &&
      lastPlanToday.cards === state.cards &&
      lastPlanToday.day === localDayKey()
      ? lastPlanToday : null;
    const info = cached ? cached.info
      : planInfo(agg ? agg.plan : null);
    renderPlanCard(info);
    if (cached) {
      renderTodayCard(info, agg, cached.rec);
    } else {
      const rec = todayInfo(info, agg);
      lastPlanToday = { cards: state.cards,
                        day: localDayKey(), info, rec };
      renderTodayCard(info, agg, rec);
    }
  }
  // v3.5.9: one scope for every mode.  practiceCards() is the
  // starred/due/missed/... subset; distractor pools still use the
  // whole deck so a single starred card can start Learn/MC/Test.
  function practiceCards() {
    return practiceScopeCards(state.cards, state.stats, state.mode);
  }
  function scopeEmptyToast() {
    // v3.10.409: title alone ("no missed cards") gave no next
    // step; the empty-state hint says how cards get in/out.
    const spec = emptyStateSpec(
      emptyKindForScope(state.mode, state.cards.length));
    toast(t(spec.titleKey) +
      (spec.hintKey ? " " + t(spec.hintKey) : ""));
  }
  function resetAgain() {
    // finish*() installs a mode-specific "again" handler; leaving
    // mid-flow must not let it hijack the next normal session.
    doneScreen = null;
    const again = $("again");
    again.onclick = null;
    again.textContent = t("again");
  }
  /* v3.8.3 sheet drag state, shared by showSheet/hideSheet
     (cancel on programmatic open/close) and the drag
     installer near the Esc dispatch (which owns closing).  One drag at a time; phase runs
     pending -> dragging -> settling|closing.  The click a
     captured pointer fires after pointerup must never read
     as a backdrop tap, so a finished/cancelled drag arms a
     one-shot click swallow for its sheet. */
  let sheetDragState = null;
  let sheetDragClickSwallow = null;  // {id, until}
  function clearSheetDragStyles(sheet) {
    if (!sheet) return;
    sheet.classList.remove("sheet-dragging", "sheet-settling");
    sheet.style.removeProperty("--sheet-scrim");
    const card = sheet.querySelector(".sheet-card");
    if (card) { card.style.transform = "";
                card.style.opacity = ""; }
  }
  function cancelSheetDrag(sheet) {
    if (!sheetDragState || sheetDragState.sheet !== sheet) {
      clearSheetDragStyles(sheet);
      return;
    }
    if (sheetDragState.phase === "dragging" ||
        sheetDragState.phase === "settling") {
      sheetDragClickSwallow = { id: sheet.id,
        until: Date.now() + 400 };
    }
    if (sheetDragState.raf) {
      cancelAnimationFrame(sheetDragState.raf);
    }
    sheetDragState = null;
    clearSheetDragStyles(sheet);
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
  // Body scroll lock: any sheet/page actually open (not merely
  // fading out) pins the page behind it; the last close frees it.
  let trapNodes = null, sheetNodes = null;
  function syncBodyScrollLock() {
    // Sheet/page set is static in the shell HTML: cache the
    // node lists instead of two document-wide queries per
    // sheet open/close/heal.
    if (!trapNodes) {
      trapNodes = [...document.querySelectorAll(TRAP_SELECTOR)];
      sheetNodes = [...document.querySelectorAll(
        '[id$="-sheet"], #sheet')];
    }
    const openEls = trapNodes
      .filter((el) => !el.hidden &&
                      !el.classList.contains("closing"));
    const open = openEls.length > 0;
    document.body.classList.toggle("sheet-open", open);
    if (!open) document.body.classList.remove("stats-open");
    // v3.10.384: stacked sheets each blur the full screen;
    // the top sheet's backdrop already blurs everything
    // beneath it, so lower sheets drop their own layer
    // (saturate no longer compounds twice either).
    let topId = null;
    for (let i = sheetFocusStack.length - 1; i >= 0; i--) {
      const el = $(sheetFocusStack[i].id);
      if (el && openEls.includes(el) &&
          (el.id === "sheet" || el.id.endsWith("-sheet"))) {
        topId = el.id;
        break;
      }
    }
    for (const el of sheetNodes) {
      el.classList.toggle("sheet-under",
        !!topId && el.id !== topId && !el.hidden &&
        (openEls.includes(el) ||
         el.classList.contains("closing")));
    }
  }
  /* v3.8.7 scroll repair: a stale lock (sheet closed while
     the app was backgrounded, keyboard dismissal race, ...)
     left the main screen unscrollable with taps still live.
     Re-sync on every return to the page and on the first
     touch of a gesture, so it can never stick. Cheap: the
     class check short-circuits when nothing is locked. */
  function healScrollLock() {
    if (!document.body.classList.contains("sheet-open") &&
        !document.body.classList.contains("stats-open")) return;
    syncBodyScrollLock();
  }
  document.addEventListener("pointerdown", healScrollLock, true);
  document.addEventListener("touchstart", healScrollLock,
    { capture: true, passive: true });
  window.addEventListener("pageshow", healScrollLock);
  window.addEventListener("focus", healScrollLock);
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) healScrollLock();
  });
  function focusableIn(root) {
    return [...root.querySelectorAll(
      'button, input, textarea, select, a[href], ' +
      '[tabindex]:not([tabindex="-1"])')]
      .filter((el) => !el.disabled && el.type !== "hidden" &&
              !el.closest("[hidden]") &&
              !el.closest(".closing") && !el.closest("[inert]"));
  }
  function focusIntoSheet(id) {
    const sheet = $(id);
    if (!sheet || sheet.hidden) return;
    if (sheet.contains(document.activeElement)) return;
    // v3.9.1: do not autofocus the first field — on touch
    // devices that pops the keyboard over the sheet entrance
    // (exam/browser/goal/test/folder sheets).  Only fields
    // marked data-autofocus (add/edit card question) grab
    // focus; otherwise the card itself takes it, and Tab
    // still lands on the first control via the trap.
    const auto = sheet.querySelector("[data-autofocus]");
    if (auto && !auto.disabled && !auto.closest("[hidden]") &&
        !auto.closest("[inert]")) {
      auto.focus({ preventScroll: true });
      return;
    }
    const card = sheet.querySelector(".sheet-card") || sheet;
    if (!card.hasAttribute("tabindex")) {
      card.setAttribute("tabindex", "-1");
    }
    card.focus({ preventScroll: true });
  }
  function activateFocusTrap(id, returnFocusOverride) {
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
    const opener = returnFocusOverride || document.activeElement;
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
    if (back && document.contains(back) &&
        !back.closest("[hidden]") && !back.closest(".closing") &&
        !back.closest("[inert]")) {
      back.focus({ preventScroll: true });
      return;
    }
    // Opener gone or inside a now-closed sheet: land in the
    // sheet still open underneath, if any.
    const top = sheetFocusStack[sheetFocusStack.length - 1];
    if (top) { focusIntoSheet(top.id); return; }
    // More -> Image (and friends): the opener row sits inside
    // an already-closed sheet, so return focus to the button
    // that started the chain instead of dropping it to <body>
    // (cover picker from the deck list, test report from the
    // mode sheet, folder/quizlet/share from More, ...).
    const host = back && back.closest
      ? back.closest('[id$="-sheet"], #sheet') : null;
    if (host && (host.id === "more-sheet" ||
                 host.id === "image-sheet")) {
      $("more-open").focus({ preventScroll: true });
      return;
    }
    const hostFocus = {
      "folder-sheet": "more-open",
      "folder-edit-sheet": "more-open",
      "deck-rename-sheet": "more-open",
      "quizlet-sheet": "more-open", "plan-sheet": "more-open",
      "share-sheet": "more-open",
      "share-preview-sheet": "more-open",
      "browser-sheet": "more-open",
      "backup-sheet": "more-open", "sheet": "add",
      "deck-sheet": "deck-open", "cover-sheet": "deck-open",
      "mode-sheet": "modes-open", "test-sheet": "modes-open",
      "test-report-sheet": "modes-open",
      "exam-sheet": "modes-open",
    }[host && host.id];
    if (hostFocus && $(hostFocus)) {
      $(hostFocus).focus({ preventScroll: true });
    }
  }
  // v3.10.417: Safari compositionend-before-Enter guard
  // (see imeOwnsKey).  Capture phase so the timestamp is
  // set before any field handler sees the confirming Enter.
  let compositionEndedAt = -1e9;
  document.addEventListener("compositionend", () => {
    compositionEndedAt = performance.now();
  }, true);
  const imeKey = (e) => imeOwnsKey(
    e, performance.now() - compositionEndedAt);
  // Enter confirms these fields (IME-safe); before, Enter
  // did nothing and the user had to hunt the button.
  const enterConfirms = (inputId, buttonId) => {
    $(inputId).addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !imeKey(e)) {
        e.preventDefault();
        $(buttonId).click();
      }
    });
  };
  document.addEventListener("keydown", (e) => {
    if (e.key !== "Tab") return;
    // Fallback for WebViews without inert: never Tab into a
    // sheet that is fading out.
    const ae = document.activeElement;
    if (ae && ae.closest &&
        (ae.closest(".closing") || ae.closest("[inert]"))) {
      e.preventDefault();
      ae.blur();
      return;
    }
    if (!sheetFocusStack.length) return;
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
        if (!sheetDragState || sheetDragState.sheet !== el) {
          clearSheetDragStyles(el);
        }
        syncBodyScrollLock();
      }
    });
    document.querySelectorAll(TRAP_SELECTOR).forEach((el) =>
      trapObserver.observe(el,
        { attributes: true, attributeFilter: ["hidden"] }));
  }
  /* Sheet height morph: when an open sheet's content grows or
     shrinks (list rebuild, hint row, photo preview, language
     switch) the card height animates to the new size instead
     of jumping.  A ResizeObserver sees the new natural height;
     WAAPI replays from the previous height, bottom-anchored,
     so the top edge glides.  Interruptible: a content change
     mid-morph cancels and re-aims from the height reached.
     Open/close/rotation/reduced-motion never morph (see
     sheetMorphPlan).  Sheets toggled via hidden= directly are
     covered too: hidden reports height 0, which resets the
     baseline so reopening never morphs from a stale size. */
  const sheetMorphState = new WeakMap();
  const prefersReducedMotion = () =>
    typeof window.matchMedia === "function" &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  function resetSheetMorph(sheet) {
    const card = sheet && sheet.querySelector(".sheet-card");
    if (!card) return;
    const st = sheetMorphState.get(card);
    if (st && st.anim) st.anim.cancel();
    sheetMorphState.set(card,
      { h: 0, w: 0, anim: null, pendingFrom: null });
    card.classList.remove("sheet-morphing");
  }
  function onSheetCardResize(card) {
    const sheet = card.closest('[id$="-sheet"], #sheet');
    if (!sheet) return;
    let st = sheetMorphState.get(card);
    if (!st) {
      st = { h: 0, w: 0, anim: null, pendingFrom: null };
      sheetMorphState.set(card, st);
    }
    if (st.anim) return;  // echoes of our own height animation
    const rect = card.getBoundingClientRect();
    const open = !sheet.hidden &&
      !sheet.classList.contains("closing");
    const fromHeight = st.pendingFrom !== null
      ? st.pendingFrom : st.h;
    const plan = sheetMorphPlan({ open,
      reducedMotion: prefersReducedMotion(),
      fromHeight, toHeight: rect.height,
      fromWidth: st.w, toWidth: rect.width,
      scrollable: card.scrollHeight > card.clientHeight + 1 });
    st.pendingFrom = null;
    st.h = rect.height;
    st.w = rect.width;
    if (!plan || typeof card.animate !== "function") return;
    card.classList.add("sheet-morphing");
    const anim = card.animate(
      [{ height: plan.from + "px" },
       { height: plan.to + "px" }],
      { duration: 340, easing: "cubic-bezier(.22,1,.36,1)" });
    st.anim = anim;
    const done = () => {
      if (st.anim !== anim) return;
      st.anim = null;
      card.classList.remove("sheet-morphing");
    };
    anim.onfinish = done;
    anim.oncancel = done;
  }
  if (typeof ResizeObserver !== "undefined") {
    const sheetResizeObserver = new ResizeObserver((entries) => {
      for (const entry of entries) onSheetCardResize(entry.target);
    });
    document.querySelectorAll(".sheet-card").forEach((card) => {
      sheetMorphState.set(card,
        { h: 0, w: 0, anim: null, pendingFrom: null });
      sheetResizeObserver.observe(card);
      // Content changed mid-morph: the animated height hides
      // the new natural height from the ResizeObserver, so
      // cancel and let it re-measure from the reached height.
      if (typeof MutationObserver !== "undefined") {
        new MutationObserver((records) => {
          const st = sheetMorphState.get(card);
          if (!st || !st.anim) return;
          if (!records.some((r) => r.target !== card)) return;
          st.pendingFrom = card.getBoundingClientRect().height;
          st.anim.cancel();
        }).observe(card, { childList: true, subtree: true,
          characterData: true, attributes: true,
          attributeFilter: ["hidden", "class"] });
      }
    });
  }
  // v3.10.384: scroll-choreographed reveal (GSAP principle,
  // native): stats panels below the fold used to play their
  // list-rise on page open, unseen.  IntersectionObserver
  // reveals each panel once as it scrolls into view; no IO
  // or reduced motion leaves them simply visible.
  if (typeof IntersectionObserver !== "undefined" &&
      !prefersReducedMotion()) {
    const revealObserver = new IntersectionObserver((entries) => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue;
        entry.target.classList.add("in");
        revealObserver.unobserve(entry.target);
      }
    }, { threshold: 0.12 });
    document.querySelectorAll("#stats-page .stats-panel")
      .forEach((panel) => {
        panel.classList.add("scroll-reveal");
        revealObserver.observe(panel);
      });
  }
  // v3.6.2: sheet show/hide race guard — rapid close→reopen
  // must not let the close timer hide the reopened sheet.
  function syncBackgroundInert() {
    const anyOpen = [...document.querySelectorAll(
      "[id$='-sheet'], #sheet")].some((el) =>
        !el.hidden && !el.classList.contains("closing"));
    document.querySelectorAll("body > *").forEach((el) => {
      if (!el.id.endsWith("-sheet") && el.id !== "sheet" &&
          !el.classList.contains("toast")) el.inert = anyOpen;
    });
  }
  function showSheet(id, returnFocus) {
    const sheet = $(id);
    // v3.10.5 cross-tier: opening a sheet finishes any
    // sheet still fading out, instantly.  The closing
    // layer intercepts taps (anti click-through), so a
    // higher-tier exit (z 30 -> 29) would otherwise block
    // the lower sheet just opened beneath it for 220ms.
    document.querySelectorAll(".closing").forEach((el) => {
      if (el === sheet) return;
      el.classList.remove("closing");
      el.hidden = true;
      clearSheetDragStyles(el);
    });
    cancelSheetDrag(sheet);  // no stale drag transform/scrim
    resetSheetMorph(sheet);  // opening size is the baseline
    sheet.dataset.sheetToken =
      String(Number(sheet.dataset.sheetToken || 0) + 1);
    const token = sheet.dataset.sheetToken;
    // v3.9.1: a reopened sheet starts at the top — the
    // title, back row and grabber live inside the scrolling
    // card, so a remembered scrollTop hides them.  A sheet
    // already open (refresh) keeps its place.
    const reopening = sheet.hidden ||
      sheet.classList.contains("closing");
    sheet.classList.remove("closing");
    // v3.9.4: inert lives on the card, never the container
    // (an inert container is not hit-testable at all).
    sheet.inert = false;
    sheet.querySelectorAll(".sheet-card").forEach((card) => {
      card.inert = false;
      card.style.opacity = "";  // v3.10.7: drop exit snapshot
    });
    sheet.removeAttribute("aria-hidden");
    sheet.hidden = false;
    syncBackgroundInert();
    if (reopening) {
      sheet.querySelectorAll(
        ".sheet-card, #browser-list, #deck-list, " +
        "#folder-list, #folder-edit-list, #test-review, " +
        ".quizlet-preview").forEach((el) => {
          el.scrollTop = 0;
        });
    }
    activateFocusTrap(id, returnFocus);
    syncBodyScrollLock();
    if (prefersReducedMotion()) {
      // No slide to start: land in the shown state at once
      // instead of one invisible frame.
      sheet.classList.add("show");
      return;
    }
    requestAnimationFrame(() => {
      if (sheet.dataset.sheetToken === token) {
        sheet.classList.add("show");
      }
    });
  }
  function hideSheet(id) {
    const sheet = $(id);
    // v3.9.1: already closing — a second hide must not restart
    // the fade or re-arm the hide timer.
    if (sheet.classList.contains("closing")) return;
    // A drag-close already travelled the card off-screen:
    // keep its inline transform through the fade (clearing
    // it would flash the card back).  Any other hide (Esc,
    // button) cancels a live drag/spring first.
    if (!(sheetDragState && sheetDragState.sheet === sheet &&
          sheetDragState.phase === "closing")) {
      cancelSheetDrag(sheet);
    }
    resetSheetMorph(sheet);  // no morph while fading out
    sheet.dataset.sheetToken =
      String(Number(sheet.dataset.sheetToken || 0) + 1);
    const token = sheet.dataset.sheetToken;
    // v3.10.7 F: snapshot card opacity BEFORE .show drops
    // it, hold it inline through the exit — forcing
    // opacity:1 jumped when closing mid-entrance/drag, and
    // letting it transition double-faded with the container.
    // Only the container fades now.  Cleared on reopen.
    sheet.querySelectorAll(".sheet-card").forEach((card) => {
      card.style.opacity =
        getComputedStyle(card).opacity;
    });
    sheet.classList.remove("show");
    // Synchronously dead to taps and Tab while it fades; the
    // .closing layer also drops below any sheet opened next.
    // v3.9.4: only the card goes inert — inerting the
    // container would make the shell itself un-hit-testable
    // and taps would fall through to reveal/grade behind,
    // pointer-events:auto notwithstanding.  The container
    // stays live and catches every tap until it hides.
    // Closing-blocked tradeoff (stated plainly): that means
    // ALL taps are blocked for the 220ms exit, legitimate
    // taps on the UI beneath included — accepted so no tap
    // can fall through to reveal/grade; it ends on hide or
    // when another sheet opens (cross-tier finish).
    sheet.classList.add("closing");
    deactivateFocusTrap(id);
    sheet.inert = false;
    sheet.querySelectorAll(".sheet-card").forEach((card) => {
      card.inert = true;
    });
    sheet.setAttribute("aria-hidden", "true");
    syncBackgroundInert();
    syncBodyScrollLock();
    setTimeout(() => {
      if (sheet.dataset.sheetToken === token) {
        sheet.hidden = true;
        syncBodyScrollLock();
      }
    }, sheetHideDelay(prefersReducedMotion()));
  }
  // v3.10.110 full-page exit: stats/match/blocks/sprint
  // rise in with page-rise (CSS) and leave the same way --
  // 280ms down-fade, then hidden -- instead of the old hard
  // cut (stats/sprint had no motion at all).  Cleanup
  // (timers, session state) still runs at close start in
  // each close*; only the hide waits.  Reopening mid-exit
  // cancels and springs back from the reached position.
  // Reduced motion hides instantly, as before.
  const pageExitAnims = new Map();
  // v3.10.384: an edge-swipe exit already travelled the
  // page off-screen; its close* cleanup must hide at once
  // instead of replaying the down-fade from rest.
  const pageExitSuppress = new Set();
  function closePage(id) {
    const el = $(id);
    if (!el || el.hidden || pageExitAnims.has(id)) return;
    const finish = () => {
      el.hidden = true;
      const anyOpen = ["stats-page", "match-page",
        "blocks-page", "sprint-page"].some((pid) => {
          const page = $(pid);
          return page && !page.hidden;
        });
      if (!anyOpen) {
        document.body.classList.remove("stats-open");
      }
    };
    if (prefersReducedMotion() ||
        pageExitSuppress.delete(id) ||
        typeof el.animate !== "function") {
      finish();
      return;
    }
    const anim = el.animate([
      { transform: "translate3d(0,0,0) scale(1)",
        opacity: 1 },
      { transform: "translate3d(0,36px,0) scale(.99)",
        opacity: 0 },
    ], { duration: 280, easing: "cubic-bezier(.4,0,1,1)" });
    pageExitAnims.set(id, anim);
    anim.onfinish = () => {
      if (pageExitAnims.get(id) !== anim) return;
      pageExitAnims.delete(id);
      finish();
    };
    anim.oncancel = () => {
      if (pageExitAnims.get(id) === anim) {
        pageExitAnims.delete(id);
      }
    };
  }
  function cancelPageExit(id) {
    const anim = pageExitAnims.get(id);
    if (!anim) return;
    const el = $(id);
    pageExitAnims.delete(id);
    if (!el || el.hidden) { anim.cancel(); return; }
    const style = getComputedStyle(el);
    const from = style.transform && style.transform !== "none"
      ? style.transform : "translate3d(0,36px,0) scale(.99)";
    const opacity = parseFloat(style.opacity);
    anim.cancel();
    if (prefersReducedMotion() ||
        typeof el.animate !== "function") return;
    el.animate([
      { transform: from,
        opacity: Number.isFinite(opacity) ? opacity : 0 },
      { transform: "translate3d(0,0,0) scale(1)",
        opacity: 1 },
    ], { duration: 380,
         easing: "cubic-bezier(.32,.72,0,1)" });
  }
  function openModeSheet() {
    // Reuse the aggregate frame's scope counts when present
    // (chromeOnly path); a pending aggregate refresh after
    // a grade corrects them next frame.  No cache yet falls
    // back to a fresh scan inside refreshModeSheet.
    refreshModeSheet(true);
    showSheet("mode-sheet");
    // Measure after unhiding: hidden chips report offsetWidth 0.
    // Snap (no transition): the capsule must already sit on
    // the active chip while the sheet slides in, never fly
    // across it.  Re-measure once the entrance settles.
    syncSegIndicator(true);
    requestAnimationFrame(() => syncSegIndicator(true));
    setTimeout(() => syncSegIndicator(true), 500);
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
  let resumePhotoAfterKey = false;
  let imageSheetOpen = false;
  function openMoreSheet() {
    moreSheetOpen = true;
    syncRecoveryEntry();
    syncAssessmentLockRows(currentAssessmentLock().locked);
    renderThemePicker();
    const keyInput = $("gemini-key");
    if (keyInput) keyInput.placeholder = t("geminiKeyPh");
    if (keyInput && document.activeElement !== keyInput) {
      try { keyInput.value =
        localStorage.getItem("cardmark.gemini.key.v1") || "";
      } catch (e) {}
    }
    if (keyInput && !keyInput._wired) {
      keyInput._wired = true;
      try {
        keyInput.value =
          localStorage.getItem("cardmark.gemini.key.v1") || "";
      } catch (e) {}
      keyInput.addEventListener("input", () => {
        try {
          localStorage.setItem("cardmark.gemini.key.v1",
                               keyInput.value.trim());
          keyInput._saveWarned = false;
        } catch (e) {
          // v3.10.422: a silently unsaved key looked saved
          // until auto-cards asked for it again.  Say so
          // once per failure episode, in plain words.
          if (!keyInput._saveWarned) {
            keyInput._saveWarned = true;
            toast(t("geminiKeySaveFail"));
          }
        }
      });
    }
    showSheet("more-sheet");
    $("more-open").setAttribute("aria-expanded", "true");
  }
  function closeMoreSheet(resume) {
    if (!moreSheetOpen) return;
    moreSheetOpen = false;
    hideSheet("more-sheet");
    if (resume && resumePhotoAfterKey && pendingPhoto) {
      resumePhotoAfterKey = false;
      showSheet("sheet");
    }
    $("more-open").setAttribute("aria-expanded", "false");
  }
  function openImageSheet() {
    imageSheetOpen = true;
    showSheet("image-sheet", $("more-open"));
    $("image-open").setAttribute("aria-expanded", "true");
  }
  function closeImageSheet() {
    if (!imageSheetOpen) return;
    imageSheetOpen = false;
    hideSheet("image-sheet");
    $("image-open").setAttribute("aria-expanded", "false");
  }
  let lastScopeCounts = null;  // {cards, ...scopeCounts}
  function refreshModeSheet(chromeOnly, agg) {
    // Scope counts cannot change on a language or theme
    // switch: reuse them, only the labels re-translate.
    // Otherwise one aggregate pass (shared with dashboard,
    // v3.10.384) labels every chip, the starred/mistake
    // banners and the summary line together.
    let counts = chromeOnly && lastScopeCounts &&
      lastScopeCounts.cards === state.cards
      ? lastScopeCounts : null;
    if (!counts) {
      counts = { cards: state.cards,
                 ...(agg ? agg.scope
                     : scopeCounts(state.cards, state.stats)) };
      lastScopeCounts = counts;
    }
    const kindKeys = { mc: "mcMode", exam: "examMode",
      learn: "learnMode", write: "writeMode", spell: "spellMode",
      dictation: "dictationMode", test: "testMode" };
    const scopeKeys = { all: "all", due: "dueM",
      missed: "missed", favorites: "fav", leeches: "leeches",
      mistakes: "mistakes" };
    setText($("starred-count"),
      t("starredCount", { n: counts.favorites }));
    $("starred-practice").classList.toggle(
      "on", state.mode === "favorites");
    $("starred-practice").classList.toggle(
      "is-empty", !counts.favorites);
    setAttr($("starred-practice"), "aria-pressed",
            String(state.mode === "favorites"));
    setText($("mistakes-count"),
      t("mistakesCount", { n: counts.mistakes }));
    $("mistakes-practice").classList.toggle(
      "on", state.mode === "mistakes");
    $("mistakes-practice").classList.toggle(
      "is-empty", !counts.mistakes);
    setAttr($("mistakes-practice"), "aria-pressed",
            String(state.mode === "mistakes"));
    // Chip labels carry their counts ("到期（3）") and empty
    // scopes dim — still tappable, so the empty-scope toast
    // can explain instead of a dead disabled chip.
    SCOPE_NODES.forEach((chip) => {
        const scope = cleanScope(chip.dataset.mode);
        const n = counts[scope] || 0;
        setText(chip, t("modeScopeCount",
          { label: t(scopeKeys[scope]), n }));
        // v3.10.495: the active chip follows state here too —
        // render() owns it normally, but a cross-tab scope
        // change while this sheet is open defers render()
        // until the sheet closes.
        const on = scope === cleanScope(state.mode);
        chip.classList.toggle("on", on);
        setAttr(chip, "aria-pressed", String(on));
        chip.classList.toggle("is-empty", !n);
        // Still tappable (the toast explains the empty
        // scope), so it must not read as disabled to AT.
        if (chip.hasAttribute("aria-disabled")) {
          chip.removeAttribute("aria-disabled");
        }
      });
    const scope = cleanScope(state.mode);
    const scopeLabel = t(scopeKeys[scope]);
    setText($("mode-summary"), counts[scope]
      ? t("modeSummary", { scope: scopeLabel,
          n: counts[scope], total: counts.all })
      : t("modeSummaryEmpty", { scope: scopeLabel }));
    const label = t(kindKeys[practiceKind] || scopeKeys[scope]);
    setText($("modes-open-current"),
      t("modesCurrent", { mode: label }));
    // Count labels decide chip widths/wrap: re-place the
    // capsule on the active chip after every relabel
    // (transition kept: render() already aimed it, this
    // only corrects for any width the relabel changed).
    syncSegIndicator();
  }
  function start(jumpTo, keepKind, cardsOverride) {
    // v3.10.477: the reveal height morph animates the
    // persistent #card node; restarting (scope/mode/deck)
    // inside its 340ms used to force the old card's height
    // onto the new card, clipping it until the morph ended.
    cancelRevealAnims();
    // v3.10.459: switching scope/mode/deck inside the
    // feedback pause used to drop the just-answered card
    // ungraded (start() cleared every pending answer; only
    // the exit buttons settled).  Settle first, like desktop
    // _flush_mc_pending on every session-ending entry.
    settlePendingModeAnswers();
    if (!keepKind) collectLearnMissed();
    bumpSession();  // v3.7.2: undo/pending MC die with session
    resetAgain();
    // Suspend feature removed (v3.10.384): clear legacy
    // flags so previously suspended cards return to practice.
    for (const rec of Object.values(state.stats || {})) {
      if (rec && (rec.suspended || rec.suspendedUntil)) {
        delete rec.suspended; delete rec.suspendedUntil;
      }
    }
    if (!keepKind) {
      practiceKind = "normal";
      exam = null;
      learn = null; learnQuestion = null;
      typed = null; typedFeedback = ""; typedBusy = false;
      test = null; testFeedback = ""; testBusy = false;
      testDisplayItem = null;
      setHidden($("learn-bar"), true);
      setHidden($("typed-bar"), true);
      setHidden($("test-bar"), true);
      setHidden($("exam-bar"), true);
      if (examTimer) { clearInterval(examTimer); examTimer = null; }
    }
    mcCurrent = null; mcAnswered = false; mcAnsweredIndex = null; mcFeedback = "";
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
  let lastPersistKey = null;
  let queueIdsCache = null;  // {queue, length, epoch, ids}
  const sessionScheduler = createCoalescingScheduler(900, {
    setTimeout: (cb) => typeof requestIdleCallback === "function"
      ? requestIdleCallback(cb, { timeout: 900 })
      : setTimeout(cb, 900),
    clearTimeout: (id) => {
      if (typeof cancelIdleCallback === "function") {
        cancelIdleCallback(id);
      }
      clearTimeout(id);
    },
  });
  function flushPersistSession() {
    sessionScheduler.flush();
  }
  function clearPersistedSession() {
    lastPersistedCore = null;
    lastPersistKey = null;
    sessionScheduler.cancel();
    try { localStorage.removeItem(SESSION_KEY); }
    catch (e) { /* blocked storage: session just won't resume */ }
  }
  function persistSession() {
    // Non-persistable states clear synchronously (an exam or
    // finished queue must never resurrect after a reload);
    // the record computation + write coalesce to idle, so a
    // grade tap pays O(1) here.  pagehide flushes it.
    if (folderPractice || exam || doneScreen ||
        (practiceKind !== "normal" && practiceKind !== "mc") ||
        !queue.length || index >= queue.length) {
      if (lastPersistedCore !== null ||
          sessionScheduler.pending) {
        clearPersistedSession();
      }
      return;
    }
    sessionScheduler.schedule(computePersistSession);
  }
  function computePersistSession() {
    if (folderPractice || exam || doneScreen) {
      if (lastPersistedCore !== null) clearPersistedSession();
      return;
    }
    ensureDeckIds(state);
    const deck = state.decks[state.activeDeck] || {};
    // Identity memo before hashing the whole queue: the queue
    // array, position, counts, scope/kind, deck and edit epoch
    // decide the record, so an unchanged render (theme/lang,
    // reveal, hint) neither re-hashes nor rewrites storage
    // nor extends the 24h expiry.
    const persistKey = [queue, queue.length, index, reviewed,
      correct, state.mode, practiceKind, state.activeDeck,
      deck.id || "", deckListEpoch, queue[index] || null];
    if (memoKeyHit(lastPersistKey, persistKey)) return;
    lastPersistKey = persistKey;
    // v3.8.5: queue ids are cached per queue identity (a
    // grade used to re-map 20,000 ids, rebuild a 20,000-entry
    // deck Set, and stringify the record twice — per tap).
    // The write itself coalesces to idle like save(), with
    // a synchronous pagehide flush.
    if (!queueIdsCache || queueIdsCache.queue !== queue ||
        queueIdsCache.length !== queue.length ||
        queueIdsCache.epoch !== deckListEpoch) {
      queueIdsCache = { queue, length: queue.length,
        epoch: deckListEpoch,
        ids: queue.map((c) => cardId(c)) };
    }
    const session = makePersistedSession({
      deckId: deck.id, deckName: deck.name, mode: state.mode,
      practiceKind, queueIds: queueIdsCache.ids,
      index, reviewed, correct, exam: !!exam });
    if (!session) {
      if (lastPersistedCore !== null) clearPersistedSession();
      return;
    }
    // A queue that no longer belongs to the active deck (e.g.
    // state replaced by another tab's sync) must not be saved
    // against this deck.  Validated once per queue identity,
    // not per grade.
    if (!queueIdsCache.validatedFor ||
        queueIdsCache.validatedFor !== state.cards) {
      const deckIds = new Set(state.cards.map((c) => cardId(c)));
      queueIdsCache.valid =
        session.queueIds.every((id) => deckIds.has(id));
      queueIdsCache.validatedFor = state.cards;
    }
    if (!queueIdsCache.valid) {
      clearPersistedSession();
      return;
    }
    // Compare without savedAt: re-renders that change nothing
    // (language/theme) neither rewrite storage nor extend the
    // 24h expiry — it runs from the last real progress change.
    const core = [session.deckId, session.mode,
      session.practiceKind, session.index, session.reviewed,
      session.correct, queueIdsCache.ids];
    const sameCore = (other) => !!other &&
      core.every((value, i) => value === other[i]);
    if (sameCore(lastPersistedCore)) return;
    try {
      localStorage.setItem(SESSION_KEY, JSON.stringify(session));
      lastPersistedCore = core;
    } catch (e) { /* full/blocked: degrade to no resume */ }
  }
  function restoreSession() {
    if (typeof remoteAssessmentLock !== "undefined" &&
        remoteAssessmentLock &&
        remoteAssessmentLock.expiresAt > Date.now()) return false;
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
    setHidden($("exam-bar"), true);
    setHidden($("learn-bar"), true);
    setHidden($("typed-bar"), true);
    setHidden($("test-bar"), true);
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
    mcCurrent = null; mcAnswered = false; mcAnsweredIndex = null; mcFeedback = "";
    // v3.10.13: seed the persist memo with the restored core,
    // so the boot render does not rewrite savedAt=now and
    // slide the 24h expiry forward on every open.  Only real
    // progress changes extend it now.
    queueIdsCache = { queue, length: queue.length,
      epoch: deckListEpoch, ids: restored.queueIds,
      validatedFor: state.cards, valid: true };
    lastPersistedCore = [restored.deckId, restored.mode,
      restored.practiceKind, restored.index, restored.reviewed,
      restored.correct, restored.queueIds];
    render();
    toast(t("sessionRestored",
            { i: index + 1, n: queue.length }));
    return true;
  }
  /* Unified assessment lock: while an exam, test, or typed
     session runs, every answer-revealing surface gates on
     assessmentLock() — search, card browser, and the More rows
     for edit / export / backup / share / print (disabled in
     the menu, and each handler re-checks so no path around
     the disabled row can leak answers).  render() refreshes
     on lock-state change, so starting, finishing, timing
     out, or leaving for another mode locks/unlocks itself. */
  const ASSESSMENT_LOCKED_ROWS = ["add", "browser", "edit-card",
    "export", "export-csv", "export-anki",
    "backup-export", "share-open",
    "print-export", "quizlet-open", "new-deck", "rename-deck",
    "delete-deck", "split-open", "folders-open",
    "sample"];
  const ASSESSMENT_KEY = "cardmark.assessment.v1";
  const tabId = Math.random().toString(36).slice(2) + "-" +
    Date.now().toString(36);
  // v3.10.25: each tab publishes under its own key, so two
  // simultaneous assessments cannot overwrite each other
  // and one finishing cannot unlock the other.  The legacy
  // single slot is still read (old-version tabs).
  const OWN_ASSESSMENT_KEY = ASSESSMENT_KEY + "." + tabId;
  let remoteAssessmentLock = null;
  let publishedLockKind = null;
  let lockHeartbeat = null;
  function readRemoteAssessmentLock() {
    const records = [];
    try {
      for (let i = 0; i < localStorage.length; i++) {
        const key = localStorage.key(i);
        if (key === ASSESSMENT_KEY ||
            (key && key.startsWith(ASSESSMENT_KEY + "."))) {
          records.push(localStorage.getItem(key));
        }
      }
    } catch (e) { /* blocked storage: local lock only */ }
    return pickRemoteAssessmentLock(records, Date.now(), tabId);
  }
  remoteAssessmentLock = readRemoteAssessmentLock();
  function localAssessmentLock() {
    return assessmentLock({
      exam,
      test: test && practiceKind === "test" ? test : null,
      typed: typed && TYPED_MODES.includes(practiceKind)
        ? typed : null,
      learn: practiceKind === "learn" && learn && !learn.done
        ? learn : null,
      // v3.10.25: the MC lock spans the whole session,
      // feedback pause included — dropping it once answered
      // let another tab read answers mid-round.
      mc: practiceKind === "mc" && mcCurrent
        ? mcCurrent : null });
  }
  function currentAssessmentLock() {
    const local = localAssessmentLock();
    if (local.locked) return local;
    if (remoteAssessmentLock &&
        remoteAssessmentLock.expiresAt > Date.now()) {
      return { locked: true, kind: remoteAssessmentLock.kind,
               showAnswers: false, remote: true };
    }
    remoteAssessmentLock = null;
    return local;
  }
  // Publish/heartbeat this tab's lock; called from
  // refreshExamLock (every render) and a 5s heartbeat.
  function publishAssessmentLock() {
    const kind = localAssessmentLock().kind;
    if (kind === publishedLockKind && !kind) return;
    publishedLockKind = kind;
    try {
      if (kind) {
        localStorage.setItem(OWN_ASSESSMENT_KEY, JSON.stringify(
          makeAssessmentLockRecord(kind, tabId)));
      } else {
        localStorage.removeItem(OWN_ASSESSMENT_KEY);
      }
    } catch (e) { /* blocked storage: local lock only */ }
    if (kind && !lockHeartbeat) {
      lockHeartbeat = setInterval(() => {
        if (localAssessmentLock().locked) {
          publishedLockKind = null;  // force re-publish
          publishAssessmentLock();
        } else {
          clearInterval(lockHeartbeat);
          lockHeartbeat = null;
          publishAssessmentLock();
        }
      }, 5000);
    }
    if (!kind && lockHeartbeat) {
      clearInterval(lockHeartbeat);
      lockHeartbeat = null;
    }
  }
  window.addEventListener("pagehide", () => {
    if (!publishedLockKind) return;
    try {
      localStorage.removeItem(OWN_ASSESSMENT_KEY);
    } catch (e) { /* expiry bounds it */ }
  });
  // Handler guard: true (and a lock toast) when the action
  // must not run during an assessment.
  function assessmentBlocked() {
    if (!currentAssessmentLock().locked) return false;
    toast(t("examLocked"));
    return true;
  }
  // v3.10.14: a REMOTE lock (another tab's assessment) must
  // also block this tab's main study flow — reveal/next/hint,
  // mode entry, deck switching, edit save — not just the
  // More rows, or answers can be read here mid-exam there.
  function remoteAssessmentBlocked() {
    // v3.10.25: check the remote record directly — going
    // through currentAssessmentLock() masked the remote lock
    // whenever this tab held a local one (MC/typed/test
    // answering), so the guard could never fire there.
    if (!remoteAssessmentLock ||
        remoteAssessmentLock.expiresAt <= Date.now()) {
      remoteAssessmentLock = null;
      return false;
    }
    toast(t("examLocked"));
    return true;
  }
  // v3.9.1: Match/Blocks/Sprint show answers, so they cannot
  // open during an assessment or a Learn/MC round (peeking,
  // then returning to answer; a pending MC commit also used
  // to be cancelled by the game's bumpSession and stick).
  function gameEntryBlocked() {
    if (currentAssessmentLock().remote) {
      toast(t("examLocked")); return true;
    }
    const kind = gameEntryBlockedKind({
      exam,
      test: test && practiceKind === "test" ? test : null,
      typed: typed && TYPED_MODES.includes(practiceKind)
        ? typed : null,
      learn: practiceKind === "learn" ? learn : null,
      mc: practiceKind === "mc" && mcCurrent ? mcCurrent : null,
    });
    if (!kind) return false;
    toast(t("gameLocked"));
    return true;
  }
  // Empty state: with no current card (empty deck / scope, or
  // a finished queue) edit/delete have nothing to act on, so
  // the rows disable and the sheet explains why instead of
  // silently doing nothing on tap.
  function syncMoreCardRows(locked) {
    const empty = !current();
    for (const id of ["edit-card", "delete-card"]) {
      const el = $(id);
      setDisabled(el, locked || empty);
      setAttr(el, "aria-disabled", String(locked || empty));
    }
    const note = $("more-no-card");
    if (note) {
      setHidden(note, !empty);
      setText(note, t("moreNoCard"));
    }
  }
  let lastLockRowsKey = null;
  function syncAssessmentLockRows(locked) {
    // Runs on every render via refreshExamLock: label
    // querySelectors + aria writes only when the lock,
    // empty-card or language state actually changes.
    const key = locked + "|" + !current() + "|" + state.lang;
    if (key === lastLockRowsKey) return;
    lastLockRowsKey = key;
    for (const id of ASSESSMENT_LOCKED_ROWS) {
      const el = $(id);
      el.disabled = locked;
      el.setAttribute("aria-disabled", String(locked));
    }
    syncMoreCardRows(locked);
    // File imports are <label>s for file inputs: no disabled
    // attribute, so dim them, drop them from Tab order, and
    // let the change handlers refuse while locked (v3.10.13:
    // every import entry, not just backup).
    for (const id of ["backup-file", "import-file",
                      "import-csv-file", "share-file",
                      "quizlet-file", "camera-file",
                      "album-file"]) {
      const label = document.querySelector(
        'label[for="' + id + '"]');
      if (label) {
        label.classList.toggle("row-locked", locked);
        label.setAttribute("aria-disabled", String(locked));
        label.tabIndex = locked ? -1 : 0;
      }
    }
  }
  let lastExamLocked = false;
  let remoteLockExpiryTimer = null;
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
    publishAssessmentLock();
    // v3.10.18:: a remote lock must lift itself at TTL
    // expiry — without a timer the rows stayed disabled
    // until the next tap/render after the other tab died.
    if (remoteLockExpiryTimer) {
      clearTimeout(remoteLockExpiryTimer);
      remoteLockExpiryTimer = null;
    }
    if (remoteAssessmentLock &&
        remoteAssessmentLock.expiresAt > Date.now()) {
      remoteLockExpiryTimer = setTimeout(() => {
        remoteLockExpiryTimer = null;
        refreshExamLock();
        render();
      }, remoteAssessmentLock.expiresAt - Date.now() + 50);
    }
    const locked = currentAssessmentLock().locked;
    syncAssessmentLockRows(locked);
    if (locked === lastExamLocked) {
      // Keep a visible lock notice in the current language.
      if (locked) document.querySelectorAll(".exam-locked")
        .forEach((el) => { setText(el, t("examLocked")); });
      return;
    }
    lastExamLocked = locked;
    if (locked) {
      // Purge anything already on screen that shows answers.
      if (currentAssessmentLock().remote) {
        // v3.10.17: purge revealed answers (the card face is
        // #card, there is no #answer), close answer-showing
        // games and the edit sheet with its filled answer.
        revealed = false; hintShown = false;
        for (const id of ["match-page", "blocks-page",
                          "sprint-page"]) {
          const page = $(id); if (page) page.hidden = true;
        }
        if (!$("sheet").hidden && editingCard) closeSheet();
        // v3.10.20: finished-exam missed list, test report
        // and answered MC feedback also carry answers.
        hideSheet("test-report-sheet");
        const review = $("test-review");
        if (review) review.innerHTML = "";
        mcFeedback = "";
        render();
      }
      // Quick search is search: an open palette closes with
      // the lock instead of staying runnable over the exam.
      if (!$("palette-sheet").hidden) hideSheet("palette-sheet");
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
  const I18N_ARIA_NODES =
    document.querySelectorAll("[data-i18n-aria]");
  const SCOPE_NODES = document.querySelectorAll(".mode.scope");
  const GRADE_NODES = document.querySelectorAll(".grade");
  const MODE_TILE_NODES = document.querySelectorAll(".mode-tile");
  const MAIN_NODE = document.querySelector("main");
  const BAR_NODE = document.querySelector(".bar");
  // Memo keys are compared element-wise with ===, so photo
  // data-URI strings compare by reference, never by copying
  // or hashing megabytes of base64.
  function memoKeyHit(last, next) {
    return !!last && last.length === next.length &&
      next.every((value, i) => value === last[i]);
  }
  /* Directional mode switch: render() is the single update
     point, so a practice-kind or scope change is detected
     here once and the main column micro-slides in from the
     side the mode order travels towards, fading in.
     Interruptible: a switch mid-slide retargets from the
     transform/opacity reached (modeSlideKeyframes), never
     queues and never snaps.  Transform/opacity only; the
     card itself stays inert on tap as before. */
  let lastRenderedKind = null, lastRenderedScope = null;
  let modeSlideAnim = null;
  function slideForModeChange() {
    const kind = practiceKind, scope = cleanScope(state.mode);
    const prevKind = lastRenderedKind, prevScope = lastRenderedScope;
    lastRenderedKind = kind;
    lastRenderedScope = scope;
    if (prevKind === null) return;  // boot: page-slide covers it
    const direction = kind !== prevKind
      ? modeSlideDirection(PRACTICE_MODE_ORDER, prevKind, kind)
      : modeSlideDirection(PRACTICE_SCOPES, prevScope, scope);
    // v3.10.477: a mode/scope switch inside the reveal
    // morph cancels it (see start()); the morph targets
    // the persistent #card, not the card it started on.
    if (direction) cancelRevealAnims();
    if (!direction || !MAIN_NODE ||
        typeof MAIN_NODE.animate !== "function" ||
        prefersReducedMotion()) return;
    let currentX = null, currentOpacity = 1;
    if (modeSlideAnim || cardAdvanceAnim) {
      const style = getComputedStyle(MAIN_NODE);
      const matrix = style.transform && style.transform !== "none"
        ? new DOMMatrixReadOnly(style.transform) : null;
      currentX = matrix ? matrix.m41 : 0;
      currentOpacity = parseFloat(style.opacity);
      if (modeSlideAnim) {
        modeSlideAnim.cancel();
        modeSlideAnim = null;
      }
      // v3.10.453: main has one animation owner.  A mode
      // switch during the 420ms card entrance (or 200ms
      // exit) used to stack a second WAAPI animation on
      // the same transform/opacity: the older one kept
      // running underneath, its done cleared will-change
      // mid-slide, and the two springs fought.  Cancelling
      // the advance settles it through its own oncancel
      // (an exit commit still runs its token/kind guards,
      // so a grade switched away from never lands); loop
      // because that commit can start an entrance.
      while (cardAdvanceAnim) {
        const advance = cardAdvanceAnim;
        advance.cancel();
        if (cardAdvanceAnim === advance) cardAdvanceAnim = null;
      }
    }
    const frames = modeSlideKeyframes(
      direction, currentX, currentOpacity);
    if (!frames) return;
    MAIN_NODE.style.willChange = "transform, opacity";
    const anim = MAIN_NODE.animate(frames,
      { duration: 420, easing: "cubic-bezier(.22,1.15,.36,1)" });
    modeSlideAnim = anim;
    const done = () => {
      if (modeSlideAnim !== anim) return;
      modeSlideAnim = null;
      MAIN_NODE.style.willChange = "";
    };
    anim.onfinish = done;
    anim.oncancel = done;
  }
  // v3.10.109 card advance: next question/card pushes in
  // from the right with a spring settle (420ms); the
  // answered screen exits left (200ms) before commit.
  // Interruptible: a new advance cancels the old one.
  let cardAdvanceAnim = null;
  let revealAnims = [];
  function cancelRevealAnims() {
    for (const anim of revealAnims) {
      try { anim.cancel(); } catch (err) { /* done */ }
    }
    revealAnims = [];
  }
  let gradeAdvanceBusy = false;  // v3.10.111 exit in flight
  function animateNextCardIn(direction) {
    cancelRevealAnims();
    const plan = cardAdvancePlan(prefersReducedMotion());
    if (!plan.enterMs || !MAIN_NODE ||
        typeof MAIN_NODE.animate !== "function") return;
    // v3.10.453: one owner for main (see slideForModeChange)
    // — grading inside a mode slide cancels the slide
    // instead of stacking the entrance on top of it.
    if (modeSlideAnim) {
      modeSlideAnim.cancel();
      modeSlideAnim = null;
    }
    if (cardAdvanceAnim) cardAdvanceAnim.cancel();
    // v3.10.384: direction -1 enters from the left (undo
    // travels back the way the grade went); default +1.
    const fromX = direction === -1 ? -28 : 28;
    MAIN_NODE.style.willChange = "transform, opacity";
    const anim = MAIN_NODE.animate([
      { transform: "translate3d(" + fromX + "px,0,0) scale(.99)",
        opacity: 0 },
      { transform: "translate3d(0,0,0) scale(1)",
        opacity: 1 },
    ], { duration: plan.enterMs,
         easing: "cubic-bezier(.22,1.15,.36,1)" });
    cardAdvanceAnim = anim;
    const done = () => {
      if (cardAdvanceAnim !== anim) return;
      cardAdvanceAnim = null;
      MAIN_NODE.style.willChange = "";
    };
    anim.onfinish = done; anim.oncancel = done;
  }
  function transitionAdvance(commit) {
    cancelRevealAnims();
    const plan = cardAdvancePlan(prefersReducedMotion());
    if (!plan.exitMs || !MAIN_NODE ||
        typeof MAIN_NODE.animate !== "function") {
      commit(); return;
    }
    if (modeSlideAnim) {
      modeSlideAnim.cancel();
      modeSlideAnim = null;
    }
    if (cardAdvanceAnim) cardAdvanceAnim.cancel();
    MAIN_NODE.style.willChange = "transform, opacity";
    const anim = MAIN_NODE.animate([
      { transform: "translate3d(0,0,0) scale(1)",
        opacity: 1 },
      { transform: "translate3d(-20px,0,0) scale(.995)",
        opacity: 0 },
    ], { duration: plan.exitMs,
         easing: "cubic-bezier(.4,0,1,1)" });
    cardAdvanceAnim = anim;
    let committed = false;
    const finish = () => {
      if (committed) return; committed = true;
      if (cardAdvanceAnim === anim) cardAdvanceAnim = null;
      MAIN_NODE.style.willChange = "";
      commit();
    };
    anim.onfinish = finish;
    anim.oncancel = finish;
  }
  // iOS segmented control: one sliding capsule indicator,
  // retargetable mid-flight (transition re-aims, never queues).
  // v3.10.51 root-cause fix: render() used to reset scope
  // chip labels to the plain i18n text, syncSegIndicator
  // measured THAT narrower/wrapped-differently layout, then
  // the aggregate refresh restored the count labels
  // ("到期（6）") and re-wrapped the chips — leaving the
  // capsule on the wrong row/size (real-device video).
  // Now: chip labels are owned by refreshModeSheet alone,
  // the capsule is placed from the target button's exact
  // offsetLeft/Top/Width/Height (multi-row wrap included),
  // every relabel/font/resize re-measures, opening snaps
  // (no flying pill during the sheet entrance), and an
  // unmeasurable target hides the capsule and falls back
  // to the button's own accent background — always aligned.
  let segNavs = null;  // static shell: query once, not per render
  function syncSegIndicator(snap) {
    if (!segNavs) segNavs = document.querySelectorAll(".modes");
    segNavs.forEach((nav) => {
      let ind = nav._segInd;
      if (!ind) {
        ind = nav.querySelector(".seg-indicator") ||
          document.createElement("span");
        ind.className = "seg-indicator";
        ind.setAttribute("aria-hidden", "true");
        if (!ind.parentNode) nav.prepend(ind);
        nav._segInd = ind;
      }
      const on = nav.querySelector(".mode.scope.on");
      const host = nav.closest('[id$="-sheet"], #sheet');
      const visible = !host || (!host.hidden &&
        !host.classList.contains("closing"));
      if (!visible || !on || !on.offsetWidth ||
          !on.offsetHeight) {
        // Unmeasurable: never show a guessed capsule.
        if (ind.style.opacity !== "0") ind.style.opacity = "0";
        nav.classList.add("seg-fallback");
        return;
      }
      nav.classList.remove("seg-fallback");
      const place = () => {
        // Base capsule is 72x48 (CSS); scale to the target's
        // exact offset size so motion stays transform-only.
        // Guarded: sync runs per render + aggregate frame,
        // usually re-placing the capsule where it already is.
        const transform = "translate3d(" +
          on.offsetLeft + "px," + on.offsetTop + "px,0)" +
          " scale(" + (on.offsetWidth / 72) + "," +
          (on.offsetHeight / 48) + ")";
        if (ind._segTransform !== transform) {
          ind._segTransform = transform;
          ind.style.transform = transform;
        }
        if (ind.style.opacity !== "1") ind.style.opacity = "1";
      };
      if (snap) {
        ind.classList.add("seg-noanim");
        place();
        // Flush so the snap lands before transitions return.
        void ind.offsetWidth;
        ind.classList.remove("seg-noanim");
      } else {
        place();
      }
    });
  }
  let segResizeQueued = false;
  const queueSegSync = () => {
    if (segResizeQueued) return;
    segResizeQueued = true;
    requestAnimationFrame(() => {
      segResizeQueued = false;
      syncSegIndicator(true);
    });
  };
  window.addEventListener("resize", queueSegSync);
  window.addEventListener("orientationchange", queueSegSync);
  let revealViewportWidth = window.innerWidth;
  const cancelRevealOnWidthChange = () => {
    if (window.innerWidth === revealViewportWidth) return;
    revealViewportWidth = window.innerWidth;
    cancelRevealAnims();  // v3.10.477: old-width morph
  };
  window.addEventListener("resize",
    cancelRevealOnWidthChange);
  window.addEventListener("orientationchange",
    cancelRevealOnWidthChange);
  if (window.visualViewport)
    window.visualViewport.addEventListener(
      "resize", queueSegSync);
  // Webfont swap changes chip widths after first paint.
  if (document.fonts && document.fonts.ready)
    document.fonts.ready.then(() => syncSegIndicator(true));
  let lastCardHtmlKey = null;
  // v3.8.5 frame budget: the aggregate surfaces (dashboard
  // metrics, plan/today cards, scope counts, stats page)
  // each scan the deck; running them inside the grade tap
  // delayed the next card's paint.  They now refresh one
  // animation frame later, coalesced — rapid grading pays
  // one aggregate pass per frame at most, and the card
  // itself paints first.  A pending full refresh is never
  // downgraded to chrome-only by a language/theme toggle
  // landing in the same frame.  Sheets that show counts
  // (mode/stats/deck) still refresh synchronously on open.
  const aggregateScheduler = createFrameScheduler();
  let aggregateChromeOnly = true;
  function scheduleAggregateRefresh(chromeOnly) {
    aggregateChromeOnly = aggregateChromeOnly && !!chromeOnly;
    aggregateScheduler.schedule(() => {
      const chrome = aggregateChromeOnly;
      aggregateChromeOnly = true;
      const cleanedPlan = chrome ? null
        : cleanStudyPlan(state.studyPlan);
      const agg = chrome ? null
        : aggregateCounts(state.cards, state.stats,
                          new Date(),
                          cleanedPlan
                            ? cleanedPlan.target_date : "");
      dashboard(chrome, agg);
      if (!$("stats-page").hidden) renderStats();
      refreshModeSheet(chrome, agg);
    });
  }
  // v3.10.401: first-run guide (sample deck only, no
  // records yet); dismissing it is remembered on this
  // device, outside the synced state/backup.
  let firstRunDismissed = false;
  try {
    firstRunDismissed =
      localStorage.getItem("cardmark.firstRun.v1") === "done";
  } catch (e) { /* blocked storage: guide may reappear */ }
  function renderFirstRun() {
    setHidden($("first-run"),
      firstRunDismissed || !isFirstRunSample(state));
  }
  function render(opts) {
    // chromeOnly: language/theme switch.  Counts, deck list,
    // card HTML and the save serialisation are memoised on
    // this path; every visible label still re-translates.
    const chromeOnly = !!(opts && opts.chromeOnly);
    scheduleAggregateRefresh(chromeOnly);
    refreshRecoveryNotice();
    renderFirstRun();
    I18N_NODES.forEach((el) => {
      // Scope chips carry count labels owned by
      // refreshModeSheet; resetting them here shrank and
      // re-wrapped the row mid-render (v3.10.51).
      if (el.classList && el.classList.contains("scope"))
        return;
      setText(el, t(el.dataset.i18n));
    });
    I18N_ARIA_NODES.forEach((el) => {
      const label = t(el.dataset.i18nAria);
      if (el.getAttribute("aria-label") !== label) {
        el.setAttribute("aria-label", label);
      }
    });
    const docLang = state.lang === "en" ? "en" : "zh-Hant";
    if (document.documentElement.lang !== docLang) {
      document.documentElement.lang = docLang;
    }
    const searchPh = t("search");
    if ($("search").placeholder !== searchPh) {
      setPlaceholder($("search"), searchPh);
    }
    SCOPE_NODES.forEach((b) => {
      const on = b.dataset.mode === state.mode;
      b.classList.toggle("on", on);
      setAttr(b, "aria-pressed", String(on));
      if (on) setAttr(b, "aria-current", "true");
      else if (b.hasAttribute("aria-current")) {
        b.removeAttribute("aria-current");
      }
    });
    syncSegIndicator();
    $("shuffle").classList.toggle("on", !!state.shuffle);
    setAttr($("shuffle"), "aria-checked",
            String(!!state.shuffle));
    setText($("lang"), state.lang === "zh" ? "English" : "繁體中文");
    // v3.10.27: theme/star/next are inline SVG, not text
    // glyphs (☀/☾/★/☆/→ rendered inconsistently per font).
    // v3.10.55 theme morph (react-toggle-dark-mode
    // principle): sun + moon live in one persistent stack
    // and crossfade/rotate via CSS on aria-pressed; only
    // the label text updates, nodes never rebuild.
    const themeBtn = $("theme");
    if (!themeBtn.querySelector(".theme-morph")) {
      themeBtn.innerHTML =
        '<span class="theme-morph" aria-hidden="true">' +
        svgIcon("sun", "btn-icon theme-sun") +
        svgIcon("moon", "btn-icon theme-moon") +
        '</span> <span class="theme-label"></span>';
    }
    if (!themeBtn._label) {
      themeBtn._label = themeBtn.querySelector(".theme-label");
    }
    setText(themeBtn._label,
      themeInfo(state.theme)[state.lang === "en" ? "en" : "zh"]);
    setAttr(themeBtn, "aria-pressed",
            String(themeInfo(state.theme).dark));
    const card = current();
    const finished = !card && queue.length > 0;
    setHidden($("empty"), !!card || finished);
    const emptySpec = emptyStateSpec(
      emptyKindForScope(state.mode, state.cards.length));
    setIcon($("empty-icon"), emptySpec.icon);
    setText($("empty-title"), t(emptySpec.titleKey));
    setText($("empty-hint"),
            emptySpec.hintKey ? t(emptySpec.hintKey) : "");
    setHidden($("empty-hint"), !emptySpec.hintKey);
    refreshHapticsRow();
    setHidden($("done"), !finished);
    setHidden($("card-wrap"), !card);
    // v3.7.4 minimal: grades appear only after the answer is
    // shown; before that the row takes no space at all.
    setHidden($("grades"), !card || !revealed);
    setHidden($("reveal"), !card || revealed);
    setHidden($("hint-next"), !card);
    setDisabled($("hint"), !card || revealed || hintShown);
    if (finished) {
      setText($("done-text"),
        `${t("done")} ${correct}/${reviewed} · ` +
        (reviewed ? Math.round(100 * correct / reviewed) : 0) + "%");
    }
    if (card) {
      const rec = state.stats[cardId(card)] || {};
      const starred = recordFavorite(rec);
      setStarIcon($("star"), starred);
      $("star").classList.toggle("on", starred);
      setAttr($("star"), "aria-checked", String(starred));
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
        ? `<div><span class="typed-chip">${svgIcon(
            practiceKind === "spell" ? "speaker"
            : practiceKind === "dictation" ? "headphones"
            : "pencil", "chip-icon")}${t(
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
      // Card HTML memo: theme switches (and any render where
      // nothing on the card changed) must not rebuild the
      // card DOM — a photo card would re-create its <img>
      // from a megabyte data-URI and re-decode it.  The key
      // holds references, so comparison is O(1) per field.
      const cardHtmlKey = [card, card.q, card.a, card.hint || "",
        card.tags.join(" "), revealed, hintShown, state.lang,
        practiceKind, learnQ ? learnQ.level : -1,
        learnQ ? !!learnQ.reverse : false,
        learnQ ? learnQ.prompt : "",
        typed && practiceKind === "dictation" ? typed.prompt : "",
        pips, typedChip, dictationFirst, testChip, isLeech(rec)];
      if (!memoKeyHit(lastCardHtmlKey, cardHtmlKey)) {
        lastCardHtmlKey = cardHtmlKey;
        const promptText = learnQ ? learnQ.prompt
          : typed && practiceKind === "dictation"
            ? typed.prompt : card.q;
        const qTier = cardTextTier(promptText, "question").className;
        const hintText = hintShown && !revealed
          ? hintFor(card, state.lang,
                    !!(learnQ && learnQ.reverse)) : "";
        // v3.10.25: dictation's expected side depends on the
        // plan kind — a "question" plan shows the answer as
        // the prompt and expects the question, so tags must
        // be filtered against q there, not a.
        const shownTags = revealed ? card.tags
          : visibleTags(card,
              learnQ && learnQ.reverse ? card.q
              : typed && practiceKind === "dictation" &&
                typed.plan && typed.plan.kind === "question"
                ? card.q : card.a);
        const hintTier = hintText
          ? cardTextTier(hintText, "hint").className : "";
        const answerText = learnQ && learnQ.reverse
          ? card.q : card.a;
        const aTier = revealed
          ? cardTextTier(answerText, "answer").className : "";
        $("card").innerHTML =
        `<div class="label">${learnQ && learnQ.reverse
          ? t("learnReverse") : t("question")}</div>` +
        `<div class="q${qTier ? " " + qTier : ""}" dir="auto">${
          revealed ? renderRich(promptText)
            : occlusionHtml(renderRich(promptText),
                            parseOcclusions(promptText))}</div>` +
        pips + typedChip + dictationFirst + testChip +
        (shownTags.length
          ? `<div class="tags">${shownTags.map((x) => "#" + esc(x.toUpperCase())).join("  ")}</div>` : "") +
        (isLeech(rec) ? `<div><span class="leech">${t("leechBadge")}</span></div>` : "") +
        (hintShown && !revealed
          ? `<div class="label answer-label">${t("hint")}</div>` +
            `<div class="hint-text${
              hintTier ? " " + hintTier : ""}" dir="auto">${
              renderRich(hintText)}</div>` : "") +
        (revealed
          ? `<div class="label answer-label">${t("answer")}</div>` +
            `<div class="a${aTier ? " " + aTier : ""}" dir="auto">${
              renderRich(answerText)}</div>` : "");
      }
      GRADE_NODES.forEach((b, i) => {
        // v3.10.412: say when the card comes back for each
        // grade, before picking — no guessing what 記得 does.
        // Normal practice only: Learn schedules at mastery and
        // exams should not coach the answer.
        if (revealed && practiceKind === "normal" && !exam) {
          const when = nextReviewLabel(previewInterval(
            rec, i + 1, state.schedulerAlgorithm,
            state.fsrsRetention, state.fsrsScale), state.lang);
          const html = esc(t("grades")[i]) +
            `<span class="grade-when">${esc(when)}</span>`;
          if (b.innerHTML !== html) b.innerHTML = html;
          setAttr(b, "aria-label",
            t("grades")[i] + "，" + t("gradeWhen", { when }));
        } else {
          setText(b, t("grades")[i]);
          b.removeAttribute("aria-label");
        }
        b.disabled = !revealed;
      });
    }
    const total = queue.length;
    let progressFrac = 0;
    if (practiceKind === "learn" && learn) {
      progressFrac = learn.progress;
      setText($("progress"),
        learn.masteredCount + " / " + learn.total);
      const rep = learn.report();
      setText($("session-acc"), rep.attempts
        ? Math.round(100 * rep.accuracy) + "%" : "");
      setHidden($("learn-bar"), false);
      setText($("learn-bar-text"), t("learnBar",
        { m: learn.masteredCount, n: learn.total }));
    } else if (test && practiceKind === "test") {
      progressFrac = test.progress;
      const at = Math.min(
        test.answered + (testBusy ? 0 : 1), test.total);
      setText($("progress"),
        Math.max(1, at) + " / " + test.total);
      setText($("session-acc"), test.answered
        ? Math.round(100 * test.correctCount / test.answered) + "%"
        : "");
      setHidden($("test-bar"), false);
      setText($("test-bar"), t("testBar", {
        i: Math.max(1, at), n: test.total, c: test.correctCount }));
    } else if (typed && TYPED_MODES.includes(practiceKind)) {
      progressFrac = typed.progress;
      setText($("progress"),
        typed.completed + " / " + typed.total);
      const rep2 = typed.report();
      setText($("session-acc"), rep2.attempts
        ? Math.round(100 * rep2.accuracy) + "%" : "");
      setHidden($("typed-bar"), false);
      setText($("typed-bar"), t(
        practiceKind === "spell" ? "spellBar"
        : practiceKind === "dictation" ? "dictationBar"
        : "writeBar",
        { m: typed.completed, n: typed.total }));
    } else if (practiceKind === "mc" && card) {
      progressFrac = total ? Math.min(index, total) / total : 0;
      setText($("progress"),
        t("progress", { i: Math.min(index + 1, total), n: total }));
      setText($("session-acc"),
        reviewed ? Math.round(100 * correct / reviewed) + "%" : "");
      setHidden($("mc-bar"), false);
      setText($("mc-bar-text"), t("mcBar",
        { i: Math.min(index + 1, total), n: total, c: correct }));
    } else {
      progressFrac = total ? Math.min(index, total) / total : 0;
      setText($("progress"), total
        ? t("progress", { i: Math.min(index + 1, total), n: total }) : "");
      setText($("session-acc"),
        reviewed ? Math.round(100 * correct / reviewed) + "%" : "");
    }
    if (practiceKind !== "mc" || !card) setHidden($("mc-bar"), true);
    renderDecks();
    renderMc();
    $("mc-mode").classList.toggle("on", practiceKind === "mc");
    $("exam-mode").classList.toggle("on", practiceKind === "exam");
    $("learn-mode").classList.toggle("on", practiceKind === "learn");
    MODE_TILE_NODES.forEach((b) => {
      const on = b.classList.contains("on");
      setAttr(b, "aria-pressed", String(on));
      if (on) setAttr(b, "aria-current", "true");
      else if (b.hasAttribute("aria-current")) {
        b.removeAttribute("aria-current");
      }
    });
    progressFrac = Math.min(1, Math.max(0, progressFrac || 0));
    const barTransform = "scaleX(" + progressFrac + ")";
    if ($("bar-fill").style.transform !== barTransform) {
      $("bar-fill").style.transform = barTransform;
    }
    setAttr(BAR_NODE, "aria-valuenow",
            String(Math.round(100 * progressFrac)));
    renderTyped();
    // v3.9.1: typed modes join learn/test — hint/next/
    // speak-answer are disabled, not merely hidden, so the
    // keyboard (H/N) cannot trigger them behind the panel.
    // Dictation keeps its own typed-hint button (H routes
    // there), which is the designed hint path.
    const answerPathLocked = practiceKind === "learn" ||
      practiceKind === "test" ||
      (typed && TYPED_MODES.includes(practiceKind));
    if (answerPathLocked) {
      setDisabled($("hint"), true);
      setDisabled($("next"), true);
    } else {
      setDisabled($("next"), !card);
    }
    setDisabled($("speak-q"), !card);
    setDisabled($("star"), !card);
    setDisabled($("speak-a"), !card || !revealed ||
      (answerPathLocked && practiceKind !== "learn"));
    if (practiceKind === "mc" || practiceKind === "exam" ||
        (practiceKind !== "normal" && mcCurrent)) {
      // MC/exam answer through options: Show-answer is a
      // dead button there (revealAnswer refuses), so it
      // never renders — even if options failed to build.
      setHidden($("reveal"), true);
      GRADE_NODES.forEach((b) => setDisabled(b, true));
    }
    if (typed && TYPED_MODES.includes(practiceKind)) {
      // Typing is the answer path: no reveal/grade/hint/skip bypass.
      setHidden($("reveal"), true);
      setHidden($("grades"), true);
      setHidden($("hint-next"), true);
    }
    if (test && practiceKind === "test") {
      setHidden($("reveal"), true);
      setHidden($("grades"), true);
      setHidden($("hint-next"), true);
    }
    // v3.7.2 QA (M4): re-apply a finished mode's completion
    // screen on every render (language/theme switches included)
    // instead of letting the empty-queue logic wipe it.
    if (doneScreen && !card) {
      setHidden($("done"), false);
      setHidden($("empty"), true);
      setHidden($("card-wrap"), true);
      setHidden($("grades"), true);
      setHidden($("reveal"), true);
      setHidden($("hint-next"), true);
      setHidden($("mc-options"), true);
      setHidden($("mc-feedback"), true);
      setText($("done-text"),
        currentAssessmentLock().showAnswers
          ? doneScreen.text() : t("examLocked"));
      if ($("done-text").style.whiteSpace !== "pre-line") {
        $("done-text").style.whiteSpace = "pre-line";
      }
      if ($("bar-fill").style.transform !== "scaleX(1)") {
        $("bar-fill").style.transform = "scaleX(1)";
      }
      const again = $("again");
      setText(again, doneScreen.againLabel());
      again.onclick = doneScreen.again;
    }
    persistSession();
    refreshExamLock();
    slideForModeChange();
    save(chromeOnly);
  }
  function grade(g, opts) {
    const card = current();
    if (practiceKind === "test") return;  // test grades itself
    if (!card || !revealed) return;
    if (gradeAdvanceBusy) return;
    // v3.10.111: a direct grade (button/keyboard/learn
    // self-grade) exits like MC -- 200ms slide-out, then
    // commit, then the 420ms spring entrance -- instead of
    // the old card hard-cutting to the new one.  MC and
    // swipe commits pass committed:true (MC already ran
    // its exit; the swiped card already travelled).
    // Guards re-checked at commit: a mode switch or remote
    // lock during the exit cancels the grade, never grades
    // the new session.  Slot lock checked before the exit
    // so a double-tap cannot exit-and-snap-back.
    if (!(opts && opts.committed) &&
        cardAdvancePlan(prefersReducedMotion()).exitMs) {
      if (practiceKind !== "learn" &&
          slotInputLocked(slotSwapLockUntil, Date.now())) {
        return;
      }
      gradeAdvanceBusy = true;
      // v3.10.384: haptic at the tap, like MC — it used to
      // fire after the 200ms exit, detached from the press
      // (and Learn self-grade never fired at all).
      if (!opts || !opts.silentHaptic) haptic(gradeHapticKind(g));
      const token = sessionToken, id = cardId(card);
      if (practiceKind === "learn" && learn) {
        // v3.10.427: the self-grade commits after the 200ms
        // exit; ending Learn inside that window used to drop
        // it (a wrong card never reached the mistake book, a
        // mastering answer never recorded).  exitLearn
        // settles it first, like MC/exam exits do.
        pendingLearnAnswer = { card, ok: g >= 3, token, learn };
      }
      transitionAdvance(() => {
        gradeAdvanceBusy = false;
        const now = current();
        if (token !== sessionToken || !now ||
            cardId(now) !== id || !revealed ||
            remoteAssessmentBlocked()) return;
        grade(g, { ...opts, committed: true,
                   silentHaptic: true });
        focusStudyFlow();
      });
      return;
    }
    if (practiceKind === "learn" && learn) {
      // Self-grade: Good/Easy = knew it, Again/Hard = not yet.
      if (!opts || !opts.silentHaptic) haptic(gradeHapticKind(g));
      commitLearn(g >= 3);
      return;
    }
    // v3.9.1: the grade row just swapped into the reveal
    // slot; ignore the second half of a double-tap, and lock
    // the slot again so it cannot reveal the next card.
    if (slotInputLocked(slotSwapLockUntil, Date.now())) return;
    slotSwapLockUntil = Date.now() + SLOT_SWAP_LOCK_MS;
    if (!opts || !opts.silentHaptic) haptic(gradeHapticKind(g));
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
    scheduleUpdate(rec, g, new Date(),
                   state.schedulerAlgorithm, state.fsrsRetention,
                   state.fsrsScale);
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
    if (practiceKind === "normal" || practiceKind === "exam") {
      announce(t("gradeAnnounce", {
        grade: t("grades")[g - 1],
        when: nextReviewLabel(daysUntilDue(rec), state.lang),
        i: Math.min(index + 1, queue.length),
        n: queue.length }));
    }
    // v3.7.2 QA (M1): feedback belongs to the answered card;
    // clear it so the next question never shows the last result.
    mcCurrent = null; mcAnswered = false; mcAnsweredIndex = null; mcFeedback = "";
    if (exam && index >= queue.length) { finishExam(false); return; }
    render();
    animateNextCardIn();
  }
  function undoGrade() {
    // v3.10.12: no undo inside MC/exam/learn/typed/test
    // (desktop parity) — Ctrl+Z after feedback showed the
    // answer and let an exam miss be re-answered correctly.
    if (practiceKind !== "normal" || exam || mcCurrent) return;
    if (gradeAdvanceBusy) return;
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
    animateNextCardIn(-1);  // v3.10.384: back from the left
    if (!$("grades").hidden && GRADE_NODES[0] &&
        !GRADE_NODES[0].disabled) {
      GRADE_NODES[0].focus({ preventScroll: true });
    }
  }
  $("undo-grade").addEventListener("click", undoGrade);
  let lastStatsDomKey = null;
  function renderStats() {
    const data = statsSummary(state.cards, state.stats, state.daily,
                              state.dailyGoal);
    const statsEmpty = $("stats-empty");
    if (statsEmpty) {
      const spec = emptyStateSpec("stats");
      setHidden(statsEmpty, data.hasHistory);
      setIcon($("stats-empty-icon"), spec.icon);
      setText($("stats-empty-title"), t(spec.titleKey));
      setText($("stats-empty-hint"), t(data.totalCards
        ? spec.hintKey : "statsEmptyNoCardsHint"));
      // v3.10.388: with no history the zero metrics/panels
      // below only add noise; keep today + guidance.
      $("stats-page").classList.toggle("stats-is-empty",
                                       !data.hasHistory);
    }
    const weekdays = state.lang === "en"
      ? t("weekdays").split(" ") : [...t("weekdays")];
    setText($("stats-date"),
      t("statsDate", { month: data.month, day: data.day }));
    setText($("stats-weekday"),
      t("statsWeekday", { weekday: weekdays[data.weekday] || "" }));
    setText($("stats-goal-done"), t("statsGoalDone",
      { today: data.todayReviewed, goal: data.dailyGoal }));
    setText($("stats-goal-sub"), data.goalReached
      ? t("goalReached", { today: data.todayReviewed,
                           goal: data.dailyGoal })
      : t("statsGoalRemaining", { count: data.goalRemaining }));
    rollNumber($("stats-percent"), data.goalPercent + "%");
    const ringWrap = $("stats-ring-wrap");
    if (ringWrap) {
      setAttr(ringWrap, "aria-valuenow",
        String(Math.min(100, data.goalPercent)));
      setAttr(ringWrap, "aria-label", t("ariaStatsGoal",
        { percent: Math.min(100, data.goalPercent) }));
    }
    const ring = $("stats-ring-fill");
    const circumference = 2 * Math.PI * 52;
    const dash = String(circumference);
    if (ring.style.strokeDasharray !== dash) {
      ring.style.strokeDasharray = dash;
    }
    const offset = String(circumference * (1 - data.goalRatio));
    if (ring.style.strokeDashoffset !== offset) {
      ring.style.strokeDashoffset = offset;
    }
    ring.classList.toggle("reached", data.goalReached);
    rollNumber($("s-streak"), data.streakDays + " " + t("days"));
    rollNumber($("s-total-reviewed"), data.totalReviewed);
    rollNumber($("s-acc"), data.accuracyPercent === null
      ? "—" : data.accuracyPercent + "%");
    rollNumber($("s-due"), data.due);
    // v3.8.1 insight strip: last-7-days rhythm + what to do
    // next, plus the raw right/wrong behind the accuracy %.
    const insight = statsInsight(data);
    setText($("stats-insight-main"),
      insight.state === "empty" ? t("statsInsightEmpty")
      : insight.state === "goal-reached"
        ? t("statsInsightGoal", { total: insight.weekTotal })
        : t("statsInsightWeek", { total: insight.weekTotal,
            days: insight.activeDays,
            best: insight.bestDay ? insight.bestDay.reviewed : 0 }));
    setText($("stats-insight-sub"), data.due
      ? t("statsDueHint", { due: data.due })
      : data.unseenCards
        ? t("statsDueClear", { n: data.unseenCards })
        : t("statsAllClear"));
    setText($("s-acc-detail"), (data.right + data.wrong)
      ? t("statsAccuracyDetail",
          { right: data.right, wrong: data.wrong }) : "");
    // Scope/denominator subtitles: accuracy already showed
    // right/wrong; streak/total/due showed bare numbers with
    // no scope (today? all decks? of how many cards?).
    // v3.10.431: say what the streak number means today —
    // counted through yesterday until you review, so a
    // 5-day streak with 0 today is not a contradiction.
    setText($("s-streak-detail"), data.todayReviewed
      ? t("statsStreakDetail", { today: data.todayReviewed })
      : data.streakDays
        ? t("statsStreakKeep")
        : t("statsStreakStart"));
    setText($("s-total-detail"), t("statsTotalDetail",
      { total: data.totalCards }));
    setText($("s-due-detail"), t("statsDueDetail",
      { total: data.totalCards }));
    // Heatmap (84 cells) + week + badges rebuilt on every
    // render while stats was open (theme/lang toggles too).
    // Their inputs are all in this key; text/ring above stay
    // live, the heavy DOM only rebuilds when data changes.
    // v3.10.413: all-zero week/forecast charts explain
    // themselves; today is labelled in words below, not
    // only by colour and a hover tooltip.
    const chartState = statsChartState(data.week, data.forecast);
    setHidden($("stats-week-empty"), !chartState.weekEmpty);
    setHidden($("stats-forecast-empty"),
              !chartState.forecastEmpty);
    const badges = achievementBadges(state.cards, state.stats,
      state.daily, matchBestSeconds(), new Date(),
      { cardAnswers: data.right + data.wrong,
        mastered: data.masteredCards });
    const statsDomKey = [state.lang, data.year, data.month,
      data.day, data.totalReviewed,
      data.heatmap.map((d) => d.reviewed).join(","),
      data.week.map((d) => d.reviewed).join(","),
      (data.forecast || []).map((d) => d.due).join(","),
      badges.map((b) => b.current + (b.unlocked ? "u" : ""))
        .join(",")].join("|");
    if (statsDomKey === lastStatsDomKey) return;
    lastStatsDomKey = statsDomKey;
    const heat = $("heatmap");
    heat.innerHTML = "";
    const heatFrag = document.createDocumentFragment();
    let heatIndex = 0;
    for (const day of data.heatmap) {
      const cell = document.createElement("div");
      cell.style.animationDelay =
        Math.min(heatIndex++, 60) * 4 + "ms";
      cell.className = "heat-cell l" + day.level +
        (day.isToday ? " today" : "");
      cell.title = t("heatCellTitle",
        { date: day.date, n: day.reviewed });
      heatFrag.appendChild(cell);
    }
    heat.appendChild(heatFrag);
    const weekEl = $("stats-week");
    weekEl.innerHTML = "";
    const weekFrag = document.createDocumentFragment();
    const peak = Math.max(1, ...data.week.map((d) => d.reviewed));
    let weekIndex = 0;
    for (const day of data.week) {
      const col = document.createElement("div");
      col.className = "week-col" + (day.isToday ? " today" : "");
      col.title = t("weekDayTitle",
        { date: day.date, n: day.reviewed });
      const pct = Math.round(100 * day.reviewed / peak);
      col.innerHTML = `<span class="week-count">${day.reviewed}</span>` +
        `<div class="week-bar-track"><div class="week-bar" ` +
        `style="--bar-scale:${Math.max(day.reviewed ? 8 : 3, pct) / 100};` +
        `--bar-delay:${weekIndex++ * 30}ms"></div></div>` +
        `<span class="week-day">${esc(day.isToday
          ? t("statsToday") : weekdays[day.weekday] || "")}</span>`;
      weekFrag.appendChild(col);
    }
    weekEl.appendChild(weekFrag);
    const fcEl = $("stats-forecast");
    if (fcEl) {
      fcEl.innerHTML = "";
      const fcFrag = document.createDocumentFragment();
      const fc = data.forecast || [];
      const fcPeak = Math.max(1, ...fc.map((d) => d.due));
      let fcIndex = 0;
      for (const day of fc) {
        const col = document.createElement("div");
        col.className = "week-col" + (day.isToday ? " today" : "");
        col.title = t("forecastDayTitle",
          { date: day.date, n: day.due });
        const pct = Math.round(100 * day.due / fcPeak);
        col.innerHTML = `<span class="week-count">${day.due}</span>` +
          `<div class="week-bar-track"><div class="week-bar forecast-bar" ` +
          `style="--bar-scale:${Math.max(day.due ? 8 : 3, pct) / 100};` +
          `--bar-delay:${fcIndex++ * 25}ms"></div></div>` +
          `<span class="week-day">${esc(day.isToday
            ? t("statsToday") : weekdays[day.weekday] || "")}</span>`;
        fcFrag.appendChild(col);
      }
      fcEl.appendChild(fcFrag);
    }
    renderBadges(badges);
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
  function renderBadges(badges) {
    // v3.6.1 achievement badges: unlocked in colour, locked dim
    // with a progress bar toward the target.
    badges = badges || achievementBadges(state.cards, state.stats,
      state.daily, matchBestSeconds());
    const summary = achievementSummary(badges);
    setText($("badges-count"), t("badgesCount",
      { unlocked: summary.unlocked, total: summary.total }));
    const grid = $("badges-grid");
    grid.innerHTML = "";
    const badgeFrag = document.createDocumentFragment();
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
        `<span class="badge-icon" aria-hidden="true">${svgIcon(BADGE_ICON_NAMES[badge.id] || "star")}</span>` +
        `<span class="badge-name" aria-hidden="true">${esc(t("badge_" + badge.id))}</span>` +
        `<span class="badge-detail" aria-hidden="true">${esc(detail)}</span>` +
        `<span class="badge-bar" aria-hidden="true"><i style="transform:scaleX(` +
        `${Math.min(1, Math.max(0, badge.progress || 0))})">` +
        `</i></span>`;
      badgeFrag.appendChild(cell);
    }
    grid.appendChild(badgeFrag);
  }
  function openStats() {
    cancelPageExit("stats-page");
    renderStats();
    setHidden($("stats-page"), false);
    document.body.classList.add("stats-open");
    $("stats-page").scrollTop = 0;
  }
  function closeStats() {
    closePage("stats-page");
  }
  // v3.10.394: deck list info in plain words — an empty
  // deck says what to do next, and "review 0" never shows:
  // nothing due reads as "nothing to review today".
  function deckMetaText(cards, due) {
    return t({ due: "deckMeta", none: "deckMetaNone",
               empty: "deckMetaEmpty" }[deckMetaKind(cards, due)],
             { cards, due });
  }
  function folderMetaText(decks, cards, due) {
    return t({ due: "folderMeta", none: "folderMetaNone",
               empty: "folderMetaEmpty" }[deckMetaKind(cards, due)],
             { decks, cards, due });
  }
  function masteryLine(mastery) {
    // Empty deck: no wall of zeros under the deck name.
    if (!mastery || !mastery.total) return "";
    return t("masteryLine", { unseen: mastery.unseen,
      learning: mastery.learning, mastered: mastery.mastered,
      percent: Math.round(100 * mastery.progress) });
  }
  // v3.10.74: meta lines wrap only at their " · "
  // separators — each segment stays whole instead of
  // breaking mid-phrase ("目前/牌組", "已/掌握") when
  // cover + star + check squeeze the deck column.
  function metaSegs(text) {
    return String(text).split(" · ")
      .map((seg) => `<span class="meta-seg">${esc(seg)}</span>`)
      .join(" · ");
  }
  function masteryBarHtml(mastery) {
    const f = mastery.fractions;
    // Full-width segments, transform-only: learning scales
    // from the left, mastered translates past it then scales,
    // preserving the original left-to-right segment order.
    return `<span class="mastery-bar" aria-hidden="true">` +
      `<i class="mb-learning" style="transform:scaleX(${Math.min(1, f.learning).toFixed(3)})"></i>` +
      `<i class="mb-mastered" style="transform:translateX(${(100 * f.learning).toFixed(1)}%) scaleX(${Math.min(1, f.mastered).toFixed(3)})"></i>` +
      `</span>`;
  }
  function deckEntries() {
    ensureDeckIds(state);
    return state.decks.map((d) => ({ key: d.id, name: d.name,
                                     cards: d.cards }));
  }
  let deckListMemo = null;  // {sig, lang, header}
  let deckListEpoch = 0;  // bumped when a card edit re-ids it
  function renderDecks(force) {
    // v3.5.1: custom in-app deck sheet — no native <select> popup.
    // Memoised: render() runs on every tap, and rebuilding the
    // (hidden) deck list plus per-deck summaries each time is
    // the main render cost on photo decks.  The signature
    // covers everything the list shows except language; a
    // language switch while the sheet is hidden just leaves
    // the list stale until openDeckSheet forces a rebuild,
    // and the visible header below always re-labels.
    ensureDeckIds(state);
    const active = state.decks[state.activeDeck];
    let statsPrint = 0, statsRight = 0, statsWrong = 0,
        statsSuspended = 0;
    for (const id in state.stats) {
      const rec = state.stats[id];
      if (!rec || typeof rec !== "object") continue;
      statsPrint++;
      statsRight += safeNum(rec.right) + safeNum(rec.reps) * 7 +
        (recordFavorite(rec) ? 13 : 0);
      statsWrong += safeNum(rec.wrong);
      // v3.10.384: suspended was missing from the signature —
      // suspending a card with a record changed no aggregate,
      // so the memo kept a stale due count in the header.
      if (cleanBool(rec.suspended)) statsSuspended++;
    }
    const sig = [localDayKey(), deckListEpoch, state.activeDeck,
      folderPractice
        ? folderPractice.name + "|" + state.cards.length : "",
      statsPrint, statsRight, statsWrong, statsSuspended,
      state.decks.map((d) => {
        const cover = deckCoverFor(state.deckCovers, d.id);
        return [d.id, d.name, recordFavorite(d) ? 1 : 0,
          d.cards.length, cover.color, cover.icon].join("|");
      }).join(";")].join("#");
    // force === true: cross-tab rebind, always rebuild.
    // force === "open": rebuild unless the built DOM is
    // already current (sig + language) — opening the sheet
    // used to pay per-deck summaries + DOM rebuild even
    // when nothing had changed since the last open.
    const memoHit = force !== true && deckListMemo &&
      deckListMemo.sig === sig &&
      (deckListMemo.lang === state.lang ||
       (force !== "open" && $("deck-sheet").hidden));
    let header = memoHit ? deckListMemo.header : null;
    if (!header) {
      header = folderPractice
        ? { mastery: masterySummary(state.cards, state.stats) }
        : deckSummary(active, state.stats);
    }
    if (folderPractice) {
      setText($("deck-name"),
        folderPractice.name + ` (${state.cards.length})`);
      setText($("deck-meta"), masteryLine(header.mastery));
    } else {
      setText($("deck-name"),
        active.name +
        ` (${active.cards.length})`);
      setText($("deck-meta"),
        deckMetaText(header.cards, header.due));
    }
    setAttr($("deck-open"), "aria-label",
      t("deckTitle") + "\uFF1A" + (folderPractice
        ? folderPractice.name : active.name));
    const activeCover = deckCoverFor(state.deckCovers, active.id);
    const coverEl = $("deck-cover");
    // Guarded like setStarIcon: re-parsing the same SVG on
    // every render tap is free to skip.
    if (coverEl.dataset.glyph !== activeCover.glyph) {
      coverEl.dataset.glyph = activeCover.glyph;
      coverEl.innerHTML = svgIcon(activeCover.glyph);
    }
    if (coverEl.style.background !== activeCover.colorHex) {
      coverEl.style.background = activeCover.colorHex;
    }
    // v3.10.486: ink glyph on light covers (white washed
    // out at 2.0-2.8:1); only the ink cover keeps white.
    if (coverEl.style.color !== activeCover.glyphColor) {
      coverEl.style.color = activeCover.glyphColor;
    }
    setStarIcon($("deck-star"), recordFavorite(active));
    $("deck-star").classList.toggle(
      "on", recordFavorite(active));
    setAttr($("deck-star"), "aria-pressed",
            String(recordFavorite(active)));
    if (memoHit && (force !== "open" || deckListMemo.built)) {
      return;  // list unchanged: keep its DOM
    }
    if (!force && $("deck-sheet").hidden) {
      // v3.7.9 startup: building the hidden list (per-deck
      // summaries + DOM for every deck) was pure first-paint
      // cost.  The header above is live; openDeckSheet forces
      // a fresh list, exactly like a stale-language list.
      const builtCurrent = !!(deckListMemo &&
        deckListMemo.built && deckListMemo.sig === sig);
      deckListMemo = { sig, header, built: builtCurrent,
        lang: builtCurrent ? deckListMemo.lang : state.lang };
      return;
    }
    const list = $("deck-list");
    list.innerHTML = "";
    const deckFrag = document.createDocumentFragment();
    const order = state.decks.map((d, i) => i)
      .sort((a, b) =>
        (recordFavorite(state.decks[b]) ? 1 : 0) -
        (recordFavorite(state.decks[a]) ? 1 : 0));
    for (const i of order) {
      const d = state.decks[i];
      const dsum = deckSummary(d, state.stats);
      const row = document.createElement("div");
      row.className = "deck-item" +
        (i === state.activeDeck ? " current" : "");
      row.dataset.deckIndex = i;
      const main = document.createElement("button");
      main.className = "deck-item-main";
      main.dataset.deckId = d.id;
      if (i === state.activeDeck && !folderPractice) {
        main.setAttribute("aria-current", "true");
      }
      main.innerHTML =
        `<span class="deck-item-name">${esc(d.name)}</span>` +
        `<span class="deck-item-meta">${metaSegs(
          deckMetaText(dsum.cards, dsum.due) +
          (i === state.activeDeck && !folderPractice
            ? ` · ${t("deckCurrent")}` : ""))}</span>` +
        `<span class="deck-item-meta">${metaSegs(
          masteryLine(dsum.mastery))}</span>` +
        masteryBarHtml(dsum.mastery);
      main.addEventListener("click", () => {
        closeDeckSheet();
        if (i !== state.activeDeck) {
          switchDeck(i);
          toast(t("deckSwitched",
                  { name: d.name, n: d.cards.length }));
        }
      });
      const cover = deckCoverFor(state.deckCovers, d.id);
      const coverBtn = document.createElement("button");
      coverBtn.className = "deck-item-cover";
      coverBtn.innerHTML = svgIcon(cover.glyph);
      coverBtn.style.background = cover.colorHex;
      coverBtn.style.color = cover.glyphColor;
      coverBtn.dataset.deckId = d.id;
      coverBtn.setAttribute("aria-label",
        t("ariaCover") + "\uFF1A" + d.name);
      coverBtn.addEventListener("click", () => {
        closeDeckSheet();
        openCoverSheet(d.id, d.name);
      });
      const star = document.createElement("button");
      star.className = "star deck-item-star" +
        (recordFavorite(d) ? " on" : "");
      star.innerHTML = svgIcon("star",
        recordFavorite(d) ? "filled" : "");
      star.dataset.deckId = d.id;
      star.setAttribute("aria-label",
        t("ariaStarDeck") + "\uFF1A" + d.name);
      star.setAttribute("aria-pressed",
                        String(recordFavorite(d)));
      star.addEventListener("click", () => {
        const hadFocus = document.activeElement === star;
        const wasStarred = recordFavorite(d);
        popFavoriteKeys(d);
        d.favorite = !wasStarred;
        // v3.10.25: flush first — the success toast only
        // shows once the toggle is actually persisted.
        if (flushOrWarn() && d.favorite) {
          toast(t("deckStarred"));
        }
        // v3.8.5: update + reposition this row in place
        // (favourites sort first, deck order within groups)
        // instead of rebuilding every row and recomputing
        // every deck summary over 20,000 cards per star tap.
        star.classList.toggle("on", !!d.favorite);
        star.innerHTML = svgIcon("star",
          d.favorite ? "filled" : "");
        star.setAttribute("aria-pressed",
                          String(!!d.favorite));
        if (i === state.activeDeck && !folderPractice) {
          setStarIcon($("deck-star"), !!d.favorite);
          $("deck-star").classList.toggle("on", !!d.favorite);
          $("deck-star").setAttribute("aria-pressed",
                                      String(!!d.favorite));
          setText($("deck-name"),
            d.name +
            ` (${d.cards.length})`);
        }
        const rows = [...list.querySelectorAll(".deck-item")];
        const before = rows.find((other) => {
          if (other === row) return false;
          const otherDeck =
            state.decks[Number(other.dataset.deckIndex)];
          const otherFav = recordFavorite(otherDeck);
          if (d.favorite && !otherFav) return true;
          return otherFav === !!d.favorite &&
            Number(other.dataset.deckIndex) > i;
        });
        flipReorder(list, ".deck-item", () => {
          if (before) list.insertBefore(row, before);
          else list.appendChild(row);
        });
        if (hadFocus) star.focus({ preventScroll: true });
      });
      const check = document.createElement("span");
      check.className = "deck-check";
      check.setAttribute("aria-hidden", "true");
      check.textContent = i === state.activeDeck ? "✓" : "";
      row.append(coverBtn, main, star, check);
      deckFrag.appendChild(row);
    }
    list.appendChild(deckFrag);
    deckListMemo = { sig, lang: state.lang, header,
                     built: true };
  }
  function openDeckSheet() {
    renderDecks("open");  // fresh, or reuse current DOM
    showSheet("deck-sheet");
    $("deck-open").setAttribute("aria-expanded", "true");
  }
  function closeDeckSheet() {
    hideSheet("deck-sheet");
    $("deck-open").setAttribute("aria-expanded", "false");
  }
  function switchDeck(i) {
    if (assessmentBlocked()) return;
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
  let editingFolderBase = null;  // v3.10.18 form snapshot
  function renderFolders() {
    ensureDeckIds(state);
    setPlaceholder($("folder-name"), t("folderNamePh"));
    const list = $("folder-list");
    list.innerHTML = "";
    const summaries = folderSummaries(
      state.folders, deckEntries(), state.stats);
    if (!summaries.length) {
      list.appendChild(makeEmptyState("folder", true));
    }
    const folderFrag = document.createDocumentFragment();
    summaries.forEach((summary, index) => {
      const folder = state.folders[index];
      const item = document.createElement("div");
      item.className = "folder-item";
      const head = document.createElement("div");
      head.className = "folder-item-head";
      head.innerHTML =
        `<span class="deck-item-name">${svgIcon("folder", "folder-icon")} ${esc(folder.name)}</span>` +
        `<span class="deck-item-meta">${metaSegs(
          folderMetaText(summary.deckCount,
            summary.cards, summary.due))}</span>` +
        `<span class="deck-item-meta">${metaSegs(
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
        askConfirm(t("folderDeleteConfirm",
                     { name: folder.name,
                       n: summary.deckCount }),
          () => {
            state.folders = deleteFolder(state.folders, folder.id);
            if (folderPractice && folderPractice.id === folder.id) {
              folderPractice = null;
              state.cards = state.decks[state.activeDeck].cards;
              start();
            }
            if (flushOrWarn()) toast(t("folderDeleted"));
            renderFolders(); renderDecks();
          });
      });
      actions.append(practice, edit, del);
      item.append(head, actions);
      folderFrag.appendChild(item);
    });
    list.appendChild(folderFrag);
  }
  function openFolders() {
    renderFolders();
    showSheet("folder-sheet");
  }
  function closeFolders() {
    hideSheet("folder-sheet");
  }
  function practiceFolder(folder) {
    if (assessmentBlocked()) return;
    // One tap: merged practice over the whole folder.  Stats are
    // keyed by card id, so grading writes progress back to every
    // deck containing the card; deck card lists are not touched.
    const merged = folderCards(folder, deckEntries());
    if (!merged.length) { toast(t(folderEmptyKind(folder, deckEntries()) === "noCards" ? "folderNoCards" : "folderNoDecks")); return; }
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
    editingFolderBase = { name: folder.name,
                          decks: [...folder.decks] };
    ensureDeckIds(state);
    $("folder-edit-name").value = folder.name;
    setPlaceholder($("folder-edit-name"), t("folderNamePh"));
    const members = new Set(folder.decks);
    const list = $("folder-edit-list");
    list.innerHTML = "";
    const editFrag = document.createDocumentFragment();
    for (const deck of state.decks) {
      const sum = deckSummary(deck, state.stats);
      const row = document.createElement("button");
      row.className = "folder-deck-row" +
        (members.has(deck.id) ? " on" : "");
      row.setAttribute("aria-pressed",
                       String(members.has(deck.id)));
      row.dataset.deckId = deck.id;
      row.innerHTML =
        `<span class="folder-check" aria-hidden="true">${members.has(deck.id)
          ? "✓" : "○"}</span>` +
        `<span class="folder-deck-main">` +
        `<span class="deck-item-name">${esc(deck.name)}</span>` +
        `<span class="deck-item-meta">${metaSegs(
          [deckMetaText(sum.cards, sum.due),
           masteryLine(sum.mastery)]
            .filter(Boolean).join(" · "))}</span>` +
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
        row.setAttribute("aria-pressed", String(on));
        row.querySelector(".folder-check").textContent =
          on ? "✓" : "○";
      });
      editFrag.appendChild(row);
    }
    list.appendChild(editFrag);
    showSheet("folder-edit-sheet");
  }
  function closeFolderEdit() {
    hideSheet("folder-edit-sheet");
    editingFolderId = null;
    editingFolderBase = null;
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
    // The preview prints q -> a: never while locked.
    if (currentAssessmentLock().locked) {
      $("quizlet-preview").innerHTML = "";
      $("quizlet-preview-label").textContent = t("examLocked");
      return { total: 0, cards: [], warnings: [] };
    }
    document.querySelectorAll("[data-term-sep]").forEach((b) => {
      const on = b.dataset.termSep === quizletSep.term;
      b.classList.toggle("on", on);
      setAttr(b, "aria-pressed", String(on));
    });
    document.querySelectorAll("[data-card-sep]").forEach((b) => {
      const on = b.dataset.cardSep === quizletSep.card;
      b.classList.toggle("on", on);
      setAttr(b, "aria-pressed", String(on));
    });
    const sep = quizletSeparators();
    const preview = quizletPreview(
      $("quizlet-text").value, sep.term, sep.card, []);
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
      warn.textContent = "⚠ " +
        importSkippedText(preview.warnings);
      box.appendChild(warn);
    }
    if (!preview.cards.length && !preview.warnings.length) {
      box.textContent = "—";
    }
    $("quizlet-confirm").textContent =
      t("quizletConfirm", { n: preview.total });
    return preview;
  }
  const debouncedQuizlet = createDebouncer(
    refreshQuizletPreview, SEARCH_DEBOUNCE_MS);
  function openQuizletImport() {
    if (assessmentBlocked()) return;
    setPlaceholder($("quizlet-text"), t("quizletPastePh"));
    setPlaceholder($("quizlet-name"), t("quizletNamePh"));
    setPlaceholder($("quizlet-term-custom"), t("sepCustomPh"));
    setPlaceholder($("quizlet-card-custom"), t("sepCustomPh"));
    showSheet("quizlet-sheet");
    refreshQuizletPreview();
  }
  function closeQuizletImport() {
    hideSheet("quizlet-sheet");
  }
  let quizletBusy = false;
  function confirmQuizletImport() {
    debouncedQuizlet.cancel();
    if (assessmentBlocked()) return;
    if (quizletBusy) return;  // rapid double-tap imports once
    quizletBusy = true;
    setTimeout(() => { quizletBusy = false; }, 600);
    const sep = quizletSeparators();
    const { cards, warnings } = parseQuizletText(
      $("quizlet-text").value, sep.term, sep.card, []);
    if (!cards.length) {
      // Import always gives feedback, even on failure.
      toast(t("quizletNone") +
        (warnings.length
          ? " " + importSkippedText(warnings) : ""));
      refreshQuizletPreview();
      return;
    }
    const name = uniqueDeckName(
      $("quizlet-name").value.trim() || "Quizlet",
      state.decks.map((d) => d.name));
    const snapshot = snapshotState();
    state.decks.push({ name, favorite: false, cards });
    ensureDeckIds(state);
    closeQuizletImport();
    switchDeck(state.decks.length - 1);
    if (!flushSaveChecked()) { rollbackState(snapshot); return; }
    toast(t("quizletDone", { n: cards.length, name }) +
      (warnings.length
        ? "；" + importSkippedText(warnings) : ""));
  }
  function speak(which, rate = 1) {
    const card = current();
    if (!card) return;
    // v3.9.1: one resolver for normal + slow replay; the
    // answer side stays silent until revealed, and a Learn
    // reverse question speaks its prompt, never the option.
    const text = speakableText({
      card, which, revealed,
      reverse: practiceKind === "learn" && learnQuestion
        ? !!learnQuestion.reverse : false,
      learnPrompt: practiceKind === "learn" && learnQuestion
        ? learnQuestion.prompt : null });
    // v3.10.403: a photo-only side has nothing to read; the
    // speaker used to do nothing at all (looked broken).
    if (!text) { toast(t("ttsEmpty")); return; }
    speakRaw(text, rate);
  }
  function speakRaw(text, rate = 1, noTtsKey = "ttsNo",
                    retried = false) {
    if (!text) { toast(t("ttsEmpty")); return false; }
    if (!("speechSynthesis" in window) ||
        typeof SpeechSynthesisUtterance === "undefined") {
      // Graceful degradation: the round continues on clues.
      toast(t(noTtsKey));
      return false;
    }
    const token = ++ttsSpeakToken;
    try {
      const utter = new SpeechSynthesisUtterance(text);
      utter.rate = cleanSpeechRate(rate);
      utter.lang = detectSpeechLanguage(text);
      // v3.10.441: no voice for this language used to read
      // it garbled with the default voice and no note; an
      // empty voice list (engine still loading) did the
      // same on the first tap.  Wait once for the list,
      // and say plainly when no fitting voice exists.
      const pick = ttsVoicePick(
        speechSynthesis.getVoices(), utter.lang);
      if (pick.state === "missing") {
        toast(t("ttsNoVoice", { lang: ttsLanguageName(
          utter.lang, state.lang) }));
        return false;
      }
      if (pick.state === "loading" && !retried &&
          typeof speechSynthesis.addEventListener ===
            "function") {
        let done = false;
        const retry = () => {
          if (done) return;
          done = true;
          if (token === ttsSpeakToken) {
            speakRaw(text, rate, noTtsKey, true);
          }
        };
        speechSynthesis.addEventListener(
          "voiceschanged", retry, { once: true });
        setTimeout(retry, 700);
        return true;
      }
      if (pick.voice) utter.voice = pick.voice;
      // v3.10.403: a failing voice engine used to fail in
      // silence; say what to try next (our own cancel of
      // the previous reading stays silent).
      utter.onerror = (event) => {
        if (ttsErrorKind(event) === "failed") {
          toast(t("ttsFailed"));
        }
      };
      speechSynthesis.cancel();
      // A paused engine queues the utterance and stays
      // silent (known Chrome state after cancel).
      try { speechSynthesis.resume(); } catch (e) { /* ok */ }
      speechSynthesis.speak(utter);
    } catch (e) {
      toast(t("ttsFailed"));
      return false;
    }
    return true;
  }
  function speakDictation(rate = DICTATION_NORMAL_RATE) {
    if (!typed) return false;
    return speakRaw(typed.speakText, rate, "dictationNoTts");
  }
  let lastMcOptionsKey = null;
  function renderMc() {
    const box = $("mc-options");
    const card = current();
    if (practiceKind === "normal" ||
        TYPED_MODES.includes(practiceKind) || !card) {
      setHidden(box, true);
      setHidden($("mc-feedback"), true);
      if (!card) mcCurrent = null;
      return;
    }
    if (practiceKind === "test") {
      // Test reuses the MC panel for choice/true-false/matching;
      // written items use the typed panel instead.
      const item = testBusy && testDisplayItem ? testDisplayItem
        : (test && test.current);
      if (!item || item.kind === "written") {
        setHidden(box, true);
        setHidden($("mc-feedback"), true);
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
      // v3.10.53: Learn is flip + self-grade, NOT multiple
      // choice (that is MC mode).  No options panel here;
      // reveal + grade row are the answer path.
      setHidden(box, true);
      setHidden($("mc-feedback"), true);
      mcCurrent = null;
      return;
    } else if (!mcCurrent || mcCurrent.cardId !== cardId(card)) {
      const built = makeMultipleChoice(card, state.cards);
      mcCurrent = built ? { cardId: cardId(card), ...built } : null;
      mcAnswered = false; mcAnsweredIndex = null;
      mcFeedback = "";  // v3.7.2 (M1): new question, no old result
      if (!built) {
        // Mid-session pool change made this card unbuildable:
        // explain instead of a blank options area (Next skips).
        setHidden(box, true);
        const fb0 = $("mc-feedback");
        setHidden(fb0, false);
        setText(fb0, t("mcNo"));
        return;
      }
    }
    // Options memo: option text is card content, so a theme
    // switch (or any render with the same question/answered
    // state) keeps the existing buttons — focus and answered
    // styling survive untouched, only feedback re-translates
    // below.  True/false options are translated strings, so
    // a language switch changes the key and rebuilds them.
    const mcKey = [practiceKind, mcCurrent.cardId,
      mcCurrent.correctIndex, mcCurrent.testKind || "",
      mcAnswered, mcAnsweredIndex,
      currentAssessmentLock().showAnswers,
      ...mcCurrent.options];
    setHidden(box, false);
    if (!memoKeyHit(lastMcOptionsKey, mcKey)) {
      lastMcOptionsKey = mcKey;
      // Rebuilding must not lose keyboard focus: remember the
      // focused option and restore it below.  Answered options
      // use aria-disabled, not disabled, so focus can stay.
      const focusedMcIndex = [...box.querySelectorAll(".mc-option")]
        .indexOf(document.activeElement);
      box.innerHTML = "";
      mcCurrent.options.forEach((option, i) => {
        const btn = document.createElement("button");
        btn.className = "mc-option" + (!mcAnswered ||
          !currentAssessmentLock().showAnswers ? ""
          : i === mcCurrent.correctIndex ? " right"
          : i === mcAnsweredIndex ? " wrong" : "");
        if (mcAnswered) btn.setAttribute("aria-disabled", "true");
        const badgeText = mcCurrent.testKind === "truefalse"
          ? "✓✗"[i] : "ABCD"[i];
        btn.setAttribute("aria-label", badgeText + ". " + option);
        const badge = document.createElement("span");
        badge.className = "mc-badge";
        badge.textContent = badgeText;
        const label = document.createElement("span");
        label.className = "mc-label";
        label.dir = "auto";
        label.textContent = option;
        btn.append(badge, label);
        btn.addEventListener("click", () => answerMc(i));
        box.appendChild(btn);
      });
      if (focusedMcIndex >= 0) {
        const target = box.querySelectorAll(
          ".mc-option")[focusedMcIndex];
        if (target) target.focus({ preventScroll: true });
      }
    }
    if (mcAnswered && mcAnsweredIndex !== null &&
        currentAssessmentLock().showAnswers) {
      // Feedback is derived, never stored translated: a language
      // switch re-renders it in the current language.
      mcFeedback = mcAnsweredIndex === mcCurrent.correctIndex
        ? t("mcCorrect")
        : t("mcWrong", { a: mcCurrent.correct });
    }
    const fb = $("mc-feedback");
    setHidden(fb, !mcFeedback);
    setText(fb, mcFeedback);
  }
  function answerMc(i) {
    const card = current();
    if (!card || !mcCurrent || mcAnswered) return;
    // v3.10.25: another tab's assessment lock blocks
    // answering here too — the feedback would reveal the
    // correct option mid-exam there.
    if (remoteAssessmentBlocked()) return;
    // v3.10.481: an answer tapped after time ran out does
    // not count (desktop _answer_mc checks the same way);
    // hand the exam in instead.  An answer tapped before
    // the limit still settles in finishExam (v3.10.12).
    if (exam && examTimeUp(exam, Date.now())) {
      finishExam(true); return;
    }
    const ok = i === mcCurrent.correctIndex;
    haptic(ok ? "correct" : "wrong");
    mcAnswered = true;
    mcAnsweredIndex = i;
    mcFeedback = ok ? t("mcCorrect")
                    : t("mcWrong", { a: mcCurrent.correct });
    document.querySelectorAll(".mc-option").forEach((btn, j) => {
      btn.setAttribute("aria-disabled", "true");
      if (j === mcCurrent.correctIndex) btn.classList.add("right");
      else if (j === i) btn.classList.add("wrong");
    });
    const fb = $("mc-feedback");
    fb.hidden = false;
    fb.textContent = mcFeedback;
    // v3.10.384: grow the feedback line in instead of
    // pushing everything below it down in one frame; the
    // feedback-rise keyframe only moved the text itself.
    if (typeof fb.animate === "function") {
      // v3.10.453: same 180px layout budget — a feedback
      // line carrying a very long correct answer snaps in
      // (feedback-rise still animates) instead of growing
      // through hundreds of px of layout per frame.
      const morph = heightMorphPlan(
        0, fb.offsetHeight, prefersReducedMotion());
      if (morph) {
        fb.style.overflow = "hidden";
        const anim = fb.animate([
          { height: "0px", opacity: 0 },
          { height: morph.to + "px", opacity: 1 },
        ], { duration: 300,
             easing: "cubic-bezier(.32,.72,0,1)" });
        const done = () => { fb.style.overflow = ""; };
        anim.onfinish = done; anim.oncancel = done;
        revealAnims.push(anim);  // v3.10.477: one owner
      }
    }
    if (exam) pendingExamAnswer = { card, ok, exam };
    else if (practiceKind === "mc") {
      pendingMcAnswer = { card, ok, token: sessionToken };
    }
    const kindAtAnswer = practiceKind;
    const cardAtAnswer = card;
    // v3.7.2 QA (M2): session token guard — restarting the
    // same deck/mode within the feedback pause shows the same
    // card object again, and identity checks alone would let
    // this stale timeout grade the new session.
    const tokenAtAnswer = sessionToken;
    // v3.9.6 (D): defer while a non-game overlay is open;
    // the token/kind/card guards above still cancel a
    // commit made stale by a mode switch during the wait.
    afterFeedbackPause(
      Math.max(0, mcFeedbackPauseMs(
          ok, prefersReducedMotion()) -
        cardAdvancePlan(prefersReducedMotion()).exitMs),
      anySheetOpen, () => {
      if (tokenAtAnswer !== sessionToken) return;
      if (practiceKind !== kindAtAnswer ||
          current() !== cardAtAnswer) return;  // switched away
      // v3.10.25: a remote lock that arrived during the
      // feedback pause cancels the commit — nothing is
      // graded (Learn/Test have not consumed the answer
      // yet) and the answered flags reset so the question
      // can be answered again once the lock lifts instead
      // of deadlocking on aria-disabled options.
      if (remoteAssessmentBlocked()) {
        pendingExamAnswer = null;
        mcAnswered = false; mcAnsweredIndex = null;
        mcFeedback = "";
        render();
        return;
      }
      transitionAdvance(() => {
        if (tokenAtAnswer !== sessionToken) return;
        if (practiceKind === "learn" && learn) {
          commitLearn(ok); return;
        }
        if (practiceKind === "test" && test) {
          commitTestChoice(i); return;
        }
        pendingExamAnswer = null;
        pendingMcAnswer = null;
        revealed = true;
        grade(ok ? 3 : 1, { silentHaptic: true, committed: true });
      });
    });
  }
  // v3.10.25: typed/test-written grade at submit time, but
  // their feedback commit lands ~1s later.  Snapshot the
  // stats/daily recordMastered is about to touch so a remote
  // lock arriving during the pause can cancel the scoring
  // at commit time (the session already consumed the answer,
  // so it settles by advancing, never by re-asking).
  function snapshotMastered(card) {
    const id = cardId(card), day = localDayKey();
    return { id, day,
      rec: state.stats[id]
        ? JSON.parse(JSON.stringify(state.stats[id])) : null,
      daily: state.daily[day] ? { ...state.daily[day] } : null };
  }
  function rollbackMastered(snap) {
    if (!snap) return;
    if (snap.rec) state.stats[snap.id] = snap.rec;
    else delete state.stats[snap.id];
    if (snap.daily) state.daily[snap.day] = snap.daily;
    else delete state.daily[snap.day];
  }
  function recordMastered(card, g) {
    // SM-2 + daily exactly once per finished card (Learn mastery
    // or a finished Write/Spell card) — never per retry.
    const id = cardId(card);
    const rec = state.stats[id] || (state.stats[id] = {});
    scheduleUpdate(rec, g, new Date(),
                   state.schedulerAlgorithm, state.fsrsRetention,
                   state.fsrsScale);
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
    if (remoteAssessmentBlocked()) return;
    const learnCards = practiceCards();
    if (!learnCards.length) { scopeEmptyToast(); return; }
    const round = learnQueue(learnCards, state.stats);
    const session = createLearnSession(round, state.cards);
    const question = session.question();
    if (!round.length || !question) {
      toast(t("learnNo"));
      return;
    }
    // v3.10.459: entering Learn from MC/exam/a Learn round
    // inside the feedback pause settles the answered card
    // (and collects Learn misses) instead of dropping it.
    // After eligibility, so a failed entry leaves the
    // pending callback to settle normally.
    settlePendingModeAnswers();
    collectLearnMissed();
    resetAgain();
    learnQuestion = question;
    learn = session;
    bumpSession();
    typed = null; setHidden($("typed-bar"), true);
    test = null; testBusy = false; setHidden($("test-bar"), true);
    practiceKind = "learn";
    exam = null;
    if (examTimer) { clearInterval(examTimer); examTimer = null; }
    setHidden($("exam-bar"), true);
    queue = [learn.current];
    index = 0; revealed = false; hintShown = false;
    mcCurrent = null; mcAnswered = false; mcAnsweredIndex = null; mcFeedback = "";
    render();
  }
  function commitLearn(ok) {
    pendingLearnAnswer = null;
    if (!learn) return;
    const event = learn.answer(ok);
    mcCurrent = null; mcAnswered = false; mcAnsweredIndex = null; mcFeedback = "";
    if (event && event.grade) recordMastered(event.card, event.grade);
    if (!learn || learn.done) { finishLearn(); return; }
    learnQuestion = learn.question();
    if (!learnQuestion) { finishLearn(); return; }
    queue = [learn.current];
    index = 0; revealed = false; hintShown = false;
    render();
    animateNextCardIn();
  }
  function finishLearn() {
    const report = learn ? learn.report() : null;
    learn = null; learnQuestion = null;
    practiceKind = "normal";
    setHidden($("learn-bar"), true);
    queue = []; index = 0; revealed = false;
    bumpSession();
    // v3.7.2 (M4): descriptor, re-rendered by render() so a
    // language/theme switch keeps (and translates) this screen.
    doneScreen = report ? {
      text: () => t("learnDone", {
        m: report.mastered, n: report.total,
        acc: Math.round(100 * report.accuracy) + "%",
        time: examElapsedLabel(report.elapsedSeconds, state.lang) }),
      againLabel: () => t("learnAgain"),
      again: () => startLearn(),
    } : null;
    render();
  }
  function matchBestKey(pairs) { return "matchBest" + pairs; }
  function renderMatchStatus() {
    if (!match) return;
    const report = match.report();
    setText($("match-status"), t("matchStatus", {
      time: report.elapsedText, m: report.matched,
      n: report.pairs, x: report.mistakes }));
  }
  function openMatch() {
    if (gameEntryBlocked()) return;
    // v3.10.480: Restart re-enters here with the page open.
    // A board that can no longer be dealt (cards changed in
    // another tab) must close like desktop instead of leaving
    // the old tiles on screen with no game behind them, and
    // restarting must not stack another history entry that
    // Back then has to chew through one press at a time.
    const wasOpen = !$("match-page").hidden;
    const matchCards = practiceCards();
    if (!matchCards.length) {
      if (wasOpen) closeMatch();
      scopeEmptyToast(); return;
    }
    match = createMatchGame(matchCards, MATCH_PAIRS);
    if (match.pairs < 2) {
      const pairsFound = match.pairs;
      match = null;
      if (wasOpen) closeMatch();
      toast(t("matchNo", { n: pairsFound }));
      return;
    }
    bumpSession();
    const grid = $("match-grid");
    grid.innerHTML = "";
    const matchFrag = document.createDocumentFragment();
    match.tiles.forEach((tile, i) => {
      const btn = document.createElement("button");
      btn.className = "match-tile";
      // v3.10.74: text in a span so CSS can clamp long
      // tiles; aria-label below keeps the full text.
      const tileText = document.createElement("span");
      tileText.className = "match-tile-text";
      tileText.dir = "auto";
      tileText.textContent = tile.text;
      btn.appendChild(tileText);
      btn.dataset.tileId = tile.tileId;
      btn.setAttribute("aria-pressed", "false");
      // v3.10.453: cap the cascade — 12 tiles at 35ms
      // steps left the last tile invisible (backwards fill)
      // yet tappable for 385ms and unsettled until ~845ms.
      // Capped, the board is readable by ~600ms like the
      // deck list's capped stagger.
      btn.style.animationDelay =
        Math.min(i * 35, 140) + "ms";
      btn.setAttribute("aria-label", tile.text);
      btn.addEventListener("click", () => pickMatchTile(btn, tile));
      matchFrag.appendChild(btn);
    });
    grid.appendChild(matchFrag);
    setHidden($("match-done"), true);
    cancelPageExit("match-page");
    setHidden($("match-page"), false);
    if (!wasOpen) pushOverlayHistory();
    document.body.classList.add("stats-open");
    renderMatchStatus();
    if (matchTimer) clearInterval(matchTimer);
    matchTimer = setInterval(renderMatchStatus, 100);
  }
  function closeMatch() {
    closePage("match-page");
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
      btn.setAttribute("aria-pressed", "true");
    } else if (event.result === "deselected") {
      btn.classList.remove("selected");
      btn.setAttribute("aria-pressed", "false");
    } else if (event.result === "same_kind") {
      const other = tileEl(event.otherTileId);
      if (other) {
        other.classList.remove("selected");
        other.setAttribute("aria-pressed", "false");
      }
      btn.classList.add("selected");
      btn.setAttribute("aria-pressed", "true");
      toast(t("matchSameKind"));
    } else if (event.result === "matched") {
      for (const id of [event.tileId, event.otherTileId]) {
        const el = tileEl(id);
        if (el) {
          el.classList.remove("selected");
          el.setAttribute("aria-pressed", "false");
          el.classList.add("matched");
          // aria-disabled, not disabled: disabling the
          // focused tile dropped keyboard focus to <body>
          // and every match restarted Tab from the top.
          el.setAttribute("aria-disabled", "true");
        }
      }
      haptic(event.done ? "gradeEasy" : "correct");
      if (event.done) finishMatch();
      else if (document.activeElement &&
          document.activeElement.classList &&
          document.activeElement.classList.contains("matched")) {
        const next = document.querySelector(
          ".match-tile:not(.matched)");
        if (next) next.focus();
      }
    } else if (event.result === "wrong") {
      haptic("wrong");
      for (const id of [event.tileId, event.otherTileId]) {
        const el = tileEl(id);
        if (!el) continue;
        el.classList.remove("selected");
        el.setAttribute("aria-pressed", "false");
        el.classList.add("wrong");
        setTimeout(() => el.classList.remove("wrong"), 420);
      }
    }
    renderMatchStatus();
    // v3.10.474: matched/wrong speak (see matchAnnounceKind);
    // counts come from the report after this pick.
    const announceKind = matchAnnounceKind(
      event.result, event.done);
    if (announceKind) {
      const report = match.report();
      announce(announceKind === "matched"
        ? t("matchAnnounceMatched",
            { m: report.matched, n: report.pairs })
        : t("matchAnnounceWrong", { x: report.mistakes }));
    }
  }
  function finishMatch() {
    if (matchTimer) { clearInterval(matchTimer); matchTimer = null; }
    const report = match.report();
    const key = matchBestKey(report.pairs);
    // v3.10.480: 0 / junk is no best yet, never a record
    // to beat (see healState).
    const previous = typeof state[key] === "number" &&
        Number.isFinite(state[key]) && state[key] > 0
      ? state[key] : null;
    const isRecord = previous === null ||
      report.elapsedSeconds < previous;
    if (isRecord) state[key] = report.elapsedSeconds;
    save();
    const best = state[key];
    const done = $("match-done");
    setHidden(done, false);
    setText(done, t("matchDone",
        { time: examElapsedLabel(report.elapsedSeconds, state.lang), x: report.mistakes }) + "\n" +
      (isRecord && previous !== null
        ? t("matchRecord") + " " : "") +
      t("matchBest", { time: formatClockTenths(best) }));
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
    setHidden(panel, !active);
    if (!active) return;
    const spell = practiceKind === "spell";
    const dictation = practiceKind === "dictation";
    const mask = $("typed-mask");
    setHidden(mask, !spell);
    if (spell) setText(mask, typed.hint().masked);
    setPlaceholder($("typed-input"), t(
      spell ? "spellPh" : dictation ? "dictationPh" : "typedPh"));
    setDisabled($("typed-input"), typedBusy || testBusy);
    setDisabled($("typed-check"), typedBusy || testBusy);
    setText($("typed-check"), t(
      typed && typed.phase === "copying"
        ? "typedCopyCheck" : "typedCheck"));
    const replay = $("typed-replay");
    setHidden(replay, !(spell || dictation));
    const replayHtml = svgIcon("speaker", "btn-icon") + " " +
      esc(t(dictation ? "dictationReplay" : "spellReplay"));
    if (replay._html !== replayHtml) {
      replay._html = replayHtml;
      replay.innerHTML = replayHtml;
    }
    const slow = $("typed-slow");
    setHidden(slow, !dictation);
    const slowHtml = svgIcon("turtle", "btn-icon") + " " +
      esc(t("dictationSlow"));
    if (slow._html !== slowHtml) {
      slow._html = slowHtml;
      slow.innerHTML = slowHtml;
    }
    const hintBtn = $("typed-hint");
    setHidden(hintBtn, !dictation);
    setText(hintBtn, t("dictationHintBtn"));
    const fb = $("typed-feedback");
    const feedback = testWritten ? testFeedback : typedFeedback;
    setHidden(fb, !feedback);
    setText(fb, feedback);
    const fbClass = "typed-feedback " +
      (testWritten ? testFeedbackKind : typedFeedbackKind);
    if (fb.className !== fbClass) fb.className = fbClass;
  }
  function startTyped(mode) {
    if (currentAssessmentLock().remote) {
      toast(t("examLocked")); return;
    }
    resetAgain();
    const typedCards = practiceCards();
    if (!typedCards.length) { scopeEmptyToast(); return; }
    const round = typedQueue(typedCards, state.stats, mode);
    const session = createTypedSession(round, mode);
    if (!session.total) {
      toast(t(mode === "spell" ? "spellNo"
              : mode === "dictation" ? "dictationNo" : "writeNo"));
      return;
    }
    typed = session;
    bumpSession();
    typedFeedback = ""; typedFeedbackKind = ""; typedBusy = false;
    test = null; testBusy = false; setHidden($("test-bar"), true);
    practiceKind = mode;
    learn = null; learnQuestion = null;
    setHidden($("learn-bar"), true);
    exam = null;
    if (examTimer) { clearInterval(examTimer); examTimer = null; }
    setHidden($("exam-bar"), true);
    queue = [typed.current];
    index = 0; revealed = false; hintShown = false;
    mcCurrent = null; mcAnswered = false; mcAnsweredIndex = null; mcFeedback = "";
    $("typed-input").value = "";
    render();
    $("typed-input").focus();
    if (mode === "spell") speakRaw(typed.expected);
    if (mode === "dictation") speakDictation();
  }
  function submitTyped() {
    if (!typed || typedBusy) return;
    // v3.10.25: remote assessment lock blocks typed
    // answering (wrong/copy feedback reveals the answer).
    if (remoteAssessmentBlocked()) return;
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
    const masteredSnap = event.grade
      ? snapshotMastered(event.card) : null;
    if (event.grade) recordMastered(event.card, event.grade);
    if (event.result === "correct" || event.result === "copy_correct") {
      haptic(event.result === "correct" ? "correct" : "gradeHard");
      typedFeedback = t("typedCorrect"); typedFeedbackKind = "good";
      typedBusy = true;
      render();
      const sessionAtAnswer = typed;
      const tokenAtAnswer = sessionToken;  // v3.9.8: as MC
      afterFeedbackPause(700, anySheetOpen, () => {
        if (tokenAtAnswer !== sessionToken) return;
        if (typed !== sessionAtAnswer) return;  // switched away
        // v3.10.25: remote lock during the pause cancels
        // the scoring and resets busy (no deadlock); the
        // consumed answer settles by advancing, and the
        // next expected answer is not spoken aloud.
        const remoteLocked = remoteAssessmentBlocked();
        if (remoteLocked) rollbackMastered(masteredSnap);
        typedBusy = false;
        typedFeedback = ""; typedFeedbackKind = "";
        if (!typed || typed.done) { finishTyped(); return; }
        queue = [typed.current];
        index = 0; revealed = false; hintShown = false;
        input.value = "";
        render();
        input.focus();
        if (!remoteLocked && spell) speakRaw(typed.expected);
        if (!remoteLocked && practiceKind === "dictation") {
          speakDictation();
        }
      });
      return;
    }
    // Misses: shake the input only (the card never moves).
    haptic(event.result === "near" && typed.phase !== "copying"
      ? "near" : "wrong");
    input.classList.remove("shake");
    void input.offsetWidth;
    input.classList.add("shake");
    if (event.result === "near" && typed.phase !== "copying") {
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
    setHidden($("typed-bar"), true);
    $("typed-panel").hidden = true;
    queue = []; index = 0; revealed = false;
    bumpSession();
    doneScreen = report ? {
      text: () => t(
        mode === "spell" ? "spellDone"
        : mode === "dictation" ? "dictationDone" : "writeDone", {
          m: report.completed, n: report.total,
          acc: Math.round(100 * report.accuracy) + "%",
          time: examElapsedLabel(report.elapsedSeconds, state.lang) }) +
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
    const testCards = testSourceCards();
    if (!testCards.length) { scopeEmptyToast(); return; }
    const counts = testKindCounts(testCards, state.cards);
    if (!TEST_KINDS.some((k) => counts[k] > 0)) {
      toast(t("testNo")); return;
    }
    if (![...testKindsPicked].some((k) => counts[k] > 0)) {
      testKindsPicked = new Set(
        TEST_KINDS.filter((k) => counts[k] > 0));
    }
    document.querySelectorAll("#test-kind-grid .test-kind").forEach((btn) => {
      const kind = btn.dataset.kind;
      setText(btn, t(testKindKey(kind)) + " · " + counts[kind]);
      setDisabled(btn, counts[kind] === 0);
      btn.classList.toggle("on", testKindsPicked.has(kind));
      setAttr(btn, "aria-pressed",
              String(testKindsPicked.has(kind)));
    });
    $("test-count").value = testConfig.count;
    setText($("test-start"), t("testStart"));
    setHidden($("test-hint"), true);
    showSheet("test-sheet");
  }
  function closeTestSheet() {
    hideSheet("test-sheet");
  }
  function startTest(count, kinds) {
    if (currentAssessmentLock().remote) {
      toast(t("examLocked")); return;
    }
    const paper = buildTestPaper(
      testSourceCards(), count, kinds, state.cards);
    if (!paper.length) { toast(t("testNo")); return false; }
    testConfig = { count: cleanTestCount(count),
                   kinds: kinds.slice() };
    test = createTestSession(paper);
    bumpSession();
    testFeedback = ""; testFeedbackKind = ""; testBusy = false;
    practiceKind = "test";
    typed = null; setHidden($("typed-bar"), true);
    learn = null; learnQuestion = null;
    setHidden($("learn-bar"), true);
    exam = null;
    if (examTimer) { clearInterval(examTimer); examTimer = null; }
    setHidden($("exam-bar"), true);
    showTestItem();
    return true;
  }
  function showTestItem() {
    if (!test || !test.current) return;
    testDisplayItem = test.current;
    queue = [test.current.card];
    index = 0; revealed = false; hintShown = false;
    mcCurrent = null; mcAnswered = false; mcAnsweredIndex = null; mcFeedback = "";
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
    mcCurrent = null; mcAnswered = false; mcAnsweredIndex = null; mcFeedback = "";
    if (test.done) { finishTest(); return; }
    showTestItem();
    animateNextCardIn();
  }
  function submitTestWritten() {
    if (!test || testBusy || !test.current ||
        test.current.kind !== "written") return;
    // v3.10.25: remote assessment lock blocks written-test
    // answering (feedback reveals the correct answer).
    if (remoteAssessmentBlocked()) return;
    const input = $("typed-input");
    const event = test.answer(input.value);
    if (!event) return;
    if (event.result === "empty") {
      testFeedback = t("typedEmpty"); testFeedbackKind = "near";
      renderTyped();
      input.focus();
      return;
    }
    const masteredSnap = event.grade
      ? snapshotMastered(event.card) : null;
    if (event.grade) recordMastered(event.card, event.grade);
    testFeedback = event.correct ? t("mcCorrect")
      : t("mcWrong", { a: event.correctAnswer });
    testFeedbackKind = event.correct ? "good" : "bad";
    haptic(event.correct ? "correct" : "wrong");
    if (!event.correct) {
      input.classList.remove("shake");
      void input.offsetWidth;
      input.classList.add("shake");
    }
    testBusy = true;
    render();
    const sessionAtAnswer = test;
    const tokenAtAnswer = sessionToken;  // v3.9.8: as MC
    afterFeedbackPause(950, anySheetOpen, () => {
      if (tokenAtAnswer !== sessionToken) return;
      if (test !== sessionAtAnswer) return;  // switched away
      // v3.10.25: remote lock during the pause cancels the
      // scoring and resets busy (no deadlock); the consumed
      // item settles by advancing.  A finished test tears
      // down without its answer-bearing report sheet.
      const remoteLocked = remoteAssessmentBlocked();
      if (remoteLocked) rollbackMastered(masteredSnap);
      testBusy = false;
      testFeedback = ""; testFeedbackKind = "";
      if (!test || test.done) {
        if (remoteLocked) {
          test = null; testDisplayItem = null;
          practiceKind = "normal";
          setHidden($("test-bar"), true);
          $("typed-panel").hidden = true;
          start();
        } else finishTest();
        return;
      }
      showTestItem();
    });
  }
  function finishTest() {
    const report = test ? test.report() : null;
    const config = testConfig;
    test = null; testBusy = false; testDisplayItem = null;
    testFeedback = "";
    practiceKind = "normal";
    setHidden($("test-bar"), true);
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
    const reviewFrag = document.createDocumentFragment();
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
      reviewFrag.appendChild(row);
    }
    review.appendChild(reviewFrag);
    const missedBtn = $("test-review-missed");
    missedBtn.textContent = t("testReviewMissed");
    missedBtn.disabled = !report.missedCards.length;
    missedBtn.onclick = () => {
      hideSheet("test-report-sheet");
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
      hideSheet("test-report-sheet");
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
    setText($("blocks-status"), t("blocksStatus", {
      score: blocks.score, lives: hearts, level: blocks.level,
      cleared: blocks.cleared }) + " · " +
      t("blocksBest", { score: Math.max(blocksBest(),
                                         blocks.score) }));
    setText($("blocks-submit"), t("blocksSubmit"));
    setPlaceholder($("blocks-input"), t("blocksPh"));
  }
  function setBlocksFeedback(text, kind) {
    const fb = $("blocks-feedback");
    setText(fb, text);
    const fbClass = "blocks-feedback " + (kind || "");
    if (fb.className !== fbClass) fb.className = fbClass;
  }
  function drawBlocks() {
    if (!blocks) return;
    const field = $("blocks-field");
    const block = $("blocks-block");
    if (!blocks.current) { setHidden(block, true); return; }
    setHidden(block, false);
    setText(block, speechText(blocks.prompt) || blocks.prompt);
    // Cache travel per prompt/size: reading clientHeight +
    // offsetHeight after the text write forced layout on
    // every 50ms tick.
    const travelKey = blocks.prompt + "|" +
      field.clientWidth + "x" + field.clientHeight;
    if (block._travelKey !== travelKey) {
      block._travelKey = travelKey;
      block._travel = Math.max(0,
        field.clientHeight - block.offsetHeight - 30);
    }
    const travel = block._travel;
    const transform = `translate(-50%, ${Math.round(
      blocksDrawRatio(blocks.y, prefersReducedMotion()) *
      travel)}px)`;
    if (block._transform !== transform) {
      block._transform = transform;
      block.style.transform = transform;
    }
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
      haptic("wrong");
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
    if (gameEntryBlocked()) return;
    recordBlocksBest();
    const blocksCards = practiceCards();
    if (!blocksCards.length) { scopeEmptyToast(); return; }
    blocks = createBlocksGame(blocksCards);
    if (!blocks.pool.length) {
      blocks = null;
      toast(t("blocksNo"));
      return;
    }
    bumpSession();
    $("blocks-input").value = "";
    setDisabled($("blocks-input"), false);
    setDisabled($("blocks-submit"), false);
    cancelPageExit("blocks-page");
    setHidden($("blocks-page"), false);
    pushOverlayHistory();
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
    closePage("blocks-page");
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
      haptic("correct");
      input.value = "";
      setBlocksFeedback(
        t("blocksCleared", { points: event.points }), "good");
      const block = $("blocks-block");
      block.classList.remove("pop");
      void block.offsetWidth;
      block.classList.add("pop");
    } else if (event.result === "near") {
      haptic("near");
      setBlocksFeedback(t("blocksNear"), "near");
      input.classList.remove("shake");
      void input.offsetWidth;
      input.classList.add("shake");
    } else {
      haptic("wrong");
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
    setDisabled($("blocks-input"), true);
    setDisabled($("blocks-submit"), true);
    drawBlocks();
    renderBlocksStatus();
  }
  // ---- v3.7.0: study plan card + local reminder ----
  function planInfo(precomputed) {
    return studyPlanForecast(state.cards, state.stats,
                             state.daily, state.studyPlan,
                             new Date(), precomputed || null);
  }
  function reminderText(info) {
    const r = info.reminder || {};
    const key = { streak_risk: "reminderStreakRisk",
      behind: "reminderBehind", past: "reminderPast",
      due_today: "reminderDueToday",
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
  function renderPlanCard(precomputed) {
    const info = precomputed || planInfo();
    const ring = $("plan-ring-fill");
    const circumference = 2 * Math.PI * 26;
    const dash = String(circumference);
    if (ring.style.strokeDasharray !== dash) {
      ring.style.strokeDasharray = dash;
    }
    const offset = String(
      circumference * (1 - (info.active ? info.todayRatio : 0)));
    if (ring.style.strokeDashoffset !== offset) {
      ring.style.strokeDashoffset = offset;
    }
    ring.classList.toggle("reached",
      info.active && info.todayRemaining === 0 &&
      info.todayTarget > 0);
    setText($("plan-percent"),
      (info.active ? info.todayPercent : 0) + "%");
    if (info.active) {
      setText($("plan-today"), t("planToday", {
        done: info.todayDone, target: info.todayTarget,
        new: info.newQuota, review: info.reviewQuota }));
      setText($("plan-sub"), [planStatusText(info),
        reminderText(info)].filter(Boolean).join(" · "));
    } else {
      setText($("plan-today"), t("plan"));
      setText($("plan-sub"), t("planNone"));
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
  let planBase = null;  // v3.10.18 form snapshot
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
    setText($("plan-preview"), [
      t("planToday", { done: info.todayDone,
        target: info.todayTarget, new: info.newQuota,
        review: info.reviewQuota }),
      forecast, planStatusText(info),
    ].filter(Boolean).join("\n"));
    const sw = $("plan-reminder-switch");
    sw.classList.toggle("on", planReminderOn);
    setAttr(sw, "aria-checked", String(planReminderOn));
    setText(sw, t("planReminder") +
      (planReminderOn ? " ✓" : ""));
    refreshPlanNotifyButton();
  }
  function planNotifyEffective() {
    // Stored intent alone is not on: permission can be
    // revoked in system settings after it was granted.
    return !!state.planNotify && "Notification" in window &&
      Notification.permission === "granted";
  }
  function refreshPlanNotifyButton() {
    // v3.10.469: the button is a switch with a visible
    // state.  It used to only ever turn notifications on
    // (no way back off) and showed no state at all.
    const btn = $("plan-notify");
    const on = planNotifyEffective();
    btn.classList.toggle("on", on);
    setAttr(btn, "aria-checked", String(on));
    setText(btn, t("planNotify") + (on ? " ✓" : ""));
  }
  function openPlanSheet() {
    const plan = state.studyPlan || {};
    $("plan-target").value = plan.target_date || "";
    setPlaceholder($("plan-target"), "YYYY-MM-DD");
    $("plan-daily-new").value =
      plan.daily_new ?? PLAN_DEFAULT_NEW;
    $("plan-daily-review").value =
      plan.daily_review ?? PLAN_DEFAULT_REVIEW;
    planReminderOn = plan.reminder !== false;
    planBase = state.studyPlan
      ? { ...state.studyPlan } : null;
    refreshPlanPreview();
    showSheet("plan-sheet");
  }
  function closePlanSheet() { hideSheet("plan-sheet"); }
  // ---- v3.7.0: share pack ----
  let pendingShare = null;
  function encodingWarningToast() {
    if (!lastEncodingWarning) return;
    const key = lastEncodingWarning === "gbk"
      ? "encodingGbk" : "encodingAmbiguous";
    lastEncodingWarning = null;
    setTimeout(() => toast(t(key)), 80);
  }
  function exportDisplayName() {
    // Folder practice merges cards into state.cards; exports
    // must carry the folder name, not the active deck's
    // (v3.10.384).
    if (folderPractice && folderPractice.name) {
      return folderPractice.name;
    }
    const deck = state.decks[state.activeDeck];
    return deck ? deck.name : "CardMark";
  }
  function currentSharePack() {
    return makeSharePack(state.cards, exportDisplayName());
  }
  function refreshShareSheet() {
    const pack = currentSharePack();
    $("share-current").textContent = t("shareCurrent", {
      name: pack.name, count: pack.card_count,
      images: pack.images.length }) +
      (pack.dropped_cards
        ? "\n" + t("shareDropped", { n: pack.dropped_cards })
        : "") +
      (pack.truncated_cards
        ? "\n" + t("shareTruncated",
                    { n: pack.truncated_cards })
        : "");
  }
  function openShareSheet() {
    if (assessmentBlocked()) return;
    refreshShareSheet();
    $("share-paste").value = "";
    showSheet("share-sheet");
  }
  function closeShareSheet() { hideSheet("share-sheet"); }
  async function copyShareText(text, doneKey) {
    // v3.10.492: the button says Copy, so it copies — it
    // used to open the system share sheet instead whenever
    // navigator.share existed, and cancelling that sheet
    // copied nothing while the label promised a copy
    // (desktop always copied).  Clipboard first, the old
    // execCommand path where the async clipboard is
    // unavailable, honest toast when both fail.
    try {
      await navigator.clipboard.writeText(text);
    } catch (e) {
      const box = document.createElement("textarea");
      box.value = text;
      box.style.position = "fixed";
      box.style.opacity = "0";
      document.body.appendChild(box);
      box.select();
      let ok = false;
      try { ok = document.execCommand("copy"); } catch (err) {}
      box.remove();
      if (!ok) {
        toast(t("shareCopyFailed"));
        return;
      }
    }
    closeShareSheet();
    toast(t(doneKey));
  }
  function openSharePreview(parsed) {
    if (assessmentBlocked()) return;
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
    if (parsed.droppedCards) {
      lines.push(t("shareDropped",
                   { n: parsed.droppedCards }));
    }
    if (parsed.truncatedCards) {
      lines.push(t("shareTruncated",
                   { n: parsed.truncatedCards }));
    }
    lines.push(t("sharePreviewNote"));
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
    if (!pendingShare || assessmentBlocked()) return;
    const parsed = pendingShare;
    const snapshot = snapshotState();
    pendingShare = null;
    hideSheet("share-preview-sheet");
    // v3.10.424: same-name import used to create a second
    // deck with the identical name (rename forbids that);
    // auto-rename like other imports and say the real name.
    const finalName = uniqueDeckName(parsed.name,
      state.decks.map((d) => d.name));
    state.decks.push({ name: finalName, favorite: false,
                       cards: parsed.cards });
    ensureDeckIds(state);
    switchDeck(state.decks.length - 1);
    if (!flushSaveChecked()) { rollbackState(snapshot); return; }
    toast(t("shareDone", { name: finalName,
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
    setText($("sprint-status"), t("sprintStatus", {
      seconds: Math.max(0, Math.ceil(sprint.remaining)),
      score: sprint.score, combo: sprint.combo,
      correct: sprint.correct }) + " · " +
      t("sprintBest",
        { score: Math.max(sprintBest(), sprint.score) }));
    setText($("sprint-prompt"),
      speechText(sprint.prompt) || sprint.prompt);
    setText($("sprint-submit"), t("sprintSubmit"));
    setText($("sprint-skip"), t("sprintSkip"));
    setText($("sprint-restart"), t("sprintRestart"));
    setPlaceholder($("sprint-input"), t("sprintPh"));
    if (feedback != null) {
      const fb = $("sprint-feedback");
      setText(fb, feedback);
      const fbClass = "blocks-feedback " + (kind || "");
      if (fb.className !== fbClass) fb.className = fbClass;
    }
  }
  function sprintTick() {
    if (!sprint) return;
    if (sprint.done) { finishSprint(); return; }
    renderSprint();
  }
  function openSprint() {
    if (gameEntryBlocked()) return;
    recordSprintBest();
    const sprintCards = practiceCards();
    if (!sprintCards.length) { scopeEmptyToast(); return; }
    sprint = createSprintGame(sprintCards);
    if (!sprint.pool.length) {
      sprint = null;
      toast(t("sprintNo"));
      return;
    }
    bumpSession();
    $("sprint-input").value = "";
    setDisabled($("sprint-input"), false);
    setDisabled($("sprint-submit"), false);
    setDisabled($("sprint-skip"), false);
    cancelPageExit("sprint-page");
    setHidden($("sprint-page"), false);
    pushOverlayHistory();
    activateFocusTrap("sprint-page");  // capture opener pre-input-focus
    document.body.classList.add("stats-open");
    renderSprint(t("sprintHint"), "");
    if (sprintTimer) clearInterval(sprintTimer);
    sprintTimer = setInterval(sprintTick, 100);
    $("sprint-input").focus();
  }
  function closeSprint() {
    recordSprintBest();
    closePage("sprint-page");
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
    haptic(event.result === "correct" ? "correct"
      : event.result === "near" ? "near" : "wrong");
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
    setDisabled($("sprint-input"), true);
    setDisabled($("sprint-submit"), true);
    setDisabled($("sprint-skip"), true);
  }
  function startExam(count, minutes) {
    if (currentAssessmentLock().remote) {
      toast(t("examLocked")); return;
    }
    let cards = practiceCards();
    if (!cards.length) { scopeEmptyToast(); return; }
    // v3.10.14: de-dupe identical cards — results key by
    // cardId, so duplicates made a perfect score impossible.
    const seenIds = new Set();
    cards = cards.filter((c) => {
      const id = cardId(c);
      if (seenIds.has(id)) return false;
      seenIds.add(id); return true;
    });
    // Exam questions are MC-built: an unbuildable card used
    // to enter the exam with no options and a dead Show-
    // answer button (reveal is blocked in exam), stranding
    // the question.  Filter like MC mode and say so.
    const examPool = cards.length;
    cards = mcBuildableCards(cards, state.cards);
    if (!cards.length) { toast(t("mcNo")); return; }
    const examSkipped = examPool - cards.length;
    // v3.10.459: settle/collect like startLearn above.
    settlePendingModeAnswers();
    collectLearnMissed();
    bumpSession();
    resetAgain();
    for (let i = cards.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [cards[i], cards[j]] = [cards[j], cards[i]];
    }
    queue = cards.slice(0, Math.max(1, count));
    index = 0; revealed = false; reviewed = 0; correct = 0;
    hintShown = false; mcCurrent = null; mcAnswered = false; mcAnsweredIndex = null;
    mcFeedback = "";
    practiceKind = "exam";
    typed = null; setHidden($("typed-bar"), true);
    test = null; testBusy = false; setHidden($("test-bar"), true);
    learn = null; learnQuestion = null;
    setHidden($("learn-bar"), true);
    exam = { results: {}, startedAt: Date.now(),
             limitSeconds: Math.max(60, minutes * 60),
             total: queue.length, missed: [] };
    lastExamBarKey = null;
    lastExamUrgency = null;
    if (examTimer) clearInterval(examTimer);
    examTimer = setInterval(tickExam, 250);
    pushOverlayHistory();
    tickExam();
    render();
    if (examSkipped) toast(t("mcSkipped", { n: examSkipped }));
  }
  let lastExamBarKey = null;
  let lastExamUrgency = null;
  function tickExam() {
    if (!exam) return;
    const elapsed = (Date.now() - exam.startedAt) / 1000;
    const remaining = Math.max(0, exam.limitSeconds - elapsed);
    const bar = $("exam-bar");
    setHidden(bar, false);
    const progress = examProgress({
      total: queue.length, index,
      answered: Object.keys(exam.results || {}).length,
      remainingSeconds: remaining,
      limitSeconds: exam.limitSeconds });
    // Progress track + urgency colour update every tick
    // (transform/opacity-friendly CSS var); the text itself
    // only rewrites when the second/position/answered count
    // changes, so the timer never jitters or spams AT.
    const examProgressVar = progress.elapsedRatio.toFixed(3);
    if (bar._examProgress !== examProgressVar) {
      bar._examProgress = examProgressVar;
      bar.style.setProperty("--exam-progress", examProgressVar);
    }
    bar.classList.toggle("is-warning",
      progress.urgency === "warning");
    bar.classList.toggle("is-critical",
      progress.urgency === "critical");
    // v3.10.474: announce the urgency crossing once (the
    // timer text itself stays aria-live="off").
    const urgencyAnnounce = examUrgencyAnnouncement(
      lastExamUrgency, progress.urgency);
    lastExamUrgency = progress.urgency;
    if (urgencyAnnounce) {
      announce(t(urgencyAnnounce === "critical"
        ? "examAnnounceCritical" : "examAnnounceWarning"));
    }
    const mm = Math.floor(remaining / 60);
    const ss = String(Math.floor(remaining % 60)).padStart(2, "0");
    const key = [mm, ss, progress.position, progress.answered,
                 progress.urgency, state.lang].join("|");
    if (key !== lastExamBarKey) {
      lastExamBarKey = key;
      $("exam-bar-text").textContent = t("examBarDetail",
        { time: `${mm}:${ss}`, i: progress.position,
          n: progress.total, answered: progress.answered }) +
        (progress.urgency === "critical"
          ? " · ⚠ " + t("examCritical")
          : progress.urgency === "warning"
            ? " · ⚠ " + t("examWarning") : "");
    }
    if (remaining <= 0) finishExam(true);
  }
  // v3.10.459: one settle path for every way out of a mode
  // (exit buttons already settled; switching scope/mode/deck
  // inside the 900/1200ms feedback pause dropped the answer).
  // Desktop flushes pending MC on every session-ending entry;
  // the phone now matches for Learn/MC/exam.  Match has no
  // pending answer (tiles settle on tap, best time on finish).
  function settlePendingModeAnswers() {
    const pendingExam = pendingExamAnswer;
    const pendingMc = pendingMcAnswer;
    const pendingLearn = pendingLearnAnswer;
    if (!pendingExam && !pendingMc && !pendingLearn) return;
    pendingExamAnswer = null;
    pendingMcAnswer = null;
    pendingLearnAnswer = null;
    // A remote lock that arrived during the pause cancels
    // the scoring (v3.10.25); the scheduled callback stays
    // live to reset the answered flags, so do not bump.
    if (remoteAssessmentBlocked()) return;
    // Invalidate the scheduled feedback callback first, or
    // it would grade the same answer a second time.
    const tokenBefore = sessionToken;
    bumpSession();
    if (pendingLearn && pendingLearn.token === tokenBefore &&
        pendingLearn.learn === learn &&
        current() === pendingLearn.card) {
      commitLearn(pendingLearn.ok);
    }
    if (pendingExam && pendingExam.exam === exam &&
        queue.includes(pendingExam.card) &&
        !(cardId(pendingExam.card) in exam.results)) {
      exam.results[cardId(pendingExam.card)] = pendingExam.ok;
      recordMastered(pendingExam.card, pendingExam.ok ? 3 : 1);
      reviewed++; if (pendingExam.ok) correct++;
    }
    if (pendingMc && pendingMc.token === tokenBefore &&
        current() === pendingMc.card) {
      slotSwapLockUntil = 0;
      revealed = true;
      grade(pendingMc.ok ? 3 : 1,
            { silentHaptic: true, committed: true });
    }
  }
  // v3.10.459: leaving a Learn round early by switching
  // (not just the exit button) collects wrong answers into
  // the mistake book once, like exitLearn (v3.10.392).
  function collectLearnMissed() {
    if (practiceKind !== "learn" || !learn || learn.done) return 0;
    const missed = learn.report().missedCards || [];
    for (const card of missed) recordMastered(card, 1);
    return missed.length;
  }
  function exitExam() {
    // v3.10.53: an exam can always be left — stop the
    // timer, drop the pending answer unscored, back to a
    // normal session.  Answered cards keep their grades.
    if (!exam) return;
    // v3.10.424: ending inside the feedback pause used to
    // drop the just-answered card ungraded (desktop flushes
    // it, finishExam settles it).  Settle it first.
    if (pendingExamAnswer && pendingExamAnswer.exam === exam &&
        queue.includes(pendingExamAnswer.card) &&
        !(cardId(pendingExamAnswer.card) in exam.results) &&
        !remoteAssessmentBlocked()) {
      const { card, ok } = pendingExamAnswer;
      exam.results[cardId(card)] = ok;
      recordMastered(card, ok ? 3 : 1);
      reviewed++; if (ok) correct++;
    }
    pendingExamAnswer = null;
    exam = null;
    practiceKind = "normal";
    if (examTimer) { clearInterval(examTimer); examTimer = null; }
    setHidden($("exam-bar"), true);
    $("exam-bar").classList.remove("is-warning", "is-critical");
    lastExamBarKey = null;
    lastExamUrgency = null;
    mcCurrent = null; mcAnswered = false;
    mcAnsweredIndex = null; mcFeedback = "";
    bumpSession();
    toast(t("examExited"));
    start();
  }
  // v3.10.384: Learn/MC get the same always-visible end
  // button the exam has — leaving used to mean reopening
  // the mode sheet and re-tapping the active tile.
  function exitLearn() {
    if (practiceKind !== "learn" || !learn) return;
    // v3.10.427: settle a self-grade still in its exit
    // transition before leaving (desktop commits at once).
    // The flush may finish the round — then the done screen
    // is already up and there is nothing left to exit.
    if (pendingLearnAnswer &&
        pendingLearnAnswer.token === sessionToken &&
        pendingLearnAnswer.learn === learn &&
        current() === pendingLearnAnswer.card &&
        !remoteAssessmentBlocked()) {
      commitLearn(pendingLearnAnswer.ok);
      if (practiceKind !== "learn" || !learn) return;
    }
    pendingLearnAnswer = null;
    // v3.10.392: wrong answers on unmastered cards used to
    // vanish on early exit — record Again once per missed
    // card so the mistake book collects them.
    const missed = learn.report().missedCards || [];
    for (const card of missed) recordMastered(card, 1);
    learn = null; learnQuestion = null;
    practiceKind = "normal";
    setHidden($("learn-bar"), true);
    bumpSession();
    toast(missed.length
      ? t("learnExitedMissed", { n: missed.length })
      : t("learnExited"));
    start();
  }
  function exitMc() {
    if (practiceKind !== "mc") return;
    // v3.10.393: ending MC inside the 900/1200ms feedback
    // pause used to drop the just-answered card ungraded
    // (desktop flushes it).  Settle it first, then leave.
    if (pendingMcAnswer &&
        pendingMcAnswer.token === sessionToken &&
        current() === pendingMcAnswer.card &&
        !remoteAssessmentBlocked()) {
      const pending = pendingMcAnswer;
      pendingMcAnswer = null;
      slotSwapLockUntil = 0;
      revealed = true;
      grade(pending.ok ? 3 : 1,
            { silentHaptic: true, committed: true });
    }
    pendingMcAnswer = null;
    practiceKind = "normal";
    $("mc-bar").hidden = true;
    mcCurrent = null; mcAnswered = false;
    mcAnsweredIndex = null; mcFeedback = "";
    bumpSession();
    toast(t("mcExited"));
    start();
  }
  function finishExam(timeUp) {
    if (!exam) return;
    // v3.10.12: time-up inside the 950ms MC feedback pause
    // discarded the just-answered question.  Commit it first.
    if (pendingExamAnswer && pendingExamAnswer.exam === exam &&
        queue.includes(pendingExamAnswer.card) &&
        !(cardId(pendingExamAnswer.card) in exam.results)) {
      const { card, ok } = pendingExamAnswer;
      pendingExamAnswer = null;
      // v3.10.25: a remote lock at this commit cancels the
      // pending scoring instead of settling it.
      if (!remoteAssessmentBlocked()) {
        exam.results[cardId(card)] = ok;
        recordMastered(card, ok ? 3 : 1);
        reviewed++; if (ok) correct++;
      }
      mcCurrent = null; mcAnswered = false;
      mcAnsweredIndex = null; mcFeedback = "";
    }
    pendingExamAnswer = null;
    const elapsed = Math.min((Date.now() - exam.startedAt) / 1000,
                             exam.limitSeconds);
    const report = examReport(exam.total, exam.results, elapsed,
                              exam.limitSeconds);
    const missed = queue.filter((c) => !exam.results[cardId(c)]);
    exam = null;
    practiceKind = "normal";
    if (examTimer) { clearInterval(examTimer); examTimer = null; }
    setHidden($("exam-bar"), true);
    $("exam-bar").classList.remove("is-warning", "is-critical");
    lastExamBarKey = null;
    lastExamUrgency = null;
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
        (report.total > report.answered
          ? " · " + t("examUnanswered",
              { n: report.total - report.answered }) : "") +
        (missed.length ? "\n" + missed.slice(0, 8).map((c) =>
          "• " + speechText(c.q).slice(0, 40) + " → " +
          speechText(c.a).slice(0, 40)).join("\n") +
          (missed.length > 8
            ? "\n" + t("examMissedMore",
                { n: missed.length - 8 }) : "") : ""),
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
  function scopeFeedback() {
    if (!queue.length) { scopeEmptyToast(); return; }
    const scopeKeys = { all: "all", due: "dueM",
      missed: "missed", favorites: "fav", leeches: "leeches",
      mistakes: "mistakes" };
    toast(t("scopeStarted", {
      mode: t(scopeKeys[cleanScope(state.mode)]),
      n: queue.length }));
  }
  document.querySelectorAll(".mode.scope[data-mode]").forEach((b) =>
    b.addEventListener("click", () => {
      // v3.10.18:: scope chips restart the queue — a remote
      // assessment lock must block them like deck switching.
      if (remoteAssessmentBlocked()) return;
      state.mode = cleanScope(b.dataset.mode); start();
      scopeFeedback();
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
  $("more-close").addEventListener("click", () => closeMoreSheet(true));
  $("more-sheet").addEventListener("click", (e) => {
    // v3.10.12: the haptics switch toggles in place — closing
    // the menu on tap hid the state it just changed.
    if (e.target.closest("#haptics-toggle")) return;
    if (e.target.closest(".more-row") ||
        e.target.matches('input[type="file"]')) {
      resumePhotoAfterKey = false;
      closeMoreSheet();
    } else if (e.target === $("more-sheet")) closeMoreSheet(true);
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
    if (remoteAssessmentBlocked()) return;
    const summary = starredSummary(state.cards, state.stats);
    if (!summary.starred) { toast(t("starredEmpty")); return; }
    state.mode = "favorites";
    closeModeSheet();
    start();
    toast(t("starredStarted", { n: summary.starred }));
  });
  $("mistakes-practice").addEventListener("click", () => {
    if (remoteAssessmentBlocked()) return;
    const summary = mistakeSummary(state.cards, state.stats);
    if (!summary.mistakes) { toast(t("mistakesEmpty")); return; }
    state.mode = "mistakes";
    closeModeSheet();
    start();
    // v3.10.444: Shuffle reshuffles the queue in start(),
    // so the start toast must not still claim weakest-first.
    toast(t(state.shuffle ? "mistakesStartedShuffled"
            : "mistakesStarted", { n: summary.mistakes }));
  });
  $("shuffle").addEventListener("click", () => {
    if (remoteAssessmentBlocked()) return;
    state.shuffle = !state.shuffle; start();
    toast(t(state.shuffle ? "shuffleOn" : "shuffleOff"));
  });
  // v3.7.2 (M4): render() re-applies doneScreen; the test
  // report sheet re-renders from lastTestReport when open.
  function refreshAfterLangTheme() {
    const activeId = document.activeElement &&
      document.activeElement.id;
    render({ chromeOnly: true });
    renderThemePicker();
    if (activeId && document.activeElement === document.body) {
      const back = $(activeId);
      if (back) back.focus({ preventScroll: true });
    }
    if (lastTestReport && !$("test-report-sheet").hidden) {
      renderTestReport(lastTestReport.report,
                       lastTestReport.config);
    }
  }
  $("lang").addEventListener("click", () => {
    state.lang = state.lang === "zh" ? "en" : "zh";
    refreshAfterLangTheme();
  });

  function renderThemePicker() {
    const grid = $("theme-grid");
    if (!grid) return;
    // v3.10.396: rebuilding the grid used to drop keyboard
    // focus to <body> on every pick (the focused swatch was
    // removed), so keyboard / screen-reader users lost their
    // place in the 24-theme menu.  Remember which swatch had
    // focus and restore it on the rebuilt one; opening the
    // sheet (focus elsewhere) never steals focus.
    const focused = document.activeElement;
    const focusTheme = focused && grid.contains(focused)
      ? focused.dataset.theme : null;
    grid.innerHTML = "";
    const en = state.lang === "en";
    for (const th of THEMES) {
      const b = document.createElement("button");
      b.type = "button";
      b.dataset.theme = th.id;
      b.className = "theme-swatch" + (state.theme === th.id ? " on" : "");
      b.setAttribute("aria-pressed", String(state.theme === th.id));
      const fg = th.dark ? "#f5f5f7" : "#23211f";
      // v3.10.436: preview button text uses the theme's
      // real accent-fg (dark themes used bg, close but not
      // the colour the button actually renders).
      const accFg = th.accFg;
      b.innerHTML =
        '<span class="theme-preview" style="background:' + th.bg + '">' +
        '<span class="tp-card" style="background:' + th.panel +
        ';color:' + fg + '">' + (en ? "Aa Card" : "Aa 字卡") + '</span>' +
        '<span class="tp-btn" style="background:' + th.accent +
        ';color:' + accFg + '">' + (en ? "Start" : "開始") + '</span></span>' +
        '<span class="theme-name"><span>' +
        th[en ? "en" : "zh"] + '</span>' +
        (state.theme === th.id
          ? '<span class="theme-check" aria-hidden="true">✓</span>'
          : '') + '</span>';
      b.addEventListener("click", () => {
        if (state.theme === th.id) return;
        beginThemeSwitch();
        state.theme = th.id;
        if (th.dark) state.themeDark = th.id;
        else state.themeLight = th.id;
        applyTheme();
        refreshAfterLangTheme();
        renderThemePicker();
      });
      grid.appendChild(b);
    }
    if (focusTheme) {
      const back = grid.querySelector(
        '[data-theme="' + focusTheme + '"]');
      if (back) back.focus({ preventScroll: true });
    }
  }
  let themeSwitchTimer = 0;
  function beginThemeSwitch() {
    // v3.10.384: crossfade every surface together.  Only
    // body/pills transitioned before; card/dashboard/sheet
    // snapped, so mid-toggle was grey body + dark cards +
    // light pills.  The class is temporary (380ms) so the
    // transition cost is not paid on every state change;
    // the reflow makes the class take effect before the
    // variables flip, and the timer resets on rapid
    // re-toggles.  Reduced motion flips instantly.
    const root = document.documentElement;
    if (!prefersReducedMotion()) {
      root.classList.add("theme-switching");
      void root.offsetHeight;
      clearTimeout(themeSwitchTimer);
      themeSwitchTimer = setTimeout(() =>
        root.classList.remove("theme-switching"), 380);
    }
  }
  $("theme").addEventListener("click", () => {
    beginThemeSwitch();
    // Main button flips light/night only (colour themes live
    // in More), but flipping back returns to the remembered
    // pick for that side instead of plain light/night.
    Object.assign(state, toggleThemeChoice(state));
    applyTheme();  // render() saves state (theme persists)
    refreshAfterLangTheme();
  });
  // v3.4.3: ONLY this button reveals the answer.  Tapping the
  // card body does nothing (no reveal/hide, no animation).
  function revealAnswer() {
    if (remoteAssessmentBlocked()) return;
    if (practiceKind === "exam" || practiceKind === "mc") return;
    if (slotInputLocked(slotSwapLockUntil, Date.now())) return;
    if (!current() || revealed) return;
    if (practiceKind !== "normal" && mcCurrent) return;
    if (TYPED_MODES.includes(practiceKind) ||
        practiceKind === "test") return;
    revealed = true;
    slotSwapLockUntil = Date.now() + SLOT_SWAP_LOCK_MS;
    const hadFocus = document.activeElement === $("reveal") ||
      document.activeElement === document.body;
    // v3.10.384: morph the card height as the answer lands
    // instead of the whole column jumping in one frame
    // while the answer rises.  #card is overflow:hidden, so
    // the growing answer is revealed by the morph itself.
    const cardNode = $("card");
    const fromH = cardNode ? cardNode.offsetHeight : 0;
    render();
    if (cardNode && fromH &&
        typeof cardNode.animate === "function") {
      // v3.10.453: capped like the sheet morph — a photo or
      // long answer snaps instead of laying out the column
      // every frame; the answer rise below still glides.
      const morph = heightMorphPlan(
        fromH, cardNode.offsetHeight, prefersReducedMotion());
      if (morph) {
        revealAnims.push(cardNode.animate([
          { height: morph.from + "px" },
          { height: morph.to + "px" },
        ], { duration: 340,
             easing: "cubic-bezier(.32,.72,0,1)" }));
      }
    }
    // v3.10.111: the answer rises in (380ms spring, same
    // rhythm as the grade slot) instead of popping at full
    // opacity while only the grades animated.
    if (!prefersReducedMotion()) {
      document.querySelectorAll(
        "#card .answer-label, #card .a").forEach((el) => {
          if (typeof el.animate === "function") {
            revealAnims.push(el.animate([
              { opacity: 0,
                transform: "translate3d(0,10px,0)" },
              { opacity: 1,
                transform: "translate3d(0,0,0)" },
            ], { duration: 380,
                 easing: "cubic-bezier(.22,1.15,.36,1)" }));
          }
        });
    }
    // The reveal button hides itself: hand focus to the
    // grade row (the answer itself is announced by the
    // card live region), never drop it to <body>.
    if (hadFocus && !$("grades").hidden) {
      const first = GRADE_NODES[0];
      if (first && !first.disabled) {
        first.focus({ preventScroll: true });
      }
    }
  }
  $("haptics-toggle").addEventListener("click", () => {
    state.haptics = state.haptics === false;
    refreshHapticsRow();
    save();
    if (state.haptics) haptic("tap");  // feel what you turned on
  });
  $("reveal").addEventListener("click", revealAnswer);
  GRADE_NODES.forEach((b) =>
    b.addEventListener("click", () => {
      grade(Number(b.dataset.grade));
      focusStudyFlow();
    }));
  $("star").addEventListener("click", () => {
    const card = current(); if (!card) return;
    const id = cardId(card);
    const rec = state.stats[id] || (state.stats[id] = {});
    const wasStarred = recordFavorite(rec);
    popFavoriteKeys(rec);
    if (!wasStarred) rec.favorite = true;
    render();
    // v3.10.25: success toast only after a checked flush.
    if (flushOrWarn()) {
      toast(t(rec.favorite ? "starOn" : "starOff"));
    }
  });
  $("again").addEventListener("click", () => {
    if (remoteAssessmentBlocked()) return;
    start();
    focusStudyFlow();
  });
  $("hint").addEventListener("click", () => {
    if (remoteAssessmentBlocked()) return;
    if (!current() || revealed || practiceKind === "test" ||
        practiceKind === "learn" ||
        TYPED_MODES.includes(practiceKind)) return;
    hintShown = true; render();  // hint only — answer stays hidden
    if (!prefersReducedMotion()) {
      document.querySelectorAll(
        "#card .answer-label, #card .hint-text")
        .forEach((el) => {
          if (typeof el.animate === "function") {
            revealAnims.push(el.animate([
              { opacity: 0,
                transform: "translate3d(0,8px,0)" },
              { opacity: 1,
                transform: "translate3d(0,0,0)" },
            ], { duration: 340,
                 easing: "cubic-bezier(.22,1.15,.36,1)" }));
          }
        });
    }
    // The hint button disables itself once shown.
    if (document.activeElement === document.body) {
      $("reveal").focus({ preventScroll: true });
    }
  });
  $("next").addEventListener("click", () => {
    if (gradeAdvanceBusy) return;
    if (mcAnswered) return;  // v3.10.14: feedback pause commits first
    if (remoteAssessmentBlocked()) return;
    if (!current() || practiceKind === "test" ||
        practiceKind === "learn" ||
        TYPED_MODES.includes(practiceKind)) return;
    // v3.10.384: skip travels like a grade (200ms exit,
    // commit, 420ms spring entrance) instead of hard-cutting;
    // guards re-checked at commit like grade().
    const token = sessionToken, skipId = cardId(current());
    gradeAdvanceBusy = true;
    transitionAdvance(() => {
      gradeAdvanceBusy = false;
      const now = current();
      if (token !== sessionToken || !now ||
          cardId(now) !== skipId ||
          remoteAssessmentBlocked()) return;
      index++; revealed = false; hintShown = false;  // skip: no grading
      mcCurrent = null; mcAnswered = false; mcAnsweredIndex = null; mcFeedback = "";
      if (exam && index >= queue.length) {
        finishExam(false);
        focusStudyFlow();
        return;
      }
      render();
      animateNextCardIn();
      if (!$("done").hidden) focusStudyFlow();
    });
  });
  $("speak-q").addEventListener("click", () => speak("question"));
  $("speak-a").addEventListener("click", () => speak("answer"));
  $("mc-mode").addEventListener("click", () => {
    if (remoteAssessmentBlocked()) return;
    if (practiceKind === "mc") { exitMc(); return; }
    const mcPool = practiceCards();
    if (!mcPool.length) { scopeEmptyToast(); return; }
    // v3.10.384: never enter MC on cards with no possible
    // options — that degraded silently to flip+grade under
    // a Multiple-choice label.  Ask only buildable cards
    // and say how many were skipped.
    const mcCards = mcBuildableCards(mcPool, state.cards);
    if (!mcCards.length) { toast(t("mcNo")); return; }
    const mcSkipped = mcPool.length - mcCards.length;
    // v3.10.459: settle/collect before learn/exam are
    // cleared below (start() would find nothing left).
    settlePendingModeAnswers();
    collectLearnMissed();
    learn = null; learnQuestion = null;
    typed = null; setHidden($("typed-bar"), true);
    test = null; testBusy = false; setHidden($("test-bar"), true);
    setHidden($("learn-bar"), true);
    // v3.7.2 QA (M5): leaving an exam for MC must stop its
    // timer, or finishExam would hijack the MC session later.
    exam = null;
    if (examTimer) { clearInterval(examTimer); examTimer = null; }
    setHidden($("exam-bar"), true);
    practiceKind = "mc";
    start(null, true, mcCards);
    if (mcSkipped) toast(t("mcSkipped", { n: mcSkipped }));
  });
  let examAvailable = null;
  function refreshExamHint() {
    // Cached at sheet open: typing in count/minutes used to
    // re-filter the whole deck per keystroke for a hint.
    // v3.10.495: a cross-tab sync clears the cache while
    // the sheet is open — recompute the buildable count
    // (and re-cache it) instead of overstating it as every
    // practice card.
    if (examAvailable == null) {
      examAvailable = mcBuildableCards(
        practiceCards(), state.cards).length;
    }
    const available = examAvailable;
    const count = Math.min(available,
      Math.max(1, parseInt($("exam-count").value, 10) || 20));
    const minutes = Math.max(1,
      parseFloat($("exam-minutes").value) || 10);
    setText($("exam-hint"), t("examHint", { available, count,
      minutes: Math.round(minutes * 10) / 10,
      seconds: count ? Math.round(minutes * 60 / count) : 0 }));
  }
  $("exam-count").addEventListener("input", refreshExamHint);
  $("exam-minutes").addEventListener("input", refreshExamHint);
  $("exam-mode").addEventListener("click", () => {
    const examPool = practiceCards();
    examAvailable = mcBuildableCards(examPool, state.cards).length;
    if (!examAvailable) {
      if (examPool.length) toast(t("mcNo"));
      else scopeEmptyToast();
      return;
    }
    setText($("exam-title"), t("examTitle"));
    setText($("exam-count-label"), t("examCount"));
    setText($("exam-minutes-label"), t("examMinutes"));
    setText($("exam-start"), t("examStart"));
    refreshExamHint();
    showSheet("exam-sheet");
  });
  $("exam-cancel").addEventListener("click", () => {
    hideSheet("exam-sheet");
  });
  $("exam-start").addEventListener("click", () => {
    const count = Math.max(1, parseInt($("exam-count").value) || 20);
    const minutes = Math.max(1, parseFloat($("exam-minutes").value) || 10);
    hideSheet("exam-sheet");
    startExam(count, minutes);
  });
  $("learn-mode").addEventListener("click", () => {
    if (practiceKind === "learn") { exitLearn(); return; }
    startLearn();
  });
  $("match-mode").addEventListener("click", openMatch);
  document.querySelectorAll("#test-kind-grid .test-kind").forEach((btn) =>
    btn.addEventListener("click", () => {
      const kind = btn.dataset.kind;
      if (testKindsPicked.has(kind)) testKindsPicked.delete(kind);
      else testKindsPicked.add(kind);
      btn.classList.toggle("on", testKindsPicked.has(kind));
      btn.setAttribute("aria-pressed",
                       String(testKindsPicked.has(kind)));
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
    hideSheet("test-report-sheet");
  });
  $("blocks-close").addEventListener("click", closeBlocks);
  $("exam-exit").addEventListener("click", exitExam);
  $("learn-exit").addEventListener("click", exitLearn);
  $("mc-exit").addEventListener("click", exitMc);
  // v3.10.54 drop-to-import: drag files over the window for
  // a restrained overlay; drop routes each file into the
  // existing import input (same guards/flows as picking).
  let dragDepth = 0;
  const dropOverlay = $("drop-overlay");
  const dragTypes = (e) => [...(e.dataTransfer?.types || [])];
  const dragHasFiles = (e) => dragTypes(e).includes("Files");
  // v3.10.493: dragging a link or an image out of another
  // window carries no Files, so nothing prevented the drop
  // and the browser navigated away from the app to the
  // link.  Refuse it plainly instead -- unless the drop
  // lands in a text field, where dragging text in is the
  // user's own editing and stays native.
  const dragIsLink = (e) => !dragHasFiles(e) &&
    dragTypes(e).includes("text/uri-list") &&
    !(e.target && e.target.closest &&
      e.target.closest("input, textarea, [contenteditable]"));
  const hideDropOverlay = () => {
    dragDepth = 0;
    dropOverlay.hidden = true;
  };
  window.addEventListener("dragenter", (e) => {
    if (!dragHasFiles(e)) return;
    e.preventDefault();
    dragDepth++;
    dropOverlay.querySelector(".drop-hint").textContent =
      t("dropHint");
    dropOverlay.hidden = false;
  });
  window.addEventListener("dragover", (e) => {
    if (dragHasFiles(e)) {
      e.preventDefault();
      e.dataTransfer.dropEffect = "copy";
    } else if (dragIsLink(e)) {
      e.preventDefault();
      e.dataTransfer.dropEffect = "none";
    }
  });
  window.addEventListener("dragleave", (e) => {
    if (!dragHasFiles(e)) return;
    // Leaving the window itself (relatedTarget null) always
    // ends the drag; counting child enter/leave pairs alone
    // leaked depth when the node under the cursor was
    // re-rendered mid-drag, leaving the scrim up for good.
    if (!e.relatedTarget) { hideDropOverlay(); return; }
    dragDepth = Math.max(0, dragDepth - 1);
    if (!dragDepth) dropOverlay.hidden = true;
  });
  window.addEventListener("dragend", hideDropOverlay);
  window.addEventListener("drop", (e) => {
    if (dragIsLink(e)) {
      e.preventDefault();
      hideDropOverlay();
      toast(t("dropNotFile"));
      return;
    }
    if (!dragHasFiles(e)) return;
    e.preventDefault();
    hideDropOverlay();
    // A dropped folder arrives as a file entry too; naming
    // it beats routing "decks.md" the folder into an import
    // that then fails as if the deck were damaged.
    const dropped = [];
    for (const item of [...(e.dataTransfer.items || [])]) {
      if (item.kind !== "file") continue;
      const file = item.getAsFile();
      if (!file) continue;
      let isDirectory = false;
      try {
        isDirectory = Boolean(
          item.webkitGetAsEntry?.()?.isDirectory);
      } catch (err) { /* entry API unavailable: route by name */ }
      dropped.push({ name: file.name, type: file.type,
                     isDirectory, file });
    }
    if (!dropped.length)
      for (const file of e.dataTransfer.files)
        dropped.push({ name: file.name, type: file.type,
                       isDirectory: false, file });
    const plan = planDrop(dropped);
    for (const [route, routed] of plan.groups) {
      const input = $(route);
      try {
        const dt = new DataTransfer();
        routed.forEach((f) => dt.items.add(f.file || f));
        input.files = dt.files;
      } catch (err) { continue; }
      input.dispatchEvent(new Event("change",
        { bubbles: true }));
    }
    const notes = [];
    if (plan.folders.length)
      notes.push(t("dropFolder", { n: plan.folders.length }));
    if (plan.skipped.length)
      notes.push(t("dropOnlyFirst",
        { n: plan.skipped.length }));
    if (plan.unknown.length) notes.push(t("dropUnknown"));
    if (notes.length) {
      const msg = notes.join("；");
      // After an import dispatch its reading/summary toast
      // would erase this note in the same breath; let that
      // land first, then say what was left out.
      if (plan.groups.length) setTimeout(() => toast(msg), 3000);
      else toast(msg);
    }
  });
  // v3.10.53: Android/browser back leaves the topmost mode
  // instead of the app.  Opening a game/exam pushes one
  // history entry; popstate closes that mode only.
  let overlayHistoryPushed = false;
  function pushOverlayHistory() {
    try {
      history.pushState({ cardmarkOverlay: true }, "");
      overlayHistoryPushed = true;
    } catch (e) { /* file:// etc: Esc/close still work */ }
  }
  window.addEventListener("popstate", () => {
    if (!overlayHistoryPushed) return;
    overlayHistoryPushed = false;
    if (!$("blocks-page").hidden) { closeBlocks(); return; }
    if (!$("match-page").hidden) { closeMatch(); return; }
    if (!$("sprint-page").hidden) { closeSprint(); return; }
    if (exam) exitExam();
  });
  $("blocks-restart").addEventListener("click", openBlocks);
  $("blocks-submit").addEventListener("click", submitBlocks);
  $("blocks-input").addEventListener("keydown", (e) => {
    // v3.10.64: Enter confirming an IME candidate is not submit.
    if (imeKey(e)) return;
    if (e.key === "Enter") submitBlocks();
  });
  // v3.7.0 plan / share / sprint controls
  $("sprint-close").addEventListener("click", closeSprint);
  $("sprint-restart").addEventListener("click", openSprint);
  $("sprint-submit").addEventListener("click", submitSprint);
  $("sprint-skip").addEventListener("click", skipSprint);
  $("sprint-input").addEventListener("keydown", (e) => {
    if (imeKey(e)) return;
    if (e.key === "Enter") submitSprint();
  });
  // ---- v3.7.2: today's picks + deck cover sheet ----
  function todayInfo(precomputed, agg) {
    return todayRecommendation(state.cards, state.stats,
                               state.daily, state.studyPlan,
                               new Date(), precomputed,
                               agg ? agg.today : null);
  }
  // In-progress normal/MC session the user can pick straight
  // back up (restored on reload, or simply mid-queue).  The
  // today card surfaces it as its own one-tap target next to
  // the today's-picks start pill — no extra toolbar button.
  function resumeInfo() {
    if (exam || folderPractice || doneScreen) return null;
    if (practiceKind !== "normal" && practiceKind !== "mc") {
      return null;
    }
    if (!queue.length || index <= 0 || index >= queue.length) {
      return null;
    }
    return { i: index + 1, n: queue.length, reviewed };
  }
  function continueLast() {
    const info = resumeInfo();
    if (!info) { startToday(); return; }
    closeModeSheet();
    $("card-wrap").scrollIntoView({
      behavior: reducedMotionScrollBehavior(
        prefersReducedMotion()), block: "center" });
    const reveal = $("reveal");
    if (reveal && !reveal.hidden) {
      reveal.focus({ preventScroll: true });
    }
    toast(t("sessionRestored", { i: info.i, n: info.n }));
  }
  function renderTodayCard(precomputed, agg, recOverride) {
    const rec = recOverride || todayInfo(precomputed, agg);
    const deck = state.decks[state.activeDeck] || {};
    ensureDeckIds(state);
    const cover = deckCoverFor(state.deckCovers, deck.id);
    const coverBtn = $("today-cover");
    if (coverBtn.dataset.glyph !== cover.glyph) {
      coverBtn.dataset.glyph = cover.glyph;
      coverBtn.innerHTML = svgIcon(cover.glyph);
    }
    if (coverBtn.style.background !== cover.colorHex) {
      coverBtn.style.background = cover.colorHex;
    }
    if (coverBtn.style.color !== cover.glyphColor) {
      coverBtn.style.color = cover.glyphColor;
    }
    const resume = resumeInfo();
    const mix = rec.total
      ? t("todayMix", { mistakes: rec.mistakes, due: rec.due,
                        new: rec.new })
      : t(todayEmptyKind(state.cards.length, rec.total)
            === "deck" ? "todayNoCards" : "todayEmpty");
    const title = resume
      ? t("continueTitle") + (deck.name ? " · " + deck.name : "")
      : t("todayTitle") + (deck.name ? " · " + deck.name : "");
    const mixText = resume
      ? t("continueMix", resume) + " · " + mix
      : mix;
    setText($("today-title"), title);
    setText($("today-mix"), mixText);
    const card = document.querySelector(".today-card");
    if (card) card.classList.toggle("has-resume", !!resume);
    const main = $("today-main");
    main.disabled = !resume && !rec.total;
    // Keep the visible title/mix in the accessible name:
    // a bare "start" label hid which deck and what mix.
    setAttr(main, "aria-label",
      t(resume ? "ariaContinue" : "ariaTodayStart") +
      "\uFF1A" + title + "\uFF0C" + mixText);
    const startBtn = $("today-start");
    setText(startBtn, t("todayStart", { count: rec.total }));
    startBtn.disabled = !rec.total;
    if (startBtn.hasAttribute("aria-label")) {
      startBtn.removeAttribute("aria-label");
    }
  }
  function startToday() {
    if (remoteAssessmentBlocked()) return;
    const rec = todayInfo();
    if (!rec.total) { toast(t(state.cards.length ? "todayNone" : "todayNoCards")); return; }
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
    preview.innerHTML = svgIcon(DECK_COVER_GLYPHS[coverEditing.icon]);
    preview.style.background = hex;
    preview.style.color =
      deckCoverGlyphColor(coverEditing.color);
    $("cover-hint").textContent =
      t("coverHint", { name: coverEditing.name });
    // v3.10.13: radiogroup pattern — only the checked option
    // is in Tab order; arrows/Home/End move, select and focus.
    document.querySelectorAll(".cover-swatch").forEach((btn) => {
      const on = btn.dataset.color === coverEditing.color;
      btn.textContent = on ? "✓" : "";
      btn.setAttribute("aria-checked", String(on));
      btn.tabIndex = on ? 0 : -1;
    });
    document.querySelectorAll(".cover-icon-btn").forEach((btn) => {
      const on = btn.dataset.icon === coverEditing.icon;
      btn.classList.toggle("on", on);
      btn.setAttribute("aria-checked", String(on));
      btn.tabIndex = on ? 0 : -1;
    });
  }
  function openCoverSheet(deckId, deckName) {
    ensureDeckIds(state);
    const cover = deckCoverFor(state.deckCovers, deckId);
    coverEditing = { deckId, name: deckName || "",
                     color: cover.color, icon: cover.icon,
                     base: { color: cover.color,
                             icon: cover.icon } };
    const colors = $("cover-colors");
    colors.innerHTML = "";
    for (const [name, hex] of DECK_COVER_COLORS) {
      const btn = document.createElement("button");
      btn.className = "cover-swatch";
      btn.dataset.color = name;
      btn.style.background = hex;
      btn.setAttribute("role", "radio");
      btn.setAttribute("aria-label",
        t("coverColor") + "：" +
        deckCoverLabel("color", name, state.lang));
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
      btn.innerHTML = svgIcon(DECK_COVER_GLYPHS[name]);
      btn.setAttribute("role", "radio");
      btn.setAttribute("aria-label",
        t("coverIcon") + "：" +
        deckCoverLabel("icon", name, state.lang));
      btn.addEventListener("click", () => {
        coverEditing.icon = name;
        paintCoverSheet();
      });
      icons.appendChild(btn);
    }
    const radioKeys = (container, selector, pick) => {
      container.onkeydown = (e) => {
        const buttons = [...container.querySelectorAll(selector)];
        const at = buttons.indexOf(document.activeElement);
        if (at < 0) return;
        const next = radioGroupTarget(buttons.length, at, e.key);
        if (next === null) return;
        e.preventDefault();
        pick(buttons[next]);
        paintCoverSheet();
        buttons[next].focus();
      };
    };
    radioKeys(colors, ".cover-swatch",
              (btn) => { coverEditing.color = btn.dataset.color; });
    radioKeys(icons, ".cover-icon-btn",
              (btn) => { coverEditing.icon = btn.dataset.icon; });
    paintCoverSheet();
    showSheet("cover-sheet");
  }
  function closeCoverSheet() { hideSheet("cover-sheet"); }
  $("today-start").addEventListener("click", startToday);
  // The whole title/mix area is the same one tap: continue
  // when a session is in progress, otherwise today's picks.
  $("today-main").addEventListener("click", () => {
    if (resumeInfo()) continueLast();
    else startToday();
  });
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
    // v3.10.17: apply only fields the user changed — the
    // other tab's icon/colour survives an untouched save.
    const now = deckCoverFor(state.deckCovers,
                             coverEditing.deckId);
    const base = coverEditing.base || now;
    state.deckCovers = setDeckCover(state.deckCovers,
      coverEditing.deckId,
      coverEditing.color !== base.color
        ? coverEditing.color : now.color,
      coverEditing.icon !== base.icon
        ? coverEditing.icon : now.icon);
    closeCoverSheet(); render();
    if (flushOrWarn()) toast(t("coverSaved"));
  });
  $("cover-reset").addEventListener("click", () => {
    if (!coverEditing) return;
    const now = deckCoverFor(state.deckCovers,
                             coverEditing.deckId);
    const base = coverEditing.base || now;
    if (now.color !== base.color || now.icon !== base.icon) {
      // Remote changed it while the sheet was open: keep it.
      closeCoverSheet(); render();
      toast(t("changedElsewhere"));
      return;
    }
    state.deckCovers = setDeckCover(state.deckCovers,
      coverEditing.deckId, null, null);
    closeCoverSheet(); render();
    if (flushOrWarn()) toast(t("coverSaved"));
  });
  $("plan-card").addEventListener("click", openPlanSheet);
  $("plan-open").addEventListener("click", openPlanSheet);
  $("plan-cancel").addEventListener("click", closePlanSheet);
  $("plan-sheet").addEventListener("click", (e) => {
    if (e.target === $("plan-sheet")) closePlanSheet();
  });
  const debouncedPlanPreview = createDebouncer(
    refreshPlanPreview, SEARCH_DEBOUNCE_MS);
  for (const id of ["plan-target", "plan-daily-new",
                    "plan-daily-review"]) {
    $(id).addEventListener("input",
      () => debouncedPlanPreview.schedule());
  }
  $("plan-reminder-switch").addEventListener("click", () => {
    planReminderOn = !planReminderOn;
    refreshPlanPreview();
  });
  $("plan-notify").addEventListener("click", async () => {
    // Permission is requested only from this user gesture;
    // without it (or without Notification support) the plan
    // reminder stays an in-app toast.
    // v3.10.469: tapping while on turns it off again (it
    // used to re-request permission and fire a notification
    // on the spot, even with the reminder switch off, the
    // plan done, or today's reminder already shown — and
    // there was no way to turn notifications back off).
    // Enabling sends nothing now; the next app open reminds
    // at most once a day, like the toast.
    if (planNotifyEffective()) {
      state.planNotify = false;
      save();
      refreshPlanNotifyButton();
      toast(t("planNotifyDisabled"));
      return;
    }
    if (!("Notification" in window)) {
      state.planNotify = false;
      save();
      refreshPlanNotifyButton();
      toast(t("planNotifyOff"));
      return;
    }
    try {
      const permission = await Notification.requestPermission();
      state.planNotify = permission === "granted";
      save();
      refreshPlanNotifyButton();
      toast(t(state.planNotify ? "planNotifyOn"
                               : "planNotifyOff"));
    } catch (e) {
      state.planNotify = false;
      save();
      refreshPlanNotifyButton();
      toast(t("planNotifyOff"));
    }
  });
  $("plan-save").addEventListener("click", () => {
    const target = $("plan-target").value.trim();
    if (target && !isIsoDay(target)) {
      toast(t("planBadDate"));
      return;
    }
    // v3.10.432: an empty quota box healed back to the
    // 10/50 defaults and over-cap values clamped, closing
    // as if saved as typed; keep the sheet open instead.
    for (const [id, cap] of [["plan-daily-new", PLAN_MAX_NEW],
                             ["plan-daily-review",
                              PLAN_MAX_REVIEW]]) {
      if (planQuotaInputProblem($(id).value, cap)) {
        toast(t("planQuotaBad"));
        $(id).focus();
        return;
      }
    }
    // v3.10.17: only fields the user changed are applied;
    // untouched fields keep the other tab's newer values,
    // and a remotely deleted plan is not resurrected by an
    // untouched save.
    const draft = draftPlan();
    if (planBase && !state.studyPlan &&
        JSON.stringify(draft) ===
          JSON.stringify(cleanStudyPlan(planBase))) {
      closePlanSheet(); render();
      toast(t("changedElsewhere"));
      return;
    }
    if (planBase && state.studyPlan) {
      const mergedPlan = { ...state.studyPlan };
      for (const f of ["target_date", "daily_new",
                       "daily_review", "reminder"]) {
        if (draft[f] !== cleanStudyPlan(planBase)[f]) {
          mergedPlan[f] = draft[f];
        }
      }
      state.studyPlan = cleanStudyPlan(mergedPlan);
    } else {
      state.studyPlan = draft;
    }
    closePlanSheet();
    if (flushOrWarn()) toast(t("planSaved"));
    render();
  });
  $("plan-clear").addEventListener("click", () => {
    // v3.10.17: clear only the plan this sheet opened on.
    if (planBase && state.studyPlan &&
        JSON.stringify(cleanStudyPlan(state.studyPlan)) !==
          JSON.stringify(cleanStudyPlan(planBase))) {
      closePlanSheet(); render();
      toast(t("changedElsewhere"));
      return;
    }
    state.studyPlan = null;
    closePlanSheet();
    if (flushOrWarn()) toast(t("planCleared"));
    render();
  });
  $("share-open").addEventListener("click", openShareSheet);
  $("share-cancel").addEventListener("click", closeShareSheet);
  $("share-sheet").addEventListener("click", (e) => {
    if (e.target === $("share-sheet")) closeShareSheet();
  });
  $("share-export").addEventListener("click", () => {
    if (assessmentBlocked()) return;
    const pack = currentSharePack();
    if (!pack.card_count) { toast(t("shareEmpty")); return; }
    const blob = new Blob([JSON.stringify(pack, null, 2)],
      { type: "application/json;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = safeFileName(pack.name, "cardmark") + ".cardmark.json";
    a.click();
    URL.revokeObjectURL(a.href);
    closeShareSheet();
    toast(t("shareExported"));
  });
  $("share-copy-text").addEventListener("click", () => {
    if (assessmentBlocked()) return;
    const pack = currentSharePack();
    if (!pack.card_count) { toast(t("shareEmpty")); return; }
    copyShareText(shareText(pack, state.lang),
                  "shareCopiedText");
  });
  $("share-copy-code").addEventListener("click", () => {
    if (assessmentBlocked()) return;
    const pack = currentSharePack();
    if (!pack.card_count) { toast(t("shareEmpty")); return; }
    if (sharePackTextFloor(pack) > 6000) {
      toast(t("shareCodeTooBig"));
      return;
    }
    let code = "";
    try { code = encodeShareCode(pack); }
    catch (e) { toast(t("shareCodeTooBig")); return; }
    if (code.length > 8000) {
      toast(t("shareCodeTooBig"));
      return;
    }
    copyShareText(code, "shareCopiedCode");
  });
  $("share-file").addEventListener("change", async (e) => {
    const file = e.target.files[0];
    e.target.value = "";
    if (!file || assessmentBlocked() || importFileRejected(file,
        IMPORT_BACKUP_MAX_BYTES)) return;
    toast(t("shareReading", { name: file.name }));
    try {
      const parsed = parseSharePack(await readImportFileText(file));
      encodingWarningToast();
      if (assessmentBlocked()) return;
      closeShareSheet();
      openSharePreview(parsed);
    } catch (err) {
      toast(t("shareBad", { e: importErrorText(err) }));
    }
  });
  $("share-paste-import").addEventListener("click", () => {
    if (assessmentBlocked()) return;
    try {
      const parsed = decodeShareCode($("share-paste").value);
      closeShareSheet();
      openSharePreview(parsed);
    } catch (err) {
      toast(t("shareBad", { e: importErrorText(err) }));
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
    // v3.10.64: IME composition Enter must not submit/leak answer.
    if (imeKey(e)) return;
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
    const name = $("folder-name").value.trim();
    const problem = folderNameProblem(state.folders, name);
    if (problem) {
      toast(t(problem === "duplicate"
        ? "folderNameDuplicate"
        : problem === "too_long"
          ? "folderNameTooLong" : "folderNameEmpty"));
      return;
    }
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
    // v3.10.17: per-field against the open-time base — an
    // untouched name/membership never reverts the other
    // tab, and a remotely deleted folder is not fake-saved.
    const current = state.folders.find(
      (f) => f.id === editingFolderId);
    if (!current) {
      closeFolderEdit(); renderFolders();
      toast(t("changedElsewhere"));
      return;
    }
    const base = editingFolderBase ||
      { name: current.name, decks: [...current.decks] };
    const typedName = $("folder-edit-name").value
      .replace(/\s+/g, " ").trim();
    if (typedName !== base.name) {
      const problem = folderNameProblem(
        state.folders, typedName, editingFolderId);
      if (problem) {
        toast(t(problem === "duplicate"
          ? "folderNameDuplicate"
          : problem === "too_long"
            ? "folderNameTooLong" : "folderNameEmpty"));
        return;
      }
      state.folders = renameFolder(state.folders,
        editingFolderId, typedName);
    }
    const baseSet = new Set(base.decks);
    const pickedSet = new Set(picked);
    const members = current.decks.filter(
      (id) => !baseSet.has(id) || pickedSet.has(id));
    for (const id of picked) {
      if (!baseSet.has(id) && !members.includes(id)) {
        members.push(id);
      }
    }
    state.folders = setFolderDecks(
      state.folders, editingFolderId,
      members.slice(0, MAX_FOLDER_DECKS));
    if (folderPractice &&
        folderPractice.id === editingFolderId) {
      folderPractice = state.folders.find(
        (f) => f.id === editingFolderId) || null;
      if (folderPractice) {
        state.cards = folderCards(folderPractice, deckEntries());
        start();
      }
    }
    closeFolderEdit(); renderFolders(); renderDecks();
    if (flushOrWarn()) toast(t("folderSaved"));
  });
  $("quizlet-open").addEventListener("click", openQuizletImport);
  const refreshSplitPreview = () => {
    const state = splitPreviewState($("split-text").value);
    if (state.kind === "empty") {
      $("split-preview").textContent = t("splitEmpty");
      return;
    }
    if (state.kind === "none") {
      $("split-preview").textContent = t("splitNone");
      return;
    }
    const clip = (v) => v.length > 40 ? v.slice(0, 40) + "…" : v;
    const lines = [t("splitPreview",
      { n: state.total, s: state.skipped }),
      t("splitSample", { samples: state.samples.map(
        (c) => clip(c.q) + " → " + clip(c.a)).join("；") })];
    if (state.truncated) lines.push(t("splitTruncated",
      { n: SPLIT_MAX_CARDS }));
    $("split-preview").textContent = lines.join("\n");
  };
  $("split-open").addEventListener("click", () => {
    if (assessmentBlocked()) return;
    // v3.10.90: name/notes fields had no placeholder or
    // visible label (aria duplicated the sheet title);
    // mirror the Quizlet sheet's placeholders on open.
    setPlaceholder($("split-name"), t("splitNamePh"));
    setPlaceholder($("split-text"), t("splitTextPh"));
    refreshSplitPreview();
    showSheet("split-sheet");
  });
  $("split-cancel").addEventListener("click", () => {
    hideSheet("split-sheet");
  });
  // v3.10.384: preview reparse is ~100ms on a 20,000-line
  // paste; coalesce keystrokes like search does.  Opening
  // the sheet and separator taps stay immediate.
  const debouncedSplit = createDebouncer(refreshSplitPreview,
                                         SEARCH_DEBOUNCE_MS);
  $("split-text").addEventListener("input",
    () => debouncedSplit.schedule());
  $("split-confirm").addEventListener("click", () => {
    debouncedSplit.cancel();
    if (assessmentBlocked()) return;
    const preview = splitPreviewState($("split-text").value);
    if (preview.kind === "empty") { toast(t("splitEmpty")); return; }
    const { cards } = capImport(preview.cards, []);
    if (!cards.length) { toast(t("splitNone")); return; }
    const name = uniqueDeckName(
      $("split-name").value.trim() || t("splitTitle"),
      state.decks.map((d) => d.name));
    const snapshot = snapshotState();
    state.decks.push({ name, favorite: false, cards });
    ensureDeckIds(state);
    hideSheet("split-sheet");
    switchDeck(state.decks.length - 1);
    if (!flushSaveChecked()) { rollbackState(snapshot); return; }
    toast(t("splitDone", { n: cards.length, name }) +
      (preview.truncated
        ? " " + t("splitTruncated", { n: SPLIT_MAX_CARDS }) : ""));
  });
  $("quizlet-cancel").addEventListener("click",
    closeQuizletImport);
  $("quizlet-confirm").addEventListener("click",
    confirmQuizletImport);
  $("quizlet-text").addEventListener("input",
    () => debouncedQuizlet.schedule());
  $("quizlet-term-custom").addEventListener("input", () => {
    quizletSep.term = "custom"; debouncedQuizlet.schedule();
  });
  $("quizlet-card-custom").addEventListener("input", () => {
    quizletSep.card = "custom"; debouncedQuizlet.schedule();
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
    if (!file || assessmentBlocked() || importFileRejected(file,
        IMPORT_TEXT_MAX_BYTES)) return;
    toast(t("quizletReading", { name: file.name }));
    try {
      const content = await readImportFileText(file);
      encodingWarningToast();
      if (assessmentBlocked()) return;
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
      const preview = refreshQuizletPreview();
      toast(t("quizletReadDone",
        { name: file.name, n: preview.total }));
    } catch (err) {
      toast(t("importFailed",
              { name: file.name, e: importErrorText(err) }));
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
    const wasStarred = recordFavorite(deck);
    popFavoriteKeys(deck);
    deck.favorite = !wasStarred;
    render();
    // v3.10.25: success toast only after a checked flush.
    if (flushOrWarn() && deck.favorite) {
      toast(t("deckStarred"));
    }
  });
  // Card gestures via Pointer Events: swipe-to-grade only, and
  // only once the answer is showing (revealed via the button).
  // Taps/clicks on the card are inert — no reveal, no hide, no
  // press scale/flip animation, and before revealing the card
  // does not even track the finger.  Once revealed, a decisive
  // horizontal drag follows the finger with rubber-band
  // resistance past the grade bar, arms a Good/Again stamp at
  // the bar, and springs back if released short of it (or
  // cancelled, or a second finger lands).  MC/exam options,
  // typed modes and Test block swipe grading so the answer
  // can never be bypassed; links and code blocks keep their
  // own tap/scroll instead of starting a swipe.
  let press = null;
  let swipeResetTimer = null;
  const cardEl = $("card");
  function swipeGradeable() {
    return revealed && !!current() &&
      !(mcCurrent && practiceKind !== "normal") &&
      !TYPED_MODES.includes(practiceKind) &&
      practiceKind !== "test";
  }
  function clearSwipeVisual(rebound) {
    cardEl.classList.remove("is-swiping", "is-armed");
    delete cardEl.dataset.swipe;
    delete cardEl.dataset.swipeLabel;
    if (swipeResetTimer) {
      clearTimeout(swipeResetTimer);
      swipeResetTimer = null;
    }
    if (rebound && !prefersReducedMotion()) {
      cardEl.classList.add("is-rebounding");
      cardEl.style.setProperty("--swipe-x", "0px");
      cardEl.style.setProperty("--swipe-rot", "0deg");
      cardEl.style.setProperty("--swipe-progress", "0");
      swipeResetTimer = setTimeout(() => {
        swipeResetTimer = null;
        cardEl.classList.remove("is-rebounding");
        cardEl.style.removeProperty("--swipe-x");
        cardEl.style.removeProperty("--swipe-rot");
        cardEl.style.removeProperty("--swipe-progress");
      }, 420);
    } else {
      cardEl.classList.remove("is-rebounding");
      cardEl.style.removeProperty("--swipe-x");
      cardEl.style.removeProperty("--swipe-rot");
      cardEl.style.removeProperty("--swipe-progress");
    }
  }
  function swipeVelocity(done, e) {
    return gestureVelocity(
      done.samples.map((sample) =>
        ({ pos: sample.x, at: sample.at })),
      performance.now(), e.clientX);
  }
  cardEl.addEventListener("pointerdown", (e) => {
    if (press) {  // second finger: cancel, spring back
      press = null;
      clearSwipeVisual(true);
      return;
    }
    if (!primaryGesturePointer(e)) return;
    if (e.target.closest &&
        e.target.closest("a,button,input,textarea,select,pre")) {
      return;
    }
    if (!swipeGradeable()) return;  // inert until revealed
    clearSwipeVisual(false);  // interrupt any rebound in flight
    press = { id: e.pointerId, card: current(),
              x: e.clientX, y: e.clientY,
              at: performance.now(), locked: false,
              armed: false, width: cardEl.clientWidth,
              samples: [{ x: e.clientX, at: performance.now() }] };
    try { cardEl.setPointerCapture(e.pointerId); }
    catch (err) { /* capture is a nicety, not a requirement */ }
  });
  cardEl.addEventListener("pointermove", (e) => {
    if (!press || e.pointerId !== press.id) return;
    if (current() !== press.card) {
      // v3.10.479: the card changed under the finger
      // (keyboard/other-hand grade + reveal): this swipe
      // belongs to the old card, never grade the new one.
      press = null;
      clearSwipeVisual(true);
      return;
    }
    if (!gesturePointerHeld(e)) {
      press = null;  // chord / missed release: never grade
      clearSwipeVisual(true);
      return;
    }
    const now = performance.now();
    press.samples.push({ x: e.clientX, at: now });
    press.samples = press.samples.filter(
      (sample) => now - sample.at <= 140);
    const dx = e.clientX - press.x;
    const dy = e.clientY - press.y;
    if (!press.locked &&
        Math.abs(dy) > 24 && Math.abs(dy) > Math.abs(dx) * 1.2) {
      press = null;  // vertical scroll owns this gesture
      return;
    }
    const drag = swipeDragOffset(dx, dy, press.width);
    if (!drag) {
      if (press.locked) {
        cardEl.style.setProperty("--swipe-x", "0px");
        cardEl.style.setProperty("--swipe-rot", "0deg");
        cardEl.style.setProperty("--swipe-progress", "0");
        cardEl.classList.remove("is-armed");
        delete cardEl.dataset.swipe;
        delete cardEl.dataset.swipeLabel;
        press.armed = false;
        press.paintKey = null;
      }
      return;
    }
    if (!press.locked) {
      press.locked = true;
      cardEl.classList.add("is-swiping");
    }
    e.preventDefault();
    // v3.10.384: quantise paint writes — 120Hz pointermove
    // wrote three custom properties + dataset + class per
    // event; sub-pixel repeats now skip the style write
    // (armed/haptic edge still evaluated every event).
    const paintKey = Math.round(drag.x * 2) + "|" +
      drag.direction + "|" + (drag.armed ? 1 : 0);
    if (paintKey !== press.paintKey) {
      press.paintKey = paintKey;
      cardEl.style.setProperty("--swipe-x", drag.x + "px");
      cardEl.style.setProperty("--swipe-rot",
        (prefersReducedMotion() ? 0 : drag.rotation) + "deg");
      cardEl.style.setProperty("--swipe-progress",
        String(Math.round(drag.progress * 50) / 50));
      if (cardEl.dataset.swipe !== drag.direction) {
        cardEl.dataset.swipe = drag.direction;
        cardEl.dataset.swipeLabel = t("grades")[
          drag.direction === "right" ? 2 : 0]
          .replace(/^\d+\s*/, "");
      }
      cardEl.classList.toggle("is-armed", drag.armed);
    }
    if (drag.armed && !press.armed) haptic("tap");
    press.armed = drag.armed;
  });
  const endPress = (e, cancelled) => {
    if (!press || e.pointerId !== press.id) return;
    const done = press;
    press = null;
    const gesture = cancelled || current() !== done.card
      ? null : classifyCardGesture(
      e.clientX - done.x, e.clientY - done.y,
      performance.now() - done.at,
      { width: done.width, velocityX: swipeVelocity(done, e) });
    // Grading resets instantly so the next card is clean;
    // anything short of a grade springs back to centre.
    clearSwipeVisual(!(gesture && swipeGradeable()));
    if (!gesture) return;               // tap/scroll/drag: inert
    if (mcCurrent && practiceKind !== "normal") return;
    if (TYPED_MODES.includes(practiceKind) ||
        practiceKind === "test") return;
    if (!revealed) return;              // swipe never reveals
    grade(gesture === "swipe-right" ? 3 : 1, { committed: true });
  };
  cardEl.addEventListener("pointerup", (e) => endPress(e, false));
  cardEl.addEventListener("pointercancel", (e) => endPress(e, true));
  cardEl.addEventListener("lostpointercapture", (e) => {
    if (press && e.pointerId === press.id) endPress(e, true);
  });
  window.addEventListener("blur", () => {
    if (!press) return;
    press = null;
    clearSwipeVisual(true);
  });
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
  // search (v3.7.9): keystrokes debounce, only the first
  // SEARCH_RESULT_LIMIT rows reach the DOM, Enter opens the
  // first hit, ArrowDown/Up walk the list, Escape clears.
  // While a search is pending the box shows skeleton rows.
  let searchShown = [];  // cards behind the visible rows
  function showSearchSkeleton() {
    const box = $("results");
    // v3.10.112: while refining a query, keep the current
    // results on screen until the debounced run replaces
    // them (iOS search behaviour).  Swapping to 3 skeleton
    // rows on every keystroke collapsed the box height,
    // then results popped back — a jump per character.
    // Skeleton is only for the first, empty search.
    if (!box.hidden && box.querySelector(".result")) {
      box.setAttribute("aria-busy", "true");
      return;
    }
    box.innerHTML = "";
    box.hidden = false;
    box.setAttribute("aria-busy", "true");
    for (let i = 0; i < 3; i++) {
      const row = document.createElement("div");
      row.className = "skeleton-row";
      row.setAttribute("aria-hidden", "true");
      box.appendChild(row);
    }
  }
  function runSearch() {
    const box = $("results");
    box.removeAttribute("aria-busy");
    if (!currentAssessmentLock().showAnswers) {
      searchShown = [];
      showExamLockResults();  // typed query never yields answers
      return;
    }
    const query = $("search").value;
    box.innerHTML = "";
    if (!query.trim()) {
      searchShown = [];
      box.hidden = true;
      return;
    }
    const { shown, hidden } = searchCardsLimited(
      state.cards, query, SEARCH_RESULT_LIMIT);
    searchShown = shown;
    box.hidden = false;
    if (!shown.length) {
      box.appendChild(makeEmptyState(
        state.cards.length ? "search" : "deck", true));
      announce(t("noResult"));
      return;
    }
    announce(t("searchResultsAnnounce",
               { n: shown.length + hidden }));
    const frag = document.createDocumentFragment();
    shown.forEach((card) => {
      const div = document.createElement("button");
      div.className = "result";
      div.textContent = card.q.replace(/!\[[^\]]*\]\([^)]*\)/g, "\u{1F5BC}")
        .replace(/\n/g, " ") + " \u2192 " +
        card.a.replace(/\n/g, " ") +
        (card.tags.length ? "  " + card.tags.map((x) => "#" + x).join(" ") : "");
      div.addEventListener("click", () => {
        if (currentAssessmentLock().locked) {
          showExamLockResults(); return;
        }
        box.hidden = true; $("search").value = "";
        searchShown = [];
        state.mode = "all"; state.shuffle = false; start(card);
        focusStudyFlow();
      });
      frag.appendChild(div);
    });
    if (hidden > 0) {
      const more = document.createElement("div");
      more.className = "result-more";
      more.textContent = t("searchMore", { n: hidden });
      frag.appendChild(more);
    }
    box.appendChild(frag);
  }
  const debouncedSearch = createDebouncer(runSearch,
                                          SEARCH_DEBOUNCE_MS);
  $("search").addEventListener("input", () => {
    if (!currentAssessmentLock().showAnswers) {
      debouncedSearch.cancel();
      searchShown = [];
      showExamLockResults();
      return;
    }
    if (!$("search").value.trim()) {
      debouncedSearch.cancel();
      runSearch();  // clearing is instant, never debounced
      return;
    }
    showSearchSkeleton();
    debouncedSearch.schedule();
  });
  $("search").addEventListener("keydown", (e) => {
    // Enter during IME composition confirms the candidate;
    // it must never open a card.
    const composing = imeKey(e);
    if (e.key === "Enter" && !composing) {
      debouncedSearch.flush();  // search what is typed, now
    }
    const action = searchKeyAction(e.key, {
      count: searchShown.length, composing,
      hasValue: !!$("search").value });
    if (!action) return;
    e.preventDefault();
    e.stopPropagation();
    if (action === "open-first") {
      const first = $("results").querySelector(".result");
      if (first) first.click();
    } else if (action === "focus-first") {
      const first = $("results").querySelector(".result");
      if (first) first.focus();
    } else if (action === "clear") {
      debouncedSearch.cancel();
      $("search").value = "";
      runSearch();
    } else if (action === "blur") {
      $("search").blur();
    }
  });
  $("results").addEventListener("keydown", (e) => {
    const rows = [...$("results").querySelectorAll(".result")];
    const at = rows.indexOf(document.activeElement);
    if (at < 0) return;
    if (e.key === "Escape") {
      e.preventDefault();
      e.stopPropagation();
      $("search").focus();
      return;
    }
    const next = resultNavIndex(e.key, at, rows.length);
    if (next === null) return;
    e.preventDefault();
    e.stopPropagation();
    if (next === -1) $("search").focus();
    else rows[next].focus();
  });
  // import / export
  $("import-file").addEventListener("change", async (e) => {
    const files = [...e.target.files];
    e.target.value = "";
    if (!files.length || assessmentBlocked()) return;
    const parsed = [], failures = [];
    for (let i = 0; i < files.length; i++) {
      const file = files[i];
      // Progress first: a big multi-file import never looks
      // frozen, and the final toast summarises the outcome.
      toastImportProgress(i + 1, files.length, file.name);
      if (importFileTooLarge(file.size, IMPORT_TEXT_MAX_BYTES)) {
        failures.push(t("importTooLarge", { name: file.name,
          mb: Math.round(IMPORT_TEXT_MAX_BYTES / 1048576) }));
        continue;
      }
      const unsupported = importUnsupportedKind(file.name);
      if (unsupported) {
        failures.push(t(unsupported === "apkg"
          ? "importApkgMobile" : unsupported === "sheet"
          ? "importSheetFile" : "importBinaryFile"));
        continue;
      }
      try {
        const text = await readImportFileText(file);
        encodingWarningToast();
        let cards = capImport(parseDeck(text), []).cards;
        if (!cards.length && /[\t,;|]|#separator:/i.test(text)) {
          // Anki TSV / comma .txt dropped/picked here: md
          // grammar finds nothing, the import grammar does
          // (v3.10.461: comma .txt used to stop at no cards).
          cards = parseImportText(text, "tsv", []).cards;
        }
        if (!cards.length) {
          failures.push(t("importNoCards", { name: file.name }));
          continue;
        }
        parsed.push({
          name: file.name.replace(/[.．。](md|markdown|txt|ｍｄ|ｍａｒｋｄｏｗｎ|ｔｘｔ)$/i, ""),
          cards });
      } catch (err) {
        failures.push(t("importFailed",
          { name: file.name, e: importErrorText(err) }));
      }
    }
    // v3.7.2 QA (H5): same-named imports are auto-renamed
    // ("name (2)") and kept alongside the existing deck —
    // never an overwrite.  Several same-named files in one
    // batch each land as their own deck, and the toast total
    // is exactly the cards added.
    if (assessmentBlocked()) return;
    const plan = planMdImport(
      state.decks.map((d) => d.name), parsed);
    if (plan.decks.length) {
      const snapshot = snapshotState();
      const firstNew = state.decks.length;
      for (const deck of plan.decks) state.decks.push(deck);
      ensureDeckIds(state);
      switchDeck(firstNew);
      if (!flushSaveChecked()) { rollbackState(snapshot); return; }
      toast((plan.decks.length > 1 || failures.length
          ? t("importSummaryDecks", { decks: plan.decks.length,
              n: plan.total, name: plan.decks[0].name })
          : t("importedDeck",
              { n: plan.total, name: plan.decks[0].name })) +
        (plan.renamed.length
          ? "；" + t("importRenamed", {
              names: plan.renamed.map((r) => r.to).join("、") })
          : "") +
        (failures.length
          ? "；" + t("importSummaryFailed",
              { failed: failures.length }) +
            "：" + failures[0] : ""));
    } else {
      toast(failures.join("；") ||
        t("importNoCards", { name: files[0].name }));
    }
  });
  $("backup-export").addEventListener("click", () => {
    if (assessmentBlocked()) return;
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
    if (!file || assessmentBlocked() ||
        importFileRejected(file, IMPORT_BACKUP_MAX_BYTES)) return;
    toast(t("backupReading", { name: file.name }));
    try {
      pendingBackup = parseBackup(await readImportFileText(file));
      encodingWarningToast();
    } catch (err) {
      toast(t("backupBad", { e: importErrorText(err) }));
      return;
    }
    // v3.10.13: re-check after the async read — an assessment
    // may have started (here or another tab) while reading.
    if (assessmentBlocked()) { pendingBackup = null; return; }
    $("backup-title").textContent = t("backupTitle");
    const summary = backupSummary(pendingBackup);
    $("backup-text").textContent = t("backupChoose", {
      when: String(pendingBackup.exported_at || "?")
        .slice(0, 19).replace("T", " "),
      ...summary }) +
      (summary.dropped
        ? "\n\n" + t("backupDropped", { n: summary.dropped })
        : "") +
      (!summary.hasDecks ? "\n\n" + t("backupNoDecks") : "");
    $("backup-merge").textContent = t("backupMerge");
    $("backup-overwrite").textContent = t("backupOverwrite");
    showSheet("backup-sheet");
  });
  function applyPendingBackup(mode) {
    if (!pendingBackup || assessmentBlocked()) return;
    const snapshot = snapshotState();
    let backupNotes = [];
    let merged;
    try {
      merged = mergeBackupData(state, pendingBackup, mode);
    } catch (err) {
      toast(t("backupBad", { e: importErrorText(err) }));
      return;
    }
    state.stats = merged.stats;
    state.daily = merged.daily;
    // v3.10.13: folders/covers follow their decks through the
    // id remap; merge unions with local, overwrite replaces —
    // and a deck-less (desktop) backup never replaces them.
    let backupIdMap = null;
    if (merged.decks && merged.decks.length) {
      // mergeBackupData already healed decks/cards (v3.7.2);
      // cleanDecks again is cheap insurance at the boundary.
      const clean = cleanDecks(merged.decks);
      if (clean.length) {
        if (mode === "overwrite") {
          backupIdMap = {};
          merged.decks.forEach((deck, i) => {
            if (deck.id && clean[i] &&
                !(deck.id in backupIdMap)) {
              backupIdMap[deck.id] = clean[i].id;
            }
          });
          state.decks = clean;
          deckListMemo = null;  // rows capture old deck objects
          state.activeDeck = clampActiveDeck(merged.active_deck,
                                             clean.length);
        } else {
          // v3.9.1: same-named decks are renamed and kept,
          // never dropped whole with their new cards.
          const plan = planBackupDeckMerge(
            state.decks.map((d) => d.name), clean, state.decks);
          backupIdMap = plan.idMap;
          for (const deck of plan.decks) state.decks.push(deck);
          // v3.10.5: skipped identical decks are reported
          // too, not silently dropped; one combined toast
          // after backupDone so neither overwrites the other.
          const notes = [];
          if (plan.renamed.length) {
            notes.push(t("backupRenamed", {
              names: plan.renamed.map((r) => r.to).join("、") }));
          }
          if (plan.skipped.length) {
            notes.push(t("backupSkipped", {
              names: plan.skipped.join("、") }));
          }
          backupNotes = notes;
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
    if (settings.scheduler_algorithm != null) {
      state.schedulerAlgorithm =
        cleanSchedulerAlgorithm(settings.scheduler_algorithm);
    }
    if (settings.fsrs_retention != null) {
      state.fsrsRetention = cleanRetention(settings.fsrs_retention);
    }
    // v3.10.384: scale restores on its own — a backup with
    // only fsrs_scale (no retention) used to drop it.
    if (settings.fsrs_scale != null) {
      state.fsrsScale = cleanFsrsScale(settings.fsrs_scale);
    }
    // v3.10.464: a remembered pick from the wrong side
    // (theme_light: "night") used to replace the local
    // light pick and only heal away on the next toggle.
    if (THEME_IDS.includes(settings.theme_light) &&
        !themeInfo(settings.theme_light).dark) {
      state.themeLight = settings.theme_light;
    }
    if (THEME_IDS.includes(settings.theme_dark) &&
        themeInfo(settings.theme_dark).dark) {
      state.themeDark = settings.theme_dark;
    }
    if (THEME_IDS.includes(settings.theme)) {
      state.theme = settings.theme;
      if (themeInfo(state.theme).dark) {
        state.themeDark = state.theme;
      } else {
        state.themeLight = state.theme;
      }
      applyTheme();
    }
    if (typeof settings.haptics === "boolean") {
      state.haptics = settings.haptics;
    }
    if ("study_plan" in settings) {
      state.studyPlan = cleanStudyPlan(settings.study_plan);
    }
    // Old backups have no folders/covers fields: keep local.
    // With decks, remap through backupIdMap; without decks
    // (desktop backup) local folders/covers stay untouched.
    // v3.10.16: overwrite replaced the decks but the backup
    // carries no folders/covers — clear the local ones
    // instead of re-attaching them to reused deck ids.
    if (mode === "overwrite" && backupIdMap &&
        !Array.isArray(settings.folders)) {
      state.folders = [];
    }
    if (mode === "overwrite" && backupIdMap &&
        !("deck_covers" in settings)) {
      state.deckCovers = {};
    }
    if (backupIdMap &&
        (Array.isArray(settings.folders) ||
         "deck_covers" in settings)) {
      const remapped = remapDeckRefs(
        settings.folders, settings.deck_covers, backupIdMap);
      if (mode === "overwrite") {
        if (Array.isArray(settings.folders)) {
          state.folders = remapped.folders;
        }
        if ("deck_covers" in settings) {
          state.deckCovers = remapped.covers;
        }
      } else {
        const union = mergeFoldersCovers(
          state.folders, state.deckCovers,
          remapped.folders, remapped.covers);
        state.folders = union.folders;
        state.deckCovers = union.covers;
      }
    }
    if (typeof settings.sprint_best === "number" &&
        Number.isFinite(settings.sprint_best)) {
      state.sprintBest = Math.max(state.sprintBest || 0,
                                   settings.sprint_best);
    }
    // v3.10.16: mode/shuffle were exported but never restored;
    // blocks/match bests now restore (best = max / min time).
    if (typeof settings.mode === "string") {
      state.mode = cleanScope(settings.mode);
    }
    if (typeof settings.shuffle === "boolean") {
      state.shuffle = settings.shuffle;
    }
    if (typeof settings.blocks_best === "number" &&
        Number.isFinite(settings.blocks_best)) {
      state.blocksBest = Math.max(state.blocksBest || 0,
                                  settings.blocks_best);
    }
    // v3.10.384: desktop writes flat match_best_<pairs> keys,
    // phone writes a match_best object — accept both shapes.
    const matchBests = [];
    if (settings.match_best &&
        typeof settings.match_best === "object") {
      matchBests.push(...Object.entries(settings.match_best));
    }
    for (const [key, value] of Object.entries(settings)) {
      const m = /^match_best_(\d+)$/.exec(key);
      if (m) matchBests.push(["matchBest" + m[1], value]);
    }
    for (const [key, value] of matchBests) {
      if (/^matchBest\d+$/.test(key) &&
          typeof value === "number" &&
          Number.isFinite(value) && value > 0) {
        state[key] = state[key] > 0
          ? Math.min(state[key], value) : value;
      }
    }
    ensureDeckIds(state);
    folderPractice = null;
    state.activeDeck = clampActiveDeck(state.activeDeck,
                                       state.decks.length);
    state.cards = state.decks[state.activeDeck].cards;
    if (!flushSaveChecked()) {
      // Roll back; pendingBackup + sheet stay for retry.
      rollbackState(snapshot);
      toast(t("backupBad", { e: t("recoveryStorageTitle") }));
      return;
    }
    pendingBackup = null;
    hideSheet("backup-sheet");
    start();
    toast(t("backupDone"));
    if (backupNotes.length) {
      setTimeout(() => toast(backupNotes.join("；")), 50);
    }
  }
  $("backup-merge").addEventListener("click",
    () => applyPendingBackup("merge"));
  $("backup-overwrite").addEventListener("click",
    () => applyPendingBackup("overwrite"));
  $("backup-cancel").addEventListener("click", () => {
    pendingBackup = null;
    hideSheet("backup-sheet");
  });
  const deckNameForExport = exportDisplayName;
  $("export").addEventListener("click", () => {
    if (assessmentBlocked()) return;
    if (!state.cards.length) {
      toast(t("exportEmptyDeck")); return;
    }
    const blob = new Blob([formatDeck(state.cards)],
      { type: "text/markdown;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = safeFileName(deckNameForExport(),
      "cardmark-deck") + ".md";
    a.click();
    URL.revokeObjectURL(a.href);
    toast(t("deckExported"));
  });
  $("export-csv").addEventListener("click", () => {
    if (assessmentBlocked()) return;
    if (!state.cards.length) {
      toast(t("exportEmptyDeck")); return;
    }
    const blob = new Blob([exportCardsCsv(state.cards)],
      { type: "text/csv;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = safeFileName(exportDisplayName(),
      "cardmark") + ".csv";
    a.click();
    URL.revokeObjectURL(a.href);
    toast(t("csvExported"));
  });
  $("export-anki").addEventListener("click", () => {
    if (assessmentBlocked()) return;
    if (!state.cards.length) {
      toast(t("exportEmptyDeck")); return;
    }
    const blob = new Blob([exportCardsAnki(state.cards)],
      { type: "text/plain;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = safeFileName(exportDisplayName(),
      "cardmark") + ".txt";
    a.click();
    URL.revokeObjectURL(a.href);
    toast(t("ankiExported"));
  });
  $("sample").addEventListener("click", () => {
    if (assessmentBlocked()) return;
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
    dupWarned = null;
    pendingPhoto = photo || null;
    editingPhoto = null;
    editingExtraPhotos = { q: [], a: [] };
    editingPhotoMarkdown = { front: null, back: null };
    editingBase = null;
    addDeckId = state.decks[state.activeDeck]
      ? state.decks[state.activeDeck].id : null;
    showSheet("sheet");
    $("photo-wrap").hidden = !pendingPhoto;
    photoSide = "front"; drawStrokes = []; cropRect = null;
    pendingOcc = [];
    setPhotoMode(photoMode === "draw" && photo ? "draw" : "occ");
    renderOccCovers();
    $("photo-side").textContent = t("photoFront");
    // v3.10.467: the hint must match the side shown — it
    // kept the previous card's back-side hint.
    const sideHint = $("photo-side-hint");
    if (sideHint) sideHint.textContent = t("photoSideHintFront");
    if (pendingPhoto) {
      const img = $("photo-preview");
      img.onload = () => {
        const c = $("photo-canvas");
        c.width = img.naturalWidth; c.height = img.naturalHeight;
        redrawStrokes();
      };
      img.src = pendingPhoto;
    }
    setPlaceholder($("f-q"), t("qPh"));
    setPlaceholder($("f-a"), t("aPh"));
    setPlaceholder($("f-hint"), t("hintPh"));
    setPlaceholder($("f-tags"), t("tagsPh"));
  }
  function closeSheet() {
    // v3.10.434: cancelling an edit used to leave that
    // card's text in the form, so the next "add card"
    // opened prefilled with the old card (desktop dialogs
    // always start fresh).  An add draft is kept on
    // purpose; an edit's fields are not a draft.
    if (editingCard) {
      $("f-q").value = $("f-a").value = $("f-hint").value =
        $("f-tags").value = "";
    }
    hideSheet("sheet"); pendingPhoto = null; editingCard = null;
    pendingOcc = [];
    dupWarned = null;
    editingPhoto = null;
    editingExtraPhotos = { q: [], a: [] };
    editingPhotoMarkdown = { front: null, back: null };
    editingBase = null; addDeckId = null;
  }
  $("add").addEventListener("click", () => {
    if (assessmentBlocked()) return;
    if (folderPractice) { toast(t("folderReadonly")); return; }
    openSheet(null);
  });
  $("sheet-cancel").addEventListener("click", closeSheet);
  // Photo editor: occlusion boxes, freehand drawing baked
  // into the image on save, and crop. Strokes are stored in
  // normalised coordinates so undo/clear/crop stay exact.
  function setPhotoMode(mode) {
    photoMode = mode;
    // v3.10.397: selected tool was colour-only; expose it.
    document.querySelectorAll("[data-photo-mode]").forEach((b) => {
      const on = b.dataset.photoMode === mode;
      b.classList.toggle("on", on);
      b.setAttribute("aria-pressed", String(on));
    });
    $("draw-tools").hidden = mode !== "draw";
    $("crop-tools").hidden = mode !== "crop";
    if ($("occ-tools")) $("occ-tools").hidden = mode !== "occ";
    $("photo-hint").textContent = t(
      mode === "draw" ? "drawHint" :
      mode === "crop" ? "cropHint" : "occHint");
  }
  function redrawStrokes() {
    const c = $("photo-canvas"), ctx = c.getContext("2d");
    ctx.clearRect(0, 0, c.width, c.height);
    ctx.lineCap = ctx.lineJoin = "round";
    for (const s of drawStrokes) {
      ctx.strokeStyle = s.color;
      ctx.lineWidth = Math.max(3, c.width * 0.006);
      ctx.beginPath();
      s.points.forEach(([x, y], i) => {
        const px = x / 100 * c.width, py = y / 100 * c.height;
        if (i) ctx.lineTo(px, py); else ctx.moveTo(px, py);
      });
      ctx.stroke();
    }
  }
  function bakePhoto() {
    if (!pendingPhoto || !drawStrokes.length) return pendingPhoto;
    const img = $("photo-preview");
    if (!img.naturalWidth || !img.naturalHeight) return pendingPhoto;
    const c = document.createElement("canvas");
    c.width = img.naturalWidth; c.height = img.naturalHeight;
    const ctx = c.getContext("2d");
    ctx.fillStyle = "#fff"; ctx.fillRect(0, 0, c.width, c.height);
    ctx.drawImage(img, 0, 0);
    ctx.drawImage($("photo-canvas"), 0, 0);
    return c.toDataURL("image/jpeg", 0.85);
  }
  document.querySelectorAll("[data-photo-mode]").forEach((b) =>
    b.addEventListener("click", () => setPhotoMode(b.dataset.photoMode)));
  document.querySelectorAll(".draw-color").forEach((b) =>
    b.addEventListener("click", () => {
      drawColor = b.dataset.color;
      document.querySelectorAll(".draw-color").forEach((x) => {
        x.classList.toggle("on", x === b);
        x.setAttribute("aria-pressed", String(x === b));
      });
    }));
  // v3.10.411: existing covers are visible in the editor
  // (they used to be invisible raw syntax in the question
  // box), with a plain count and a way to clear them.
  function renderOccCovers() {
    const stage = $("photo-stage");
    if (!stage) return;
    stage.querySelectorAll(".occ-saved").forEach((el) => el.remove());
    for (const o of parseOcclusions(pendingOcc.join(" "))) {
      const cover = document.createElement("span");
      cover.className = "occ-cover occ-saved";
      cover.setAttribute("aria-hidden", "true");
      cover.style.left = o.x + "%"; cover.style.top = o.y + "%";
      cover.style.width = o.w + "%"; cover.style.height = o.h + "%";
      stage.appendChild(cover);
    }
    const count = $("occ-count");
    if (count) {
      count.textContent = pendingOcc.length
        ? t("occCount", { n: pendingOcc.length }) : "";
    }
    const tools = $("occ-tools");
    if (tools) tools.hidden = photoMode !== "occ";
  }
  $("occ-clear").addEventListener("click", () => {
    if (!pendingOcc.length) { toast(t("occNone")); return; }
    pendingOcc = []; renderOccCovers();
    toast(t("occCleared"));
  });
  $("draw-undo").addEventListener("click", () => {
    if (!drawStrokes.length) { toast(t("drawNone")); return; }
    drawStrokes.pop(); redrawStrokes();
  });
  $("draw-clear").addEventListener("click", () => {
    if (!drawStrokes.length) { toast(t("drawNone")); return; }
    drawStrokes = []; redrawStrokes();
  });
  $("photo-side").addEventListener("click", () => {
    if (editingPhoto && editingPhoto[photoSide]) {
      editingPhoto[photoSide] = bakePhoto() || editingPhoto[photoSide];
    }
    photoSide = photoSide === "front" ? "back" : "front";
    if (editingPhoto && !editingPhoto[photoSide] &&
        (editingPhoto.front || editingPhoto.back)) {
      // Single-photo card: toggling moves the photo.
      const url = bakePhoto() || pendingPhoto;
      const markdown = editingPhotoMarkdown.front ||
        editingPhotoMarkdown.back;
      editingPhoto = { front: null, back: null };
      editingPhoto[photoSide] = url;
      editingPhotoMarkdown = { front: null, back: null };
      editingPhotoMarkdown[photoSide] = markdown;
      pendingPhoto = url;
    }
    if (editingPhoto && editingPhoto[photoSide]) {
      pendingPhoto = editingPhoto[photoSide];
      drawStrokes = [];
      const img = $("photo-preview");
      img.onload = () => {
        const c = $("photo-canvas");
        c.width = img.naturalWidth; c.height = img.naturalHeight;
        redrawStrokes();
      };
      img.src = pendingPhoto;
    }
    $("photo-side").textContent =
      t(photoSide === "front" ? "photoFront" : "photoBack");
    const sideHint = $("photo-side-hint");
    if (sideHint) sideHint.textContent =
      t(photoSide === "front" ? "photoSideHintFront"
                              : "photoSideHintBack");
  });
  $("crop-apply").addEventListener("click", () => {
    if (!pendingPhoto) { toast(t("cropNone")); return; }
    if (!cropRect) { toast(t("cropNone")); return; }
    const img = $("photo-preview"), c = document.createElement("canvas");
    // v3.10.467: a photo that has not loaded (or cannot load
    // on this device) cropped to a 1x1 white square and
    // replaced the real photo.
    if (!img.naturalWidth || !img.naturalHeight) {
      toast(t("photoBad")); return;
    }
    const sx = cropRect.x / 100 * img.naturalWidth;
    const sy = cropRect.y / 100 * img.naturalHeight;
    c.width = Math.max(1, Math.round(cropRect.w / 100 * img.naturalWidth));
    c.height = Math.max(1, Math.round(cropRect.h / 100 * img.naturalHeight));
    const ctx = c.getContext("2d");
    ctx.fillStyle = "#fff"; ctx.fillRect(0, 0, c.width, c.height);
    ctx.drawImage(img, sx, sy, c.width, c.height, 0, 0, c.width, c.height);
    // Keep strokes that fall inside the crop, remapped.
    drawStrokes = drawStrokes.map((s) => ({ color: s.color,
      points: s.points.filter(([x, y]) =>
        x >= cropRect.x && x <= cropRect.x + cropRect.w &&
        y >= cropRect.y && y <= cropRect.y + cropRect.h)
        .map(([x, y]) => [(x - cropRect.x) / cropRect.w * 100,
                          (y - cropRect.y) / cropRect.h * 100]) }))
      .filter((s) => s.points.length > 1);
    // Remap occlusion boxes into cropped coordinates;
    // boxes outside the crop drop out (v3.10.467: intersect,
    // so a box crossing the right/bottom edge no longer
    // overflows past 100%).
    const qEl = $("f-q");
    qEl.value = qEl.value.replace(
      /\{\{occ:[^{}]*\}\}/g,
      (m) => cropOcclusionSyntax(m, cropRect)).trim();
    // v3.10.411: covers kept aside remap the same way.
    pendingOcc = pendingOcc
      .map((syntax) => cropOcclusionSyntax(syntax, cropRect))
      .filter(Boolean);
    renderOccCovers();
    cropRect = null;
    pendingPhoto = c.toDataURL("image/jpeg", 0.85);
    img.onload = () => {
      const pc = $("photo-canvas");
      pc.width = img.naturalWidth; pc.height = img.naturalHeight;
      redrawStrokes();
    };
    img.src = pendingPhoto;
    toast(t("cropApply") + " ✓");
  });
  $("draw-open").addEventListener("click", () => {
    if (assessmentBlocked()) return;
    if (folderPractice) { toast(t("folderReadonly")); return; }
    const c = document.createElement("canvas");
    c.width = 1024; c.height = 768;
    const ctx = c.getContext("2d");
    ctx.fillStyle = "#fff"; ctx.fillRect(0, 0, c.width, c.height);
    photoMode = "draw";
    openSheet(c.toDataURL("image/jpeg", 0.9));
  });
  // Auto-make cards from the photo, no typing: device OCR
  // (TextDetector) when the browser provides it — each text
  // block becomes cover-the-block / answer-is-the-text.
  // Otherwise ink-band splitting: each content band becomes
  // cover-the-band / answer-is-the-band-crop. Either way the
  // cards land in the deck and Learn starts immediately.
  $("photo-local").addEventListener("click", () => {
    // Local making: no key, no network — jump to the tools.
    const stage = $("photo-stage");
    if (stage) stage.scrollIntoView({ block: "center" });
    toast(t("localCardHint"));
  });
  $("photo-auto").addEventListener("click", async () => {
    // v3.10.450: editing an existing photo card shows this
    // button too, but the handler silently returned — a
    // hollow button.  Say plainly it is for a new photo.
    if (assessmentBlocked()) return;
    if (editingCard) { toast(t("geminiEditCard")); return; }
    if (!pendingPhoto) { toast(t("photoBad")); return; }
    if (folderPractice) { toast(t("folderReadonly")); return; }
    const autoDeckId = addDeckId, autoPhoto = pendingPhoto;
    const img = $("photo-preview");
    if (!img.naturalWidth || !img.naturalHeight) {
      toast(t("photoBad")); return;
    }
    // Auto cards share the photo across many cards: store a
    // smaller copy so localStorage survives the duplication.
    const photo = (() => {
      const src = bakePhoto();
      if (!src) return src;
      const c = document.createElement("canvas");
      const scale = Math.min(1, 768 / img.naturalWidth);
      c.width = Math.round(img.naturalWidth * scale);
      c.height = Math.round(img.naturalHeight * scale);
      const ctx = c.getContext("2d");
      ctx.fillStyle = "#fff"; ctx.fillRect(0, 0, c.width, c.height);
      ctx.drawImage(img, 0, 0, c.width, c.height);
      if (drawStrokes.length) ctx.drawImage(
        $("photo-canvas"), 0, 0, c.width, c.height);
      return c.toDataURL("image/jpeg", 0.72);
    })();
    const cards = [];
    const cropData = (x, y, w, h) => {
      const c = document.createElement("canvas");
      c.width = Math.max(1, Math.round(w / 100 * img.naturalWidth));
      c.height = Math.max(1, Math.round(h / 100 * img.naturalHeight));
      const ctx = c.getContext("2d");
      ctx.fillStyle = "#fff"; ctx.fillRect(0, 0, c.width, c.height);
      ctx.drawImage(img, x / 100 * img.naturalWidth,
        y / 100 * img.naturalHeight, c.width, c.height,
        0, 0, c.width, c.height);
      return c.toDataURL("image/jpeg", 0.85);
    };
    const geminiKey = (() => {
      try {
        return (localStorage.getItem("cardmark.gemini.key.v1") || "")
          .trim();
      } catch (e) { return ""; }
    })();
    if (!geminiKey) {
      toast(t("geminiNeedKey"));
      resumePhotoAfterKey = true;
      hideSheet("sheet");
      openMoreSheet();
      const keyInput = $("gemini-key");
      if (keyInput) keyInput.focus({ preventScroll: true });
      return;
    }
    if (typeof navigator !== "undefined" &&
        navigator.onLine === false) {
      toast(t("geminiOffline")); return;
    }
    const autoBtn = $("photo-auto");
    autoBtn.disabled = true;
    const autoLabel = autoBtn.textContent;
    autoBtn.textContent = t("geminiWorking");
    try {
      const resp = await fetch(
        "https://generativelanguage.googleapis.com/v1beta/" +
        "models/gemini-3.5-flash-lite:generateContent",
        { method: "POST",
          signal: typeof AbortSignal !== "undefined" &&
            AbortSignal.timeout ? AbortSignal.timeout(60000)
            : undefined,
          headers: { "Content-Type": "application/json",
                     "x-goog-api-key": geminiKey },
          body: JSON.stringify({
            contents: [{ parts: [
              { text: "把這張照片做成字卡。只回 JSON 陣列，" +
                "最多 20 張，每張 {q,a,hint,tags,occ}。" +
                "q 是問題或挖空題，a 是答案與意思（全部填好，" +
                "使用者不用打字，之後可修改），hint 簡短提示，" +
                "tags 陣列。occ 是要遮住的區域百分比 " +
                "{x,y,w,h}（0-100），不遮就 null。" +
                "語言跟照片內容一致，意思用繁體中文說明。" },
              { inline_data: { mime_type: "image/jpeg",
                  data: photo.split(",")[1] || "" } },
            ] }],
            generationConfig: {
              responseMimeType: "application/json" },
          }) });
      const bodyText = await resp.text();
      if (!resp.ok) {
        const kind = geminiErrorKind(resp.status, bodyText);
        toast(t(kind === "quota" ? "geminiQuota" :
                kind === "auth" ? "geminiAuth" :
                kind === "busy" ? "geminiBusy" : "geminiFail"));
        return;
      }
      let parsed = null;
      try { parsed = JSON.parse(bodyText); } catch (e) {}
      const text = parsed && parsed.candidates &&
        parsed.candidates[0] && parsed.candidates[0].content &&
        (parsed.candidates[0].content.parts || [])
          .map((x) => x.text || "").join("");
      // v3.10.435: an empty/blocked reply is a failure, not
      // "nothing in this photo could be split into cards"
      // (that message is only for a real empty list).
      if (!String(text || "").trim()) {
        toast(t("geminiFail")); return;
      }
      for (const c of parseGeminiCards(text)) {
        cards.push({
          q: (c.occ
            ? `![photo](${photo}) ` +
              occlusionSyntax(c.occ.x, c.occ.y, c.occ.w, c.occ.h, "")
              + (c.q ? "\n" + c.q : "")
            : (c.q || `![photo](${photo})`)),
          a: c.a, hint: c.hint,
          tags: [...new Set(["auto", ...c.tags])] });
      }
    } catch (e) {
      toast(t(e && (e.name === "TimeoutError" ||
                     e.name === "AbortError")
        ? "geminiTimeout" : "geminiOffline"));
      return;
    } finally {
      autoBtn.disabled = false;
      autoBtn.textContent = autoLabel;
    }
    if (!cards.length) { toast(t("autoNone")); return; }
    if (pendingPhoto !== autoPhoto || assessmentBlocked() ||
        folderPractice) { toast(t("geminiFail")); return; }
    const deck = state.decks.find((d) => d.id === autoDeckId);
    if (!deck) { toast(t("storageSynced")); return; }
    const snapshot = snapshotState();
    deck.cards.push(...cards);
    if (deck === state.decks[state.activeDeck]) {
      state.cards = deck.cards;
    } else {
      state.activeDeck = state.decks.indexOf(deck);
      state.cards = deck.cards;
    }
    deckListEpoch++;
    if (!flushSaveChecked()) { rollbackState(snapshot); return; }
    closeSheet();
    toast(t("autoDone", { n: cards.length }));
    state.mode = "all"; state.shuffle = false;
    start(cards[0]);
  });
  (() => {
    const stage = $("photo-stage"), canvas = $("photo-canvas");
    let start = null, box = null, stroke = null, activePointer = null;
    // v3.10.418: a second finger (pinch attempt, palm) or a
    // system cancel must not leave a half stroke/box behind:
    // the in-progress mark is dropped, like the card swipe's
    // second-finger cancel.  downPointers tracks every finger
    // still on the canvas so a third finger cannot restart
    // drawing while the cancelled pair is still down.
    const downPointers = new Set();
    const cancelPhotoGesture = () => {
      if (stroke) {
        const i = drawStrokes.indexOf(stroke);
        if (i >= 0) drawStrokes.splice(i, 1);
        redrawStrokes();
      }
      if (box) { box.remove(); box = null; }
      start = null; stroke = null; activePointer = null;
    };
    const pos = (e) => {
      const r = stage.getBoundingClientRect();
      return { x: Math.min(100, Math.max(0,
                 (e.clientX - r.left) / r.width * 100)),
               y: Math.min(100, Math.max(0,
                 (e.clientY - r.top) / r.height * 100)) };
    };
    canvas.addEventListener("pointerdown", (e) => {
      downPointers.add(e.pointerId);
      if (!pendingPhoto) return;
      if (activePointer !== null || downPointers.size > 1) {
        cancelPhotoGesture();  // second finger: drop the mark
        return;
      }
      // v3.10.454: right/middle mouse, pen barrel/eraser and
      // a non-primary finger alone never start a mark (the
      // pointer stays tracked, so a chorded second contact
      // still cancels instead of drawing).
      if (!primaryGesturePointer(e)) return;
      activePointer = e.pointerId;
      e.preventDefault();
      try { canvas.setPointerCapture(e.pointerId); }
      catch (err) { /* capture is best-effort, like drags */ }
      start = pos(e);
      if (photoMode === "draw") {
        stroke = { color: drawColor, points: [[start.x, start.y]] };
        drawStrokes.push(stroke);
      } else {
        box = document.createElement("span");
        box.className = "occ-cover occ-draft";
        stage.appendChild(box);
      }
    });
    canvas.addEventListener("pointermove", (e) => {
      if (!start || e.pointerId !== activePointer) return;
      if (!gesturePointerHeld(e)) {
        cancelPhotoGesture();  // chord / missed release
        return;
      }
      const now = pos(e);
      if (photoMode === "draw" && stroke) {
        stroke.points.push([now.x, now.y]);
        redrawStrokes();
        return;
      }
      if (!box) return;
      const q = (v) => Math.round(v * 10) / 10;
      const x = q(Math.min(start.x, now.x));
      const y = q(Math.min(start.y, now.y));
      const key = x + "|" + y + "|" +
        q(Math.abs(now.x - start.x)) + "|" +
        q(Math.abs(now.y - start.y));
      if (box._occKey === key) return;
      box._occKey = key;
      box.style.left = x + "%"; box.style.top = y + "%";
      box.style.width = Math.abs(now.x - start.x) + "%";
      box.style.height = Math.abs(now.y - start.y) + "%";
    });
    canvas.addEventListener("pointercancel", (e) => {
      downPointers.delete(e.pointerId);
      if (e.pointerId !== activePointer) return;
      cancelPhotoGesture();
    });
    // v3.10.454: capture lost mid-mark (browser takeover
    // without a cancel) drops the half mark like a cancel;
    // after a normal pointerup activePointer is already
    // null, so this no-ops.  Window blur does the same —
    // the lift may never reach the canvas.
    canvas.addEventListener("lostpointercapture", (e) => {
      if (e.pointerId !== activePointer) return;
      downPointers.delete(e.pointerId);
      cancelPhotoGesture();
    });
    window.addEventListener("blur", () => {
      downPointers.clear();
      cancelPhotoGesture();
    });
    canvas.addEventListener("pointerup", (e) => {
      downPointers.delete(e.pointerId);
      if (e.pointerId !== activePointer) return;
      activePointer = null;
      if (!start) return;
      const now = pos(e);
      const x = Math.min(start.x, now.x), y = Math.min(start.y, now.y);
      const w = Math.abs(now.x - start.x), h = Math.abs(now.y - start.y);
      start = null; stroke = null;
      if (box) { box.remove(); box = null; }
      if (photoMode === "draw") return;
      if (w < 3 || h < 3) {
        // v3.10.411: a too-small drag used to vanish silently.
        toast(t(photoMode === "crop"
          ? "cropTooSmall" : "occTooSmall"));
        return;
      }
      if (photoMode === "crop") { cropRect = { x, y, w, h }; return; }
      pendingOcc.push(
        occlusionSyntax(x, y, w, h, $("f-a").value));
      renderOccCovers();
      toast(t("occAdded"));
    });
    // A finger that never started a mark has no capture, so
    // its lift outside the canvas would strand downPointers
    // and block drawing forever; forget lifts anywhere.
    const forgetPointer = (e) => downPointers.delete(e.pointerId);
    window.addEventListener("pointerup", forgetPointer);
    window.addEventListener("pointercancel", forgetPointer);
  })();
  $("sheet-save").addEventListener("click", () => {
    if (assessmentBlocked()) { closeSheet(); return; }
    if (folderPractice) {
      toast(t("folderReadonly")); closeSheet(); return;
    }
    // Mask typed {{cloze}} like import does, or the answer
    // shows in the question (occ: markers stay).
    const rawQ = $("f-q").value.trim();
    const rawA = $("f-a").value.trim();
    const hint = $("f-hint").value.trim();
    // v3.10.466: a pasted article in one box used to save
    // and then fail every later save on storage quota.
    const tooLong = cardFormTooLong(rawQ, rawA, hint);
    if (tooLong) {
      toast(t("cardTooLong"));
      $({ question: "f-q", answer: "f-a",
          hint: "f-hint" }[tooLong]).focus();
      return;
    }
    const typedCloze = clozeSpans(rawQ).some(
      (span) => !/^occ:/i.test(span.content.trim()));
    let q = maskCloze(rawQ);
    // v3.10.466: typed {{cloze}} / labelled covers carry
    // their answer like import derives it; the user no
    // longer types the same word again, and a labelled
    // cover no longer saves an empty answer.
    let a = cardFormAnswer(
      rawQ + " " + pendingOcc.join(" "), rawA);
    const photo = bakePhoto();
    const frontPhoto = photo && photoSide === "front";
    const backPhoto = photo && photoSide === "back";
    const editFront = editingPhoto && editingPhoto.front;
    const editBack = editingPhoto && editingPhoto.back;
    // v3.10.390: name the empty field and focus it. A photo
    // on that side, or an occlusion box (answer is the
    // covered text), counts as filled.
    const hasOcc = pendingOcc.length > 0 ||
      /\{\{occ:/.test(rawQ);
    const qEmpty = !q && !frontPhoto && !editFront;
    const aEmpty = !a && !backPhoto && !editBack && !hasOcc;
    if (qEmpty || aEmpty) {
      toast(t(qEmpty ? "requiredQ" : "requiredA"));
      $(qEmpty ? "f-q" : "f-a").focus();
      return;
    }
    // v3.10.411: covers kept aside go back into the stored
    // question; the box itself only ever showed plain text.
    q = withOcclusions(q, pendingOcc);
    const tags = parseTagInput($("f-tags").value);
    if (editingCard && editingPhoto) {
      const edited = bakePhoto();
      const front = photoSide === "front" && edited
        ? edited : editingPhoto.front;
      const back = photoSide === "back" && edited
        ? edited : editingPhoto.back;
      // v3.10.467: an unchanged photo keeps its original
      // markdown (alt/title/spaced path); a drawn-on or
      // cropped photo is a new data URL and wraps fresh.
      const keptMd = (markdown, url) => markdown && url &&
        (extractCardImages(markdown).images[0] || {}).path === url
        ? markdown : `![photo](${url})`;
      const frontMd = keptMd(editingPhotoMarkdown.front, front);
      const backMd = keptMd(editingPhotoMarkdown.back, back);
      if (front) q = frontMd + (q ? "\n" + q : "");
      if (back) a = backMd + (a ? "\n" + a : "");
      // v3.10.466: kept-aside extra photos go back too
      // (v3.10.467: verbatim markdown, not re-wrapped).
      for (const markdown of editingExtraPhotos.q) {
        q += (q ? "\n" : "") + markdown;
      }
      for (const markdown of editingExtraPhotos.a) {
        a += (a ? "\n" : "") + markdown;
      }
      // v3.10.466: an untouched field restores the stored
      // text verbatim — a photo in the middle of the text
      // does not jump to the front on a hint-only edit.
      const base0 = editingBase;
      if (base0 && rawQ === base0.plainQ &&
          pendingOcc.join(" ") === (base0.occ || []).join(" ") &&
          (editingPhoto.front || null) ===
            (base0.photoFront || null) &&
          !(photoSide === "front" &&
            bakePhoto() !== (base0.photoFront || null))) {
        q = base0.q;
      }
      if (base0 && rawA === base0.plainA &&
          (editingPhoto.back || null) ===
            (base0.photoBack || null) &&
          !(photoSide === "back" &&
            bakePhoto() !== (base0.photoBack || null)) &&
          !(a && !rawA && a !== base0.a)) {
        a = base0.a;
      }
    }
    // v3.10.390: duplicate question in the same deck warns
    // once; saving again with the same text adds it anyway.
    const dupDeck = editingCard
      ? (state.decks.find((d) => editingBase &&
           d.id === editingBase.deckId) ||
         state.decks[state.activeDeck])
      : (addDeckId
          ? state.decks.find((d) => d.id === addDeckId)
          : state.decks[state.activeDeck]);
    // v3.10.466: saving an edit that changed nothing used
    // to warn about a pre-existing duplicate and restart
    // the practice session; it just closes now.
    const unchangedEdit = !!(editingCard && editingBase &&
      q === editingBase.q && a === editingBase.a &&
      hint === editingBase.hint &&
      JSON.stringify(tags) === JSON.stringify(editingBase.tags));
    const dupKey = normalizeQuestion(q);
    if (!unchangedEdit && dupKey && dupDeck &&
        dupWarned !== dupKey + "|" + a) {
      const matches = dupDeck.cards.filter(
        (c) => cardQuestionKey(c) === dupKey);
      const onlySelf = editingCard && matches.length === 1 &&
        cardId(matches[0]) ===
          cardId(editingBase || editingCard);
      if (matches.length && !onlySelf) {
        dupWarned = dupKey + "|" + a;
        toast(t("duplicateCard"));
        return;
      }
    }
    if (editingCard) {
      // v3.10.16: resolve the target in its own deck by the
      // base id; a vanished/renamed target keeps the form
      // open (input is never silently discarded), and only
      // fields the user actually changed are applied, so
      // the other tab's hint/tags survive an untouched save.
      const base = editingBase || { q: editingCard.q,
        a: editingCard.a, hint: editingCard.hint || "",
        tags: [...(editingCard.tags || [])],
        deckId: state.decks[state.activeDeck]
          ? state.decks[state.activeDeck].id : null };
      const deck = state.decks.find((d) => d.id === base.deckId)
        || state.decks[state.activeDeck];
      const target = deck && deck.cards.find(
        (c) => cardId(c) === cardId(base));
      if (!target) { toast(t("storageSynced")); return; }
      const newCloze = typedCloze ||
        (q.includes("[...]") && !!target.cloze);
      if (unchangedEdit && newCloze === !!target.cloze) {
        $("f-q").value = $("f-a").value = $("f-hint").value =
          $("f-tags").value = "";
        closeSheet();
        if (flushOrWarn()) toast(t("cardSaved"));
        return;
      }
      const oldId = cardId(target);
      target.cloze = newCloze;
      if (q !== base.q) target.q = q;
      if (a !== base.a) target.a = a;
      deckListEpoch++;  // new id: due/mastery may shift
      if (hint !== base.hint) target.hint = hint;
      if (JSON.stringify(tags) !== JSON.stringify(base.tags)) {
        target.tags = tags;
      }
      const newId = cardId(target);
      if (newId !== oldId && state.stats[oldId]) {
        // Never clobber a stronger record at the new id;
        // keepStronger compares numerically (array > would
        // compare as strings) and ORs favourite/suspended.
        keepStronger(state.stats, newId, state.stats[oldId]);
        delete state.stats[oldId];
      }
      if (deck === state.decks[state.activeDeck]) {
        state.cards = deck.cards;
      }
      const card = target;
      $("f-q").value = $("f-a").value = $("f-hint").value =
        $("f-tags").value = "";
      closeSheet();
      if (flushOrWarn()) toast(t("cardSaved"));
      start(card);
      return;
    }
    const question = frontPhoto
      ? `![photo](${photo})` + (q ? "\n" + q : "") : q;
    const answer = backPhoto
      ? `![photo](${photo})` + (a ? "\n" + a : "") : a;
    const card = { q: question, a: answer, tags, hint,
                   cloze: typedCloze };
    // v3.10.16: write to the deck the form was opened
    // from, even if another tab switched decks meanwhile.
    const targetDeck = addDeckId
      ? state.decks.find((d) => d.id === addDeckId) : null;
    if (addDeckId && !targetDeck) {
      toast(t("storageSynced")); return;
    }
    if (targetDeck &&
        targetDeck !== state.decks[state.activeDeck]) {
      targetDeck.cards.push(card);
      deckListEpoch++;
      $("f-q").value = $("f-a").value = $("f-hint").value =
        $("f-tags").value = "";
      closeSheet();
      if (flushOrWarn()) toast(t("added"));
      renderDecks();
      return;
    }
    state.cards.push(card);
    $("f-q").value = $("f-a").value = $("f-hint").value =
      $("f-tags").value = "";
    closeSheet();
    state.mode = "all"; state.shuffle = false;
    if (flushOrWarn()) toast(t("added"));
    start(card);
  });
  // photo: camera (capture) and album (no capture, so Android
  // WebView opens the gallery picker) share one handler; images are
  // downscaled to max 1024px JPEG so localStorage survives.
  const onPhotoFile = (e) => {
    const file = e.target.files[0];
    e.target.value = "";
    handlePhotoFile(file);
  };
  const handlePhotoFile = (file) => {
    if (!file || assessmentBlocked()) return;
    // v3.9.4 G: reject over 25 MB before decoding.
    if (importFileTooLarge(file.size, PHOTO_MAX_BYTES)) {
      toast(t("photoTooLarge",
        { mb: Math.round(PHOTO_MAX_BYTES / 1048576) }));
      return;
    }
    const img = new Image();
    img.onerror = () => {
      URL.revokeObjectURL(img.src);
      toast(t("photoBad"));
    };
    img.onload = () => {
      if (assessmentBlocked()) {
        URL.revokeObjectURL(img.src);
        return;
      }
      const plan = photoDecodePlan(img.naturalWidth,
                                   img.naturalHeight);
      if (!plan) {
        URL.revokeObjectURL(img.src);
        toast(t("photoBad"));
        return;
      }
      const canvas = document.createElement("canvas");
      canvas.width = plan.width;
      canvas.height = plan.height;
      const ctx = canvas.getContext("2d");
      ctx.fillStyle = "#fff";
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
      openSheet(canvas.toDataURL("image/jpeg", 0.82));
      URL.revokeObjectURL(img.src);
    };
    img.src = URL.createObjectURL(file);
  };
  $("camera-file").addEventListener("change", onPhotoFile);
  $("album-file").addEventListener("change", onPhotoFile);
  // v3.10.446: Ctrl+V pastes a copied picture as a photo
  // card, matching desktop (the ? sheet lists it now).
  // Text paste inside fields wins; a sheet/exam owns the
  // keyboard, so nothing stacks over it.
  document.addEventListener("paste", (e) => {
    const el = e.target;
    if (el && (el.tagName === "INPUT" ||
        el.tagName === "TEXTAREA" || el.isContentEditable)) {
      return;
    }
    if (anySheetOpen() || assessmentBlocked()) return;
    const item = [...(e.clipboardData?.items || [])]
      .find((it) => it.type && it.type.startsWith("image/"));
    const file = item && item.getAsFile();
    if (!file) return;
    e.preventDefault();
    handlePhotoFile(file);
  });
  // ---- v3.5: edit/delete, browser, import, print, goal ----
  function openEditSheet(card) {
    if (!card || assessmentBlocked()) return;
    dupWarned = null;
    editingCard = card;
    editingBase = { q: card.q, a: card.a,
      hint: card.hint || "", tags: [...(card.tags || [])],
      deckId: state.decks[state.activeDeck]
        ? state.decks[state.activeDeck].id : null };
    addDeckId = null;
    // Prefilled edit: photo cards show the image as preview
    // and only the text in the fields — never a raw data URL
    // the user would have to retype around.  v3.10.466: every
    // photo is kept aside, not just the first per side; the
    // second one used to sit raw (a giant data URL) in the
    // text box.  v3.10.467: not just data: photos — an
    // imported assets/... or web photo sat raw too, like
    // desktop already kept aside.
    const qExtract = extractCardImages(card.q);
    const aExtract = extractCardImages(card.a);
    const qImages = qExtract.images, aImages = aExtract.images;
    editingPhoto = {
      front: qImages[0] ? qImages[0].path : null,
      back: aImages[0] ? aImages[0].path : null };
    editingPhotoMarkdown = {
      front: qImages[0] ? qImages[0].markdown : null,
      back: aImages[0] ? aImages[0].markdown : null };
    editingExtraPhotos = {
      q: qImages.slice(1).map((image) => image.markdown),
      a: aImages.slice(1).map((image) => image.markdown) };
    if (!editingPhoto.front && !editingPhoto.back) {
      editingPhoto = null;
    }
    editingBase.photoFront = editingPhoto
      ? editingPhoto.front : null;
    editingBase.photoBack = editingPhoto
      ? editingPhoto.back : null;
    pendingPhoto = editingPhoto
      ? (editingPhoto.front || editingPhoto.back) : null;
    photoSide = editingPhoto && editingPhoto.front
      ? "front" : "back";
    drawStrokes = []; cropRect = null;
    showSheet("sheet");
    $("photo-wrap").hidden = !pendingPhoto;
    setPhotoMode("occ");
    if (pendingPhoto) {
      $("photo-side").textContent =
        t(photoSide === "front" ? "photoFront" : "photoBack");
      const sideHint = $("photo-side-hint");
      if (sideHint) sideHint.textContent =
        t(photoSide === "front" ? "photoSideHintFront"
                                : "photoSideHintBack");
      const img = $("photo-preview");
      img.onload = () => {
        const c = $("photo-canvas");
        c.width = img.naturalWidth; c.height = img.naturalHeight;
        redrawStrokes();
      };
      img.src = pendingPhoto;
    }
    // v3.10.411: raw {{occ:...}} syntax no longer sits in
    // the question box; covers show on the photo instead.
    const extracted = extractOcclusions(qExtract.text);
    pendingOcc = extracted.syntax;
    $("f-q").value = extracted.text;
    renderOccCovers();
    $("f-a").value = aExtract.text;
    // v3.10.466: snapshot the plain fields so an untouched
    // save restores the stored text verbatim (a photo in the
    // middle of the text does not jump to the front) and
    // counts as no change at all.
    editingBase.plainQ = extracted.text;
    editingBase.plainA = $("f-a").value;
    editingBase.occ = [...pendingOcc];
    $("f-hint").value = card.hint || "";
    $("f-tags").value = (card.tags || []).join(" ");
    setPlaceholder($("f-q"), t("qPh"));
    setPlaceholder($("f-a"), t("aPh"));
    setPlaceholder($("f-hint"), t("hintPh"));
    setPlaceholder($("f-tags"), t("tagsPh"));
  }
  $("edit-card").addEventListener("click", () => {
    if (assessmentBlocked()) return;
    if (!current()) { toast(t("moreNoCard")); return; }
    if (folderPractice) { toast(t("folderReadonly")); return; }
    openEditSheet(current());
  });
  // v3.6.0: in-app frosted confirm sheet — the last native
  // dialog is gone, so every popup matches the app UI.
  let confirmAction = null;
  function askConfirm(message, action, okLabel) {
    $("confirm-text").textContent = message;
    $("confirm-ok").textContent = okLabel || t("deleteAction");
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
    // v3.10.17: a lock may have arrived while the confirm
    // sheet was open — destructive actions re-check.
    if (action && !assessmentBlocked()) action();
  });
  $("delete-card").addEventListener("click", () => {
    if (assessmentBlocked()) return;
    if (folderPractice) { toast(t("folderReadonly")); return; }
    const card = current();
    if (!card) { toast(t("moreNoCard")); return; }
    const deleteId = cardId(card);
    const deleteDeckId = state.decks[state.activeDeck]
      ? state.decks[state.activeDeck].id : null;
    askConfirm(t("deleteConfirm"), () => {
      // v3.10.16: resolve by id at confirm time — after a
      // cross-tab sync the captured object is detached and
      // identity filtering deleted nothing yet said deleted.
      const deck = state.decks.find((d) => d.id === deleteDeckId);
      let removed = 0, gone = null;
      if (deck) {
        const at = deck.cards.findIndex(
          (c) => cardId(c) === deleteId);
        if (at >= 0) gone = { index: at, card: deck.cards[at] };
        const result = removeOneCard(deck.cards, deleteId);
        deck.cards = result.cards;
        removed = result.removed;
        if (deck === state.decks[state.activeDeck]) {
          state.cards = deck.cards;
        }
      }
      if (!removed) toast(t("storageSynced"));
      else if (flushOrWarn()) {
        // v3.10.434: delete is undoable for a few seconds,
        // back into its original position.
        toast(t("cardDeleted"), t("undoDelete"), () => {
          const home = state.decks.find(
            (d) => d.id === deleteDeckId);
          if (!home || !gone) { toast(t("storageSynced")); return; }
          home.cards = restoreRemovedCards(home.cards, [gone]);
          if (home === state.decks[state.activeDeck]) {
            state.cards = home.cards;
          }
          deckListEpoch++;
          if (flushOrWarn()) toast(t("cardRestored"));
          start(gone.card);
        }, 8000);
      }
      start();
    });
  });
  // v3.10.250/251: rename / delete the active deck.
  let renameDeckId = null, renameDeckBase = "";
  let deckSheetCreate = false;  // v3.10.401 create vs rename
  function openCreateDeck() {
    if (assessmentBlocked()) return;
    if (folderPractice) { toast(t("folderReadonly")); return; }
    deckSheetCreate = true;
    renameDeckId = null; renameDeckBase = "";
    $("deck-rename-title").textContent = t("newDeckTitle");
    $("deck-rename-hint").textContent = t("newDeckHint");
    $("deck-rename-input").value = "";
    setPlaceholder($("deck-rename-input"), t("deckNamePh"));
    showSheet("deck-rename-sheet");
  }
  $("new-deck").addEventListener("click", openCreateDeck);
  $("first-run-create").addEventListener("click", openCreateDeck);
  $("first-run-practice").addEventListener("click", () => {
    // v3.10.445: "Practise the sample" only dismissed the
    // guide and started nothing — a hollow button for the
    // newest user.  Dismiss, then really start on the
    // sample deck and bring the card into view.
    if (remoteAssessmentBlocked()) return;
    firstRunDismissed = true;
    try {
      localStorage.setItem("cardmark.firstRun.v1", "done");
    } catch (e) { /* session-only dismissal */ }
    state.mode = "all";
    start();
    $("card-wrap").scrollIntoView({
      behavior: reducedMotionScrollBehavior(
        prefersReducedMotion()), block: "center" });
    const reveal = $("reveal");
    if (reveal && !reveal.hidden) {
      reveal.focus({ preventScroll: true });
    }
  });
  $("rename-deck").addEventListener("click", () => {
    if (assessmentBlocked()) return;
    if (folderPractice) { toast(t("folderReadonly")); return; }
    const deck = state.decks[state.activeDeck];
    if (!deck) return;
    deckSheetCreate = false;
    $("deck-rename-title").textContent = t("renameDeckTitle");
    $("deck-rename-hint").textContent = t("renameDeckHint");
    renameDeckId = deck.id; renameDeckBase = deck.name;
    $("deck-rename-input").value = deck.name;
    setPlaceholder($("deck-rename-input"), t("deckNamePh"));
    showSheet("deck-rename-sheet");
  });
  enterConfirms("folder-name", "folder-create");
  enterConfirms("browser-tag", "browser-add-tag");
  enterConfirms("goal-input", "goal-save");
  enterConfirms("scheduler-retention", "goal-save");
  enterConfirms("exam-count", "exam-start");
  enterConfirms("exam-minutes", "exam-start");
  // v3.10.455: the plan and test-count fields were the last
  // single-line fields where Enter did nothing.
  enterConfirms("plan-target", "plan-save");
  enterConfirms("plan-daily-new", "plan-save");
  enterConfirms("plan-daily-review", "plan-save");
  enterConfirms("test-count", "test-start");
  $("deck-rename-input").addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !imeKey(e)) {
      e.preventDefault();
      $("deck-rename-save").click();
    }
  });
  $("deck-rename-cancel").addEventListener("click", () => {
    hideSheet("deck-rename-sheet");
  });
  $("deck-rename-save").addEventListener("click", () => {
    const typed = $("deck-rename-input").value
      .replace(/\s+/g, " ").trim();
    if (!typed) { toast(t("deckNameEmpty")); return; }
    if (deckSheetCreate) {
      const made = createDeck(state.decks, typed);
      if (!made.created) {
        toast(t(made.duplicate ? "deckNameDuplicate"
          : made.tooLong ? "deckNameTooLong"
          : "deckNameEmpty"));
        return;
      }
      state.decks = made.decks;
      hideSheet("deck-rename-sheet");
      firstRunDismissed = true;
      try {
        localStorage.setItem("cardmark.firstRun.v1", "done");
      } catch (e) { /* guide hides via isFirstRunSample */ }
      switchDeck(made.index);
      if (flushOrWarn()) {
        toast(t("deckCreated", { name: made.name }));
      }
      renderDecks(true); render();
      return;
    }
    const deck = state.decks.find((d) => d.id === renameDeckId);
    if (!deck) {
      hideSheet("deck-rename-sheet");
      toast(t("changedElsewhere")); return;
    }
    if (typed !== renameDeckBase || deck.name === renameDeckBase) {
      const result = renameDeck(state.decks, renameDeckId, typed);
      if (!result.renamed) {
        toast(t(result.duplicate ? "deckNameDuplicate"
          : result.tooLong ? "deckNameTooLong"
          : "deckNameEmpty"));
        return;
      }
      state.decks = result.decks;
      state.cards = state.decks[state.activeDeck].cards;
    }
    hideSheet("deck-rename-sheet");
    if (flushOrWarn()) toast(t("deckRenamed", { name: deck.name }));
    renderDecks(true); render();
  });
  $("delete-deck").addEventListener("click", () => {
    if (assessmentBlocked()) return;
    if (folderPractice) { toast(t("folderReadonly")); return; }
    const deck = state.decks[state.activeDeck];
    if (!deck) return;
    if (state.decks.length <= 1) {
      toast(t("deleteDeckLast")); return;
    }
    const deleteId = deck.id;
    askConfirm(t("deleteDeckConfirm",
                 { name: deck.name, n: deck.cards.length }), () => {
      const result = deleteDeck(state.decks, state.folders,
                                state.deckCovers, deleteId);
      if (!result.deleted) { toast(t("changedElsewhere")); return; }
      state.decks = result.decks;
      state.folders = result.folders;
      state.deckCovers = result.covers;
      state.activeDeck = clampActiveDeck(
        Math.min(state.activeDeck, state.decks.length - 1),
        state.decks.length);
      state.cards = state.decks[state.activeDeck].cards;
      if (flushOrWarn()) toast(t("deckDeleted"));
      renderDecks(true); start();
    });
  });
  let schedulerDraft = "sm2";
  const paintScheduler = () => {
    for (const [id, value] of [["scheduler-sm2", "sm2"],
                               ["scheduler-fsrs", "fsrs"]]) {
      const on = schedulerDraft === value;
      $(id).classList.toggle("on", on);
      $(id).setAttribute("aria-pressed", String(on));
    }
    $("scheduler-retention").disabled = schedulerDraft !== "fsrs";
    $("fsrs-optimize").disabled = schedulerDraft !== "fsrs";
  };
  $("scheduler-sm2").addEventListener("click", () => {
    schedulerDraft = "sm2"; paintScheduler();
  });
  $("scheduler-fsrs").addEventListener("click", () => {
    schedulerDraft = "fsrs"; paintScheduler();
  });
  $("goal-edit").addEventListener("click", () => {
    goalBase = {
      dailyGoal: state.dailyGoal,
      schedulerAlgorithm:
        cleanSchedulerAlgorithm(state.schedulerAlgorithm),
      retentionPercent:
        Math.round(cleanRetention(state.fsrsRetention) * 100),
    };
    $("goal-input").value = state.dailyGoal;
    schedulerDraft = cleanSchedulerAlgorithm(state.schedulerAlgorithm);
    $("scheduler-retention").value =
      Math.round(cleanRetention(state.fsrsRetention) * 100);
    paintScheduler();
    showSheet("goal-sheet");
  });
  $("fsrs-optimize").addEventListener("click", () => {
    const result = fsrsOptimize(state.stats);
    const status = $("fsrs-optimize-status");
    if (result.samples < 50) {
      status.textContent = t("fsrsOptimizeNeed",
        { samples: result.samples });
      return;
    }
    if (result.adopted) {
      const current = cleanFsrsScale(state.fsrsScale);
      state.fsrsScale = result.scale;
      if (flushOrWarn()) {
        status.textContent = t("fsrsOptimizeDone",
          { samples: result.samples,
            dir: result.scale >= current
              ? (state.lang === "en" ? "longer" : "拉長")
              : (state.lang === "en" ? "shorter" : "縮短") });
      }
    } else {
      status.textContent = t("fsrsOptimizeKeep",
        { samples: result.samples });
    }
  });
  $("goal-cancel").addEventListener("click", () => {
    hideSheet("goal-sheet");
  });
  $("goal-save").addEventListener("click", () => {
    // v3.10.404: empty/typo goal used to silently become
    // 20 (or clamp) and close; keep the sheet open instead.
    if (goalInputProblem($("goal-input").value)) {
      toast(t("dailyGoalBad"));
      $("goal-input").focus();
      return;
    }
    // v3.10.432: same for "how much to remember" — an
    // empty box healed to 90 and 10/999 clamped silently.
    // Only checked with FSRS picked (disabled under SM-2).
    if (schedulerDraft === "fsrs" &&
        retentionInputProblem(
          $("scheduler-retention").value)) {
      toast(t("retentionBad"));
      $("scheduler-retention").focus();
      return;
    }
    // v3.10.464: field-level merge like the plan sheet —
    // only fields changed in this sheet apply, so another
    // tab's newer goal/scheduler/retention survives an
    // untouched field, and a scheduler pick here is no
    // longer dropped when the goal moved elsewhere.
    const mergedGoal = goalSheetMerge(goalBase, {
      dailyGoal: cleanDailyGoal($("goal-input").value),
      schedulerAlgorithm: schedulerDraft,
      retentionPercent: Number($("scheduler-retention").value),
    }, state);
    state.dailyGoal = mergedGoal.dailyGoal;
    state.schedulerAlgorithm = mergedGoal.schedulerAlgorithm;
    state.fsrsRetention = mergedGoal.fsrsRetention;
    hideSheet("goal-sheet");
    if (flushOrWarn()) {
      toast(t("goalSaved", { goal: state.dailyGoal }));
    }
    render(); renderStats();
  });
  $("import-csv-file").addEventListener("change", async (e) => {
    const files = [...e.target.files];
    e.target.value = "";
    if (!files.length || assessmentBlocked()) return;
    // v3.10.493: several csv/tsv files dropped (or picked)
    // together import as several decks, like .md already
    // did; only files[0] used to land and the rest vanished
    // without a word.  Parse everything first, then push
    // once, so a save failure rolls the whole batch back.
    if (files.length > 1) {
      const parsed = [], failures = [], warningTexts = [];
      for (let i = 0; i < files.length; i++) {
        const file = files[i];
        toastImportProgress(i + 1, files.length, file.name);
        if (importFileTooLarge(file.size,
            IMPORT_TEXT_MAX_BYTES)) {
          failures.push(t("importTooLarge", { name: file.name,
            mb: Math.round(IMPORT_TEXT_MAX_BYTES / 1048576) }));
          continue;
        }
        const kind = importUnsupportedKind(file.name);
        if (kind) {
          failures.push(t(kind === "apkg"
            ? "importApkgMobile" : kind === "sheet"
            ? "importSheetFile" : "importBinaryFile"));
          continue;
        }
        try {
          const ext = (file.name.split(".").pop() || "")
            .toLowerCase();
          const { cards, warnings } = parseImportText(
            await readImportFileText(file), ext, []);
          encodingWarningToast();
          if (!cards.length) {
            failures.push(t("importNone") +
              (warnings.length
                ? " " + importSkippedText(warnings) : ""));
            continue;
          }
          if (warnings.length)
            warningTexts.push(importSkippedText(warnings));
          parsed.push({ file, cards });
        } catch (err) {
          failures.push(t("importFailed",
            { name: file.name, e: importErrorText(err) }));
        }
      }
      if (assessmentBlocked()) return;
      if (!parsed.length) {
        toast(failures.join("；") || t("importNone"));
        return;
      }
      const names = state.decks.map((d) => d.name);
      const decks = parsed.map(({ file, cards }) => {
        const name = uniqueDeckName(
          file.name.replace(/[.．。](csv|tsv|txt|ｃｓｖ|ｔｓｖ|ｔｘｔ)$/i, "").trim() ||
            "Imported", names);
        names.push(name);
        return { name, favorite: false, cards };
      });
      const snapshot = snapshotState();
      const firstNew = state.decks.length;
      for (const deck of decks) state.decks.push(deck);
      switchDeck(firstNew);
      if (!flushSaveChecked()) {
        rollbackState(snapshot);
        toast(t("importFailed",
          { name: files[0].name,
            e: t("recoveryStorageTitle") }));
        return;
      }
      toast(t("importSummaryDecks", { decks: decks.length,
          n: decks.reduce((sum, d) => sum + d.cards.length, 0),
          name: decks[0].name }) +
        (warningTexts.length
          ? "；" + warningTexts.join("；") : "") +
        (failures.length
          ? "；" + t("importSummaryFailed",
              { failed: failures.length }) +
            "：" + failures[0] : ""));
      return;
    }
    const file = files[0];
    if (importFileRejected(file, IMPORT_TEXT_MAX_BYTES)) return;
    const unsupportedKind = importUnsupportedKind(file.name);
    if (unsupportedKind) {
      toast(t(unsupportedKind === "apkg"
        ? "importApkgMobile" : unsupportedKind === "sheet"
        ? "importSheetFile" : "importBinaryFile"));
      return;
    }
    toast(t("importReadingOne", { name: file.name }));
    try {
      const ext = (file.name.split(".").pop() || "").toLowerCase();
      const { cards, warnings } = parseImportText(
        await readImportFileText(file), ext, []);
      encodingWarningToast();
      if (assessmentBlocked()) return;
      if (!cards.length) {
        toast(t("importNone") +
          (warnings.length
            ? " " + importSkippedText(warnings) : ""));
        return;
      }
      const name = uniqueDeckName(
        file.name.replace(/[.．。](csv|tsv|txt|ｃｓｖ|ｔｓｖ|ｔｘｔ)$/i, "").trim() ||
          "Imported",
        state.decks.map((d) => d.name));
      const snapshot = snapshotState();
      state.decks.push({ name, favorite: false, cards });
      switchDeck(state.decks.length - 1);
      if (!flushSaveChecked()) {
        rollbackState(snapshot);
        toast(t("importFailed",
          { name: file.name, e: t("recoveryStorageTitle") }));
        return;
      }
      toast(t("importedDeck", { n: cards.length, name }) +
        (warnings.length
          ? "；" + importSkippedText(warnings) : ""));
    } catch (err) {
      toast(t("importFailed",
        { name: file.name, e: importErrorText(err) }));
    }
  });
  $("print-export").addEventListener("click", () => {
    if (assessmentBlocked()) return;
    if (!state.cards.length) {
      toast(t("exportEmptyDeck")); return;
    }
    const blob = new Blob(
      [printableHtml(state.cards, exportDisplayName(),
                     state.lang)],
      { type: "text/html;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = safeFileName(exportDisplayName(),
      "cardmark-print") + ".html";
    a.click();
    URL.revokeObjectURL(a.href);
    toast(t("printExported"));
  });
  // Card browser: search + sort + multi-select bulk actions.
  let browserSort = "added", browserCards = [];
  let browserMastery = "";
  function renderBrowser() {
    document.querySelectorAll("[data-sort]").forEach((b) => {
      const on = b.dataset.sort === browserSort;
      b.classList.toggle("on", on);
      setAttr(b, "aria-pressed", String(on));
    });
    document.querySelectorAll("[data-mastery]").forEach((b) => {
      const on = b.dataset.mastery === browserMastery;
      b.classList.toggle("on", on);
      setAttr(b, "aria-pressed", String(on));
    });
    const locked = !currentAssessmentLock().showAnswers;
    // Lock/unlock every browser control with the list itself;
    // the close button stays live so the sheet can be dismissed.
    for (const id of ["browser-search", "browser-tag",
                      "browser-fav", "browser-add-tag",
                      "browser-delete"]) setDisabled($(id), locked);
    document.querySelectorAll("[data-sort], [data-mastery]")
      .forEach((b) => { setDisabled(b, locked); });
    if (locked) {
      browserCards = [];
      const list = $("browser-list");
      list.innerHTML = "";
      list.removeAttribute("aria-busy");
      const row = document.createElement("p");
      row.className = "browser-item exam-locked";
      row.textContent = t("examLocked");
      list.appendChild(row);
      return;
    }
    // v3.10.398: opening the browser on a 20,000-card deck
    // copied the whole deck twice before sorting (empty
    // search slice + no-mastery-filter slice).  Neither
    // filterByMastery nor sortCards mutates its input, so
    // the no-op stages pass the list through; a real query
    // or mastery filter behaves exactly as before.
    const browserQuery = $("browser-search").value;
    const searched = browserQuery.trim()
      ? searchCards(state.cards, browserQuery)
      : state.cards;
    const filtered = browserMastery
      ? filterByMastery(searched, state.stats, browserMastery)
      : searched;
    // v3.7.9: cap the rendered rows (a 5000-card deck built
    // 5000 checkbox rows per keystroke); bulk actions work on
    // the visible selection, the note says how to narrow down.
    // v3.8.5: sort only the shown prefix (bounded heap) and
    // keep the true total from the filtered list.
    browserCards = sortCards(filtered, state.stats,
                             browserSort, BROWSER_RESULT_LIMIT);
    const list = $("browser-list");
    // v3.10.112: rows rise in only on the first render
    // after opening; filter/sort/bulk re-renders must not
    // replay the entrance on every keystroke (measured
    // opacity 0.67 mid-typing = flicker).
    if (list.dataset.entered) list.classList.add("no-enter");
    list.dataset.entered = "1";
    list.innerHTML = "";
    list.removeAttribute("aria-busy");
    const shown = browserCards;
    const total = filtered.length;
    const hidden = total - shown.length;
    if (!shown.length) {
      list.appendChild(makeEmptyState(browserEmptyKind(
        state.cards.length, $("browser-search").value,
        browserMastery, searched.length), true));
      return;
    }
    const frag = document.createDocumentFragment();
    shown.forEach((card, idx) => {
      const rec = state.stats[cardId(card)] || {};
      const acc = cardAccuracy(rec);
      const row = document.createElement("label");
      row.className = "browser-item";
      const box = document.createElement("input");
      box.type = "checkbox";
      box.dataset.id = cardId(card);
      // v3.10.64: duplicates share an id; select by row index.
      box.dataset.idx = String(idx);
      // v3.10.74: long Q/A clamps to four lines so one
      // huge card cannot make every browser row 270px;
      // due/accuracy/tags live on their own meta line so
      // the clamp never eats them.
      const text = document.createElement("span");
      text.className = "browser-main";
      const main = document.createElement("span");
      main.className = "browser-text";
      main.dir = "auto";
      main.textContent =
        (recordFavorite(rec) ? "★ " : "") + (isLeech(rec) ? "⚠ " : "") +
        speechText(card.q) + " → " + speechText(card.a);
      const meta = document.createElement("span");
      meta.className = "browser-meta";
      meta.textContent =
        `[${rec.due || "new"}${acc !== null
          ? " · " + Math.round(acc * 100) + "%" : ""}]` +
        (card.tags.length
          ? " " + card.tags.map((x) => "#" + x).join(" ") : "");
      text.appendChild(main);
      text.appendChild(meta);
      row.appendChild(box);
      row.appendChild(text);
      frag.appendChild(row);
    });
    if (hidden > 0) {
      const more = document.createElement("p");
      more.className = "result-more browser-more";
      more.textContent = t("browserMore",
        { shown: shown.length, total });
      frag.appendChild(more);
    }
    list.appendChild(frag);
  }
  function browserSelected() {
    return [...document.querySelectorAll(
      "#browser-list input:checked")]
      .map((b) => browserCards[Number(b.dataset.idx)])
      .filter(Boolean);
  }
  $("browser").addEventListener("click", () => {
    if (assessmentBlocked()) return;
    setPlaceholder($("browser-search"), t("search"));
    setPlaceholder($("browser-tag"), t("bulkTagHint"));
    const blist = $("browser-list");
    delete blist.dataset.entered;
    blist.classList.remove("no-enter");
    showSheet("browser-sheet");
    renderBrowser();
  });
  $("browser-close").addEventListener("click", () => {
    hideSheet("browser-sheet");
  });
  const debouncedBrowser = createDebouncer(renderBrowser,
                                           SEARCH_DEBOUNCE_MS);
  $("browser-search").addEventListener("input", () => {
    $("browser-list").setAttribute("aria-busy", "true");
    debouncedBrowser.schedule();
  });
  $("browser-search").addEventListener("keydown", (e) => {
    const composing = imeKey(e);
    if (composing) return;
    if (e.key === "Enter" || e.key === "ArrowDown") {
      debouncedBrowser.flush();
      const first = $("browser-list")
        .querySelector(".browser-item input");
      if (first) {
        e.preventDefault();
        e.stopPropagation();
        first.focus();
      }
    } else if (e.key === "Escape" && $("browser-search").value) {
      // First Escape clears the query; the next closes the
      // sheet via the global shortcut dispatch.
      e.preventDefault();
      e.stopPropagation();
      debouncedBrowser.cancel();
      $("browser-search").value = "";
      renderBrowser();
    }
  });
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
    if (assessmentBlocked()) return;
    const cards = browserSelected();
    if (!cards.length) { toast(t("selectFirst")); return; }
    // v3.10.443: count only newly starred.
    let newly = 0;
    const seenIds = new Set();
    for (const card of cards) {
      const id = cardId(card);
      if (seenIds.has(id)) continue;
      seenIds.add(id);
      const rec = state.stats[id] || (state.stats[id] = {});
      if (!recordFavorite(rec)) newly++;
      popFavoriteKeys(rec);
      rec.favorite = true;
    }
    if (cards.length && flushOrWarn()) {
      toast(newly ? t("bulkFavDone", { n: newly })
                  : t("bulkFavAlready"));
    }
    renderBrowser();
    scheduleAggregateRefresh(false);
  });
  $("browser-add-tag").addEventListener("click", () => {
    if (assessmentBlocked()) return;
    if (folderPractice) { toast(t("folderReadonly")); return; }
    const cards = browserSelected();
    const tags = parseTagInput($("browser-tag").value);
    if (!cards.length) { toast(t("selectFirst")); return; }
    if (!tags.length) { toast(t("tagFirst")); return; }
    let changed = 0;
    for (const card of cards) {
      const before = new Set((card.tags || [])
        .map((x) => String(x).toLowerCase()));
      if (tags.some((x) => !before.has(x))) changed++;
      card.tags = [...new Set([...(card.tags || []), ...tags])].sort();
    }
    $("browser-tag").value = "";
    if (flushOrWarn()) {
      toast(changed ? t("bulkTagDone", { n: changed })
                    : t("bulkTagAlready"));
    }
    renderBrowser();
  });
  $("browser-delete").addEventListener("click", () => {
    if (assessmentBlocked()) return;
    if (folderPractice) { toast(t("folderReadonly")); return; }
    const cards = browserSelected();
    if (!cards.length) { toast(t("selectFirst")); return; }
    askConfirm(t("deleteManyConfirm", { n: cards.length }), () => {
      const before = state.cards.length;
      // v3.10.434: remember where each selected card sat
      // so Undo puts them all back in place.
      const gone = cards
        .map((card) => ({ card,
          index: state.cards.indexOf(card) }))
        .filter((e) => e.index >= 0);
      const deckId = state.decks[state.activeDeck]
        ? state.decks[state.activeDeck].id : null;
      state.cards = removeCardOccurrences(state.cards, cards);
      const removed = before - state.cards.length;
      if (!removed) toast(t("storageSynced", { n: removed }));
      else if (flushOrWarn()) {
        toast(t("cardsDeleted", { n: removed }),
          t("undoDelete"), () => {
            const home = state.decks.find((d) => d.id === deckId);
            if (!home || !gone.length) {
              toast(t("storageSynced")); return;
            }
            home.cards = restoreRemovedCards(home.cards, gone);
            if (home === state.decks[state.activeDeck]) {
              state.cards = home.cards;
            }
            deckListEpoch++;
            if (flushOrWarn()) {
              toast(t("cardsRestored", { n: gone.length }));
            }
            renderBrowser();
            start();
          }, 8000);
      }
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


  // ---- v3.10.52 command palette (cmdk principle) ----
  // One search box jumping to decks / modes / features.
  // Radix-style semantics: role=dialog sheet, input owns
  // aria-activedescendant, listbox/option rows, focus
  // returns to the opener via the shared sheet trap.
  let paletteItems = [], paletteShown = [], paletteAt = -1;
  function paletteCatalog() {
    const items = [];
    state.decks.forEach((deck, i) => items.push({
      id: "deck:" + i, label: deck.name,
      hint: t("paletteDeckHint", { n: deck.cards.length }),
      keywords: "deck 牌組",
      run: () => switchDeck(i) }));
    // v3.10.428: every row answers to both languages — the
    // label follows the UI language, so typing "export" in a
    // Chinese UI (or 匯出 in an English one) used to find
    // nothing even though the feature was right there.
    for (const [id, key, words] of [
        ["learn-mode", "learnMode", "learn 學習 翻卡"],
        ["mc-mode", "mcMode",
         "multiple choice quiz 選擇題 測驗"],
        ["exam-mode", "examMode", "timed exam test 計時 考試"],
        ["match-mode", "matchMode", "match game 配對"]]) {
      items.push({ id: "mode:" + id, label: t(key),
        hint: t("paletteModeHint"),
        keywords: "mode 模式 " + words,
        run: () => $(id).click() });
    }
    for (const [id, label, words, run] of [
        ["stats", t("statsPage"), "statistics stats 統計",
          () => openStats()],
        ["add", t("add"), "new card add 新增卡 加卡",
          () => $("add").click()],
        ["browser", t("browser"),
          "card browser list 瀏覽器 卡片列表 全部卡片",
          () => $("browser").click()],
        ["folders", t("folders"), "folders 資料夾",
          () => $("folders-open").click()],
        ["plan", t("plan"), "study plan 學習計畫 計畫",
          () => $("plan-open").click()],
        ["split", t("importSplit"),
          "paste text split cards 貼上 切卡",
          () => $("split-open").click()],
        ["share", t("share"), "share pack code 分享 分享碼",
          () => $("share-open").click()],
        ["new-deck", t("newDeck"), "new deck 新增牌組",
          () => $("new-deck").click()],
        ["rename-deck", t("renameDeck"),
          "rename deck 改名 牌組改名",
          () => $("rename-deck").click()],
        ["export-csv", t("exportCsv"), "export csv 匯出",
          () => $("export-csv").click()],
        // Every non-destructive More-menu action is
        // searchable here too — export/backup/print/Quizlet/
        // image/edit/restore/sample/haptics were only
        // reachable by scrolling the More sheet.
        ["export", t("export"), "export markdown 匯出",
          () => $("export").click()],
        ["export-anki", t("exportAnki"), "export anki 匯出",
          () => $("export-anki").click()],
        ["backup-export", t("backupExport"),
          "export backup 匯出備份 備份",
          () => $("backup-export").click()],
        ["backup-import", t("backupImport"),
          "import backup restore 匯入備份 還原備份",
          () => $("backup-file").click()],
        ["print-export", t("printExport"),
          "print pdf 列印 存成pdf",
          () => $("print-export").click()],
        // v3.10.494: the three file-picker rows were the
        // only non-destructive More actions missing here —
        // searching 匯入 / restore found Quizlet but never
        // the actual import rows.  Clicking the hidden file
        // input opens the same picker its label opens, and
        // the change handlers keep their lock/size guards.
        ["import-md", t("import"),
          "import markdown md txt 匯入",
          () => $("import-file").click()],
        ["import-csv", t("importCsv"),
          "import csv tsv anki apkg 匯入",
          () => $("import-csv-file").click()],
        ["quizlet", t("importQuizlet"), "import quizlet 匯入",
          () => $("quizlet-open").click()],
        ["image", t("image"),
          "image photo camera 圖片 照片 拍照",
          () => $("image-open").click()],
        ["edit-card", t("editCard"), "edit card 編輯卡",
          () => $("edit-card").click()],
        ["sample", t("sample"), "sample deck 範例",
          () => $("sample").click()],
        ["haptics", t("haptics"),
          "haptic vibration buzz 觸感 震動",
          () => $("haptics-toggle").click()],
        ["theme", t("shortcut_theme"),
          "theme dark light 主題 深色 淺色 夜晚",
          () => $("theme").click()],
        ["lang", t("shortcut_language"),
          "language english chinese 語言 中文 英文",
          () => $("lang").click()],
        ["search", t("shortcut_search"), "search cards 搜尋",
          () => $("search").focus()],
        ["shortcuts", t("shortcutsTitle"),
          "keyboard shortcuts 快捷鍵",
          () => openShortcuts()]]) {
      items.push({ id: "feature:" + id, label,
        hint: t("paletteFeatureHint"),
        keywords: "feature 功能 " + words, run });
    }
    return items;
  }
  // Selection-only update: hover/arrow navigation used to
  // rebuild the whole palette list (and re-filter) per row.
  function syncPaletteSelection() {
    const list = $("palette-list");
    [...list.children].forEach((row, i) => {
      if (!row.classList.contains("palette-item")) return;
      const on = i === paletteAt;
      row.classList.toggle("on", on);
      setAttr(row, "aria-selected", String(on));
    });
    const input = $("palette-input");
    setAttr(input, "aria-activedescendant",
            paletteAt >= 0 ? "palette-opt-" + paletteAt : "");
    const on = list.querySelector(".palette-item.on");
    if (on) on.scrollIntoView({ block: "nearest" });
  }
  function renderPalette() {
    const input = $("palette-input");
    paletteShown = paletteFilter(paletteItems, input.value);
    if (paletteAt >= paletteShown.length)
      paletteAt = paletteShown.length - 1;
    if (paletteAt < 0 && paletteShown.length) paletteAt = 0;
    const list = $("palette-list");
    list.innerHTML = "";
    if (!paletteShown.length) {
      const row = document.createElement("p");
      row.className = "palette-empty";
      row.textContent = t("paletteEmpty");
      list.appendChild(row);
    }
    paletteShown.forEach((item, i) => {
      const row = document.createElement("div");
      row.className = "palette-item" +
        (i === paletteAt ? " on" : "");
      row.id = "palette-opt-" + i;
      row.setAttribute("role", "option");
      row.setAttribute("aria-selected",
        String(i === paletteAt));
      const label = document.createElement("span");
      label.className = "palette-label";
      label.textContent = item.label;
      const hint = document.createElement("span");
      hint.className = "palette-hint";
      hint.textContent = item.hint;
      row.append(label, hint);
      row.addEventListener("pointermove", () => {
        if (paletteAt !== i) {
          paletteAt = i;
          syncPaletteSelection();
        }
      });
      row.addEventListener("click", () => runPaletteItem(i));
      list.appendChild(row);
    });
    input.setAttribute("aria-activedescendant",
      paletteAt >= 0 ? "palette-opt-" + paletteAt : "");
    input.setAttribute("aria-expanded",
      String(paletteShown.length > 0));
    const on = list.querySelector(".palette-item.on");
    if (on) on.scrollIntoView({ block: "nearest" });
  }
  // v3.10.494: deck rows capture their index, so a catalog
  // built before another tab renamed/deleted/reordered
  // decks switched to the wrong deck (the deck sheet
  // re-renders on sync for exactly this, v3.10.16; the
  // palette never did).  Rebuild in place, keeping the
  // typed query and the selected row when it still exists.
  function refreshPaletteCatalog() {
    const selected = paletteShown[paletteAt];
    paletteItems = paletteCatalog();
    renderPalette();
    if (selected) {
      const at = paletteShown.findIndex(
        (item) => item.id === selected.id);
      if (at >= 0 && at !== paletteAt) {
        paletteAt = at;
        syncPaletteSelection();
      }
    }
  }
  function openPalette() {
    // A palette still fading out is not open: reopening it
    // (Ctrl+K / the More row within the 220ms exit) used to
    // "close" the closing sheet and leave nothing on screen.
    if (!$("palette-sheet").hidden &&
        !$("palette-sheet").classList.contains("closing")) {
      closePalette(); return;
    }
    if (assessmentBlocked()) return;
    paletteItems = paletteCatalog();
    paletteAt = 0;
    $("palette-input").value = "";
    setPlaceholder($("palette-input"), t("palettePh"));
    showSheet("palette-sheet");
    renderPalette();
    $("palette-input").focus({ preventScroll: true });
  }
  function closePalette() { hideSheet("palette-sheet"); }
  function runPaletteItem(i) {
    const item = paletteShown[i];
    if (!item) return;
    // One run per opening: a second Enter/click landing
    // while the sheet fades out used to run the row again
    // (theme/language/haptics toggled twice, back to start).
    if ($("palette-sheet").hidden ||
        $("palette-sheet").classList.contains("closing"))
      return;
    // The palette cannot open during an assessment; if a
    // lock arrived while it was open, running a row must
    // not slip past it either.
    if (assessmentBlocked()) return;
    closePalette();
    item.run();
  }
  $("palette-input").addEventListener("input", () => {
    paletteAt = 0; renderPalette();
  });
  $("palette-input").addEventListener("keydown", (e) => {
    if (imeKey(e)) return;
    if (["ArrowDown", "ArrowUp", "Home", "End"]
        .includes(e.key)) {
      e.preventDefault();
      paletteAt = paletteNavIndex(
        e.key, paletteAt, paletteShown.length);
      syncPaletteSelection();
    } else if (e.key === "Enter") {
      e.preventDefault();
      // Held Enter: the first press runs the row and focus
      // returns to the opener button, so repeats would
      // natively click it and reopen the palette.
      if (e.repeat) return;
      runPaletteItem(paletteAt);
    } else if (e.key === "Escape") {
      e.preventDefault(); e.stopPropagation();
      // First Escape clears the search (the empty message
      // says clear it to see everything), like the card
      // browser; the next one closes.
      if (e.target.value) {
        e.target.value = "";
        paletteAt = 0;
        renderPalette();
      } else closePalette();
    }
  });
  $("palette-open").addEventListener("click", () => {
    closeMoreSheet();
    openPalette();
  });
  $("palette-sheet").addEventListener("click", (e) => {
    if (e.target === $("palette-sheet")) closePalette();
  });
  function anySheetOpen() {
    // v3.10.0 fail-open: a DOM surprise here must not throw
    // into shortcut/sync handlers or defer commits forever.
    try {
      return anySheetOpenFrom(
        [...document.querySelectorAll(
          '[id$="-sheet"], #sheet, #stats-page,' +
          ' #match-page, #blocks-page, #sprint-page')]
          .map((el) => ({ hidden: el.hidden,
                          closing: el.classList
                            .contains("closing") })));
    } catch (e) {
      return false;
    }
  }
  function cycleScope(delta) {
    if (remoteAssessmentBlocked()) return;
    const modes = PRACTICE_SCOPES;
    const at = Math.max(0, modes.indexOf(state.mode));
    state.mode = modes[(at + delta + modes.length) % modes.length];
    start();
    scopeFeedback();
  }
  function dispatchShortcut(action) {
    if (!action) return false;
    if (action === "close") {
      // v3.7.2 QA (M9): every overlay is Esc-closable, topmost
      // first — confirm over folder, goal over stats, folder
      // edit over folder list, report over the home session.
      // v3.8.3: sheet drag-dismiss calls this same dispatch
      // (the dragged sheet is by construction the topmost),
      // so drag-close means precisely what Esc means —
      // confirm = cancel, backup drops its pending file,
      // the assessment lock is never bypassed.
      const closeById = Object.fromEntries([
          ["confirm-sheet", closeConfirm],
          ["palette-sheet", closePalette],
          ["shortcuts-sheet", closeShortcuts],
          ["share-preview-sheet", closeSharePreview],
          ["cover-sheet", closeCoverSheet],
          ["folder-edit-sheet", closeFolderEdit],
          ["deck-rename-sheet",
          () => hideSheet("deck-rename-sheet")],
          ["test-report-sheet",
          () => hideSheet("test-report-sheet")],
          ["goal-sheet", () => { hideSheet("goal-sheet"); }],
          ["browser-sheet",
          () => { hideSheet("browser-sheet"); }],
          ["backup-sheet", () => {
          pendingBackup = null;
          hideSheet("backup-sheet");
          }],
          ["exam-sheet", () => { hideSheet("exam-sheet"); }],
          ["mode-sheet", closeModeSheet],
          ["deck-sheet", closeDeckSheet],
          ["test-sheet", closeTestSheet],
          ["folder-sheet", closeFolders],
          ["quizlet-sheet", closeQuizletImport],
          ["plan-sheet", closePlanSheet],
          ["share-sheet", closeShareSheet],
          ["split-sheet", () => hideSheet("split-sheet")],
          ["image-sheet", closeImageSheet],
          ["more-sheet", () => closeMoreSheet(true)],
          ["sheet", closeSheet]]);
      // v3.10.12: Esc closes the sheet actually on top (focus
      // stack order), not a fixed priority — ? over confirm
      // used to close the confirm underneath.
      for (let i = sheetFocusStack.length - 1; i >= 0; i--) {
        const id = sheetFocusStack[i].id;
        const el = $(id);
        if (closeById[id] && el && !el.hidden &&
            !el.classList.contains("closing")) {
          closeById[id](); return true;
        }
      }
      for (const [id, close] of [
          ["confirm-sheet", closeConfirm],
          ["palette-sheet", closePalette],
          ["shortcuts-sheet", closeShortcuts],
          ["share-preview-sheet", closeSharePreview],
          ["cover-sheet", closeCoverSheet],
          ["folder-edit-sheet", closeFolderEdit],
          ["deck-rename-sheet",
          () => hideSheet("deck-rename-sheet")],
          ["test-report-sheet",
          () => hideSheet("test-report-sheet")],
          ["goal-sheet", () => { hideSheet("goal-sheet"); }],
          ["browser-sheet",
          () => { hideSheet("browser-sheet"); }],
          ["backup-sheet", () => {
          pendingBackup = null;
          hideSheet("backup-sheet");
          }],
          ["exam-sheet", () => { hideSheet("exam-sheet"); }],
          ["mode-sheet", closeModeSheet],
          ["deck-sheet", closeDeckSheet],
          ["test-sheet", closeTestSheet],
          ["folder-sheet", closeFolders],
          ["quizlet-sheet", closeQuizletImport],
          ["plan-sheet", closePlanSheet],
          ["share-sheet", closeShareSheet],
          ["split-sheet", () => hideSheet("split-sheet")],
          ["match-page", closeMatch],
          ["sprint-page", closeSprint],
          ["blocks-page", closeBlocks],
          ["exam-exit", exitExam],
          ["learn-bar", exitLearn],
          ["mc-bar", exitMc],
          ["stats-page", closeStats],
          // v3.7.4 launchers sit low: a sheet opened from More
          // (still fading out) must Esc-close before More does.
          ["image-sheet", closeImageSheet],
          ["more-sheet", () => closeMoreSheet(true)],
          ["sheet", closeSheet]]) {
        if (id === "exam-exit" ? !!exam
            : !$(id).hidden &&
              !$(id).classList.contains("closing")) {
          close(); return true;
        }
      }
      if (document.activeElement) document.activeElement.blur();
      return true;
    }
    if (action === "shortcuts") { openShortcuts(); return true; }
    // v3.10.446: Ctrl+V pastes a photo via the paste event
    // below; swallowing the keydown would stop that event.
    if (action === "paste_photo") return false;
    if (action === "palette") {
      if (!$("palette-sheet").hidden &&
          !$("palette-sheet").classList.contains("closing")) {
        closePalette(); return true;
      }
      if (anySheetOpen()) return false;
      openPalette(); return true;
    }
    if (anySheetOpen()) {
      // Desktop parity: theme/language still work over an open
      // sheet (the sheet re-renders with it), and I toggles the
      // stats page closed when it is the only overlay.  Every
      // study key stays blocked so nothing grades behind a sheet.
      if (action === "theme") { $("theme").click(); return true; }
      if (action === "language") { $("lang").click(); return true; }
      if (action === "stats" && !$("stats-page").hidden &&
          ![...document.querySelectorAll(
            '[id$="-sheet"], #sheet,' +
            " #match-page, #blocks-page, #sprint-page")]
            .some((el) => !el.hidden &&
                          !el.classList.contains("closing"))) {
        closeStats();
        return true;
      }
      return false;
    }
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
        : speak(revealed ? "answer" : "question",
                DICTATION_SLOW_RATE),
      scope_prev: () => cycleScope(-1),
      scope_next: () => cycleScope(1),
      mistakes: () => click("mistakes-practice"),
      starred: () => click("starred-practice"),
      learn: () => click("learn-mode"),
      choice: () => click("mc-mode"),
      exam: () => click("exam-mode"),
      match: () => click("match-mode"),
      today: () => startToday(),
      stats: () => openStats(),
      search: () => {
        $("search").focus();
        if (currentAssessmentLock().locked) {
          showExamLockResults();
        }
      },
      theme: () => click("theme"),
      language: () => click("lang"),
      undo: () => undoGrade(),
      new_card: () => click("add"),
    };
    if (actions[action]) { actions[action](); return true; }
    return false;
  }
  /* v3.8.3 sheet drag-dismiss: grab the grabber/header (or
     pull the card down from its scroll top) and the sheet
     follows the finger 1:1 while the scrim + blur fade with
     it; release decides close vs spring-back from distance
     and finger velocity (sheetDragRelease), and the spring
     inherits that velocity.  Interactive children never
     start a drag, a scrolled card scrolls first (overscroll
     containment keeps the page behind still), and closing
     goes through the Esc dispatch — topmost close — so
     inert/focus return, the assessment lock and per-sheet
     cleanup (confirm cancel, pending backup) are identical
     however the sheet leaves.  Transform + scrim only. */
  function kbPx() {
    const raw = getComputedStyle(document.documentElement)
      .getPropertyValue("--kb");
    const value = parseFloat(raw);
    return Number.isFinite(value) && value > 0 ? value : 0;
  }
  function paintSheetDrag(state) {
    // v3.10.384: half-pixel quantised like the card swipe —
    // 120Hz pointermove / spring frames wrote the transform
    // even for sub-pixel repeats the compositor cannot show,
    // and each write re-rasters the sheet over its blurred
    // scrim.  Scrim was already quantised (sheetScrimFactor).
    const paintX = Math.round(state.x * 2) / 2;
    if (state.lastPaintX !== paintX) {
      state.lastPaintX = paintX;
      // Keep the keyboard lift: open sheets translate up by
      // --kb, so painting plain paintX dropped the sheet by
      // the keyboard height the first drag frame.
      state.card.style.transform =
        "translate3d(0,calc(" + paintX.toFixed(1) +
        "px - var(--kb,0px)),0)";
    }
    const scrim = sheetScrimFactor(state.x, state.height);
    if (state.lastScrim !== scrim) {
      state.lastScrim = scrim;
      state.sheet.style.setProperty("--sheet-scrim",
        String(scrim));
    }
  }
  function finishSheetDragClose(state) {
    const sheet = state.sheet;
    sheetDragState = null;
    dispatchShortcut("close");
    if (!sheet.hidden && !sheet.classList.contains("closing")) {
      // A sheet opened above mid-spring took the close
      // instead: this one is still open, so un-travel it
      // rather than leaving it parked off-screen.
      clearSheetDragStyles(sheet);
      return;
    }
    // Inline travel stays through the fade-out; clear it
    // once the sheet is actually gone (or if a reopen beat
    // us to it, showSheet already cleared and this no-ops
    // unless the sheet is hidden/closing again).
    setTimeout(() => {
      if (sheet.hidden || sheet.classList.contains("closing")) {
        if (!sheetDragState || sheetDragState.sheet !== sheet) {
          clearSheetDragStyles(sheet);
        }
      }
    }, 320);
  }
  function springSheetDrag(state, close, velocityY,
                           swallowClick = true) {
    state.phase = close ? "closing" : "settling";
    state.sheet.classList.remove("sheet-dragging");
    state.sheet.classList.add("sheet-settling");
    if (swallowClick) {
      sheetDragClickSwallow = { id: state.sheet.id,
        until: Date.now() + 400 };
    }
    if (prefersReducedMotion()) {
      if (close) finishSheetDragClose(state);
      else { sheetDragState = null;
             clearSheetDragStyles(state.sheet); }
      return;
    }
    const target = close ? state.height + 48 + kbPx() : 0;
    let sim = { x: state.x,
      v: Math.max(-2400, Math.min(2400, velocityY * 1000)) };
    let last = performance.now();
    const frame = (now) => {
      if (sheetDragState !== state) return;  // cancelled
      sim = sheetSpringStep(sim, target, now - last,
        close ? { stiffness: 300, dampingRatio: 1 }
              : { stiffness: 210, dampingRatio: 0.72 });
      last = now;
      state.x = sim.x;
      paintSheetDrag(state);
      // The close spring's tail travels off-screen: finish
      // (and return focus) once the card is fully below the
      // edge instead of waiting out the last invisible px.
      if (close && sim.x >= state.height + 16 + kbPx()) {
        sim.done = true;
      }
      if (!sim.done) {
        state.raf = requestAnimationFrame(frame);
        return;
      }
      state.raf = null;
      if (close) finishSheetDragClose(state);
      else { sheetDragState = null;
             clearSheetDragStyles(state.sheet); }
    };
    state.raf = requestAnimationFrame(frame);
  }
  function installSheetDrag() {
    document.querySelectorAll('[id$="-sheet"], #sheet')
      .forEach((sheet) => {
      const card = sheet.querySelector(".sheet-card");
      if (!card) return;
      sheet.addEventListener("pointerdown", (e) => {
        if (sheet.hidden ||
            sheet.classList.contains("closing") || card.inert) {
          return;
        }
        // Re-grabbing a sheet that is springing back home
        // catches it mid-flight; one already closing (or a
        // second finger) is left alone.
        // v3.9.1: catch the entrance transform too — grabbing
        // mid-rise starts from where the card is, no jump.
        let baseOffset = Math.max(0, transformTranslateY(
          getComputedStyle(card).transform) + kbPx());
        if (sheetDragState) {
          // v3.10.418: a second finger on the same sheet
          // cancels the drag (springs home, never closes) —
          // before, lifting the first finger could dismiss
          // the sheet mid-pinch.  Same rule as card swipe.
          if (sheetDragState.sheet === sheet &&
              (sheetDragState.phase === "pending" ||
               sheetDragState.phase === "dragging") &&
              (e.pointerId !== sheetDragState.pointerId ||
               !primaryGesturePointer(e))) {
            // Second finger, or a chorded button on the same
            // pointer: cancel home, never close (v3.10.454).
            const st = sheetDragState;
            if (st.phase === "dragging" || st.baseOffset) {
              springSheetDrag(st, false, 0, true);
            } else sheetDragState = null;
            return;
          }
          // v3.10.454: a non-primary finger / right button
          // alone never starts or re-grabs the sheet.
          if (!primaryGesturePointer(e)) return;
          if (sheetDragState.sheet !== sheet ||
              sheetDragState.phase !== "settling") return;
          baseOffset = sheetDragState.x;
          if (sheetDragState.raf) {
            cancelAnimationFrame(sheetDragState.raf);
          }
          sheetDragState = null;
        }
        if (!primaryGesturePointer(e)) return;
        if (e.target === sheet) return;  // backdrop tap closes
        if (e.target.closest(
              "button,input,textarea,select,a[href],label," +
              '[contenteditable="true"],[role="switch"],' +
              '[role="slider"]')) return;
        const rect = card.getBoundingClientRect();
        let scrolled = card.scrollTop;
        for (let el = e.target; el && el !== card;
             el = el.parentElement) {
          if (el.scrollTop > 0) { scrolled = el.scrollTop; break; }
        }
        sheetDragState = {
          sheet, card, phase: "pending",
          pointerId: e.pointerId,
          startX: e.clientX, startY: e.clientY,
          baseOffset, x: baseOffset,
          height: rect.height,
          scrollTop: scrolled,
          fromHandle: !!e.target.closest(
              ".sheet-grabber,.deck-sheet-head") ||
            e.clientY - rect.top <= 76,
          samples: [{ y: e.clientY, t: e.timeStamp }],
          raf: null,
        };
      });
      sheet.addEventListener("pointermove", (e) => {
        const state = sheetDragState;
        if (!state || state.sheet !== sheet ||
            e.pointerId !== state.pointerId) return;
        if ((state.phase === "pending" ||
             state.phase === "dragging") &&
            !gesturePointerHeld(e)) {
          // Chord / missed release: spring home, never close.
          if (state.phase === "dragging" || state.baseOffset) {
            springSheetDrag(state, false, 0, true);
          } else sheetDragState = null;
          return;
        }
        if (state.phase === "pending") {
          const intent = sheetDragIntent({
            dx: e.clientX - state.startX,
            dy: e.clientY - state.startY,
            scrollTop: state.scrollTop,
            fromHandle: state.fromHandle });
          if (intent === null) return;
          if (intent === "scroll") {
            // Card scrolls, sheet stays — unless this press
            // caught a settling sheet, which springs home.
            if (state.baseOffset) {
              springSheetDrag(state, false, 0, false);
            } else sheetDragState = null;
            return;
          }
          state.phase = "dragging";
          // v3.10.384: anchor at the intent point.  Painting
          // baseOffset + total dy jumped the sheet ~7px the
          // frame the drag locked (the 6px intent slop landed
          // at once); anchored, it follows from where it is
          // and simply lags the finger by the slop, iOS-style.
          // Re-grabbing a settling/entrance sheet anchors at
          // its caught offset, so that path never jumps either.
          state.grabY = e.clientY;
          state.grabOffset = state.x;
          sheet.classList.remove("sheet-settling");
          sheet.classList.add("sheet-dragging");
          try { sheet.setPointerCapture(e.pointerId); }
          catch (err) { /* capture is best-effort */ }
          // Pulling the sheet away dismisses the keyboard too.
          const ae = document.activeElement;
          if (ae && sheet.contains(ae) &&
              (ae.tagName === "INPUT" ||
               ae.tagName === "TEXTAREA")) ae.blur();
        }
        if (state.phase !== "dragging") return;
        state.x = sheetDragOffset(state.grabOffset +
          e.clientY - state.grabY);
        paintSheetDrag(state);
        state.samples.push({ y: e.clientY, t: e.timeStamp });
        while (state.samples.length > 2 &&
               e.timeStamp - state.samples[0].t > 120) {
          state.samples.shift();
        }
      });
      const endDrag = (e, cancelled) => {
        const state = sheetDragState;
        if (!state || state.sheet !== sheet ||
            e.pointerId !== state.pointerId) return;
        if (state.phase === "pending") {
          if (state.baseOffset) {
            springSheetDrag(state, false, 0, !cancelled);
          } else sheetDragState = null;  // plain tap
          return;
        }
        if (state.phase !== "dragging") return;
        const velocityY = cancelled ? 0 : gestureVelocity(
          state.samples.map((sample) =>
            ({ pos: sample.y, at: sample.t })),
          e.timeStamp, e.clientY);
        // Keyboard dismissal mid-drag can resize the card;
        // the close travel must clear its current height.
        state.height = card.getBoundingClientRect().height;
        const release = cancelled ? { close: false }
          : sheetDragRelease({ offset: state.x, velocityY,
              cardHeight: state.height });
        springSheetDrag(state, release.close,
          cancelled ? 0 : velocityY, !cancelled);
      };
      sheet.addEventListener("pointerup",
        (e) => endDrag(e, false));
      sheet.addEventListener("pointercancel",
        (e) => endDrag(e, true));
      // v3.10.454: capture lost without a cancel strands
      // the sheet mid-travel; treat it as a cancel (after
      // a normal pointerup the phase is settling/closing
      // and endDrag no-ops).
      sheet.addEventListener("lostpointercapture",
        (e) => endDrag(e, true));
    });
    window.addEventListener("blur", () => {
      const state = sheetDragState;
      if (!state || (state.phase !== "pending" &&
                     state.phase !== "dragging")) return;
      if (state.phase === "dragging" || state.baseOffset) {
        springSheetDrag(state, false, 0, false);
      } else sheetDragState = null;
    });
    // The click trailing a captured drag lands on the sheet
    // itself and would read as a backdrop tap (closing a
    // sheet that just sprang back): swallow exactly that one.
    document.addEventListener("click", (e) => {
      const swallow = sheetDragClickSwallow;
      if (!swallow) return;
      sheetDragClickSwallow = null;
      if (Date.now() > swallow.until) return;
      const host = e.target.closest
        ? e.target.closest('[id$="-sheet"], #sheet') : null;
      if (host && host.id === swallow.id) {
        e.preventDefault();
        e.stopPropagation();
      }
    }, true);
  }
  installSheetDrag();
  /* v3.10.384 edge-swipe-back + sticky-head scroll state.
     Full pages follow a left-edge drag (shadow + rounded
     leading corners while travelling), release decides
     close vs spring-back from distance/velocity, and the
     close runs the page's own close* cleanup so timers,
     best-score recording and body scroll lock are identical
     however the page leaves.  Starting on a control never
     drags (the back pill lives in the edge zone), vertical
     intent cancels to scroll, and the trailing click after
     a drag is swallowed.  In a browser tab Safari may claim
     the edge for its own back gesture first — that lands on
     the same overlay-history close, so either path pops. */
  let edgeDragState = null;
  let edgeClickSwallow = null;
  function installEdgeBack() {
    const pages = [["stats-page", closeStats],
                   ["match-page", closeMatch],
                   ["blocks-page", closeBlocks],
                   ["sprint-page", closeSprint]];
    for (const [id, close] of pages) {
      const page = $(id);
      if (!page) continue;
      page.addEventListener("pointerdown", (e) => {
        // v3.10.418: a second finger cancels the edge drag
        // (springs home, never pops the page mid-pinch),
        // and a page already animating closed cannot be
        // re-grabbed into a double close.
        if (edgeDragState && edgeDragState.page === page &&
            (e.pointerId !== edgeDragState.pointerId ||
             !primaryGesturePointer(e))) {
          // Second finger, or a chorded button on the same
          // pointer: spring home, never pop (v3.10.454).
          const st = edgeDragState;
          edgeDragState = null;
          if (st.phase === "dragging") {
            edgeClickSwallow = { id, until: Date.now() + 400 };
            page.classList.remove("edge-dragging");
            springEdgeBack(page, st.x);
          } else if (st.base) springEdgeBack(page, st.base);
          return;
        }
        // Edge zone is the page's own left edge (the column
        // is centred on tablets, so viewport x is wrong).
        if (edgeDragState || page.hidden ||
            !primaryGesturePointer(e) ||
            page.dataset.edgeClosing ||
            e.clientX - page.getBoundingClientRect().left >
              EDGE_BACK_ZONE_PX) {
          return;
        }
        if (e.target.closest &&
            e.target.closest("button,input,textarea,select," +
              'a[href],label,[contenteditable="true"]')) return;
        // Re-grabbing mid spring-back catches it in flight.
        let base = 0;
        if (page.dataset.edgeSpringing) {
          base = Math.max(0, transformTranslateX(
            getComputedStyle(page).transform));
          page.getAnimations().forEach((a) => a.cancel());
          delete page.dataset.edgeSpringing;
          // Cancelling the spring drops its transform; pin
          // the caught offset inline so it does not snap.
          page.style.transform =
            "translate3d(" + base + "px,0,0)";
        }
        edgeDragState = { page, close, phase: "pending",
          pointerId: e.pointerId, startX: e.clientX,
          startY: e.clientY, base, x: base,
          samples: [{ pos: e.clientX, at: e.timeStamp }] };
      });
      page.addEventListener("pointermove", (e) => {
        const state = edgeDragState;
        if (!state || state.page !== page ||
            e.pointerId !== state.pointerId) return;
        if (!gesturePointerHeld(e)) {
          // Chord / missed release: spring home, never pop.
          edgeDragState = null;
          if (state.phase === "dragging") {
            edgeClickSwallow = { id, until: Date.now() + 400 };
            page.classList.remove("edge-dragging");
            springEdgeBack(page, state.x);
          } else if (state.base) {
            springEdgeBack(page, state.base);
          }
          return;
        }
        const dx = e.clientX - state.startX;
        const dy = e.clientY - state.startY;
        if (state.phase === "pending") {
          if (Math.abs(dy) > 12 &&
              Math.abs(dy) > Math.abs(dx) * 1.2) {
            edgeDragState = null;  // vertical scroll owns it
            return;
          }
          if (dx <= EDGE_BACK_SLOP_PX ||
              dx <= Math.abs(dy) * 1.2) return;
          state.phase = "dragging";
          state.grabX = e.clientX;
          state.grabOffset = state.base;
          // Entrance rise would override the inline follow.
          page.getAnimations().forEach((a) => a.cancel());
          page.classList.add("edge-dragging");
          try { page.setPointerCapture(e.pointerId); }
          catch (err) { /* capture is best-effort */ }
        }
        state.x = Math.max(0, state.grabOffset +
          edgeBackOffset(e.clientX - state.grabX +
            EDGE_BACK_SLOP_PX));
        page.style.transform =
          "translate3d(" + state.x.toFixed(1) + "px,0,0)";
        state.samples.push({ pos: e.clientX, at: e.timeStamp });
        while (state.samples.length > 2 &&
               e.timeStamp - state.samples[0].at > 140) {
          state.samples.shift();
        }
      });
      const endEdge = (e, cancelled) => {
        const state = edgeDragState;
        if (!state || state.page !== page ||
            e.pointerId !== state.pointerId) return;
        edgeDragState = null;
        if (state.phase !== "dragging") {
          if (state.base) springEdgeBack(page, state.base);
          return;
        }
        edgeClickSwallow = { id, until: Date.now() + 400 };
        const velocityX = cancelled ? 0 : gestureVelocity(
          state.samples, e.timeStamp, e.clientX);
        const release = cancelled ? { close: false }
          : edgeBackRelease({ offset: state.x, velocityX,
              width: page.clientWidth });
        page.classList.remove("edge-dragging");
        if (prefersReducedMotion() ||
            typeof page.animate !== "function") {
          page.style.transform = "";
          if (release.close) {
            pageExitSuppress.add(id);
            state.close();
          }
          return;
        }
        if (release.close) {
          const travel = Math.max(page.clientWidth + 24,
            state.x + 40);
          page.dataset.edgeClosing = "1";
          const anim = page.animate([
            { transform: "translate3d(" + state.x + "px,0,0)",
              opacity: 1 },
            { transform: "translate3d(" + travel + "px,0,0)",
              opacity: 0.96 },
          ], { duration: 260,
               easing: "cubic-bezier(.4,0,1,1)",
               fill: "forwards" });
          anim.onfinish = () => {
            anim.cancel();
            delete page.dataset.edgeClosing;
            page.style.transform = "";
            pageExitSuppress.add(id);
            state.close();
          };
        } else {
          springEdgeBack(page, state.x);
        }
      };
      page.addEventListener("pointerup",
        (e) => endEdge(e, false));
      page.addEventListener("pointercancel",
        (e) => endEdge(e, true));
      // v3.10.454: capture lost without a cancel strands
      // the page mid-travel; treat it as a cancel (after
      // a normal pointerup the state is already null).
      page.addEventListener("lostpointercapture",
        (e) => endEdge(e, true));
    }
    window.addEventListener("blur", () => {
      const state = edgeDragState;
      if (!state) return;
      edgeDragState = null;
      if (state.phase === "dragging") {
        state.page.classList.remove("edge-dragging");
        springEdgeBack(state.page, state.x);
      } else if (state.base) {
        springEdgeBack(state.page, state.base);
      }
    });
    document.addEventListener("click", (e) => {
      const swallow = edgeClickSwallow;
      if (!swallow) return;
      edgeClickSwallow = null;
      if (Date.now() > swallow.until) return;
      const host = e.target.closest
        ? e.target.closest("#stats-page,#match-page," +
            "#blocks-page,#sprint-page") : null;
      if (host && host.id === swallow.id) {
        e.preventDefault();
        e.stopPropagation();
      }
    }, true);
  }
  function springEdgeBack(page, fromX) {
    if (prefersReducedMotion() ||
        typeof page.animate !== "function" || fromX <= 0) {
      page.style.transform = "";
      return;
    }
    page.dataset.edgeSpringing = "1";
    const anim = page.animate([
      { transform: "translate3d(" + fromX + "px,0,0)" },
      { transform: "translate3d(0,0,0)" },
    ], { duration: 380, easing: "cubic-bezier(.32,.72,0,1)" });
    anim.onfinish = anim.oncancel = () => {
      delete page.dataset.edgeSpringing;
      if (!edgeDragState || edgeDragState.page !== page) {
        page.style.transform = "";
      }
    };
  }
  installEdgeBack();
  // Sticky heads gain their material only once content is
  // actually scrolling under them (iOS scroll-edge effect);
  // at rest the sheet/page background shows through clean.
  document.querySelectorAll(
    ".sheet-card,#stats-page,#match-page,#blocks-page," +
    "#sprint-page").forEach((el) => {
    el.addEventListener("scroll", () => {
      const scrolled = el.scrollTop > 4;
      if (el._headScrolled !== scrolled) {
        el._headScrolled = scrolled;
        el.classList.toggle("head-scrolled", scrolled);
      }
    }, { passive: true });
  });
  document.addEventListener("keydown", (e) => {
    // IME composition owns the keyboard entirely (Esc cancels
    // the composition, letters build it) — never a shortcut.
    if (imeKey(e)) return;
    const el = e.target;
    const typing = !!el && (el.tagName === "INPUT" ||
      el.tagName === "TEXTAREA" || el.tagName === "SELECT" ||
      el.isContentEditable);
    const action = shortcutAction(e.key, {
      ctrl: e.ctrlKey, meta: e.metaKey, shift: e.shiftKey,
      alt: e.altKey, typing,
      optionsVisible: !$("mc-options").hidden && !!mcCurrent });
    if (!action) return;
    // One press, one action: a held key must not grade, skip
    // or toggle repeatedly.  Still swallow the repeat so a
    // held Space/arrow cannot scroll the page either.
    if (e.repeat) { e.preventDefault(); return; }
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
    setHidden(bar, !offline);
    if (offline) setText(bar, t("offlineNow"));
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
    if (e.key === ASSESSMENT_KEY ||
        (e.key && e.key.startsWith(ASSESSMENT_KEY + "."))) {
      remoteAssessmentLock = readRemoteAssessmentLock();
      refreshExamLock();
      if (remoteAssessmentLock) {
        // Purge answer surfaces the other tab just locked.
        if (!$("browser-sheet").hidden) renderBrowser();
        if (!$("quizlet-sheet").hidden) refreshQuizletPreview();
      }
      return;
    }
    if (e.key !== KEY || e.newValue == null) return;
    if (e.newValue === lastSavedJson) return;
    let healed = null;
    try { healed = healState(JSON.parse(e.newValue)); }
    catch (err) { return; }  // damaged write: keep local state
    if (!healed) return;
    if (healed.healDropped > 0) {
      // v3.10.439: quarantine the synced original before
      // adopting it — this path never did, so the next save
      // overwrote the only copy of the dropped entries
      // while the toast claimed it was quarantined.  A
      // failed quarantine holds the text and pauses saves.
      const attempt = attemptPartialQuarantine(
        localStorage, KEY, e.newValue);
      if (attempt.ok) {
        toast(t("healDropped", { n: healed.healDropped }));
      } else {
        corruptHeld.set(attempt.held.key, attempt.held);
        syncRecoveryEntry();
        showRecoveryNotice("corrupt-held");
      }
    }
    const wasAssessment = currentAssessmentLock().locked;
    const wasFolderPractice = !!folderPractice;
    // v3.10.16: pending = local state differs from the
    // last-saved base (covers quota-failed writes whose
    // scheduler already fired), and that base drives the
    // three-way settings/deck/stats merge.
    if (!folderPractice && state.decks &&
        state.decks[state.activeDeck]) {
      state.decks[state.activeDeck].cards = state.cards;
    }
    const hadPendingWrite = persistScheduler.pending ||
      !!chromeSaveTimer ||
      (lastSavedJson !== null &&
       serializeState(state) !== lastSavedJson);
    // v3.10.384: the three-way merge base (parse+heal of the
    // whole saved state) is only needed with a pending local
    // write; the common sync path paid it every time.
    let base = null;
    if (hadPendingWrite && lastSavedJson) {
      // Parse+heal of the whole saved state (~113ms at
      // 20,000 cards) memoised on its JSON: repeated syncs
      // against the same base reuse it.  mergePending-
      // Progress only reads base, never mutates it.
      if (baseHealCache && baseHealCache.json === lastSavedJson) {
        base = baseHealCache.base;
      } else {
        try {
          base = healState(JSON.parse(lastSavedJson));
          baseHealCache = { json: lastSavedJson, base };
        } catch (err) { base = null; }
      }
    }
    state = hadPendingWrite
      ? mergePendingProgress(state, healed, base) : healed;
    folderPractice = null;
    if (chromeSaveTimer) {  // adopted state supersedes it
      clearTimeout(chromeSaveTimer);
      chromeSaveTimer = null;
    }
    // A coalesced write of the stale local state must never
    // land after adopting the other tab's newer state.
    persistScheduler.cancel();
    sessionScheduler.cancel();
    if (hadPendingWrite) save();  // persist the merged progress
    queueIdsCache = null;
    lastDashCounts = null;
    lastScopeCounts = null;
    lastCardHtmlKey = null;
    deckListMemo = null;
    examAvailable = null;
    bumpSession();  // undo/pending MC belonged to the old state
    applyTheme();
    // v3.10.468: an open More sheet kept the old check ring
    // when the other tab picked a theme (focus is preserved
    // by renderThemePicker itself).
    renderThemePicker();
    // v3.10.13: refresh visible list sheets immediately and
    // rebind form-sheet snapshots to the adopted state, so a
    // save cannot write into a detached card/deck or overwrite
    // the other tab's newer edit with a stale snapshot.
    if (!$("browser-sheet").hidden) renderBrowser();
    if (!$("folder-sheet").hidden) renderFolders();
    // v3.10.16: deck rows capture index/deck objects —
    // re-render so a tap cannot switch to the wrong deck.
    if (!$("deck-sheet").hidden) renderDecks(true);
    // Same stale-index hazard in the open command palette:
    // rebuild its catalog against the adopted state.
    if (!$("palette-sheet").hidden &&
        !$("palette-sheet").classList.contains("closing"))
      refreshPaletteCatalog();
    // v3.10.495: the other open surfaces stay current too.
    // render() defers while a sheet is open, so an open
    // mode sheet kept stale scope counts/active chip, the
    // stats page kept stale numbers, More kept a stale
    // haptics switch (tapping it flipped against what it
    // showed), and share/exam sheets described the deck
    // as it was before the other tab's edit.
    if (!$("mode-sheet").hidden) refreshModeSheet();
    if (!$("stats-page").hidden) renderStats();
    refreshHapticsRow();
    if (!$("share-sheet").hidden) refreshShareSheet();
    if (!$("exam-sheet").hidden) refreshExamHint();
    if (editingCard) {
      // v3.10.16: rebind when possible; when the card was
      // renamed/deleted remotely, keep the form (and the
      // user's input) — save resolves by base id and
      // reports instead of silently discarding.
      const fresh = state.cards.find(
        (c) => cardId(c) === cardId(editingCard));
      if (fresh) editingCard = fresh;
    }
    if (coverEditing &&
        !state.decks.some((d) => d.id === coverEditing.deckId)) {
      coverEditing = null;
      if (!$("cover-sheet").hidden) hideSheet("cover-sheet");
    }
    // v3.10.384: no pending write — the adopted state is
    // exactly what the other tab saved, so its JSON is the
    // already-saved mark; re-serialising 20,000 cards to
    // rediscover that was pure sync cost.  (If healing
    // normalised anything, the next save writes the healed
    // form once and both tabs converge.)  With a pending
    // write the scheduled save owns lastSavedJson — it must
    // not be overwritten with the unmerged remote state.
    if (!hadPendingWrite) lastSavedJson = e.newValue;
    // The other tab may have switched decks or deleted/edited
    // cards: a queue that no longer belongs to the active deck
    // must not keep grading cards this deck no longer has.
    // Rebuild from scratch via start() — which also ends any
    // exam/test/typed session and clears its timer — and say
    // so when an assessment was cut short.  A finished screen
    // whose retry queue went stale rebuilds the same way, and
    // an empty queue over a now-non-empty scope refills.
    const syncById = new Map();
    const staleQueue = wasFolderPractice ||
      !queueBelongsToCards(queue, state.cards, syncById);
    if (staleQueue || (!queue.length && practiceCards().length)) {
      // v3.10.2: game pages close IMMEDIATELY — their cards
      // may be deleted/edited in the other tab, and playing
      // on would grade old answers.  Only restarting the
      // queue and toasting defer while a sheet is open
      // (v3.10.1), and the token supersedes: a newer sync
      // or a mode switch bumps the session and this rebuild
      // must not restart over that newer session.
      if (!$("match-page").hidden) closeMatch();
      if (!$("blocks-page").hidden) closeBlocks();
      if (!$("sprint-page").hidden) closeSprint();
      const rebuildToken = sessionToken;
      const rebuildStale = () => {
        if (rebuildToken !== sessionToken) return;
        start();
        toast(t(wasAssessment ? "storageExamEnded"
                              : "storageSynced"));
      };
      if (anySheetOpen()) {
        afterFeedbackPause(0, anySheetOpen, rebuildStale);
      } else {
        rebuildStale();
      }
      return;
    }
    // Queue still belongs: refresh card objects in place so
    // edits from the other tab (tags/hint) show immediately,
    // keep position, and clamp the session counters.
    const byId = syncById;
    queue = queue.map((c) => byId.get(cardId(c)) || c);
    const counts = clampSessionCounts(reviewed, correct,
                                      queue.length);
    reviewed = counts.reviewed;
    correct = counts.correct;
    // v3.9.8: bumpSession() above cancelled any pending
    // feedback commit; settle/reset its flags here or the
    // answered question / busy input deadlocks the screen.
    // v3.9.9: settling defers while an overlay is open —
    // advancing/finishing underneath a sheet would steal
    // focus, speak, or open the test report below it (the
    // D rule, applied to sync).  The answered/busy flags
    // stay set meanwhile, so nothing can be answered twice
    // behind the sheet; a mode switch or a newer sync bumps
    // the session token and supersedes this settle (both
    // reset the flags themselves).
    const settleToken = sessionToken;
    const settleSync = () => {
      if (settleToken !== sessionToken) return;
      // v3.10.0: refresh the sessions' own card copies
      // first (typed/test), so settling, prompts, expected
      // answers and speech all use the synced edits.
      if (typed && typed.refreshCards) typed.refreshCards(byId);
      if (test && test.refreshCards) test.refreshCards(byId);
      if (learn && learn.refreshCards) {
        learn.refreshCards(byId);
        // Rebuild the on-screen question from refreshed
        // cards (unless already answered — settle resets it).
        if (!mcAnswered && !learn.done) {
          learnQuestion = learn.question() || learnQuestion;
          queue = [learn.current]; index = 0;
        }
      }
      // v3.10.0 busy同真: process EVERY pending flag in
      // one pass.  The old early returns meant typed+test
      // busy together settled only the first and left the
      // other busy flag disabling the input forever.
      let settled = false, rendered = false;
      for (const action of storageSyncPendingActions(
          { mcAnswered, typedBusy, testBusy })) {
        if (action === "reset-choice") {
          mcCurrent = null; mcAnswered = false;
          mcAnsweredIndex = null; mcFeedback = "";
          settled = true;
        } else if (action === "advance-typed") {
          typedBusy = false;
          typedFeedback = ""; typedFeedbackKind = "";
          $("typed-input").value = "";
          if (!typed || typed.done) {
            finishTyped(); rendered = true;
          } else {
            queue = [byId.get(cardId(typed.current)) ||
                     typed.current];
            index = 0; revealed = false; hintShown = false;
            // v3.9.9: refresh focus/speech exactly like a
            // normal typed advance, or Spell/Dictation lands
            // on a silent question with no keyboard.
            render(); rendered = true;
            $("typed-input").focus();
            if (practiceKind === "spell") speakRaw(typed.expected);
            if (practiceKind === "dictation") speakDictation();
          }
          settled = true;
        } else if (action === "advance-test") {
          testBusy = false;
          testFeedback = ""; testFeedbackKind = "";
          if (!test || test.done) {
            finishTest();
          } else {
            showTestItem();
          }
          rendered = true;
          settled = true;
        }
      }
      if (!rendered) render();
      toast(t("storageSynced"));
    };
    if (anySheetOpen()) {
      afterFeedbackPause(0, anySheetOpen, settleSync);
    } else {
      settleSync();
    }
  });
  if ("serviceWorker" in navigator &&
      location.protocol.startsWith("http")) {
    let hadController = !!navigator.serviceWorker.controller;
    // v3.10.415: waiting + installed + controllerchange can
    // all fire for one update — say it once, with a button
    // that actually reloads (reopening a resumed PWA often
    // just brings the old page back).  Reloading is the
    // user's tap, never forced mid-card.
    let updateTold = false;
    const tellUpdate = () => {
      if (updateTold) return;
      updateTold = true;
      toast(t("updateReady"), t("updateNow"),
            () => location.reload());
    };
    navigator.serviceWorker.addEventListener(
      "controllerchange", () => {
        // First install also fires this; only a takeover of an
        // existing controller means a new version is ready.
        if (hadController) tellUpdate();
        hadController = true;
      });
    navigator.serviceWorker.register("sw.js").then((reg) => {
      if (reg.waiting && navigator.serviceWorker.controller) {
        tellUpdate();
      }
      reg.addEventListener("updatefound", () => {
        const worker = reg.installing;
        if (!worker) return;
        worker.addEventListener("statechange", () => {
          if (worker.state === "installed" &&
              navigator.serviceWorker.controller) {
            tellUpdate();
          } else if (worker.state === "activated" &&
                     !hadController) {
            // First install: clients.claim() may already have
            // set a controller, so gate on hadController (the
            // state at register time), not the live value —
            // the old check could never fire.
            toast(t("offlineReady"));
          }
        });
      });
      // v3.10.415: check for a new version when the app
      // returns to the front or the network returns
      // (throttled by updateCheckDue), so a PWA resumed
      // from memory for days still learns about updates.
      let lastCheck = Date.now();
      const maybeCheck = () => {
        if (!updateCheckDue(lastCheck, Date.now(),
                            navigator.onLine)) return;
        lastCheck = Date.now();
        reg.update().catch(() => {});
      };
      document.addEventListener("visibilitychange", () => {
        if (document.visibilityState === "visible") maybeCheck();
      });
      window.addEventListener("online", maybeCheck);
    }).catch(() => {});
  }
  try {
    if (!restoreSession()) start();
  } catch (e) {
    // A damaged session/render must not white-screen the app:
    // fall back to a fresh queue and explain, data untouched.
    try { start(); } catch (ignored) { /* banner below */ }
    showRecoveryNotice(recoveryNoticeKind({ runtimeError: true }));
  }
  // First-screen timing (head mark -> first render done) for
  // on-device checks; dataset only, nothing user-facing.
  try {
    performance.mark("cardmark:first-render");
    const boot = performance.measure("cardmark:boot",
      "cardmark:head", "cardmark:first-render");
    document.documentElement.dataset.bootMs =
      String(Math.round(boot.duration));
  } catch (e) { /* marks unsupported: boot is unaffected */ }
  if (stateRecovered) {
    showRecoveryNotice(corruptHeld.size ? "corrupt-held"
      : recoveryNoticeKind({ stateRecovered: true }));
  } else if (partialHealDropped > 0) {
    toast(t("healDropped", { n: partialHealDropped }));
  }
}

/* v3.10.7: track visualViewport so sheet height caps
   (--vvh) shrink with the software keyboard instead of
   sliding under it.  Transform/opacity unaffected.
   v3.10.8: passive listeners + rAF throttle + height
   dedupe, so keyboard/scroll bursts coalesce into one
   --vvh write per frame and no-ops write nothing. */
(function trackVisualViewport() {
  const vv = typeof window !== "undefined" && window.visualViewport;
  if (!vv) return;
  let last = -1, queued = false, kbTimer = 0;
  const apply = () => {
    queued = false;
    const h = Math.round(vv.height);
    if (h === last) return;
    last = h;
    document.documentElement.style.setProperty("--vvh", h + "px");
    // v3.10.112: --vvh only capped sheet height; the card
    // bottom stayed at the layout-viewport bottom, so on
    // iOS (visual viewport shrinks, layout does not) most
    // of the sheet sat under the keyboard (measured: 156px
    // of a 500px card visible above a 500px keyboard top).
    // --kb is the keyboard overlap; shown sheets translate
    // up by it.  Where the layout viewport itself resizes
    // (Android Chrome) innerHeight shrinks with vv.height,
    // so kb stays ~0 and nothing double-shifts.  The 80px
    // floor ignores URL-bar chrome resizes.
    const raw = Math.round(window.innerHeight - h);
    const kb = raw > 80
      ? Math.min(raw, Math.round(window.innerHeight * 0.6))
      : 0;
    document.documentElement.style.setProperty(
      "--kb", kb + "px");
    if (kb > 0) {
      clearTimeout(kbTimer);
      document.body.classList.add("kb-open");
    } else if (document.body.classList.contains("kb-open")) {
      // Keep the 320ms keyboard-shift duration for the
      // return trip too, then restore the 460ms open.
      clearTimeout(kbTimer);
      kbTimer = setTimeout(() =>
        document.body.classList.remove("kb-open"), 340);
    }
  };
  const schedule = () => {
    if (queued) return;
    queued = true;
    if (typeof requestAnimationFrame === "function") {
      requestAnimationFrame(apply);
    } else apply();
  };
  vv.addEventListener("resize", schedule, { passive: true });
  vv.addEventListener("scroll", schedule, { passive: true });
  apply();
})();
