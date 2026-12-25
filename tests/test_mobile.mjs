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
