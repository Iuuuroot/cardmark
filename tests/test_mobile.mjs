// Node tests for mobile/app.js pure logic: node tests/test_mobile.mjs
import { createRequire } from "node:module";
import assert from "node:assert";
const require = createRequire(import.meta.url);
const m = require("../mobile/app.js");

const cards = m.parseDeck(`Q: Capital of France? #geo
A: Paris

Q: In Python, define with {{def}}.
Tags: python

Q: ![cat](assets/cat.jpg) 這是什麼？
A: 貓
Tags: animal cute
`);
assert.equal(cards.length, 3);
assert.deepEqual(cards[0].tags, ["geo"]);
assert.equal(cards[1].a, "def");
assert.match(cards[1].q, /\[\.\.\.\]/);
assert.deepEqual(cards[2].tags, ["animal", "cute"]);

const rec = {};
m.sm2Update(rec, 3, new Date("2026-12-25T00:00:00Z"));
assert.equal(rec.interval, 1); assert.equal(rec.right, 1);
m.sm2Update(rec, 3, new Date("2026-12-26T00:00:00Z"));
assert.equal(rec.interval, 6);
m.sm2Update(rec, 1, new Date("2027-01-01T00:00:00Z"));
assert.equal(rec.reps, 0); assert.equal(rec.wrong, 1);
assert.equal(m.isDue(rec, new Date("2027-01-02T00:00:00Z")), true);

assert.equal(m.searchCards(cards, "paris").length, 1);
assert.equal(m.searchCards(cards, "#python").length, 1);
assert.equal(m.searchCards(cards, "貓").length, 1);
assert.equal(m.searchCards(cards, "zzz").length, 0);

const stats = {};
stats[m.cardId(cards[0])] = { favorite: true, wrong: 2, right: 1 };
assert.equal(m.filterCards(cards, stats, "favorites").length, 1);
assert.equal(m.filterCards(cards, stats, "missed").length, 1);
assert.equal(m.filterCards(cards, stats, "all").length, 3);

const round = m.parseDeck(m.formatDeck(cards));
assert.equal(round.length, 3);
assert.equal(round[0].a, "Paris");

const daily = { "2026-12-24": { reviewed: 2 }, "2026-12-25": { reviewed: 1 } };
assert.equal(m.streakDays(daily, new Date("2026-12-25T12:00:00Z")), 2);
assert.ok(m.parseDeck(m.SAMPLE_DECK).length >= 5);

// Hint: parsing, auto hint never leaks the answer, format round-trip
const hinted = m.parseDeck(`Q: What does HTTP 404 mean? #web
Hint: The server looked,
but the page is not there.
A: Resource not found
Tags: http

Q: 水的化學式？
A: H2O
`);
assert.equal(hinted[0].hint, "The server looked,\nbut the page is not there.");
assert.equal(m.hintFor(hinted[0]), hinted[0].hint);
assert.ok(!m.hintFor(hinted[1]).includes("H2O"));
assert.ok(!m.hintFor({ q: "q", a: "玉山", tags: [] }).includes("玉"));
assert.ok(m.hintFor({ q: "q", a: "Resource not found", tags: ["web"] })
  .includes("#web"));
assert.equal(m.parseDeck(m.formatDeck(hinted))[0].hint, hinted[0].hint);
console.log("mobile logic tests OK");

// v3.4.0: TTS language, multiple choice, exam, backup interop, decks
assert.equal(m.detectSpeechLanguage("台灣最高的山"), "zh-TW");
assert.equal(m.detectSpeechLanguage("What is HTTP?"), "en-US");
assert.equal(m.speechText("![cat](a.jpg) **Hi** {{there}}"), "Hi there");
const pool = m.parseDeck(m.SAMPLE_DECK);
const mc = m.makeMultipleChoice(pool[0], pool, () => 0.42);
assert.equal(mc.options.length, 4);
assert.equal(new Set(mc.options).size, 4);
assert.equal(mc.options[mc.correctIndex], pool[0].a);
assert.equal(m.makeMultipleChoice(pool[0], pool.slice(0, 1)), null);
const report = m.examReport(4, { a: true, b: false }, 95, 600);
assert.equal(report.score, 25);
assert.equal(report.elapsedText, "1m 35s");
const state = { cards: pool, stats: {}, daily: {}, lang: "zh",
  theme: "night", mode: "all", shuffle: false,
  decks: [{ name: "範例", favorite: true, cards: pool }], activeDeck: 0 };
