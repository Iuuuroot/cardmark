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
assert.equal(backup.app_version, "3.4.2");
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

// v3.4.2: tap-to-flip action + gesture classification
const flip = (over) => m.tapFlipAction({ hasCard: true, revealed: false,
  practiceKind: "normal", hasMcOptions: false, ...over });
assert.equal(flip({}), "reveal");
assert.equal(flip({ revealed: true }), "hide");
assert.equal(flip({ hasCard: false }), null);
assert.equal(flip({ practiceKind: "mc", hasMcOptions: true }), null);
assert.equal(flip({ practiceKind: "exam", hasMcOptions: true }), null);
assert.equal(flip({ practiceKind: "exam", hasMcOptions: false }), "reveal");
assert.equal(m.classifyCardGesture(2, 3, 120), "tap");
assert.equal(m.classifyCardGesture(90, 10, 200), "swipe-right");
assert.equal(m.classifyCardGesture(-90, 10, 200), "swipe-left");
assert.equal(m.classifyCardGesture(90, 200, 200), null);  // scroll
assert.equal(m.classifyCardGesture(30, 5, 200), null);    // drag
assert.equal(m.classifyCardGesture(2, 2, 900), null);     // long press
console.log("mobile tap-flip tests OK");
