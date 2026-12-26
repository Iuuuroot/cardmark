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
assert.equal(backup.app_version, "3.7.3");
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

// v3.5.4: more deck formats (mirrors desktop parse_text).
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
console.log("mobile v3.5.4 import-format tests OK");

// v3.5.5: adaptive Learn mode + timed Match game (mirror desktop).
{
  const deck = Array.from({ length: 8 }, (_, i) =>
    ({ q: "q" + i, a: "a" + i, tags: [], hint: "" }));
  assert.equal(m.masteryLevel(null), 0);
  assert.equal(m.masteryLevel({ right: 9, wrong: 1, reps: 4 }), 3);
  assert.equal(m.masteryLevel({ right: 9, wrong: 1, reps: 0 }), 1);
  const stats = {};
  stats[m.cardId(deck[0])] =
    { right: 9, wrong: 1, reps: 4, due: "2999-01-01" };
  assert.deepEqual(m.learnQueue(deck, stats).map((c) => c.q),
    ["q1", "q2", "q3", "q4", "q5", "q6", "q7", "q0"]);

  const learn = m.createLearnSession(
    m.learnQueue(deck, stats, 3), deck);
  const q0 = learn.question(() => 0.5);
  assert.equal(q0.reverse, false);
  assert.equal(q0.options[q0.correctIndex], q0.card.a);
  let n = 0;
  const grades = {};
  while (!learn.done && n < 30) {
    n++;
    const event = learn.answer(!(learn.current.q === "q1" && n === 1));
    if (event.masteredNow) grades[event.card.q] = event.grade;
  }
  assert.deepEqual(grades, { q1: 2, q2: 3, q3: 3 });
  assert.equal(learn.report().attempts, 7);
  assert.equal(learn.answer(true), null);

  // Level 1 asks reversed: prompt is the answer, options questions.
  const learn2 = m.createLearnSession(deck.slice(0, 2), deck);
  learn2.answer(true); learn2.answer(true);
  const qr = learn2.question(() => 0.5);
  assert.equal(qr.reverse, true);
  assert.equal(qr.prompt, qr.card.a);
  assert.equal(qr.options[qr.correctIndex], qr.card.q);

  const board = m.matchBoard(deck, 6, () => 0.42);
  assert.equal(board.pairs, 6);
  assert.equal(board.tiles.length, 12);
  let tick = 0;
  const game = m.createMatchGame(deck, 3, () => 0.42,
                                 () => (tick += 10));
  const [c0, c1] = game.cards;
  assert.equal(game.pick(m.cardId(c0) + ":q").result, "selected");
  assert.equal(game.pick(m.cardId(c0) + ":q").result, "deselected");
  game.pick(m.cardId(c0) + ":q");
  assert.equal(game.pick(m.cardId(c1) + ":a").result, "wrong");
  assert.equal(game.mistakes, 1);
  for (const card of game.cards) {
    game.pick(m.cardId(card) + ":q");
    assert.equal(game.pick(m.cardId(card) + ":a").result, "matched");
  }
  assert.equal(game.done, true);
  assert.equal(game.report().matched, 3);
  assert.equal(m.createMatchGame(deck.slice(0, 1)).pairs, 1);
}
console.log("mobile v3.5.5 learn/match tests OK");

// v3.5.6: Write + Spell typed modes, BOM import fix (mirror desktop).
{
  const BOM = "\uFEFF";
  // BOM decks: Q:/A: and ## heading first cards survive.
  assert.deepEqual(m.parseDeck(BOM + "Q: hi\nA: yo\n")
    .map((c) => [c.q, c.a]), [["hi", "yo"]]);
  assert.deepEqual(
    m.parseDeck(BOM + "## 台灣最高的山？\n玉山\n\n## 水？\nH2O\n")
      .map((c) => [c.q, c.a]),
    [["台灣最高的山？", "玉山"], ["水？", "H2O"]]);
  assert.equal(m.stripBom(BOM + BOM + "x"), "x");
  assert.equal(m.stripBom("a" + BOM + "b"), "a" + BOM + "b");
  // BOM CSV header / first row / Anki separator / quoted field.
  assert.deepEqual(
    m.parseImportText(BOM + "question,answer\nhi,yo\n", "csv")
      .cards.map((c) => [c.q, c.a]), [["hi", "yo"]]);
  assert.deepEqual(
    m.parseImportText(BOM + "hi,yo\nbye,see\n", "csv")
      .cards.map((c) => c.q), ["hi", "bye"]);
  const anki = m.parseImportText(BOM + "#separator:tab\nhi\tyo\n", "txt");
  assert.deepEqual(anki.cards.map((c) => [c.q, c.a]), [["hi", "yo"]]);
  assert.equal(anki.warnings.length, 0);
  assert.equal(
    m.parseImportText('"' + BOM + 'hi",yo\n', "csv").cards[0].q, "hi");
  assert.deepEqual(m.parseBackup(BOM + JSON.stringify(
    { kind: "cardmark-backup", backup_version: 1,
      stats: { a: { right: 1 } } })).stats, { a: { right: 1 } });
  // Tolerant checking: case/punctuation/space/width/parenthetical.
  for (const [typed, expected] of [
      [" paris. ", "Paris"], ["NEW   york", "New York"],
      ["Ｈ２Ｏ", "H2O"], ["玉山", "玉山（3,952 公尺）"],
      ["apple", "apple / 蘋果"]]) {
    assert.equal(m.checkTypedAnswer(typed, expected).result,
                 "correct", typed);
  }
  for (const [typed, expected] of [["appel", "apple"],
      ["aple", "apple"], ["cafe", "café"], ["bananna", "banana"]]) {
    assert.equal(m.checkTypedAnswer(typed, expected).result,
                 "near", typed);
  }
  assert.equal(m.checkTypedAnswer("xyz", "apple").result, "wrong");
  assert.equal(m.checkTypedAnswer(" ", "apple").result, "empty");
  assert.equal(m.checkTypedAnswer("to", "go").result, "wrong");
  assert.equal(m.editDistance("appel", "apple"), 1);
  assert.equal(m.editDistance("kitten", "sitting"), 3);
  const hint = m.spellHint("ice cream", "ise", 2);
  assert.equal(hint.masked, "ic_ _____");
  assert.equal(hint.letters, 8);
  assert.equal(hint.firstDiff, 1);

  const deck = [
    { q: "蘋果", a: "apple", tags: [], hint: "" },
    { q: "香蕉", a: "banana", tags: [], hint: "" },
    { q: "法國首都", a: "Paris", tags: [], hint: "" },
    { q: "long", a: "x".repeat(70), tags: [], hint: "" },
    { q: "photo", a: "![x](assets/x.png)", tags: [], hint: "" },
  ];
  assert.ok(m.typedQueue(deck, {}, "write")
    .some((c) => c.q === "long"));
  assert.ok(!m.typedQueue(deck, {}, "spell")
    .some((c) => c.q === "long" || c.q === "photo"));

  // Write flow: near -> Hard, wrong+copy -> Again, clean -> Good,
  // grade offered exactly once per finished card.
  const write = m.createTypedSession(deck.slice(0, 3), "write");
  const grades = [];
  let ev = write.answer("appel");
  assert.equal(ev.result, "near");
  assert.equal(ev.expected, "");
  assert.equal(ev.grade, null);
  ev = write.answer("Apple"); grades.push(ev.grade);
  ev = write.answer("orange");
  assert.equal(ev.result, "wrong");
  assert.equal(ev.expected, "banana");
  assert.equal(write.phase, "copying");
  assert.equal(write.answer("banan").result, "copy_wrong");
  ev = write.answer("banana"); grades.push(ev.grade);
  assert.equal(write.answer(" ").result, "empty");
  ev = write.answer("paris"); grades.push(ev.grade);
  assert.deepEqual(grades, [2, 1, 3]);
  assert.equal(write.done, true);
  assert.equal(write.answer("paris"), null);
  assert.equal(write.report().firstTryCorrect, 1);
  assert.equal(write.report().attempts, 6);

  // Spell flow: wrong replays + reveals a letter, answer hidden
  // until every letter is showing, then copying.
  const spell = m.createTypedSession(deck.slice(0, 1), "spell");
  assert.equal(spell.hint().masked, "_____");
  ev = spell.answer("xyz");
  assert.equal(ev.result, "wrong");
  assert.equal(ev.replay, true);
  assert.equal(ev.expected, "");
  assert.equal(ev.hint.masked, "a____");
  ev = spell.answer("appel");
  assert.equal(ev.result, "near");
  assert.equal(ev.hint.masked, "ap___");
  assert.equal(spell.answer("apple").grade, 1);
  const spell2 = m.createTypedSession(
    [{ q: "貓", a: "cat", tags: [], hint: "" }], "spell");
  spell2.answer("zzz"); spell2.answer("zzz");
  ev = spell2.answer("zzz");
  assert.equal(spell2.phase, "copying");
  assert.equal(ev.expected, "cat");
  assert.equal(spell2.answer("cat").result, "copy_correct");
}
console.log("mobile v3.5.6 write/spell/bom tests OK");