state.stats[m.cardId(pool[0])] = { right: 3, wrong: 1, favorite: true };
const backup = m.makeBackup(state, "2026-12-25T00:00:00Z");
assert.equal(backup.kind, "cardmark-backup");
assert.equal(backup.app_version, "3.5.3");
assert.equal(Object.values(backup.stats)[0].question, pool[0].q);
// Desktop-shaped backup (foreign key + q/a) re-keys to mobile id.
const desktopBackup = { kind: "cardmark-backup", backup_version: 1,
  stats: { abc123: { right: 9, wrong: 0, favorite: true,
                     question: pool[1].q, answer: pool[1].a } },
  daily: { "2026-12-25": { reviewed: 9, correct: 9 } },
  settings: { language: "en", theme: "light" } };
const merged = m.mergeBackupData(
  { stats: {}, daily: { "2026-12-25": { reviewed: 2, correct: 2 } } },
  m.parseBackup(JSON.stringify(desktopBackup)), "merge");
assert.equal(merged.stats[m.cardId(pool[1])].right, 9);
assert.equal(merged.daily["2026-12-25"].reviewed, 9);
assert.throws(() => m.parseBackup('{"kind":"x"}'));
const sum = m.deckSummary(state.decks[0], state.stats);
assert.equal(sum.cards, pool.length);
assert.equal(sum.favorite, true);
console.log("mobile v3.4 tests OK");

// v3.4.3: tapping the card is inert; only swipes classify, and
// the UI only grades a swipe after the button revealed the answer.
assert.equal(m.tapFlipAction, undefined);
assert.equal(m.classifyCardGesture(2, 3, 120), null);       // tap: inert
assert.equal(m.classifyCardGesture(90, 10, 200), "swipe-right");
assert.equal(m.classifyCardGesture(-90, 10, 200), "swipe-left");
assert.equal(m.classifyCardGesture(90, 200, 200), null);  // scroll
assert.equal(m.classifyCardGesture(30, 5, 200), null);    // drag
assert.equal(m.classifyCardGesture(2, 2, 900), null);     // long press
console.log("mobile no-tap-flip tests OK");

// v3.5.1: leech, goal/heatmap, import, browser sort, markdown, print.
assert.equal(m.isLeech({ wrong: 4 }), true);
assert.equal(m.isLeech({ wrong: 2, right: 1, ease: 1.5 }), true);
assert.equal(m.isLeech({ wrong: 1, right: 5 }), false);
assert.equal(m.filterCards(pool, { [m.cardId(pool[0])]: { wrong: 9 } },
  "leeches").length, 1);
assert.equal(m.cleanDailyGoal("junk"), 20);
const goal = m.dailyGoalProgress(
  { "2026-12-25": { reviewed: 20, correct: 18 } }, 20,
  new Date("2026-12-25T12:00:00Z"));
assert.equal(goal.reached, true);
const heat = m.heatmapData(
  { "2026-12-25": { reviewed: 20, correct: 18 } }, 12,
  new Date("2026-12-25T12:00:00Z"));
assert.equal(heat.length, 84);
assert.equal(heat[83].level, 4);
const imported = m.parseImportText(
  '#separator:tab\nFront\tBack\tTags\n"Q,1"\t<b>A</b>\tx y\nQ,1\tdupe\n',
  "txt", []);
assert.equal(imported.cards.length, 1);
assert.equal(imported.cards[0].a, "A");
assert.ok(imported.warnings.some((w) => w.includes("duplicate")));
const csvImp = m.parseImportText(
  'question,answer,tags,hint\n"Hi, there",Hello,"a;b",hint1\n', "csv");
assert.equal(csvImp.cards[0].q, "Hi, there");
assert.deepEqual(csvImp.cards[0].tags, ["a", "b"]);
assert.equal(m.duplicateQuestions(
  [{ q: "**Hello**?", a: "1" }, { q: "hello", a: "2" }]).length, 1);
