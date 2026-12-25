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

if (typeof module !== "undefined" && module.exports) {
  module.exports = { SAMPLE_DECK, parseDeck, cardId, sm2Update, isDue,
                     searchCards, filterCards, formatDeck, streakDays, hintFor };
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
      done: "練習完成！", again: "再練一次", hint: "點卡片翻面 · 左右滑評分",
      required: "題目和答案都要填", storage: "儲存空間約 {mb} MB（照片多時請留意）",
      sample: "範例", themeLight: "☀ 淺色", themeNight: "☾ 夜晚",
      hint: "💡 提示", next: "下一題 →", album: "選圖", camera: "拍照" },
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
      hint: "Tap card to flip · swipe to grade",
      required: "Fill in both fields",
      storage: "Storage ≈ {mb} MB (watch photo cards)", sample: "Sample",
      themeLight: "☀ Light", themeNight: "☾ Night",
      hint: "💡 Hint", next: "Next →", album: "Album", camera: "Camera" },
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
  if (!state || !Array.isArray(state.cards)) {
    state = { cards: parseDeck(SAMPLE_DECK), stats: {}, daily: {},
              lang: "zh", mode: "all", shuffle: false, theme: "light" };
  }
  if (state.theme !== "night") state.theme = "light";
  function applyTheme() {
    document.documentElement.dataset.theme = state.theme;
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.content = state.theme === "night" ? "#0b0b0f" : "#ffffff";
  }
  applyTheme();
  let queue = [], index = 0, revealed = false, reviewed = 0, correct = 0;
  let hintShown = false;
  let pendingPhoto = null;

  const t = (k, vars) => {
    let s = (STR[state.lang] || STR.zh)[k] || k;
    for (const [name, v] of Object.entries(vars || {})) {
      s = s.replace("{" + name + "}", v);
    }
    return s;
  };
  function save() {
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
  function start(jumpTo) {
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
    save();
  }
  function grade(g) {
    const card = current();
    if (!card || !revealed) return;
    const id = cardId(card);
    const rec = state.stats[id] || (state.stats[id] = {});
    if (rec.favorite) { /* keep star across reviews */ }
    sm2Update(rec, g);
    const day = new Date().toISOString().slice(0, 10);
    const entry = state.daily[day] || (state.daily[day] = { reviewed: 0, correct: 0 });
    entry.reviewed++; if (g >= 2) entry.correct++;
    reviewed++; if (g >= 2) correct++;
    index++; revealed = false; hintShown = false;
    render();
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
  $("reveal").addEventListener("click", () => { revealed = true; render(); });
  $("card").addEventListener("click", () => {
    if (!revealed) { revealed = true; render(); }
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
    render();
  });
  // swipe: tap flips (click), swipe right = Good, left = Again
  let touchX = null;
  $("card").addEventListener("touchstart", (e) => {
    touchX = e.changedTouches[0].clientX;
  }, { passive: true });
  $("card").addEventListener("touchend", (e) => {
    if (touchX === null) return;
    const dx = e.changedTouches[0].clientX - touchX;
    touchX = null;
    if (Math.abs(dx) < 48) return;
    if (!revealed) { revealed = true; render(); }
    else grade(dx > 0 ? 3 : 1);
  }, { passive: true });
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
    const file = e.target.files[0];
    if (!file) return;
    const cards = parseDeck(await file.text());
    if (cards.length) {
      state.cards = cards; state.mode = "all";
      toast(t("imported", { n: cards.length }));
      start();
    }
    e.target.value = "";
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
    state.cards = parseDeck(SAMPLE_DECK); state.mode = "all"; start();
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