// v3.5.7: Test generator + Blocks game (mirror desktop).
{
  const deck = Array.from({ length: 12 }, (_, i) =>
    ({ q: "題目" + i, a: "answer" + i, tags: [], hint: "" }));
  assert.deepEqual(m.cleanTestKinds(null), m.TEST_KINDS);
  assert.deepEqual(
    m.cleanTestKinds(["written", "choice", "choice", "bogus"]),
    ["choice", "written"]);
  assert.deepEqual(m.cleanTestKinds([]), []);
  assert.equal(m.cleanTestCount(0), 1);
  assert.equal(m.cleanTestCount(999), 100);
  assert.equal(m.cleanTestCount("junk"), 20);

  // Deterministic rng cycling for balanced kinds.
  let seed = 7;
  const rng = () => {
    seed = (seed * 1103515245 + 12345) % 2147483648;
    return seed / 2147483648;
  };
  const paper = m.buildTestPaper(deck, 8, null, null, rng);
  assert.equal(paper.length, 8);
  const kinds = {};
  for (const item of paper) kinds[item.kind] = (kinds[item.kind] || 0) + 1;
  assert.deepEqual(kinds,
    { choice: 2, truefalse: 2, matching: 2, written: 2 });
  assert.equal(new Set(paper.map((i) => m.cardId(i.card))).size, 8);
  for (const item of paper) {
    if (item.kind === "choice" || item.kind === "matching") {
      assert.equal(item.options[item.correctIndex], item.correct);
      assert.ok(item.options.length >= 2 &&
                item.options.length <= 4);
    }
    if (item.kind === "truefalse") {
      assert.deepEqual(item.options, [true, false]);
      if (item.isTrue) assert.equal(item.statement, item.correct);
      else assert.notEqual(item.statement, item.correct);
    }
  }
  assert.deepEqual(m.buildTestPaper([], 8), []);
  assert.deepEqual(m.buildTestPaper(deck, 8, []), []);
  // One card: choice/matching need a distractor, written/TF work.
  assert.deepEqual(m.buildTestPaper(deck.slice(0, 1), 5, ["choice"]), []);
  assert.deepEqual(
    m.buildTestPaper(deck.slice(0, 1), 5, ["matching"]), []);
  const one = m.buildTestPaper(deck.slice(0, 1), 5, null, null, rng);
  assert.equal(one.length, 1);
  assert.ok(["written", "truefalse"].includes(one[0].kind));
  assert.deepEqual(m.testKindCounts(deck.slice(0, 1)),
    { choice: 0, truefalse: 1, matching: 0, written: 1 });
  // Long/photo cards sit out of written/matching.
  const mixed = m.buildTestPaper(
    deck.slice(0, 6).concat([
      { q: "photo", a: "![x](assets/x.png)", tags: [], hint: "" },
      { q: "huge", a: "y".repeat(120), tags: [], hint: "" }]),
    20, null, null, rng);
  assert.ok(!mixed.some((i) => i.card.q === "photo"));
  for (const item of mixed) {
    if (item.card.q === "huge") {
      assert.ok(["choice", "truefalse"].includes(item.kind));
    }
  }

  // Session flow: alternating right/wrong, report card, grades.
  const session = m.createTestSession(paper);
  const grades = [];
  for (let step = 0; step < 8; step++) {
    const item = session.current;
    let event;
    if (step % 2 === 0) {
      event = session.answer(item.kind === "written" ? item.correct
        : item.kind === "truefalse" ? item.isTrue
        : item.correctIndex);
    } else {
      event = session.answer(item.kind === "written"
        ? "definitely wrong"
        : item.kind === "truefalse" ? !item.isTrue
        : item.options.findIndex((_, i) => i !== item.correctIndex));
    }
    grades.push(event.grade);
  }
  assert.deepEqual(grades, [3, 1, 3, 1, 3, 1, 3, 1]);
  assert.equal(session.done, true);
  assert.equal(session.answer(0), null);
  const report = session.report();
  assert.equal(report.score, 50);
  assert.equal(report.correct, 4);
  assert.equal(report.items.length, 8);
  assert.equal(report.missedCards.length, 4);
  assert.equal(Object.values(report.byKind)
    .reduce((n, d) => n + d.total, 0), 8);
  // Written: empty ignored, tolerant correct, near is wrong.
  const written = m.createTestSession(m.buildTestPaper(
    [{ q: "法國首都", a: "Paris", tags: [], hint: "" },
     { q: "蘋果", a: "apple", tags: [], hint: "" }],
    2, ["written"], null, rng));
  assert.equal(written.answer("  ").result, "empty");
  assert.equal(written.answered, 0);
  const first = written.current.correct;
  assert.equal(written.answer(" " + first.toUpperCase() + ". ")
    .correct, true);
  const second = written.current.correct;
  const near = second.slice(0, -1) +
    (second.endsWith("x") ? "y" : "x");
  assert.equal(written.answer(near).correct, false);

  // Blocks: pool, clear/near/wrong, landing, level/speed, reshuffle.
  assert.equal(m.blocksPool(deck.concat([
    { q: "photo", a: "![x](a.png)", tags: [], hint: "" },
    { q: "long", a: "x".repeat(41), tags: [], hint: "" },
    { q: "same", a: "same", tags: [], hint: "" }])).length, 12);
  const game = m.createBlocksGame(deck, rng);
  const firstCard = game.current;
  const cleared = game.submit(firstCard.a.toUpperCase() + "!");
  assert.equal(cleared.result, "cleared");
  assert.equal(cleared.points, 150);
  assert.equal(game.streak, 1);
  assert.notEqual(game.current, firstCard);
  assert.equal(game.submit("").result, "empty");
  assert.equal(game.submit("zzzzzz").result, "wrong");
  assert.equal(game.streak, 0);
  assert.equal(game.lives, m.BLOCKS_LIVES);
  const landed = game.tick(100);
  assert.equal(landed.result, "landed");
  assert.equal(game.lives, m.BLOCKS_LIVES - 1);
  assert.ok(landed.expected);
  const speedBefore = game.speed;
  for (let i = 0; i < 5; i++) game.submit(game.current.a);
  assert.ok(game.level >= 2);
  assert.ok(game.speed > speedBefore);
  assert.ok(game.speed <= 0.24);
  // No immediate repeat; one-card pool reshuffles; empty is done.
  const trio = m.createBlocksGame(deck.slice(0, 3), rng);
  let last = null;
  for (let i = 0; i < 30; i++) {
    assert.notEqual(m.cardId(trio.current), last);
    last = m.cardId(trio.current);
    trio.submit(trio.current.a);
  }
  const solo = m.createBlocksGame(deck.slice(0, 1), rng);
  assert.equal(solo.submit(solo.current.a).result, "cleared");
  assert.equal(solo.current.q, "題目0");
  const empty = m.createBlocksGame([]);
  assert.equal(empty.done, true);
  assert.equal(empty.tick(1).result, "done");
  assert.equal(empty.submit("x").result, "done");
  const over = m.createBlocksGame(deck, rng, undefined, 1);
  assert.equal(over.tick(100).result, "game_over");
  assert.equal(over.done, true);
  assert.equal(over.report().missed, 1);
}
console.log("mobile v3.5.7 test/blocks tests OK");