const sortedAcc = m.sortCards(pool, {
  [m.cardId(pool[0])]: { right: 1, wrong: 3 },
  [m.cardId(pool[1])]: { right: 4, wrong: 0 } }, "accuracy");
assert.equal(sortedAcc[0].q, pool[0].q);
const mdHtml = m.markdownToHtml(
  "**b** *i* `c` [ok](https://example.com) " +
  "[bad](javascript:alert(1)) <script>x</script>\n- one\n- two");
assert.ok(mdHtml.includes("<strong>b</strong>"));
assert.ok(mdHtml.includes("<em>i</em>"));
assert.ok(mdHtml.includes("<code>c</code>"));
assert.ok(!mdHtml.includes("javascript:"));
assert.ok(!mdHtml.includes("<script>"));
assert.ok(mdHtml.includes("&lt;script&gt;"));
assert.ok(mdHtml.includes("<li>• one</li>"));
const printHtml = m.printableHtml(
  [{ q: "<b>Q</b>", a: "**A**", tags: ["x"], hint: "h" }], "Mine");
assert.ok(printHtml.includes("Printable flashcards"));
assert.ok(printHtml.includes("&lt;b&gt;Q&lt;/b&gt;"));
assert.ok(printHtml.includes("<strong>A</strong>"));
console.log("mobile v3.5 tests OK");

// v3.5.1: statistics page summary (mirrors desktop page data).
const summary = m.statsSummary(pool, {}, {
  "2026-12-24": { reviewed: 5, correct: 4 },
  "2026-12-25": { reviewed: 8, correct: 6 },
  "2026-12-26": { reviewed: 14, correct: 12 },
}, 20, new Date("2026-12-26T12:00:00Z"));
assert.equal(summary.month, 12);
assert.equal(summary.day, 26);
assert.equal(summary.todayReviewed, 14);
assert.equal(summary.goalPercent, 70);
assert.equal(summary.goalRemaining, 6);
assert.equal(summary.totalReviewed, 27);
assert.equal(summary.heatmap.length, 84);
assert.equal(summary.week.length, 7);
assert.equal(summary.week[6].reviewed, 14);
console.log("mobile v3.5.1 stats tests OK");

// v3.5.3: more deck formats (mirrors desktop parse_text).
assert.deepEqual(
  m.parseDeck("## 台灣最高的山？ #geo\n玉山\n\n## 水的化學式？\nH2O\n")
    .map((c) => [c.q, c.a]),
  [["台灣最高的山？", "玉山"], ["水的化學式？", "H2O"]]);
assert.deepEqual(
  m.parseDeck("**Q** Capital?\n**A** Paris\n\n**Q:** 2+2?\n**A:** 4\n")
    .map((c) => [c.q, c.a]),
  [["Capital?", "Paris"], ["2+2?", "4"]]);
assert.deepEqual(
  m.parseDeck("Question: Sky?\nAnswer: Blue\n\n題目：水？\n答案：H2O\n提示：氫\n")
    .map((c) => [c.q, c.a, c.hint]),
  [["Sky?", "Blue", ""], ["水？", "H2O", "氫"]]);
assert.deepEqual(
  m.parseDeck("台灣最高的山？\n---\n玉山\n---\n水的化學式？\n---\nH2O\n")
    .map((c) => [c.q, c.a]),
  [["台灣最高的山？", "玉山"], ["水的化學式？", "H2O"]]);
assert.deepEqual(
  m.parseDeck("- 台灣最高的山？\n  - 玉山\n- 水的化學式？\n  H2O\n- 蘋果：apple\n")
    .map((c) => [c.q, c.a]),
  [["台灣最高的山？", "玉山"], ["水的化學式？", "H2O"], ["蘋果", "apple"]]);
assert.equal(m.parseDeck(
  "## Heading Q\nHeading A\n\n- List Q\n  - List A\n\nFront\n---\nBack\n"
).length, 3);
assert.equal(m.parseDeck("just prose\nno cards\n").length, 0);
console.log("mobile v3.5.3 import-format tests OK");