// v3.5.8: folders, mastery overview, Quizlet import.
{
  const cards = [
    { q: "題目0", a: "answer0", tags: [], hint: "" },
    { q: "題目1", a: "answer1", tags: [], hint: "" },
    { q: "題目2", a: "answer2", tags: [], hint: "" },
    { q: "題目3", a: "answer3", tags: [], hint: "" },
  ];
  const stats = {};
  stats[m.cardId(cards[1])] = { right: 1, wrong: 2, reps: 0 };
  stats[m.cardId(cards[2])] = { right: 3, wrong: 1, reps: 1 };
  stats[m.cardId(cards[3])] = { right: 9, wrong: 1, reps: 4 };
  assert.deepEqual(cards.map((c) => m.masteryBucket(stats[m.cardId(c)])),
    ["unseen", "learning", "learning", "mastered"]);
  const summary = m.masterySummary(cards.concat([cards[3]]), stats);
  assert.equal(summary.total, 4);  // duplicate id counts once
  assert.deepEqual([summary.unseen, summary.learning, summary.mastered],
    [1, 2, 1]);
  assert.equal(summary.progress, 0.5);
  assert.equal(m.masterySummary([], {}).progress, 0);
  assert.equal(m.filterByMastery(cards, stats, "learning").length, 2);
  assert.equal(m.filterByMastery(cards, stats, null).length, 4);
  assert.equal(m.filterByMastery(cards, stats, "bogus").length, 4);
  assert.equal(m.deckSummary({ name: "d", cards }, stats)
    .mastery.mastered, 1);

  // Folders: clean/create/rename/toggle/set/delete + merge.
  assert.deepEqual(m.cleanFolders(null), []);
  assert.equal(m.cleanFolders([{ name: "" }, "junk"])[0].name, "Folder");
  const made = m.createFolder([], "英文", ["deck-1", "deck-2", "deck-1"]);
  assert.deepEqual(made.folder.decks, ["deck-1", "deck-2"]);
  let folders = m.renameFolder(made.folders, made.folder.id, "英文單字");
  assert.equal(folders[0].name, "英文單字");
  const toggled = m.toggleDeckInFolder(folders, made.folder.id, "deck-3");
  assert.equal(toggled.member, true);
  folders = m.setFolderDecks(toggled.folders, made.folder.id,
                             ["deck-1", "deck-2", "gone"]);
  const decks = [
    { key: "deck-1", cards: cards.slice(0, 2) },
    { key: "deck-2", cards: [cards[1], cards[2], cards[3]] },
  ];
  const merged = m.folderCards(folders[0], decks);
  assert.equal(merged.length, 4);  // shared card once
  const fsum = m.folderSummary(folders[0], decks, stats);
  assert.equal(fsum.deckCount, 2);
  assert.equal(fsum.missing, 1);
  assert.equal(fsum.cards, 4);
  assert.equal(fsum.mastery.mastered, 1);
  assert.equal(m.folderSummaries(folders, decks, stats).length, 1);
  assert.deepEqual(m.deleteFolder(folders, made.folder.id), []);

  // Quizlet import: tab/comma/custom, preview, detect, dupes.
  const tabbed = m.parseQuizletText(
    "apple\t蘋果\nbanana\t香蕉, 黃色的\nbad line\napple\t重複");
  assert.equal(tabbed.cards.length, 2);
  assert.equal(tabbed.cards[1].a, "香蕉, 黃色的");
  assert.equal(tabbed.warnings.length, 2);
  assert.equal(m.parseQuizletText("apple,蘋果;banana,香蕉",
    "comma", ";").cards.length, 2);
  assert.deepEqual(m.parseQuizletText("apple::蘋果||banana::香蕉",
    "::", "||").cards.map((c) => c.a), ["蘋果", "香蕉"]);
  assert.equal(m.parseQuizletText("apple\t蘋果", "\\t").cards[0].a, "蘋果");
  assert.equal(m.decodeSeparator("\\n", "card"), "\n");
  assert.equal(m.parseQuizletText("a\tb", "tab", "\\t").cards.length, 0);
  assert.equal(m.parseQuizletText("", "tab").cards.length, 0);
  assert.equal(m.parseQuizletText("apple\t蘋果", "tab", "newline",
    [{ q: "apple", a: "x", tags: [] }]).cards.length, 0);
  const preview = m.quizletPreview(
    Array.from({ length: 9 }, (_, i) => `t${i}\td${i}`).join("\n"));
  assert.equal(preview.total, 9);
  assert.equal(preview.cards.length, 5);
  assert.deepEqual(m.detectQuizletSeparators("a,1\nb,2\nc,3"),
    { term: "comma", card: "newline" });
  assert.deepEqual(m.detectQuizletSeparators("a\t1\nb\t2"),
    { term: "tab", card: "newline" });

  // Backup carries folders + deck ids; old backups still parse.
  const backup = m.makeBackup({
    decks: [{ id: "deck-1", name: "d", favorite: false, cards }],
    activeDeck: 0, cards, stats, daily: {}, lang: "zh",
    theme: "light", mode: "all", shuffle: false, dailyGoal: 20,
    folders: [{ id: "folder-1", name: "英文", decks: ["deck-1"] }],
  });
  assert.equal(backup.app_version, "3.7.3");
  assert.equal(backup.settings.folders[0].name, "英文");
  assert.equal(backup.decks[0].id, "deck-1");
  const old = m.parseBackup(JSON.stringify({
    kind: "cardmark-backup", backup_version: 1,
    app_version: "3.5.7", stats: {}, daily: {},
    settings: { language: "zh" } }));
  assert.equal(old.settings.folders, undefined);
}
console.log("mobile v3.5.8 folders/mastery/quizlet tests OK");

// v3.6.0: starred-only scope, offline shell, boundary sweep.
{
  const cards = Array.from({ length: 6 }, (_, i) => ({
    q: `題目${i}`, a: `answer${i}`, tags: [] }));
  const stats = {};
  stats[m.cardId(cards[1])] = { favorite: true };
  stats[m.cardId(cards[4])] = { favorite: true, right: 3 };
  stats[m.cardId(cards[0])] = { right: 0, wrong: 5 };
  assert.deepEqual(
    m.starredCards(cards.concat(cards[1]), stats).map((c) => c.q),
    ["題目1", "題目4"]);  // order kept, duplicates once
  assert.deepEqual(m.starredCards([], {}), []);
  assert.deepEqual(m.starredCards(cards, {}), []);
  const summary = m.starredSummary(cards, stats);
  assert.equal(summary.total, 6);
  assert.equal(summary.starred, 2);
  assert.ok(Math.abs(summary.fraction - 2 / 6) < 1e-9);
  assert.deepEqual(m.starredSummary([], {}),
                   { total: 0, starred: 0, fraction: 0 });
  // Every scope; unknown heals to all; empty stays empty.
  assert.equal(m.practiceScopeCards(cards, stats, "all").length, 6);
  assert.deepEqual(
    m.practiceScopeCards(cards, stats, "favorites")
      .map((c) => c.q), ["題目1", "題目4"]);
  assert.deepEqual(
    m.practiceScopeCards(cards, stats, "missed").map((c) => c.q),
    ["題目0"]);
  for (const bad of [undefined, null, "", "bogus", 42]) {
    assert.equal(m.cleanScope(bad), "all");
    assert.equal(
      m.practiceScopeCards(cards, stats, bad).length, 6);
  }
  assert.deepEqual(m.practiceScopeCards(cards, {}, "favorites"),
                   []);  // no whole-deck fallback
  // One starred card starts Learn/Write/Test/Blocks (pool = deck).
  const one = m.starredCards(cards, stats).slice(0, 1);
  assert.equal(m.learnQueue(one, stats).length, 1);
  assert.ok(m.createLearnSession(
    m.learnQueue(one, stats), cards).question());
  assert.equal(m.typedQueue(one, stats, "write").length, 1);
  const paper = m.buildTestPaper(
    one, 5, m.TEST_KINDS, cards);
  assert.ok(paper.length >= 1);
  assert.ok(paper.every(
    (item) => m.cardId(item.card) === m.cardId(one[0])));
  assert.equal(m.blocksPool(one).length, 1);
  assert.ok(m.matchBoard(one).pairs < 2);  // honestly needs 2+
  // Long / image starred cards: listed, excluded where unfit.
  const odd = [{ q: "長".repeat(200), a: "答".repeat(200),
                 tags: [] },
               { q: "![x](a.png)", a: "![y](b.png)", tags: [] },
               cards[2], cards[3]];
  const oddStats = {};
  odd.forEach((c) => { oddStats[m.cardId(c)] = { favorite: true }; });
  assert.equal(m.starredCards(odd, oddStats).length, 4);
  assert.equal(m.typedQueue(odd, oddStats, "write").length, 2);
  assert.equal(m.blocksPool(odd).length, 2);
  assert.equal(m.matchBoard(odd).pairs, 2);
  // Empty boundaries never throw.
  assert.deepEqual(m.learnQueue([], {}), []);
  assert.deepEqual(m.typedQueue([], {}, "spell"), []);
  assert.deepEqual(m.blocksPool([]), []);
  assert.equal(m.matchBoard([]).pairs, 0);
  assert.deepEqual(m.buildTestPaper([], 5, m.TEST_KINDS, []), []);
  // Offline shell: complete, and every entry exists on disk.
  const fs = await import("node:fs");
  const path = await import("node:path");
  const mobileDir = path.join(
    path.dirname(new URL(import.meta.url).pathname), "..",
    "mobile");
  for (const entry of m.OFFLINE_SHELL) {
    if (entry === "./") continue;
    assert.ok(fs.existsSync(path.join(mobileDir, entry)),
              `precache entry missing on disk: ${entry}`);
  }
  for (const needed of ["index.html", "style.css", "app.js",
                        "manifest.json", "icon-192.png",
                        "icon-512.png", "icon.svg",
                        "fonts/jf-openhuninn-2.1.woff2",
                        "fonts/OFL-openhuninn.txt"]) {
    assert.ok(m.OFFLINE_SHELL.includes(needed), needed);
  }
  const sw = fs.readFileSync(
    path.join(mobileDir, "sw.js"), "utf8");
  assert.ok(sw.includes('const CACHE = "cardmark-v3.7.3"'));
  for (const entry of m.OFFLINE_SHELL) {
    assert.ok(sw.includes(`"${entry}"`),
              `sw.js SHELL missing ${entry}`);
  }
  assert.ok(!sw.includes(".addAll("));
  assert.ok(sw.includes("res.ok"));
  assert.ok(sw.includes('e.request.mode === "navigate"'));
}
console.log("mobile v3.5.9 starred/offline/mode-sheet tests OK");

// v3.6.0: corrupt stats/daily heal, SM-2 clamps, perf guards.
{
  const healed = m.cleanStats({
    a: 42, b: null, c: [1],
    d: { right: "3", wrong: -2, reps: "x", ease: NaN,
         interval: Infinity, favorite: "yes", extra: "kept" },
    e: { favorite: false } });
  assert.deepEqual(Object.keys(healed).sort(), ["d", "e"]);
  assert.equal(healed.d.right, 3);
  assert.equal(healed.d.wrong, 0);
  assert.equal(healed.d.ease, 2.5);
  assert.equal(healed.d.favorite, true);
  assert.equal(healed.d.extra, "kept");
  assert.ok(!("favorite" in healed.e));
  assert.deepEqual(m.cleanStats("junk"), {});
  assert.deepEqual(
    m.cleanDaily({ "2026-12-27": { reviewed: "x", correct: 2 },
                   bad: 5 }),
    { "2026-12-27": { reviewed: 0, correct: 2 } });
  assert.deepEqual(m.dailyEntry({ d: "junk" }, "d"),
                   { reviewed: 0, correct: 0 });
  assert.equal(m.safeNum("x"), 0);
  assert.equal(m.safeNum(-3), 0);
  assert.equal(m.safeNum(4.9), 4);
  // SM-2: junk numbers + unknown grade heal, interval capped.
  const rec = { right: "x", ease: "junk", interval: 1e12,
                reps: 9 };
  m.sm2Update(rec, 99, new Date("2026-12-27T00:00:00Z"));
  assert.equal(rec.right, 1);
  assert.ok(rec.interval <= 36500);
  assert.ok(rec.ease >= 1.3 && rec.ease <= 10);
  // Aggregates over junk never produce NaN / strings.
  const junkStats = {};
  junkStats[m.cardId(cards[0])] = { right: "x", wrong: null };
  junkStats[m.cardId(cards[1])] = 42;
  const summary = m.statsSummary(
    cards, junkStats, { "2026-12-27": { reviewed: "x" } }, 20,
    new Date("2026-12-27T12:00:00Z"));
  assert.equal(typeof summary.right, "number");
  assert.ok(Number.isFinite(summary.accuracy));
  assert.equal(m.masteryLevel(42), 0);
  assert.equal(m.cardAccuracy({ right: "x", wrong: 1 }), 0);
  assert.equal(m.isLeech({ wrong: "9" }), true);
  // Backup merge heals incoming + current junk.
  const merged = m.mergeBackupData(
    { stats: { x: "junk" }, daily: { "2026-12-27": "junk" } },
    { stats: { x: { right: "5", favorite: true }, y: 42 },
      daily: { "2026-12-27": { reviewed: "7", correct: "x" } },
      settings: {} }, "merge");
  assert.equal(merged.stats.x.right, 5);
  assert.ok(!("y" in merged.stats));
  assert.equal(merged.daily["2026-12-27"].reviewed, 7);
  // Perf + no-native-dialog guards in the shipped source.
  const fs = await import("node:fs");
  const path = await import("node:path");
  const appJs = fs.readFileSync(path.join(
    path.dirname(new URL(import.meta.url).pathname), "..",
    "mobile", "app.js"), "utf8");
  assert.equal(appJs.split("JSON.stringify(state)").length - 1, 1);
  assert.ok(appJs.includes("lastSavedJson"));
  assert.ok(!/(^|[^A-Za-z])confirm\(/.test(appJs));
  assert.ok(appJs.includes("askConfirm"));
  assert.ok(appJs.includes('app_version: "3.7.3"'));
  const sw = fs.readFileSync(path.join(
    path.dirname(new URL(import.meta.url).pathname), "..",
    "mobile", "sw.js"), "utf8");
  assert.ok(sw.includes('const CACHE = "cardmark-v3.7.3"'));
}
console.log("mobile v3.6.0 heal/perf/confirm-sheet tests OK");

// v3.6.1: mistake book, achievement badges, boundary fixes.
{
  const cards = [0, 1, 2, 3].map((i) => ({
    q: "題目" + i, a: "answer" + i, tags: [], hint: "" }));
  const stats = {};
  const grade = (card, ...grades) => {
    const rec = stats[m.cardId(card)] || (stats[m.cardId(card)] = {});
    for (const g of grades) m.sm2Update(rec, g);
    return rec;
  };
  grade(cards[0], 1);
  grade(cards[1], 1, 1);
  grade(cards[2], 3);
  assert.deepEqual(m.mistakeCards(cards, stats).map((c) => c.q),
                   ["題目1", "題目0"]);  // weakest first
  assert.equal(m.mistakeSummary(cards, stats).mistakes, 2);
  assert.deepEqual(
    m.practiceScopeCards(cards, stats, "mistakes").map((c) => c.q),
    ["題目1", "題目0"]);
  assert.ok(m.PRACTICE_SCOPES.includes("mistakes"));
  assert.equal(m.cleanScope("mistakes"), "mistakes");
  // One correct demotes, two graduate.
  grade(cards[0], 3);
  assert.deepEqual(m.mistakeCards(cards, stats).map((c) => c.q),
                   ["題目1", "題目0"]);
  grade(cards[0], 3);
  assert.deepEqual(m.mistakeCards(cards, stats).map((c) => c.q),
                   ["題目1"]);
  // recent_results recorded + capped, last_wrong set.
  const rec = grade(cards[3], 1, 3, 1, 3, 1, 3, 1, 3, 1, 3, 1, 3);
  assert.equal(rec.recent_results.length, m.RECENT_RESULTS_MAX);
  assert.ok(rec.last_wrong);
  // Legacy records (no recent_results) still collect.
  const legacy = {};
  legacy[m.cardId(cards[0])] = { right: 1, wrong: 3, reps: 0 };
  legacy[m.cardId(cards[1])] = { right: 9, wrong: 1, reps: 4 };
  legacy[m.cardId(cards[2])] = { right: 5, wrong: 2, reps: 0 };
  assert.deepEqual(
    m.mistakeCards(cards, legacy).map((c) => c.q).sort(),
    ["題目0", "題目2"]);
  assert.deepEqual(m.mistakeCards([], {}), []);
  assert.equal(m.mistakeSummary([], {}).mistakes, 0);
  // cleanRecord heals recent_results junk.
  const healed = m.cleanStats({
    x: { right: 1, recent_results: [1, 0, "x", null, true] },
    y: { right: 1, recent_results: "junk" } });
  assert.deepEqual(healed.x.recent_results, [1, 0, 1]);
  assert.ok(!("recent_results" in healed.y));

  // Badges: 12, answers/streak/mastered/match, never re-lock.
  const daily = {};
  for (let d = 18; d <= 24; d++) {
    daily[`2026-12-${d}`] = { reviewed: 20, correct: 15 };
  }
  assert.equal(m.longestStreakDays(daily), 7);
  assert.equal(m.longestStreakDays({ bad: { reviewed: 9 } }), 0);
  const badges = m.achievementBadges(cards, {}, daily, 42.5);
  assert.equal(badges.length, 12);
  const byId = Object.fromEntries(badges.map((b) => [b.id, b]));
  assert.ok(byId.first_steps.unlocked);
  assert.ok(byId.answers_100.unlocked);       // 140 daily answers
  assert.ok(!byId.answers_500.unlocked);
  assert.ok(byId.streak_7.unlocked);          // longest, not current
  assert.ok(byId.match_60.unlocked);
  assert.ok(!byId.match_30.unlocked);
  assert.equal(m.achievementSummary(badges).total, 12);
  const none = m.achievementBadges([], {}, {}, "junk");
  assert.ok(none.every((b) => !b.unlocked && b.progress === 0));

  // Boundary fixes: bounded edit distance, junk backup/daily,
  // duplicate totals, heatmap cap, junk missed counters.
  assert.equal(m.editDistance("kitten", "sitting"), 3);
  assert.equal(m.editDistance("kitten", "sitting", 2), 3);
  assert.equal(m.editDistance("appel", "apple", 1), 1);
  const t0 = Date.now();
  assert.equal(m.checkTypedAnswer(
    "x".repeat(100000), "y".repeat(100)).result, "wrong");
  assert.ok(Date.now() - t0 < 1000);
  assert.equal(m.checkTypedAnswer("appel", "apple").result, "near");
  assert.throws(() => m.parseBackup(
    { kind: m.BACKUP_KIND, backup_version: [1], stats: {} }),
    /damaged/);
  assert.throws(() => m.parseBackup(
    { kind: m.BACKUP_KIND, backup_version: 99, stats: {} }),
    /newer/);
  const cleaned = m.cleanDaily({
    bad: { reviewed: 9 }, "2026-12-27": { reviewed: 2, correct: 1 } });
  assert.deepEqual(Object.keys(cleaned), ["2026-12-27"]);
  const dupStats = {};
  dupStats[m.cardId(cards[0])] = { right: 3, wrong: 1 };
  const summary = m.statsSummary(
    [cards[0], cards[0], cards[0]], dupStats, {}, 20);
  assert.equal(summary.right, 3);
  assert.equal(summary.wrong, 1);
  assert.equal(m.heatmapData({}, 100000).length, 53 * 7);
  const junkMissed = {};
  junkMissed[m.cardId(cards[0])] = { wrong: "3", right: "10" };
  assert.equal(m.filterCards(cards, junkMissed, "missed").length, 0);
}
console.log("mobile v3.6.1 mistake-book/badges tests OK");

// v3.6.2: Dictation, keyboard shortcuts, regression fixes.
{
  const plan = m.dictationPlan(
    { q: "首都？", a: "The capital is Paris.", tags: [] });
  assert.equal(plan.kind, "answer");
  assert.equal(plan.expected, "The capital is Paris.");
  const cloze = m.dictationPlan(
    { q: "The capital is [...].", a: "Paris", tags: [] });
  assert.equal(cloze.kind, "cloze");
  assert.ok(cloze.speakText.includes("Paris"));
  assert.equal(cloze.expected, "Paris");
  assert.equal(m.dictationPlan(
    { q: "![photo](x.png)", a: "Paris", tags: [] }), null);
  assert.equal(m.dictationHint("Paris").first, "P");
  assert.equal(m.cleanSpeechRate(0.65), 0.65);
  assert.equal(m.cleanSpeechRate("fast"), 1);
  const cards2 = [{ q: "首都？", a: "Paris", tags: [] }];
  const s = m.createTypedSession(cards2, "dictation");
  assert.equal(s.speakText, "Paris");
  assert.equal(s.requestHint().first, "P");
  const ev = s.answer("Paris");
  assert.equal(ev.grade, 2);  // hint used -> Hard
  assert.equal(s.report().firstTryCorrect, 0);
  const s2 = m.createTypedSession(cards2, "dictation");
  assert.equal(s2.answer("London").replay, true);
  assert.equal(s2.answer("Paris").grade, 2);
  const s3 = m.createTypedSession(cards2, "dictation");
  s3.answer("London"); s3.answer("Berlin");
  assert.equal(s3.phase, "copying");
  assert.equal(s3.answer("Paris").grade, 1);
  // shortcuts
  assert.equal(m.shortcutAction("?"), "shortcuts");
  assert.equal(m.shortcutAction("R", { shift: true }),
               "read_slow");
  assert.equal(m.shortcutAction("d", { typing: true }), null);
  assert.equal(m.shortcutAction("b",
               { optionsVisible: true }), "option_1");
  assert.equal(m.shortcutAction("2"), "grade_2");
  assert.ok(m.KEYBOARD_SHORTCUTS.length >= 25);
  // legacy mistake demotes before graduating
  const rec = { right: 1, wrong: 3, reps: 0 };
  assert.ok(m.mistakeScore(rec) > 0);
  m.sm2Update(rec, 3);
  assert.deepEqual(rec.recent_results, [0, 1]);
  assert.ok(m.mistakeScore(rec) > 0);
  m.sm2Update(rec, 3);
  assert.equal(m.mistakeScore(rec), 0);
  // junk data cannot unlock badges / sort first
  const badges = m.achievementBadges(
    [], {}, { bad: { reviewed: 9999 },
              "2026-02-30": { reviewed: 9999 } }, true);
  assert.ok(badges.every((b) => !b.unlocked));
  const junkRec = { right: 0, wrong: 2,
                    recent_results: [NaN, Infinity, true] };
  m.sm2Update(junkRec, 3);
  assert.ok(junkRec.recent_results.every(Number.isFinite));
}
console.log("mobile v3.6.2 dictation/shortcuts tests OK");

// v3.7.0: study plan, share packs, typing sprint, regression.
{
  // Local day keys: 00:30 local is that local day, never UTC's.
  assert.equal(m.localDayKey(new Date(2026, 11, 27, 0, 30)),
               "2026-12-27");
  assert.equal(m.isIsoDay("2026-02-30"), false);
  assert.equal(m.isIsoDay("2026-12-27"), true);
  // Junk dates / string counts cannot inflate statistics.
  const summary = m.statsSummary([], {}, {
    "2026-13-99": { reviewed: 500 },
    "2026-12-27": { reviewed: "3" } }, 20,
    new Date(2026, 11, 27));
  assert.equal(summary.totalReviewed, 3);
  // Multi-blank cloze needs every part.
  assert.notEqual(m.checkTypedForCard(
    "France", "France; Germany", true).result, "correct");
  assert.equal(m.checkTypedForCard(
    "France, Germany", "France; Germany", true).result,
    "correct");
  assert.equal(m.shortcutAction("v"), "sprint");
  assert.equal(m.shortcutAction("Spacebar"), "reveal");
  assert.equal(m.shortcutAction("v", { typing: true }), null);

  // Study plan forecast mirrors desktop numbers.
  const deck = Array.from({ length: 30 }, (_, i) =>
    ({ q: "q" + i, a: "a" + i, tags: [] }));
  const stats = {};
  stats[m.cardId(deck[0])] = { right: 2, wrong: 0, reps: 2,
    due: "2026-12-27", last: "2026-12-26" };
  const info = m.studyPlanForecast(deck, stats,
    { "2026-12-26": { reviewed: 10 } },
    { target_date: "2027-01-06", daily_new: 5,
      daily_review: 20 }, new Date(2026, 11, 27, 1, 47));
  assert.equal(info.status, "ahead");
  assert.equal(info.daysLeft, 10);
  assert.equal(info.unseen, 29);
  assert.equal(info.dueToday, 1);
  assert.equal(info.newQuota, 5);
  assert.equal(info.reviewQuota, 1);
  assert.equal(info.todayTarget, 6);
  assert.equal(info.projectedFinish, "2027-01-01");
  assert.equal(info.reminder.code, "streak_risk");
  assert.equal(info.forecast[1].reviewLoad, 5);
  const behind = m.studyPlanForecast(deck, {}, {},
    { target_date: "2026-12-30", daily_new: 1,
      daily_review: 1 }, new Date(2026, 11, 27));
  assert.equal(behind.status, "behind");
  assert.equal(m.cleanStudyPlan(null), null);
  assert.equal(m.cleanStudyPlan({}), null);
  assert.equal(m.studyPlanForecast([], {}, {}, null).status,
               "none");

  // Share pack + code round-trip (desktop-compatible format).
  const pack = m.makeSharePack([
    { q: "![cat](assets/cat.jpg) 這是什麼？", a: "貓",
      tags: ["Animal"], hint: "寵物" },
    { q: "首都 [...] 與 [...]", a: "法國; 德國" },
  ], "測試牌組");
  assert.equal(pack.kind, "cardmark-share");
  assert.equal(pack.card_count, 2);
  assert.equal(pack.images.length, 1);
  assert.equal(pack.images[0].reference, "assets/cat.jpg");
  const parsed = m.parseSharePack(JSON.stringify(pack));
  assert.equal(parsed.name, "測試牌組");
  assert.equal(parsed.cards[0].tags[0], "animal");
  const code = m.encodeShareCode(pack);
  assert.ok(code.startsWith("CM1."));
  assert.equal(m.decodeShareCode("朋友傳的 " + code).cardCount, 2);
  const text = m.shareText(pack, "zh");
  assert.ok(text.includes("匯入方式") && text.includes(code));
  assert.ok(m.shareText(pack, "en").includes("Import:"));
  assert.equal(m.sharePackPreview(pack).imageCount, 1);
  assert.throws(() => m.parseSharePack("{}"), /share pack/);
  assert.throws(() => m.decodeShareCode("nothing"), /share code/);

  // Typing sprint scoring / time-up / empty pool.
  let now = 1000;
  const game = m.createSprintGame(deck, 60, () => 0.5,
                                  () => now);
  const ev = game.submit(game.current.a);
  assert.equal(ev.result, "correct");
  assert.ok(ev.points >= 100);
  assert.equal(game.combo, 1);
  assert.equal(game.skip().result, "skipped");
  assert.equal(game.combo, 0);
  now += 61;
  assert.equal(game.done, true);
  assert.equal(game.submit("a0").result, "done");
  assert.equal(m.createSprintGame([], 60).done, true);
  assert.equal(m.cleanSprintSeconds("junk"), 60);
  // Backup carries the plan + sprint best (additive).
  const backup = m.makeBackup({ decks: [], cards: [],
    stats: {}, daily: {}, lang: "zh", theme: "light",
    mode: "all", dailyGoal: 20, folders: [],
    studyPlan: { target_date: "2027-01-15", daily_new: 5,
                 daily_review: 20 },
    sprintBest: 1234 });
  assert.equal(backup.app_version, "3.7.3");
  assert.equal(backup.settings.study_plan.daily_new, 5);
  assert.equal(backup.settings.sprint_best, 1234);
}
console.log("mobile v3.7.0 plan/share/sprint tests OK");

// v3.7.2: deck covers, today's picks, perf caches, regression.
{
  const deck = Array.from({ length: 30 }, (_, i) =>
    ({ q: "q" + i, a: "a" + i, tags: [] }));
  const stats = {};
  stats[m.cardId(deck[0])] = { right: 0, wrong: 2, reps: 0,
    due: "2026-12-20", recent_results: [0, 0] };
  for (let i = 1; i < 11; i++) {
    stats[m.cardId(deck[i])] = { right: 2, wrong: 0, reps: 2,
      due: "2026-12-20" };
  }
  const rec = m.todayRecommendation(deck, stats, {},
    { daily_new: 5, daily_review: 10 }, new Date(2026, 11, 27));
  assert.equal(rec.total, 15);
  assert.equal(rec.mistakes, 1);
  assert.equal(rec.due, 9);
  assert.equal(rec.new, 5);
  assert.equal(rec.cards[0].q, "q0");
  assert.equal(new Set(rec.cards.map((c) => m.cardId(c))).size, 15);
  // Stable per-day smart shuffle; new-card quota is a hard cap.
  const rec2 = m.todayRecommendation(deck, stats, {},
    { daily_new: 5, daily_review: 10 }, new Date(2026, 11, 27));
  assert.deepEqual(rec.cards.map((c) => c.q),
                   rec2.cards.map((c) => c.q));
  const fresh = m.todayRecommendation(deck, {}, {}, null,
                                      new Date(2026, 11, 27));
  assert.equal(fresh.new, m.TODAY_DEFAULT_NEW);
  assert.equal(fresh.total, m.TODAY_DEFAULT_NEW);
  assert.equal(m.todayRecommendation([], {}, {}, null).status,
               "empty");
  // Covers: derived default stable, set/clear, junk heals.
  const cover = m.deckCoverFor({}, "deck-1");
  assert.equal(cover.custom, false);
  assert.deepEqual(m.deckCoverFor(null, "deck-1"), cover);
  const covers = m.setDeckCover({}, "deck-1", "sky", "star");
  assert.equal(m.deckCoverFor(covers, "deck-1").colorHex,
               "#3B82F6");
  assert.equal(m.deckCoverFor(covers, "deck-1").custom, true);
  assert.deepEqual(m.setDeckCover(covers, "deck-1", null, null),
                   {});
  assert.deepEqual(m.cleanDeckCovers("junk"), {});
  assert.deepEqual(m.cleanDeckCovers({
    ok: { color: "mint", icon: "book" },
    bad: { color: "junk", icon: "book" } }),
    { ok: { color: "mint", icon: "book" } });
  // Backup carries covers (additive); junk settings heal.
  const backup = m.makeBackup({ decks: [], cards: [], stats: {},
    daily: {}, lang: "zh", theme: "light", mode: "all",
    dailyGoal: 20, folders: [], studyPlan: null, sprintBest: 0,
    deckCovers: covers });
  assert.deepEqual(backup.settings.deck_covers, covers);
  const parsed = m.parseBackup({ kind: "cardmark-backup",
    backup_version: 1, stats: {}, daily: "junk",
    settings: "junk" });
  assert.deepEqual(parsed.settings, {});
  assert.deepEqual(parsed.daily, {});
  // Regression heals: folder string decks, junk due, shortcut Y.
  assert.deepEqual(
    m.cleanFolders([{ name: "x", decks: "abc" }])[0].decks, []);
  assert.equal(m.isDue({ due: "junk" }), true);
  assert.equal(m.isDue({ due: "2026-13-99" }), true);
  assert.equal(m.shortcutAction("y"), "today");
  assert.equal(m.shortcutAction("y", { typing: true }), null);
  // Perf caches never serve stale values after edits.
  const card = { q: "before", a: "a", tags: [] };
  const idBefore = m.cardId(card);
  card.q = "after";
  assert.notEqual(m.cardId(card), idBefore);
  assert.equal(m.searchCards([card], "before").length, 0);
  assert.equal(m.searchCards([card], "after").length, 1);
  // UI wiring tokens.
  const fs = await import("node:fs");
  const path = await import("node:path");
  const mobileDir = path.join(
    path.dirname(new URL(import.meta.url).pathname), "..",
    "mobile");
  const html = fs.readFileSync(
    path.join(mobileDir, "index.html"), "utf8");
  const css = fs.readFileSync(
    path.join(mobileDir, "style.css"), "utf8");
  const appJs = fs.readFileSync(
    path.join(mobileDir, "app.js"), "utf8");
  for (const token of ['class="today-card"', 'id="today-start"',
                       'id="today-cover"', 'id="cover-sheet"',
                       'id="deck-cover"']) {
    assert.ok(html.includes(token), token);
  }
  for (const token of [".today-card", ".deck-item-cover",
                       "#cover-sheet", ".cover-swatch"]) {
    assert.ok(css.includes(token), token);
  }
  assert.ok(appJs.includes("renderTodayCard"));
  assert.ok(appJs.includes("openCoverSheet"));
}
console.log("mobile v3.7.2 cover/today/perf tests OK");

// v3.7.2: QA bug sweep — state healing/quarantine, import
// rename, cross-tab sync, session guards, Esc list, folder
// caps, __proto__ safety, share strictness, CSS layering.
{
  // H2: activeDeck integer validation + clamp.
  assert.equal(m.clampActiveDeck(1.5, 3), 1);
  assert.equal(m.clampActiveDeck(-2, 3), 0);
  assert.equal(m.clampActiveDeck(99, 3), 2);
  assert.equal(m.clampActiveDeck("x", 3), 0);
  assert.equal(m.clampActiveDeck(null, 3), 0);
  assert.equal(m.clampActiveDeck(true, 3), 0);
  assert.equal(m.clampActiveDeck(1, 0), 0);
  const three = [0, 1, 2].map((i) => ({
    name: "d" + i, cards: [{ q: "q" + i, a: "a" + i }] }));
  assert.equal(m.healState({ decks: three, activeDeck: 1.5 })
    .activeDeck, 1);
  assert.equal(m.healState({ decks: three, activeDeck: -9 })
    .activeDeck, 0);
  assert.equal(m.healState({ decks: three, activeDeck: 99 })
    .cards[0].q, "q2");

  // H2: card/deck content healing (q/a strings, tags array,
  // name string); unrecognisable state heals to null so the
  // loader quarantines it instead of crashing or discarding.
  const healed = m.healState({ decks: [
    { name: 7, cards: [
      { q: 42, a: { bad: true }, tags: "nope", hint: 9 },
      { q: "ok", a: "yes", tags: [1, " #Geo ", null, {}] },
      "junk", null, { q: "", a: "" }] },
    { name: { bad: true }, cards: "junk" },
    "junk deck",
  ], activeDeck: 0, stats: "junk", daily: [], lang: "fr",
    theme: "blue", mode: "bogus" });
  assert.equal(healed.decks.length, 2);
  assert.equal(healed.decks[0].name, "7");
  assert.equal(healed.decks[1].name, "Deck");
  assert.deepEqual(healed.decks[0].cards.map((c) => c.q),
                   ["42", "ok"]);
  assert.equal(healed.decks[0].cards[0].a, "");
  assert.deepEqual(healed.decks[0].cards[0].tags, []);
  assert.equal(healed.decks[0].cards[0].hint, "9");
  assert.deepEqual(healed.decks[0].cards[1].tags, ["1", "Geo"]);
  assert.deepEqual(healed.decks[1].cards, []);
  assert.equal(healed.lang, "zh");
  assert.equal(healed.theme, "light");
  assert.equal(healed.mode, "all");
  assert.deepEqual(healed.stats, {});
  assert.deepEqual(healed.daily, {});
  assert.equal(m.healState(42), null);
  assert.equal(m.healState({ foo: 1 }), null);
  assert.equal(m.healState([]), null);
  assert.equal(m.healState(null), null);
  // Junk decks fall back to a valid legacy cards array.
  assert.equal(m.healState({ decks: ["junk"],
    cards: [{ q: "q", a: "a" }] }).cards.length, 1);
  // __proto__ in stored state never pollutes Object.prototype.
  const protoState = m.healState(JSON.parse(
    '{"__proto__":{"polluted":1},"cards":[{"q":"q","a":"a"}]}'));
  assert.equal({}.polluted, undefined);
  assert.ok(Object.prototype.hasOwnProperty.call(
    protoState, "__proto__"));

  // H2: backup active_deck clamp + deck/card healing on
  // parse, merge and export.
  const backupJson = (active) => JSON.stringify({
    kind: "cardmark-backup", backup_version: 1, stats: {},
    daily: {}, active_deck: active,
    decks: [{ name: 5, cards: [{ q: 1, a: 2, tags: "x" }] },
            { name: "b", cards: [{ q: "q", a: "a" }] }] });
  assert.equal(m.parseBackup(backupJson(1.5)).active_deck, 1);
  assert.equal(m.parseBackup(backupJson(-5)).active_deck, 0);
  assert.equal(m.parseBackup(backupJson(99)).active_deck, 1);
  assert.equal(m.parseBackup(backupJson("x")).active_deck, 0);
  const parsedBackup = m.parseBackup(backupJson(0));
  assert.equal(parsedBackup.decks[0].name, "5");
  assert.deepEqual(parsedBackup.decks[0].cards,
    [{ q: "1", a: "2", tags: [], hint: "" }]);
  assert.equal(m.mergeBackupData({ stats: {}, daily: {} },
    parsedBackup, "overwrite").active_deck, 0);
  assert.equal(m.makeBackup({ decks: three, activeDeck: 99,
    cards: [], stats: {}, daily: {} }).active_deck, 2);
  assert.equal(m.makeBackup({ decks: three, activeDeck: 1.5,
    cards: [], stats: {}, daily: {} }).active_deck, 1);

  // H5: same-named .md imports rename and keep both decks;
  // a same-named batch lands every file, total is exact.
  assert.equal(m.uniqueDeckName("英文", ["英文"]), "英文 (2)");
  assert.equal(m.uniqueDeckName("英文", ["英文", "英文 (2)"]),
               "英文 (3)");
  assert.equal(m.uniqueDeckName("數學", ["英文"]), "數學");
  const plan = m.planMdImport(["英文"], [
    { name: "英文", cards: [{ q: "a", a: "1" },
                            { q: "b", a: "2" }] },
    { name: "英文", cards: [{ q: "c", a: "3" },
                            { q: "d", a: "4" },
                            { q: "e", a: "5" }] },
    { name: "數學", cards: [{ q: "f", a: "6" }] },
    { name: "空", cards: [] },
  ]);
  assert.deepEqual(plan.decks.map((d) => d.name),
                   ["英文 (2)", "英文 (3)", "數學"]);
  assert.deepEqual(plan.decks.map((d) => d.cards.length),
                   [2, 3, 1]);
  assert.equal(plan.total, 6);
  assert.deepEqual(plan.renamed.map((r) => r.to),
                   ["英文 (2)", "英文 (3)"]);

  // M8: merge daily cleaning + __proto__-safe assignment.
  const mergedDaily = m.mergeBackupData(
    { stats: {}, daily: { "2026-12-27":
        { reviewed: 2, correct: 1 } } },
    { stats: JSON.parse('{"__proto__":{"right":2}}'),
      daily: JSON.parse(
        '{"__proto__":{"reviewed":99,"correct":99},' +
        '"2026-13-99":{"reviewed":99,"correct":99},' +
        '"2026-12-27":{"reviewed":"7","correct":"x"},' +
        '"2026-12-28":{"reviewed":3,"correct":3}}'),
      settings: {} }, "merge");
  assert.deepEqual(Object.keys(mergedDaily.daily).sort(),
                   ["2026-12-27", "2026-12-28"]);
  assert.deepEqual(mergedDaily.daily["2026-12-27"],
                   { reviewed: 7, correct: 1 });
  assert.equal({}.reviewed, undefined);
  assert.equal(Object.getPrototypeOf(mergedDaily.daily),
               Object.prototype);
  assert.ok(Object.prototype.hasOwnProperty.call(
    mergedDaily.stats, "__proto__"));
  assert.equal(mergedDaily.stats["__proto__"].right, 2);
  assert.equal({}.right, undefined);
  const cleanedStats = m.cleanStats(JSON.parse(
    '{"__proto__":{"right":1},"ok":{"right":2}}'));
  assert.ok(Object.prototype.hasOwnProperty.call(
    cleanedStats, "__proto__"));
  assert.ok(JSON.stringify(cleanedStats).includes("__proto__"));
  assert.deepEqual(m.dailyEntry({}, "__proto__"),
                   { reviewed: 0, correct: 0 });

  // M10: folder caps enforced at creation/add time.
  assert.equal(m.MAX_FOLDERS, 50);
  assert.equal(m.MAX_FOLDER_DECKS, 100);
  const fifty = Array.from({ length: 50 }, (_, i) =>
    ({ id: "folder-" + (i + 1), name: "f" + i, decks: [] }));
  assert.equal(m.createFolder(fifty, "one more").folder, null);
  assert.equal(m.createFolder(fifty, "x").folders.length, 50);
  assert.equal(m.createFolder([], "x",
    Array.from({ length: 150 }, (_, i) => "deck-" + i))
    .folder.decks.length, 100);
  const fullFolder = [{ id: "folder-1", name: "full",
    decks: Array.from({ length: 100 }, (_, i) => "deck-" + i) }];
  const toggledFull = m.toggleDeckInFolder(
    fullFolder, "folder-1", "deck-new");
  assert.equal(toggledFull.member, false);
  assert.equal(toggledFull.full, true);
  assert.equal(toggledFull.folders[0].decks.length, 100);

  // L2/L6: code-point hints, hasOwn separator decoding.
  const emojiHint = m.hintFor({ q: "q", a: "😀😀😀x", tags: [] });
  assert.ok(emojiHint.includes("開頭是「😀」"), emojiHint);
  assert.ok(emojiHint.includes("共 4 字"), emojiHint);
  assert.equal(m.decodeSeparator("__proto__", "term"),
               "__proto__");
  assert.equal(m.decodeSeparator("constructor", "card"),
               "constructor");
  assert.equal(m.decodeSeparator("tab", "term"), "\t");
  assert.equal(m.decodeSeparator("newline", "card"), "\n");

  // L7: share images type check + strict share_version.
  const pack = m.makeSharePack(
    [{ q: "q", a: "a", tags: [] }], "deck");
  assert.throws(() => m.parseSharePack(
    { ...pack, images: "assets/cat.jpg" }), /images are damaged/);
  assert.throws(() => m.parseSharePack(
    { ...pack, images: { reference: "x" } }),
    /images are damaged/);
  for (const bad of ["1", 1.5, 0, undefined, null, "1abc"]) {
    assert.throws(() => m.parseSharePack(
      { ...pack, share_version: bad }), /bad version/,
      String(bad));
  }
  assert.throws(() => m.parseSharePack(
    { ...pack, share_version: 2 }), /newer/);
  assert.equal(m.parseSharePack(pack).cardCount, 1);

  // UI wiring: CSS layering, night first paint, SW scope,
  // session guards, Esc list, sync, confirm, rename import.
  const fs = await import("node:fs");
  const path = await import("node:path");
  const mobileDir = path.join(
    path.dirname(new URL(import.meta.url).pathname), "..",
    "mobile");
  const html = fs.readFileSync(
    path.join(mobileDir, "index.html"), "utf8");
  const css = fs.readFileSync(
    path.join(mobileDir, "style.css"), "utf8");
  const appJs = fs.readFileSync(
    path.join(mobileDir, "app.js"), "utf8");
  const sw = fs.readFileSync(
    path.join(mobileDir, "sw.js"), "utf8");
  const zIndex = (selector) => {
    // Last matching rule wins in the cascade (overrides count).
    const matches = [...css.matchAll(new RegExp(
      selector.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") +
      "\\{[^}]*z-index:(\\d+)", "g"))];
    return matches.length
      ? Number(matches[matches.length - 1][1]) : null;
  };
  // H1/H3/H4/L10 CSS.
  assert.ok(css.includes("[hidden]{display:none!important}"));
  assert.ok((css.match(/--badge:/g) || []).length >= 2);
  assert.ok(zIndex("#goal-sheet") > zIndex("#stats-page"),
            "goal sheet above stats page");
  assert.ok(zIndex("#toast") > zIndex("#cover-sheet"),
            "toast above cover sheet");
  assert.ok(zIndex("#toast") > 31);
  assert.match(css, /#sprint-page\{[^}]*max-width:560px/);
  // L10: inline night-theme script before the stylesheet.
  assert.ok(html.indexOf("cardmark.mobile.v1") >= 0);
  assert.ok(html.indexOf("cardmark.mobile.v1") <
            html.indexOf('rel="stylesheet"'));
  assert.ok(html.includes('dataset.theme = "night"'));
  assert.ok(html.includes('html[data-theme="night"]'));
  assert.ok(!html.includes("<select"));
  // M13: SW deletes only its own caches; version untouched.
  assert.ok(sw.includes('k.startsWith("cardmark-")'));
  assert.ok(sw.includes('const CACHE = "cardmark-v3.7.3"'));
  // H2/H6: quarantine + legacy retry + storage sync.
  assert.ok(appJs.includes('storageKey + ".corrupt"'));
  assert.ok(appJs.indexOf("readStoredState(KEY)") <
            appJs.indexOf("readStoredState(LEGACY_KEY)"));
  assert.ok(appJs.includes('addEventListener("storage"'));
  assert.ok(appJs.includes("healState(JSON.parse(e.newValue))"));
  assert.ok(appJs.includes("storageSynced"));
  // H5: rename import, never overwrite by name.
  assert.ok(appJs.includes("planMdImport("));
  assert.ok(appJs.includes("importRenamed"));
  assert.ok(!appJs.includes("state.decks[existing].cards"));
  // M1/M2/M3/M5: feedback clear, token guards, exam timer.
  assert.ok((appJs.match(/mcFeedback = "";/g) || []).length >= 8);
  assert.ok(appJs.includes("tokenAtAnswer !== sessionToken"));
  assert.ok(appJs.includes("snap.token !== sessionToken"));
  assert.ok(appJs.includes("token: sessionToken"));
  const mcHandler = appJs.slice(
    appJs.indexOf('$("mc-mode").addEventListener'),
    appJs.indexOf('$("exam-mode").addEventListener'));
  assert.ok(mcHandler.includes("clearInterval(examTimer)"));
  assert.ok(mcHandler.includes('$("exam-bar").hidden = true'));
  assert.ok(mcHandler.includes("exam = null"));
  // M4: completion screen + report survive lang/theme.
  assert.ok(appJs.includes("doneScreen = report ? {"));
  assert.ok(appJs.includes("doneScreen.text()"));
  assert.ok(appJs.includes("renderTestReport("));
  assert.ok(appJs.includes("refreshAfterLangTheme"));
  assert.ok(appJs.includes("lastTestReport"));
  // M9: Esc closes every overlay, topmost first.
  const escList = appJs.slice(
    appJs.indexOf('if (action === "close")'),
    appJs.indexOf('if (action === "shortcuts")'));
  for (const id of ["match-page", "exam-sheet", "backup-sheet",
                    "browser-sheet", "goal-sheet",
                    "folder-edit-sheet", "test-report-sheet",
                    "confirm-sheet", "stats-page"]) {
    assert.ok(escList.includes(`"${id}"`), id);
  }
  assert.ok(escList.indexOf('"confirm-sheet"') <
            escList.indexOf('"folder-sheet"'));
  assert.ok(escList.indexOf('"goal-sheet"') <
            escList.indexOf('"stats-page"'));
  // M10: folder delete confirm + cap toasts.
  assert.ok(appJs.includes('askConfirm(t("folderDeleteConfirm"'));
  assert.ok(appJs.includes('t("folderLimit"'));
  assert.ok(appJs.includes('t("folderDeckLimit"'));
  // L1: t() replacer function, no $-pattern substitution.
  assert.ok(appJs.includes('String(vars[name] ?? "")'));
  assert.ok(!appJs.includes('s.replace("{" + name + "}", v)'));
  // House rules: no native dialogs.
  assert.ok(!/(^|[^A-Za-z])confirm\(/.test(appJs));
  assert.ok(!/(^|[^A-Za-z])alert\(/.test(appJs));
}
console.log("mobile v3.7.2 QA sweep tests OK");

// v3.7.3: session persistence, focus trap, exam lock.
{
  const now = 1_700_000_000_000;
  const deck = { id: "d1", name: "Deck", cards: m.parseDeck(
    "Q: q1\nA: a1\n\nQ: q2\nA: a2\n\nQ: q3\nA: a3\n") };
  const ids = deck.cards.map((c) => m.cardId(c));
  const rec = m.makePersistedSession({
    deckId: "d1", deckName: "Deck", mode: "all",
    practiceKind: "normal", queueIds: ids, index: 1,
    reviewed: 1, correct: 1, revealed: true }, now);
  assert.ok(rec);
  assert.equal(rec.revealed, false);  // never persisted
  assert.ok(!JSON.stringify(rec).includes("a1"));  // no answers
  // exam / learn / finished never persist
  assert.equal(m.makePersistedSession({
    practiceKind: "exam", queueIds: ids, index: 0 }, now), null);
  assert.equal(m.makePersistedSession({
    practiceKind: "normal", queueIds: ids, index: 0,
    exam: {} }, now), null);
  assert.equal(m.makePersistedSession({
    practiceKind: "learn", queueIds: ids, index: 0 }, now), null);
  assert.equal(m.makePersistedSession({
    practiceKind: "normal", queueIds: ids, index: 3 }, now), null);
  // parse: corrupt / expired / future / forged dropped silently
  assert.equal(m.parsePersistedSession("{junk", now), null);
  assert.equal(m.parsePersistedSession(
    JSON.stringify(rec), now + 25 * 3600 * 1000), null);
  assert.equal(m.parsePersistedSession(
    JSON.stringify({ ...rec, savedAt: now + 3600 * 1000 }), now), null);
  assert.equal(m.parsePersistedSession(
    JSON.stringify({ ...rec, practiceKind: "exam" }), now), null);
  const forged = m.parsePersistedSession(
    JSON.stringify({ ...rec, answer: "a1" }), now);
  assert.ok(forged && !("answer" in forged));
  // validate against live decks; deleted card before index skipped
  const ok = m.validatePersistedSession(rec, [deck], now);
  assert.equal(ok.index, 1);
  assert.equal(ok.revealed, false);
  const shrunk = { ...deck, cards: deck.cards.slice(1) };
  const ok2 = m.validatePersistedSession(rec, [shrunk], now);
  assert.equal(ok2.cards.length, 2);
  assert.equal(ok2.index, 0);  // lands on first surviving >= saved
  assert.equal(m.validatePersistedSession(rec, [], now), null);
  // focus trap arithmetic
  assert.equal(m.focusTrapTarget(3, 2, false), 0);
  assert.equal(m.focusTrapTarget(3, 0, true), 2);
  assert.equal(m.focusTrapTarget(3, 1, false), null);
  assert.equal(m.focusTrapTarget(3, -1, false), 0);
  assert.equal(m.focusTrapTarget(3, -1, true), 2);
  assert.equal(m.focusTrapTarget(0, 0, false), null);
  // exam lock gate
  assert.deepEqual(m.examLockGate(null),
                   { locked: false, showAnswers: true });
  assert.deepEqual(m.examLockGate({}),
                   { locked: true, showAnswers: false });
  assert.equal(m.isExamLocked(null), false);
  // wiring locks
  const appJs = require("node:fs").readFileSync(
    new URL("../mobile/app.js", import.meta.url), "utf8");
  assert.ok(appJs.includes("cardmark.mobile.session.v1"));
  assert.ok(appJs.includes("activateFocusTrap"));
  assert.ok(appJs.includes("refreshExamLock"));
  assert.ok(appJs.includes('t("examLocked")'));
}
console.log("mobile v3.7.3 session/focus/exam-lock tests OK");
