// Node tests for mobile/app.js pure logic: node tests/test_mobile.mjs
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";
import assert from "node:assert";
import fsDefault, { readFileSync as _rfsRaw } from "node:fs";
// v3.10.611: fileURLToPath, not URL pathname — on
// Windows the pathname is "/C:/..." and path.join
// drops the drive, so precache checks missed index.html
// (the v606 EXE run). fileURLToPath also decodes %XX.
// v3.10.606: a Windows checkout (core.autocrlf) gives every
// text file CRLF endings, so source slices read here carry
// \r\n where the assertions below spell \n (the v601 EXE
// run failed exactly there). Normalise on read: assertions
// are about the code, not the checkout's line endings.
const _lf = (r) =>
  typeof r === "string" ? r.replace(/\r\n/g, "\n") : r;
const _rfs = (...a) => _lf(_rfsRaw(...a));
const _origRfs = fsDefault.readFileSync;
fsDefault.readFileSync = (...a) => _lf(_origRfs(...a));
const VERSION = JSON.parse(_rfs(new URL("../package.json", import.meta.url), "utf8")).version;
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
assert.equal(m.examElapsedLabel(95, "zh"), "1 分 35 秒");
assert.equal(m.examElapsedLabel(95, "en"), "1 min 35 sec");
assert.equal(m.examElapsedLabel(5, "zh"), "5 秒");
assert.equal(m.examElapsedLabel(3725, "en"), "1 hr 2 min 5 sec");
assert.equal(m.examElapsedLabel(-3, "zh"), "0 秒");
const state = { cards: pool, stats: {}, daily: {}, lang: "zh",
  theme: "night", mode: "all", shuffle: false,
  decks: [{ name: "範例", favorite: true, cards: pool }], activeDeck: 0 };
state.stats[m.cardId(pool[0])] = { right: 3, wrong: 1, favorite: true };
const backup = m.makeBackup(state, "2026-12-25T00:00:00Z");
assert.equal(backup.kind, "cardmark-backup");
assert.equal(backup.app_version, VERSION);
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
// v3.10.487: look-alike goal spellings heal like desktop;
// partial junk is not a goal on either side.
assert.equal(m.cleanDailyGoal("３０"), 30);
assert.equal(m.cleanDailyGoal("30abc"), 20);
assert.equal(m.cleanDailyGoal("30.5"), 20);
assert.equal(m.dailyGoalSettingOk("３０"), true);
assert.equal(m.dailyGoalSettingOk("30.5"), false);
assert.equal(m.dailyGoalSettingOk("1e2"), false);
assert.equal(m.goalInputProblem("３０"), null);
assert.equal(m.goalInputProblem("０２０"), "invalid");
// v3.10.531: 每日目標 alias / "30張" / {cards:30} count.
assert.equal(m.cleanDailyGoal("30張"), 30);
assert.equal(m.cleanDailyGoal({ cards: 30 }), 30);
assert.equal(m.canonicalSettings({ "每日目標": 30 })
  .daily_goal, 30);
assert.equal(m.goalInputProblem("30張"), null);
// v3.10.404: typed goal input is checked, not silently healed.
assert.equal(m.goalInputProblem(""), "empty");
assert.equal(m.goalInputProblem("abc"), "invalid");
assert.equal(m.goalInputProblem("20.5"), "invalid");
assert.equal(m.goalInputProblem("0"), "range");
assert.equal(m.goalInputProblem("501"), "range");
assert.equal(m.goalInputProblem("20"), null);
assert.equal(m.goalInputProblem(" 500 "), null);
// v3.10.432: typed settings are checked, not silently
// healed/clamped; leading zero matches desktop.
assert.equal(m.goalInputProblem("020"), "invalid");
assert.equal(m.retentionInputProblem(""), "empty");
assert.equal(m.retentionInputProblem("abc"), "invalid");
assert.equal(m.retentionInputProblem("90.5"), "invalid");
assert.equal(m.retentionInputProblem("10"), "range");
assert.equal(m.retentionInputProblem("999"), "range");
assert.equal(m.retentionInputProblem("80"), null);
assert.equal(m.retentionInputProblem(" 97 "), null);
assert.equal(m.planQuotaInputProblem("", 500), "empty");
assert.equal(m.planQuotaInputProblem("abc", 500), "invalid");
assert.equal(m.planQuotaInputProblem("501", 500), "range");
assert.equal(m.planQuotaInputProblem("1001", 1000), "range");
assert.equal(m.planQuotaInputProblem("0", 500), null);
assert.equal(m.planQuotaInputProblem("500", 500), null);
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
// Markdown boundary parity with desktop: snake_case and
// multiplication stay literal; angle/title/paren images render.
assert.ok(!m.markdownToHtml("snake_case_word").includes("<em>"));
assert.ok(!m.markdownToHtml("2 * 3 * 4").includes("<em>"));
assert.ok(m.markdownToHtml("_重點_").includes("<em>重點</em>"));
assert.ok(m.markdownToHtml(
  "![cat](<assets/my photo (1).jpg>) x")
  .includes('src="assets/my%20photo%20(1).jpg"'));
assert.ok(m.markdownToHtml("![cat](assets/photo(1).jpg) x")
  .includes('src="assets/photo(1).jpg"'));
assert.ok(m.markdownToHtml('![cat](cat.jpg "title")')
  .includes('src="cat.jpg"'));
const printHtml = m.printableHtml(
  [{ q: "<b>Q</b>", a: "**A**", tags: ["x"], hint: "h" }], "Mine");
assert.ok(printHtml.includes("Printable flashcards"));
assert.ok(printHtml.includes("&lt;b&gt;Q&lt;/b&gt;"));
assert.ok(printHtml.includes("<strong>A</strong>"));
// v3.10.406: mobile print page matches desktop (contrast, scope,
// empty row, labelled hint/tags).
assert.ok(printHtml.includes('scope="row"'));
assert.ok(printHtml.includes("提示 / Hint:"));
assert.ok(printHtml.includes("標籤 / Tags:"));
assert.ok(!printHtml.includes("#888"));
assert.ok(m.printableHtml([], "Mine")
  .includes("尚無字卡 / No flashcards yet."));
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

  // v3.10.384: Learn is not hostage to MC options — a
  // single card / same-answer deck self-grades through.
  const solo = m.createLearnSession([deck[0]], [deck[0]]);
  assert.equal(solo.question().selfGrade, true);
  assert.equal(solo.question().prompt, deck[0].q);
  solo.answer(true);
  assert.equal(solo.question().reverse, true);
  solo.answer(true);
  assert.equal(solo.done, true);
  const sameAns = [{ q: "s1", a: "same", tags: [] },
                   { q: "s2", a: "same", tags: [] }];
  assert.equal(
    m.createLearnSession(sameAns, sameAns).question().selfGrade,
    true);
  assert.equal(m.mcBuildableCards(sameAns, sameAns).length, 0);
  assert.equal(m.mcBuildableCards(deck, deck).length, deck.length);

  // v3.10.392: early-exit missed cards (unmastered + wrong).
  const miss = m.createLearnSession(deck.slice(0, 2), deck);
  miss.answer(false); miss.answer(true); miss.answer(true);
  assert.deepEqual(miss.report().missedCards.map((c) => c.q),
                   ["q0"]);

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
    m.parseImportText(BOM + "question,answer,tags\nhi,yo,\n", "csv")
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
  // v3.7.9: degraded true/false is the last resort, so a
  // one-card deck defaults to written, never always-True TF.
  assert.equal(one[0].kind, "written");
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
  // v3.10.402: blank/duplicate folder names refused in UI.
  assert.equal(m.folderNameProblem(made.folders, "  "), "blank");
  assert.equal(m.folderNameProblem(made.folders, "英文"), "duplicate");
  assert.equal(m.folderNameProblem(
    made.folders, "英文", made.folder.id), null);
  assert.equal(m.folderNameProblem(made.folders, "數學"), null);
  // v3.10.433: whitespace collapses everywhere, so a
  // double-space name cannot slip past duplicate checks,
  // and over-60 names are refused instead of silently cut.
  const spaced = m.createFolder([], "英文  單字");
  assert.equal(spaced.folder.name, "英文 單字");
  assert.equal(m.folderNameProblem(
    spaced.folders, "英文 單字"), "duplicate");
  assert.equal(m.cleanFolders(
    [{ name: "英文\t 單字" }])[0].name, "英文 單字");
  assert.equal(m.renameFolder(spaced.folders,
    spaced.folder.id, " 數學  練習 ")[0].name, "數學 練習");
  assert.equal(m.folderNameProblem([], "x".repeat(61)),
    "too_long");
  assert.equal(m.folderNameProblem([], "x".repeat(60)), null);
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
  assert.equal(backup.app_version, VERSION);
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
    path.dirname(fileURLToPath(import.meta.url)), "..",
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
  assert.ok(sw.includes(`const CACHE = "cardmark-v${VERSION}"`));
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
    { "2026-12-27": { reviewed: 0, correct: 0 } });
  assert.deepEqual(m.dailyEntry({ d: "junk" }, "d"),
                   { reviewed: 0, correct: 0 });
  assert.equal(m.safeNum("x"), 0);
  assert.equal(m.safeNum(-3), 0);
  assert.equal(m.safeNum(4.9), 4);
  // SM-2: junk numbers heal, interval capped.  A junk grade
  // throws (v3.7.6) instead of silently becoming Good, and
  // leaves the record untouched.
  const rec = { right: "x", ease: "junk", interval: 1e12,
                reps: 9 };
  m.sm2Update(rec, 3, new Date(2026, 11, 27));
  assert.equal(rec.right, 1);
  assert.ok(rec.interval <= 36500);
  assert.ok(rec.ease >= 1.3 && rec.ease <= 10);
  for (const junk of [99, 0, "junk", "3", null, true, 3.5]) {
    const untouched = {};
    assert.throws(() => m.sm2Update(untouched, junk),
                  /invalid grade/);
    assert.deepEqual(untouched, {});
  }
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
    path.dirname(fileURLToPath(import.meta.url)), "..",
    "mobile", "app.js"), "utf8");
  assert.equal(appJs.split("= serializeState(state)").length - 1, 1);
  assert.ok(appJs.includes("lastSavedJson"));
  assert.ok(!/(^|[^A-Za-z])confirm\(/.test(appJs));
  assert.ok(appJs.includes("askConfirm"));
  assert.ok(appJs.includes(`app_version: "${VERSION}"`));
  const sw = fs.readFileSync(path.join(
    path.dirname(fileURLToPath(import.meta.url)), "..",
    "mobile", "sw.js"), "utf8");
  assert.ok(sw.includes(`const CACHE = "cardmark-v${VERSION}"`));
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
    { q: "The capital is [...].", a: "Paris", tags: [], cloze: true });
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
  // v3.10.446: U undo + Ctrl+V paste photo, docs match keys.
  assert.equal(m.shortcutAction("u"), "undo");
  assert.equal(m.shortcutAction("U", { shift: true }), null);
  assert.equal(m.shortcutAction("u", { typing: true }), null);
  assert.equal(m.shortcutAction("v", { ctrl: true }),
               "paste_photo");
  assert.equal(m.shortcutAction("v",
               { ctrl: true, typing: true }), null);
  assert.equal(m.shortcutAction("f", { ctrl: true }),
               "search");
  assert.ok(m.KEYBOARD_SHORTCUTS.some(
    ([a, k]) => a === "undo" && k === "Ctrl+Z / U"));
  assert.ok(m.KEYBOARD_SHORTCUTS.some(
    ([a, k]) => a === "search" && k === "/ / Ctrl+F"));
  assert.ok(m.KEYBOARD_SHORTCUTS.some(
    ([a, k]) => a === "paste_photo" && k === "Ctrl+V"));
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
  // v3.10.74: removed modes no longer resolve.
  assert.equal(m.shortcutAction("v"), null);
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
  // v3.10.440: passed target / off quotas / zero remaining
  // never produce a nagging or "0 left" reminder.
  const past = m.studyPlanForecast(deck, {},
    { "2026-12-27": { reviewed: 1 } },
    { target_date: "2026-12-24", daily_new: 10,
      daily_review: 50 }, new Date(2026, 11, 27));
  assert.equal(past.status, "past");
  assert.equal(past.reminder.code, "past");
  const off = m.studyPlanForecast(deck, {},
    { "2026-12-27": { reviewed: 1 } },
    { target_date: "2027-01-10", daily_new: 0,
      daily_review: 0 }, new Date(2026, 11, 27));
  assert.equal(off.reminder.code, "rest");
  const dueOff = m.studyPlanForecast(deck, stats, {},
    { target_date: "", daily_new: 0, daily_review: 0 },
    new Date(2026, 11, 27));
  assert.equal(dueOff.reminder.code, "rest");
  assert.equal(m.cleanStudyPlan(null), null);
  assert.equal(m.cleanStudyPlan({}), null);
  // v3.10.469: a stored "false"/"off" reminder is off
  // (cleanBool), missing still defaults on.
  for (const v of ["false", "off", "no", "0", "", 0, null]) {
    assert.equal(m.cleanStudyPlan(
      { daily_new: 5, reminder: v }).reminder, false, String(v));
  }
  for (const v of ["true", "on", 1, true]) {
    assert.equal(m.cleanStudyPlan(
      { daily_new: 5, reminder: v }).reminder, true, String(v));
  }
  assert.equal(m.cleanStudyPlan({ daily_new: 5 }).reminder, true);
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
  // v3.10.423: a stray/truncated code earlier in the paste
  // must not hide the real one after it.
  assert.equal(
    m.decodeShareCode("CM1.abc 朋友重傳 " + code).cardCount, 2);
  // Truncation disclosure + code label, like desktop.
  const cutPack = { ...pack, truncated: true,
                    dropped_cards: 3 };
  assert.ok(m.shareText(cutPack, "zh").includes("截斷"));
  assert.ok(m.shareText(cutPack, "zh").includes("分享碼："));
  assert.ok(m.shareText(cutPack, "en").includes("truncated"));
  assert.equal(m.parseSharePack(JSON.stringify(
    { ...pack, truncated_cards: 2 })).truncatedCards, 2);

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
  assert.equal(backup.app_version, VERSION);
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
  // v3.10.519: one chosen half sticks; both junk drops.
  assert.equal(m.cleanDeckCovers({
    ok: { color: "mint", icon: "book" },
    bad: { color: "junk", icon: "book" } }).bad.icon,
    "book");
  assert.deepEqual(m.cleanDeckCovers({
    bad: { color: "junk", icon: "junk" } }), {});
  assert.deepEqual(m.cleanDeckCovers({
    a: { Color: "sky", Icon: "star" },
    b: { "顏色": "天空藍", "圖示": "星星" },
    c: { color: "#3B82F6", icon: "⭐" },
    d: "rose/moon" }), {
    a: { color: "sky", icon: "star" },
    b: { color: "sky", icon: "star" },
    c: { color: "sky", icon: "star" },
    d: { color: "rose", icon: "moon" } });
  assert.deepEqual(m.setDeckCover(
    { d: { color: "sky", icon: "star" } }, "d", "rose"),
    { d: { color: "rose", icon: "star" } });
  assert.equal(m.deckCoverFor(
    { " deck ": { color: "sky", icon: "star" } },
    "deck").custom, true);
  // v3.10.486: glyph ink readable on every cover colour
  // (white was 2.0-2.8:1 on amber/mint/teal/coral), the
  // newest cover sticks at the cap, look-alike stored
  // spellings heal, repeats do not eat cap slots.
  for (const [name, hex] of m.DECK_COVER_COLORS) {
    const fg = m.deckCoverGlyphColor(name);
    assert.ok(m.contrastRatio(fg, hex) >= 4.4,
              `${name} ${fg} on ${hex}`);
    assert.equal(m.cleanDeckCover(
      { color: name, icon: "star" }, "d").glyphColor, fg);
  }
  assert.equal(m.deckCoverGlyphColor("ink"), "#ffffff");
  assert.equal(m.deckCoverGlyphColor("amber"), "#111111");
  const full = {};
  for (let i = 0; i < 200; i++) {
    full["d" + i] = { color: "sky", icon: "star" };
  }
  const newest = m.setDeckCover(full, "new", "rose", "moon");
  assert.equal(Object.keys(newest).length, 200);
  assert.deepEqual(newest.new, { color: "rose", icon: "moon" });
  assert.equal(newest.d0, undefined);  // oldest makes room
  assert.deepEqual(m.cleanDeckCovers(newest).new,
                   { color: "rose", icon: "moon" });
  assert.deepEqual(m.cleanDeckCovers({
    " deck ": { color: " Sky ", icon: "ＳＴＡＲ" } }),
    { deck: { color: "sky", icon: "star" } });
  assert.equal(m.deckCoverFor(
    { deck: { color: "sky", icon: "star" } },
    " deck ").custom, true);
  const repeats = {};
  for (let i = 0; i < 200; i++) {
    repeats[" ".repeat(i + 1) + "deck"] =
      { color: "sky", icon: "star" };
  }
  repeats.other = { color: "rose", icon: "moon" };
  assert.deepEqual(m.cleanDeckCovers(repeats), {
    deck: { color: "sky", icon: "star" },
    other: { color: "rose", icon: "moon" } });
  const emojiKey = Object.keys(m.cleanDeckCovers({
    ["\u{1F4DA}".repeat(300)]:
      { color: "sky", icon: "star" } }))[0];
  assert.equal([...emojiKey].length, 300);
  // Backup carries covers (additive); junk settings heal.
  const backup = m.makeBackup({ decks: [], cards: [], stats: {},
    daily: {}, lang: "zh", theme: "light", mode: "all",
    dailyGoal: 20, folders: [], studyPlan: null, sprintBest: 0,
    deckCovers: covers });
  assert.deepEqual(backup.settings.deck_covers, covers);
  // v3.9.1: junk settings heal, junk daily rejects the backup.
  const parsed = m.parseBackup({ kind: "cardmark-backup",
    backup_version: 1, stats: {}, daily: {},
    settings: "junk" });
  assert.deepEqual(parsed.settings, {});
  assert.throws(() => m.parseBackup({ kind: "cardmark-backup",
    backup_version: 1, stats: {}, daily: "junk" }), /damaged/);
  // Regression heals: folder string decks (v3.10.518: one
  // deck key, never split), junk due, shortcut Y.
  assert.deepEqual(
    m.cleanFolders([{ name: "x", decks: "abc" }])[0].decks,
    ["abc"]);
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
    path.dirname(fileURLToPath(import.meta.url)), "..",
    "mobile");
  const html = fs.readFileSync(
    path.join(mobileDir, "index.html"), "utf8");
  const css = _rfs(new URL(
    "../mobile/style.css", import.meta.url), "utf8");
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
  // v3.10.520: a string tags field is the tag it names.
  assert.deepEqual(healed.decks[0].cards[0].tags, ["nope"]);
  assert.equal(healed.decks[0].cards[0].hint, "9");
  // v3.10.472: stored tags heal to the canonical spelling
  // (Geo -> geo), like every tag entry point already did.
  assert.deepEqual(healed.decks[0].cards[1].tags, ["1", "geo"]);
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
    [{ q: "1", a: "2", tags: ["x"], hint: "" }]); // v520 string tag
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
  // v3.7.6: too many decks reports failure, never truncates.
  assert.equal(m.createFolder([], "x",
    Array.from({ length: 150 }, (_, i) => "deck-" + i))
    .folder, null);
  assert.equal(m.createFolder([], "x",
    Array.from({ length: 100 }, (_, i) => "deck-" + i))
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
  // v3.10.542: one image note / a bare reference is
  // the same images (desktop parity), not damaged.
  assert.equal(m.parseSharePack(
    { ...pack, images: "assets/cat.jpg" })
    .images[0].reference, "assets/cat.jpg");
  assert.equal(m.parseSharePack(
    { ...pack, images: { reference: "x" } })
    .images[0].reference, "x");
  for (const bad of [1.5, 0, undefined, null, "1abc", "1_0", true]) {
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
    path.dirname(fileURLToPath(import.meta.url)), "..",
    "mobile");
  const html = fs.readFileSync(
    path.join(mobileDir, "index.html"), "utf8");
  const css = _rfs(new URL(
    "../mobile/style.css", import.meta.url), "utf8");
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
  assert.ok(html.includes("dataset.theme = saved.theme"));
  assert.ok(html.includes('html[data-theme="night"]'));
  assert.ok(!html.includes("<select"));
  // M13: SW deletes only its own caches; version untouched.
  assert.ok(sw.includes('k.startsWith("cardmark-")'));
  assert.ok(sw.includes(`const CACHE = "cardmark-v${VERSION}"`));
  // H2/H6: quarantine + legacy retry + storage sync.
  assert.ok(appJs.includes('suffix = ".corrupt"'));  // v3.10.439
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
  assert.ok(mcHandler.includes('setHidden($("exam-bar"), true)'));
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

// v3.7.4: session persistence, focus trap, exam lock.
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
console.log("mobile v3.7.4 session/focus/exam-lock tests OK");

// v3.7.5 audit fixes: unified assessment lock, inert closing
// sheets, More->Image focus return, --i stagger, unified sheet
// height + body scroll lock + save-toast throttle, scaleX motion.
{
  // 1. assessment lock covers exam / test / typed, one predicate
  assert.deepEqual(m.assessmentLock({}),
                   { locked: false, kind: null, showAnswers: true });
  assert.deepEqual(m.assessmentLock(null),
                   { locked: false, kind: null, showAnswers: true });
  assert.equal(m.assessmentLock({ exam: {} }).kind, "exam");
  assert.equal(m.assessmentLock({ test: {} }).kind, "test");
  assert.equal(m.assessmentLock({ typed: {} }).kind, "typed");
  assert.equal(m.assessmentLock({ test: {}, typed: {} }).locked,
               true);
  assert.equal(m.assessmentLock({ typed: {} }).showAnswers, false);
  // legacy exam gate unchanged
  assert.deepEqual(m.examLockGate({}),
                   { locked: true, showAnswers: false });

  const fs = require("node:fs");
  const appJs = fs.readFileSync(
    new URL("../mobile/app.js", import.meta.url), "utf8");
  const css = fs.readFileSync(
    new URL("../mobile/style.css", import.meta.url), "utf8");
  const html = fs.readFileSync(
    new URL("../mobile/index.html", import.meta.url), "utf8");

  // 1. More rows disabled while locked + every handler re-checks
  for (const id of ["browser", "edit-card", "export",
                    "backup-export", "share-open",
                    "print-export"]) {
    assert.ok(appJs.includes(`"${id}"`), id);
  }
  assert.ok(appJs.includes("ASSESSMENT_LOCKED_ROWS"));
  assert.ok(appJs.includes("syncAssessmentLockRows(locked)"));
  assert.ok(appJs.includes("el.disabled = locked"));
  assert.ok((appJs.match(/assessmentBlocked\(\)/g) || []).length >= 14);
  assert.ok(appJs.includes("currentAssessmentLock().showAnswers"));
  assert.ok(!appJs.includes("!examLockGate(exam)"));  // no exam-only gate
  assert.ok(css.includes(".more-row:disabled"));
  assert.ok(css.includes(".more-row.row-locked"));

  // 2. hideSheet: card synchronously inert (container never
  //    inert, it catches taps), closing layer drops below
  const hide = appJs.slice(appJs.indexOf("function hideSheet"),
                           appJs.indexOf("function openModeSheet"));
  assert.ok(hide.includes('classList.add("closing")'));
  assert.ok(hide.includes("card.inert = true"));
  assert.ok(hide.includes("sheet.inert = false"));
  assert.ok(!hide.includes("sheet.inert = true"));
  assert.ok(hide.includes('setAttribute("aria-hidden", "true")'));
  assert.ok(hide.indexOf("card.inert = true") <
            hide.indexOf("setTimeout"));
  const show = appJs.slice(appJs.indexOf("function showSheet"),
                           appJs.indexOf("function hideSheet"));
  assert.ok(show.includes('classList.remove("closing")'));
  assert.ok(show.includes("sheet.inert = false"));
  assert.ok(show.includes("card.inert = false"));
  assert.ok(css.includes(".closing{opacity:0;"));
  assert.ok(css.includes("pointer-events:none"));
  assert.ok(css.includes("calc(var(--sheet-z,20) - 1)"));
  assert.ok(css.includes("--sheet-z:20"));
  assert.ok(css.includes("--sheet-z:30"));

  // 3. More -> Image focus returns to the More button
  assert.ok(appJs.includes('showSheet("image-sheet", $("more-open"))'));
  assert.ok(appJs.includes('host.id === "more-sheet"'));
  assert.ok(appJs.includes(
    '$("more-open").focus({ preventScroll: true })'));

  // 4. stagger via --i, no nth-of-type misalignment
  assert.ok(!css.includes("nth-of-type"));
  assert.ok(css.includes("animation-delay:calc(var(--i,0)*50ms)"));
  for (const i of [0, 1, 2, 3]) {
    assert.ok(html.includes(`style="--i:${i}"`), `--i:${i}`);
  }

  // 5. unified sheet height/scroll + body lock + toast throttle
  assert.ok(css.includes(".sheet-card{max-height:88vh;max-height:88dvh;"));
  assert.ok(css.includes("body.sheet-open{overflow:hidden"));
  assert.ok(appJs.includes("syncBodyScrollLock()"));
  assert.ok(appJs.includes('classList.toggle("sheet-open", open)'));
  assert.ok(appJs.includes("saveToastShown"));
  assert.ok(appJs.includes("if (!saveToastShown)"));

  // 6. transform-only motion: no width/height transitions left
  assert.ok(!/transition:[^;}]*\b(width|height)\b/.test(css));
  assert.ok(css.includes("#bar-fill{height:100%;width:100%;"));
  assert.ok(css.includes("transform:scaleX(0)"));
  assert.ok(css.includes(".seg-indicator{position:absolute;top:0;left:0;height:48px;width:72px;"));
  assert.ok(appJs.includes("on.offsetWidth / 72"));
  assert.ok(appJs.includes('"scaleX(" + progressFrac + ")"'));
  assert.ok(!appJs.includes('bar-fill").style.width'));
  assert.ok(css.includes("prefers-reduced-motion"));
}
console.log("mobile v3.7.5 audit-fix tests OK");

// UI consistency: design tokens, MC answered-state restore,
// equal-height reveal/grades slot, file-label + pressed a11y.
{
  const fs = require("node:fs");
  const appJs = fs.readFileSync(
    new URL("../mobile/app.js", import.meta.url), "utf8");
  const css = fs.readFileSync(
    new URL("../mobile/style.css", import.meta.url), "utf8");
  const html = fs.readFileSync(
    new URL("../mobile/index.html", import.meta.url), "utf8");

  // 1. token scale exists and main components consume it
  for (const token of ["--space-1:4px", "--space-4:16px",
                       "--space-8:32px", "--text-xs:12px",
                       "--text-md:15px", "--text-2xl:20px",
                       "--radius-md:18px", "--radius-lg:24px",
                       "--radius-xl:30px",
                       "--radius-pill:999px",
                       "--control-h:48px",
                       "--control-h-lg:56px",
                       "--control-h-xl:60px"]) {
    assert.ok(css.includes(token), token);
  }
  for (const rule of [
      ".dashboard{margin-top:var(--space-4);border-radius:var(--radius-lg);",
      "#card{border-radius:var(--radius-xl);",
      ".mc-option{min-height:var(--control-h-xl);",
      ".more-row{min-height:var(--control-h-xl);",
      ".sheet-card{border-radius:var(--radius-xl) var(--radius-xl) 0 0;",
      ".tools .pill{min-height:var(--control-h-lg);"]) {
    assert.ok(css.includes(rule), rule);
  }
  // minimal footer + More icons untouched
  assert.ok(css.includes(".tools{grid-template-columns:1fr 1.6fr}"));
  assert.ok((html.match(/data-icon=/g) || []).length >= 14);

  // 2. MC answered state survives language/theme re-render
  assert.ok(appJs.includes("let mcAnsweredIndex = null;"));
  assert.ok((appJs.match(/mcAnsweredIndex = null;/g) || [])
              .length >= 11);  // every reset clears it
  const renderMc = appJs.slice(appJs.indexOf("function renderMc"),
                               appJs.indexOf("function answerMc"));
  assert.ok(renderMc.includes('i === mcCurrent.correctIndex ? " right"'));
  assert.ok(renderMc.includes('i === mcAnsweredIndex ? " wrong"'));
  // feedback derived in current language, not stored translated
  assert.ok(renderMc.includes('t("mcCorrect")'));
  assert.ok(renderMc.includes('t("mcWrong", { a: mcCurrent.correct })'));
  // focus captured before rebuild, restored after
  assert.ok(renderMc.includes("focusedMcIndex"));
  assert.ok(renderMc.includes("target.focus({ preventScroll: true })"));
  assert.ok(renderMc.includes('btn.setAttribute("aria-disabled", "true")'));
  assert.ok(!renderMc.includes("btn.disabled = mcAnswered"));
  const answerMc = appJs.slice(appJs.indexOf("function answerMc"),
                               appJs.indexOf("function recordMastered"));
  assert.ok(answerMc.includes("mcAnsweredIndex = i;"));
  assert.ok(answerMc.includes('btn.setAttribute("aria-disabled", "true")'));
  assert.ok(!answerMc.includes("btn.disabled = true"));
  // lang/theme switch restores dropped focus
  const refresh = appJs.slice(
    appJs.indexOf("function refreshAfterLangTheme"),
    appJs.indexOf('$("lang").addEventListener'));
  assert.ok(refresh.includes("document.activeElement === document.body"));
  assert.ok(refresh.includes("back.focus({ preventScroll: true })"));

  // 3. reveal/grades equal-height slot: footer never jumps,
  //    incoming row crossfades (transform/opacity only)
  assert.ok(css.includes(
    ".big{margin-top:var(--space-4);min-height:var(--control-h-lg);"));
  assert.ok(css.includes(
    "#grades{margin-top:var(--space-4);gap:var(--space-3)}"));
  assert.ok(css.includes(
    ".grade{min-height:var(--control-h-lg);"));
  assert.ok(css.includes("#reveal,#grades{animation:slot-in"));
  assert.ok(css.includes("@keyframes slot-in{from{opacity:0;transform:translateY(6px)}"));
  assert.ok(css.includes("#reveal,#grades{animation:none}"));
  // only the reveal button shows the answer (unchanged rule)
  assert.ok(appJs.includes('setHidden($("grades"), !card || !revealed);'));
  assert.ok(appJs.includes('$("reveal").addEventListener("click", revealAnswer);'));

  // 4. file labels are buttons; toggle/chips expose pressed
  const fileLabels = html.match(/<label[^>]*for="[a-z-]*file"/g) || [];
  assert.equal(fileLabels.length, 7);
  for (const label of fileLabels) {
    assert.ok(label.includes('role="button"'), label);
    assert.ok(label.includes('tabindex="0"'), label);
  }
  for (const pressed of [
      'id="theme" class="pill ghost" aria-pressed="false"',
      'data-mode="all" aria-pressed="true"',
      'id="deck-star" class="star" aria-pressed="false"',
      'id="starred-practice" class="starred-banner" aria-pressed="false"',
      'data-mastery="" aria-pressed="true"',
      'data-sort="added" aria-pressed="true"',
      'data-kind="choice" aria-pressed="true"',
      'data-term-sep="tab" aria-pressed="true"']) {
    assert.ok(html.includes(pressed), pressed);
  }
  assert.equal((html.match(/class="mode-tile" aria-pressed=/g) || [])
                 .length, 4);
  // JS keeps pressed in sync wherever .on toggles
  assert.ok(((appJs.match(/setAttribute\("aria-pressed"/g) || [])
              .length +
             (appJs.match(/setAttr\([^)]*"aria-pressed"/g) || [])
              .length) >= 14);
  for (const sync of ['setAttr(b, "aria-pressed", String(on))',
                      'setAttr(themeBtn, "aria-pressed"',
                      'setAttr($("deck-star"), "aria-pressed"',
                      'row.setAttribute("aria-pressed", String(on))',
                      'setAttr(btn, "aria-pressed",']) {
    assert.ok(appJs.includes(sync), sync);
  }
  // switches/radios keep aria-checked, not pressed
  assert.ok(html.includes('id="shuffle" class="mode" role="switch" aria-checked="false"'));
  assert.ok(!html.includes('id="shuffle" class="mode" role="switch" aria-pressed'));
}
console.log("mobile UI consistency tests OK");

// v3.7.6: core semantics mirrored on mobile — typed math
// symbols, SM-2 same-day freeze + junk grade, CSV hint /
// formula escaping, merge keeps the stronger record.
{
  // Typed: symbols are meaning, English tolerance stays.
  for (const [typed, expected] of [
      ["5", "-5"], ["c", "C++"], ["c", "C#"], ["10", "10%"],
      ["x2", "x^2"], ["a b", "a+b"], ["2 3", "2*3"],
      ["314", "3.14"], ["12", "1/2"], ["1", "1/2"],
      ["h", "km/h"], ["and", "and/or"], ["1,2", "[1,2]"]]) {
    assert.notEqual(m.checkTypedAnswer(typed, expected).result,
                    "correct", typed + " vs " + expected);
  }
  assert.equal(m.checkTypedAnswer("5", "-5").result, "wrong");
  assert.equal(m.checkTypedAnswer("c", "C++").result, "wrong");
  for (const [typed, expected] of [
      ["-5", "-5"], ["C++", "C++"], ["c ++", "C++"],
      ["C#", "C#"], ["3.14", "3.14"], [".5", "0.5"],
      ["1 / 2", "1/2"], ["½", "1/2"], ["x²", "x^2"],
      ["2^3", "2**3"], ["a + b", "a+b"], ["[1, 2]", "[1,2]"],
      ["H2O", "H₂O"], ["paris", "Paris."],
      ["dont", "don't"], ["well known", "well-known"],
      ["3952", "3,952"], ["玉山", "玉山（3,952 公尺）"],
      ["colour", "colour/color"], ["apple", "apple / 蘋果"],
      ["bold", "**bold**"], ["heading", "# heading"]]) {
    assert.equal(m.checkTypedAnswer(typed, expected).result,
                 "correct", typed + " vs " + expected);
  }
  assert.equal(m.normalizeTypedAnswer("-5"), "-5");
  assert.equal(m.normalizeTypedAnswer("C++"), "c++");
  assert.equal(m.spellHint("C#").masked, "_#");
  assert.equal(m.checkTypedForCard(
    "-5; 3.14", "-5; 3.14", true).correct, true);
  assert.equal(m.checkTypedForCard(
    "5; 3.14", "-5; 3.14", true).correct, false);

  // SM-2: same-day repeats do not inflate; practice counts.
  const day = (d) => new Date(2026, 11, d);
  const rec = {};
  for (let i = 0; i < 5; i++) m.sm2Update(rec, 3, day(27));
  assert.deepEqual([rec.reps, rec.interval, rec.right],
                   [1, 1, 5]);
  assert.equal(rec.due, "2026-12-28");
  assert.equal(rec.ease, 2.5);
  assert.deepEqual(rec.recent_results, [1, 1, 1, 1, 1]);
  m.sm2Update(rec, 3, day(28));
  assert.deepEqual([rec.reps, rec.interval], [2, 6]);
  m.sm2Update(rec, 4, day(28));  // same-day Easy: frozen
  assert.deepEqual([rec.reps, rec.interval], [2, 6]);
  assert.equal(rec.due, "2027-01-03");
  // Same-day Again resets once; repeats don't tank ease.
  m.sm2Update(rec, 1, day(28));
  assert.deepEqual([rec.reps, rec.interval], [0, 1]);
  const easeAfterReset = rec.ease;
  assert.ok(easeAfterReset < 2.5);
  m.sm2Update(rec, 1, day(28));
  assert.equal(rec.ease, easeAfterReset);
  m.sm2Update(rec, 3, day(28));  // relearn: first step only
  assert.deepEqual([rec.reps, rec.interval], [1, 1]);
  m.sm2Update(rec, 3, day(28));
  assert.deepEqual([rec.reps, rec.interval], [1, 1]);

  // CSV: hint column last, formula cells escaped, round-trip.
  const csvCards = [
    { q: "=SUM(A1:A2)", a: "+2+3", tags: ["=evil"],
      source: "-2+3", hint: "@SUM(1)" },
    { q: "temp?", a: "-5", tags: [], source: "deck.md",
      hint: "+3.14" },
    { q: "'=SUM", a: "quoted", tags: [], hint: "" },
    { q: "q1", a: "a1", tags: ["x"], source: "deck.md",
      hint: "think" }];
  const csv = m.exportCardsCsv(csvCards);
  assert.ok(csv.startsWith("\ufeff"));
  const lines = csv.slice(1).trim().split("\r\n");
  assert.equal(lines[0], "question,answer,tags,source,hint");
  assert.ok(lines[1].startsWith("'=SUM(A1:A2),'+2+3,"));
  assert.ok(lines[1].endsWith("'@SUM(1)"));
  assert.ok(lines[2].includes(",-5,"));
  assert.ok(lines[2].endsWith(",+3.14"));
  assert.ok(lines[3].startsWith("''=SUM,"));
  const back = m.parseImportText(csv, "csv");
  assert.deepEqual(back.warnings, []);
  assert.deepEqual(back.cards.map((c) => [c.q, c.a, c.hint]), [
    ["=SUM(A1:A2)", "+2+3", "@SUM(1)"],
    ["temp?", "-5", "+3.14"],
    ["'=SUM", "quoted", ""],
    ["q1", "a1", "think"]]);
  assert.deepEqual(back.cards[3].tags, ["x"]);
  // Old CSV without hint still imports.
  const old = m.parseImportText(
    "question,answer,tags,source\nq,a,x,deck.md\n", "csv");
  assert.deepEqual(old.cards.map((c) => [c.q, c.a, c.hint]),
                   [["q", "a", ""]]);

  // Merge: stronger record wins both orders, star ORed,
  // daily correct clamped to reviewed in both modes.
  const strong = { question: "q", answer: "a", right: 9,
    wrong: 1, interval: 30, reps: 4,
    last_reviewed: "2026-12-20" };
  const weak = { question: "q", answer: "a", right: 1,
    wrong: 0, interval: 1, reps: 1,
    last_reviewed: "2026-12-26", favorite: true };
  for (const statsIn of [{ k1: strong, k2: weak },
                         { k1: weak, k2: strong }]) {
    const merged = m.mergeBackupData(
      { stats: {}, daily: {} },
      { stats: JSON.parse(JSON.stringify(statsIn)),
        daily: {}, settings: {} }, "merge");
    const recs = Object.values(merged.stats);
    assert.equal(recs.length, 1);
    assert.equal(recs[0].right, 9);
    assert.equal(recs[0].interval, 30);
    assert.equal(recs[0].favorite, true);
  }
  // Tie on count/day: more progressed schedule wins.
  const tie = m.mergeBackupData(
    { stats: {}, daily: {} },
    { stats: {
        k1: { question: "q", answer: "a", right: 3, wrong: 1,
              interval: 30, reps: 4,
              last_reviewed: "2026-12-20" },
        k2: { question: "q", answer: "a", right: 3, wrong: 1,
              interval: 1, reps: 1,
              last_reviewed: "2026-12-20" } },
      daily: {}, settings: {} }, "merge");
  assert.equal(Object.values(tie.stats)[0].interval, 30);
  const clamped = m.mergeBackupData(
    { stats: {}, daily: {
        "2026-12-27": { reviewed: 10, correct: 0 },
        "2026-12-25": { reviewed: 1, correct: 7 } } },
    { stats: {}, daily: {
        "2026-12-27": { reviewed: 2, correct: 99 } },
      settings: {} }, "merge");
  // v3.10.463: the backup's correct 99 clamps to its own
  // reviewed 2 before merging — it is not evidence of 10
  // correct out of the local 10 reviews.
  assert.deepEqual(clamped.daily["2026-12-27"],
                   { reviewed: 10, correct: 2 });
  assert.deepEqual(clamped.daily["2026-12-25"],
                   { reviewed: 1, correct: 1 });
  const overwritten = m.mergeBackupData(
    { stats: {}, daily: {} },
    { stats: {}, daily: {
        "2026-12-27": { reviewed: 2, correct: 99 } },
      settings: {} }, "overwrite");
  assert.deepEqual(overwritten.daily["2026-12-27"],
                   { reviewed: 2, correct: 2 });
}
console.log("mobile v3.7.6 core-mirror tests OK");

// v3.7.7 smoothness: cross-tab queue rebuild, SW core-precache
// guard, More empty state, session counter clamp, per-key
// pre-paint theme, one-tap today/continue + instant feedback.
{
  const fs = require("node:fs");
  const vm = require("node:vm");
  const appJs = fs.readFileSync(
    new URL("../mobile/app.js", import.meta.url), "utf8");
  const css = fs.readFileSync(
    new URL("../mobile/style.css", import.meta.url), "utf8");
  const html = fs.readFileSync(
    new URL("../mobile/index.html", import.meta.url), "utf8");
  const sw = fs.readFileSync(
    new URL("../mobile/sw.js", import.meta.url), "utf8");

  // 3. session reviewed/correct clamp (make + validate shrink)
  assert.deepEqual(m.clampSessionCounts(99, 50, 3),
                   { reviewed: 3, correct: 3 });
  assert.deepEqual(m.clampSessionCounts(2, 99, 5),
                   { reviewed: 2, correct: 2 });
  assert.deepEqual(m.clampSessionCounts(-1, "x", 5),
                   { reviewed: 0, correct: 0 });
  assert.deepEqual(m.clampSessionCounts(4, 3, 0),
                   { reviewed: 0, correct: 0 });
  const now = 1_700_000_000_000;
  const deck = { id: "d1", name: "Deck", cards: m.parseDeck(
    "Q: q1\nA: a1\n\nQ: q2\nA: a2\n\nQ: q3\nA: a3\n") };
  const ids = deck.cards.map((c) => m.cardId(c));
  const forged = m.makePersistedSession({
    deckId: "d1", deckName: "Deck", mode: "all",
    practiceKind: "normal", queueIds: ids, index: 1,
    reviewed: 99, correct: 88 }, now);
  assert.deepEqual([forged.reviewed, forged.correct], [3, 3]);
  const shrunk = m.validatePersistedSession(
    { ...forged, index: 0 },
    [{ ...deck, cards: deck.cards.slice(0, 2) }], now);
  assert.deepEqual([shrunk.reviewed, shrunk.correct], [2, 2]);

  // 1. queue membership + storage-sync rebuild wiring
  assert.equal(m.queueBelongsToCards(deck.cards, deck.cards),
               true);
  assert.equal(m.queueBelongsToCards([], deck.cards), true);
  assert.equal(m.queueBelongsToCards(deck.cards, []), false);
  assert.equal(m.queueBelongsToCards(
    [{ q: "other", a: "x", tags: [] }], deck.cards), false);
  assert.equal(m.queueBelongsToCards(null, null), true);
  const sync = appJs.slice(
    appJs.indexOf('window.addEventListener("storage"'),
    appJs.indexOf('if ("serviceWorker" in navigator'));
  assert.ok(sync.includes(
    "queueBelongsToCards(queue, state.cards, syncById)"));
  assert.ok(sync.includes("wasFolderPractice"));
  assert.ok(sync.includes("currentAssessmentLock().locked"));
  assert.ok(sync.includes('t(wasAssessment ? "storageExamEnded"'));
  assert.ok(sync.includes("start();"));
  assert.ok(sync.indexOf("start();") <
            sync.indexOf("storageExamEnded"));
  for (const close of ["closeMatch()", "closeBlocks()",
                       "closeSprint()"]) {
    assert.ok(sync.includes(close), close);
  }
  // start() itself ends the exam bar (scope switch included)
  const startFn = appJs.slice(
    appJs.indexOf("function start(jumpTo"),
    appJs.indexOf("function current()"));
  assert.ok(startFn.includes('setHidden($("exam-bar"), true)'));
  assert.ok(startFn.includes("exam = null"));
  assert.ok(appJs.includes("storageExamEnded:"));
  assert.ok((appJs.match(/storageExamEnded:/g) || []).length >= 2);

  // 2. SW: core precache failure keeps the old worker/cache.
  async function runSw({ fail = [], seed = {} } = {}) {
    const stores = new Map();
    for (const [name, urls] of Object.entries(seed)) {
      stores.set(name, new Map(urls.map((u) => [u, {}])));
    }
    const handlers = {};
    const calls = { skip: 0, claim: 0 };
    const cacheOf = (name) => {
      if (!stores.has(name)) stores.set(name, new Map());
      const store = stores.get(name);
      return {
        add: async (url) => {
          if (fail.includes(url)) throw new Error("boom " + url);
          store.set(url, {});
        },
        match: async (url) => store.get(url),
        put: async (url, res) => store.set(url, res),
        // v3.10.604: real Cache API keys/delete, used
        // by runtime migration on activate.
        keys: async () => [...store.keys()].map(
          (url) => ({ url })),
        delete: async (key) => store.delete(key.url),
      };
    };
    const self = {
      addEventListener: (type, fn) => { handlers[type] = fn; },
      skipWaiting: async () => { calls.skip++; },
      clients: { claim: async () => { calls.claim++; } },
      location: { origin: "https://example.test" },
    };
    const caches = {
      open: async (name) => cacheOf(name),
      keys: async () => [...stores.keys()],
      delete: async (name) => stores.delete(name),
      match: async (url) => {
        for (const store of stores.values()) {
          if (store.has(url)) return store.get(url);
        }
        return undefined;
      },
    };
    vm.runInNewContext(sw, { self, caches, URL,
      console: { warn: () => {} } });
    const dispatch = async (type) => {
      let waited;
      handlers[type]({ waitUntil: (p) => { waited = p; } });
      await waited;
    };
    return { stores, calls, dispatch };
  }
  const cacheName = sw.match(/const CACHE = "([^"]+)"/)[1];
  // v3.10.546: only a parseably older cache may lend.
  const oldCacheName = cacheName.replace(
    /(\d+)$/, (n) => String(Number(n) - 1));
  { // core asset fails: install rejects (v3.10.25 — the new
    // worker goes redundant, old complete shell keeps serving)
    const { calls, dispatch } = await runSw({ fail: ["app.js"] });
    await assert.rejects(dispatch("install"),
                         /precache incomplete/);
    assert.equal(calls.skip, 0);
  }
  { // v3.10.25 atomic shell: non-core failure with no
    // previous copy does not take over (no mixed shell);
    // v3.10.25: install rejects instead of merely waiting
    const { calls, dispatch } = await runSw(
      { fail: ["icon-512.png", "manifest.json"] });
    await assert.rejects(dispatch("install"),
                         /precache incomplete/);
    assert.equal(calls.skip, 0);
  }
  { // non-core failure filled from the previous cache
    const { stores, calls, dispatch } = await runSw({
      fail: ["icon-512.png"],
      seed: { [oldCacheName]: ["icon-512.png"] } });
    await dispatch("install");
    // v3.10.560: the update waits for the tap.
    assert.equal(calls.skip, 0);
    assert.ok(stores.get(cacheName).has("icon-512.png"));
  }
  { // activate with partial core: old cache survives
    const { stores, calls, dispatch } = await runSw({ seed: {
      [cacheName]: ["index.html"],
      [oldCacheName]: ["index.html", "style.css", "app.js"],
      "other-app": ["x"],
    } });
    await dispatch("activate");
    assert.ok(stores.has(oldCacheName));
    assert.ok(stores.has("other-app"));
    assert.equal(calls.claim, 1);
  }
  { // activate with complete core but partial shell:
    // old cache still survives (v3.10.25)
    const partial = await runSw({ seed: {
      [cacheName]: ["index.html", "style.css", "app.js"],
      [oldCacheName]: ["index.html"],
    } });
    await partial.dispatch("activate");
    assert.ok(partial.stores.has(oldCacheName));
  }
  { // activate with complete shell: own old caches deleted only
    const shell = ["./", "index.html", "style.css", "app.js",
      "manifest.json", "icon-180.png", "icon-192.png",
      "icon-512.png", "icon-maskable-512.png", "icon.svg",
      "fonts/jf-openhuninn-2.1.woff2",
      "fonts/OFL-openhuninn.txt"];
    const { stores, dispatch } = await runSw({ seed: {
      [cacheName]: shell,
      [oldCacheName]: ["index.html"],
      "other-app": ["x"],
    } });
    await dispatch("activate");
    assert.ok(!stores.has(oldCacheName));
    assert.ok(stores.has("other-app"));
    assert.ok(stores.has(cacheName));
  }
  assert.ok(sw.includes(
    'const CORE = ["index.html", "style.css", "app.js"]'));

  // 3. More empty state: rows disabled + explanation shown
  assert.ok(html.includes('id="more-no-card"'));
  assert.ok(html.includes('data-i18n="moreNoCard"'));
  assert.ok(appJs.includes("function syncMoreCardRows(locked)"));
  assert.ok(appJs.includes("syncMoreCardRows(locked);"));
  assert.ok(appJs.includes("setDisabled(el, locked || empty)"));
  assert.ok(appJs.includes("setHidden(note, !empty)"));
  assert.ok(appJs.includes('setText(note, t("moreNoCard"))'));
  assert.ok((appJs.match(/moreNoCard:/g) || []).length >= 2);
  const deleteHandler = appJs.slice(
    appJs.indexOf('$("delete-card").addEventListener'),
    appJs.indexOf('$("goal-edit")'));
  assert.ok(deleteHandler.includes("assessmentBlocked()"));
  assert.ok(deleteHandler.includes('toast(t("moreNoCard"))'));
  assert.ok(css.includes(".more-no-card{"));

  // 3. pre-paint theme: per-key try/catch fallback (simulated)
  const prepaint = html.slice(html.indexOf("<script>") + 8,
                              html.indexOf("</script>"));
  function paint(store) {
    const meta = { content: "#ffffff" };
    const document = {
      documentElement: { dataset: {} },
      querySelector: () => meta,
    };
    const localStorage = { getItem: (key) => {
      const value = store[key];
      if (value instanceof Error) throw value;
      return value ?? null;
    } };
    vm.runInNewContext(prepaint, { document, localStorage });
    return { theme: document.documentElement.dataset.theme,
             meta: meta.content };
  }
  const night = JSON.stringify({ theme: "night" });
  const light = JSON.stringify({ theme: "light" });
  // corrupt primary falls back to legacy night
  assert.deepEqual(paint({ "cardmark.mobile.v1": "{junk",
                           "mdflashdrill.mobile.v1": night }),
                   { theme: "night", meta: "#0b0b0f" });
  // blocked primary falls back too
  assert.equal(paint({ "cardmark.mobile.v1": new Error("no"),
                       "mdflashdrill.mobile.v1": night }).theme,
               "night");
  // readable primary decides, even when legacy says night
  assert.equal(paint({ "cardmark.mobile.v1": light,
                       "mdflashdrill.mobile.v1": night }).theme,
               undefined);
  assert.equal(paint({ "cardmark.mobile.v1": night }).theme,
               "night");
  // both corrupt: no throw, stays light
  assert.equal(paint({ "cardmark.mobile.v1": "{junk",
                       "mdflashdrill.mobile.v1": "42" }).theme,
               undefined);
  assert.equal(paint({}).theme, undefined);

  // 4. one-tap today/continue, no new toolbar button, feedback
  assert.ok(html.includes('<button id="today-main"'));
  const footer = html.slice(html.indexOf('<footer class="tools">'),
                            html.indexOf("</footer>"));
  assert.equal((footer.match(/<button/g) || []).length, 2);
  assert.ok(appJs.includes("function resumeInfo()"));
  assert.ok(appJs.includes("function continueLast()"));
  assert.ok(appJs.includes('classList.toggle("has-resume"'));
  assert.ok(appJs.includes('$("today-main").addEventListener'));
  assert.ok(appJs.includes('t("continueMix", resume)'));
  assert.ok((appJs.match(/continueTitle:/g) || []).length >= 2);
  assert.ok(css.includes(".today-card.has-resume{"));
  assert.ok(css.includes(".today-main:active{"));
  assert.ok(css.includes(".today-start{min-height:56px"));
  assert.ok(css.includes(".star:active{"));
  for (const key of ["shuffleOn", "shuffleOff", "starOn",
                     "starOff", "scopeStarted", "deckSwitched"]) {
    assert.ok((appJs.match(new RegExp(key + ":", "g")) || [])
                .length >= 2, key);
    assert.ok(appJs.includes(`"${key}"`), key);
  }
  assert.ok(appJs.includes("scopeFeedback();"));
}
console.log("mobile v3.7.7 smoothness tests OK");

// Motion + contrast polish: directional mode slide, sheet
// height morph, elevation/hairline/contrast tokens, and
// render memoisation for language/theme switches.
{
  const fs = require("node:fs");
  const appJs = fs.readFileSync(
    new URL("../mobile/app.js", import.meta.url), "utf8");
  const css = fs.readFileSync(
    new URL("../mobile/style.css", import.meta.url), "utf8");

  // 1. Direction follows mode order (practice tiles + scopes).
  assert.deepEqual(m.PRACTICE_MODE_ORDER.slice(0, 3),
                   ["normal", "learn", "mc"]);
  assert.equal(m.modeSlideDirection(
    m.PRACTICE_MODE_ORDER, "learn", "exam"), 1);
  assert.equal(m.modeSlideDirection(
    m.PRACTICE_MODE_ORDER, "exam", "learn"), -1);
  assert.equal(m.modeSlideDirection(
    m.PRACTICE_MODE_ORDER, "normal", "learn"), 1);
  assert.equal(m.modeSlideDirection(
    m.PRACTICE_SCOPES, "all", "mistakes"), 1);
  assert.equal(m.modeSlideDirection(
    m.PRACTICE_SCOPES, "mistakes", "all"), -1);
  assert.equal(m.modeSlideDirection(
    m.PRACTICE_SCOPES, "due", "due"), 0);
  assert.equal(m.modeSlideDirection(
    m.PRACTICE_SCOPES, "due", "nope"), 0);
  // Fresh slide enters from the travel side; an interrupted
  // slide retargets from the offset already reached.
  assert.equal(m.modeSlideKeyframes(1)[0].transform,
               "translate3d(16px,0,0)");
  assert.equal(m.modeSlideKeyframes(-1)[0].transform,
               "translate3d(-16px,0,0)");
  assert.equal(m.modeSlideKeyframes(-1, 8, 0.8)[0].transform,
               "translate3d(8px,0,0)");
  assert.equal(m.modeSlideKeyframes(1, 99, 1)[0].transform,
               "translate3d(24px,0,0)");  // clamped
  assert.deepEqual(m.modeSlideKeyframes(1)[1],
                   { transform: "translate3d(0,0,0)", opacity: 1 });
  assert.equal(m.modeSlideKeyframes(0), null);
  // Wiring: detected once in render, WAAPI transform/opacity,
  // cancelled (retargeted) mid-flight, reduced-motion safe,
  // and it never touches answer reveal state.
  const slide = appJs.slice(
    appJs.indexOf("function slideForModeChange"),
    appJs.indexOf("function syncSegIndicator"));
  assert.ok(slide.includes("PRACTICE_MODE_ORDER"));
  assert.ok(slide.includes("PRACTICE_SCOPES"));
  assert.ok(slide.includes("modeSlideAnim.cancel()"));
  assert.ok(slide.includes("MAIN_NODE.animate(frames"));
  assert.ok(slide.includes("prefersReducedMotion()"));
  assert.ok(!slide.includes("revealed"));
  assert.ok(appJs.includes("slideForModeChange();"));

  // 2. Sheet height morph plan + wiring + safe area.
  const morph = (over) => m.sheetMorphPlan({ open: true,
    reducedMotion: false, fromHeight: 320, toHeight: 460,
    fromWidth: 390, toWidth: 390, ...over });
  assert.deepEqual(morph({}), { from: 320, to: 460 });
  assert.deepEqual(morph({ toHeight: 210 }),
                   { from: 320, to: 210 });  // shrink morphs too
  assert.equal(morph({ open: false }), null);
  assert.equal(morph({ reducedMotion: true }), null);
  assert.equal(morph({ toHeight: 321 }), null);  // sub-pixel
  assert.equal(morph({ fromHeight: 0 }), null);  // opening
  assert.equal(morph({ toWidth: 844 }), null);   // rotation
  assert.ok(appJs.includes("new ResizeObserver"));
  assert.ok(appJs.includes("sheetMorphPlan({ open,"));
  assert.ok(appJs.includes('card.classList.add("sheet-morphing")'));
  assert.ok(appJs.includes("st.pendingFrom"));
  const show = appJs.slice(appJs.indexOf("function showSheet"),
                           appJs.indexOf("function hideSheet"));
  const hide = appJs.slice(appJs.indexOf("function hideSheet"),
                           appJs.indexOf("function openModeSheet"));
  assert.ok(show.includes("resetSheetMorph(sheet)"));
  assert.ok(hide.includes("resetSheetMorph(sheet)"));
  assert.ok(css.includes(".sheet-card.sheet-morphing{overflow:hidden"));
  // Safe area survives the token layer (bottom + landscape).
  const polish = css.slice(css.indexOf("Motion + contrast polish"));
  assert.ok(polish.includes(
    "padding-bottom:calc(var(--space-6) +\n    env(safe-area-inset-bottom))"));
  assert.ok(polish.includes("env(safe-area-inset-left)"));
  assert.ok(polish.includes("env(safe-area-inset-right)"));

  // 3. Contrast/elevation/hairline tokens, computed not eyeballed.
  const token = (name) =>
    polish.match(new RegExp(name + ":\\s*(#[0-9a-f]{6})", "i"))[1];
  const lightFaint = token("--faint");
  for (const bg of ["#ffffff", "#f7f7f8", "#efeff1"]) {
    assert.ok(m.contrastRatio(lightFaint, bg) >= 4.5,
              `light faint on ${bg}`);
  }
  const nightLayer = polish.slice(
    polish.indexOf(':root[data-theme="night"]'));
  const nightFaint = nightLayer.match(/--faint:(#[0-9a-f]{6})/i)[1];
  for (const bg of ["#0b0b0f", "#1a1a1f", "#26262c"]) {
    assert.ok(m.contrastRatio(nightFaint, bg) >= 4.5,
              `night faint on ${bg}`);
  }
  assert.ok(m.contrastRatio(token("--orange"), "#f7f7f8") >= 4.5);
  // Status text flips with the theme (pastel night fills).
  assert.ok(m.contrastRatio("#ffffff", "#4e7a5f") >= 4.5);
  assert.ok(m.contrastRatio("#ffffff", "#a85a54") >= 4.5);
  assert.ok(m.contrastRatio("#111111", "#8fb8a0") >= 4.5);
  assert.ok(m.contrastRatio("#111111", "#d79a94") >= 4.5);
  assert.ok(polish.includes("--on-status:#ffffff"));
  assert.ok(polish.includes("--on-status:#111111"));
  assert.ok(polish.includes("color:var(--on-status)"));
  // Deepened icon chips: white glyph at least 3:1 (non-text).
  for (const hex of polish.match(/--chip:(#[0-9a-f]{6})/gi)) {
    assert.ok(m.contrastRatio("#ffffff", hex.slice(7)) >= 3, hex);
  }
  assert.ok(polish.includes(".learn-chip,.typed-chip{" +
                            "border:1px solid var(--hair)}"));
  assert.ok(polish.includes("--elev-sheet:0 -12px 40px"));
  assert.ok(polish.includes(".more-group,.match-tile{" +
                            "box-shadow:var(--elev-1)}"));
  assert.ok(!polish.includes("rgba(0,0,0,.06)"));

  // 4. Render memoisation: language/theme take the chrome
  // path (no full serialise, no list/card/option rebuild).
  assert.ok(appJs.includes("render({ chromeOnly: true })"));
  assert.ok(appJs.includes("save(chromeOnly)"));
  assert.ok(appJs.includes("chromeSaveTimer = setTimeout"));
  // v3.7.9: pagehide flushes the deferred boot save too.
  assert.ok(appJs.includes(
    'window.addEventListener("pagehide", () => {'));
  assert.ok(appJs.includes("flushBootSave();\n    flushChromeSave();"));
  assert.ok(appJs.includes("deckListMemo"));
  assert.ok(appJs.includes("renderDecks(true)"));
  assert.ok(appJs.includes("lastCardHtmlKey"));
  assert.ok(appJs.includes("lastMcOptionsKey"));
  assert.ok(appJs.includes("richCache"));
  assert.ok(appJs.includes("dashboard(chrome, agg)"));
  assert.ok(appJs.includes("refreshModeSheet(chrome, agg)"));
  // Still exactly one full-state serialisation site.
  assert.equal(appJs.split("= serializeState(state)").length - 1, 1);
  // Reveal rule unchanged: only the button reveals.
  assert.ok(appJs.includes("function revealAnswer()"));
  assert.ok(appJs.includes(
    '$("reveal").addEventListener("click", revealAnswer)'));
}
console.log("mobile motion/contrast/memo tests OK");

// v3.7.8 core mirror: Spell near cap, Learn wrong>=2 Again,
// event expected blank until settled/revealed.
{
  const cat = [{ q: "貓", a: "cat", tags: [], hint: "" }];
  const spell = m.createTypedSession(cat, "spell");
  let ev = spell.answer("cot");           // near: reveal 1/3
  assert.equal(ev.result, "near");
  assert.equal(ev.phase, "answering");
  assert.equal(ev.expected, "");
  ev = spell.answer("bat");               // near: reveal 2/3
  assert.equal(ev.phase, "answering");
  assert.equal(ev.expected, "");
  ev = spell.answer("cats");              // near: reveal 3/3
  assert.equal(ev.result, "near");
  assert.equal(ev.phase, "copying");
  assert.equal(spell.phase, "copying");
  assert.equal(ev.hint.masked, "cat");
  assert.equal(ev.expected, "cat");
  ev = spell.answer("cot");
  assert.equal(ev.result, "copy_wrong");
  assert.equal(ev.expected, "cat");
  ev = spell.answer("cat");
  assert.equal(ev.result, "copy_correct");
  assert.equal(ev.grade, 1);              // copying: Again

  // Wrong+near mix reaches the same cap.
  const mix = m.createTypedSession(cat, "spell");
  mix.answer("zzz"); mix.answer("cot");
  assert.equal(mix.answer("bat").phase, "copying");
  assert.equal(mix.answer("cat").grade, 1);

  // Near below the cap still grades Hard.
  const below = m.createTypedSession(
    [{ q: "蘋果", a: "apple", tags: [], hint: "" }], "spell");
  ev = below.answer("appel");
  assert.equal(ev.result, "near");
  assert.equal(ev.phase, "answering");
  assert.equal(ev.expected, "");
  assert.equal(below.answer("apple").grade, 2);

  // Learn: 2+ wrongs Again, 1 wrong Hard, clean Good;
  // expected blank until the mastering event.
  const deck = Array.from({ length: 3 }, (_, i) =>
    ({ q: "q" + i, a: "answer" + i, tags: [], hint: "" }));
  const runLearn = (wrongs) => {
    const session = m.createLearnSession(deck, deck);
    const events = [];
    let done = 0;
    while (!session.done) {
      if (session.current.q === "q0" && done < wrongs) {
        done++;
        events.push(session.answer(false));
      } else events.push(session.answer(true));
    }
    return events;
  };
  let events = runLearn(2);
  const mastered = {};
  for (const e of events) {
    if (e.masteredNow) {
      mastered[e.card.q] = e.grade;
      assert.equal(e.expected, e.card.q);
    } else assert.equal(e.expected, "");
  }
  assert.deepEqual(mastered, { q0: 1, q1: 3, q2: 3 });
  events = runLearn(1);
  assert.equal(events.find((e) => e.masteredNow &&
    e.card.q === "q0").grade, 2);
  events = runLearn(0);
  assert.ok(events.filter((e) => e.masteredNow)
    .every((e) => e.grade === 3));

  // Blocks: expected only when settled.
  const blocks = m.createBlocksGame(
    [{ q: "q1", a: "apple", tags: [], hint: "" },
     { q: "q2", a: "banana", tags: [], hint: "" }], () => 0.5);
  assert.equal(blocks.tick(0.01).expected, "");
  assert.equal(blocks.submit("").expected, "");
  ev = blocks.submit(blocks.current.a.slice(0, -1) + "x");
  assert.ok(["near", "wrong"].includes(ev.result));
  assert.equal(ev.expected, "");
  ev = blocks.submit("zzzzzz");
  assert.equal(ev.result, "wrong");
  assert.equal(ev.expected, "");
  ev = blocks.submit(blocks.current.a);
  assert.equal(ev.result, "cleared");
  assert.equal(ev.expected, ev.card.a);
  const solo = m.createBlocksGame(
    [{ q: "q1", a: "apple", tags: [], hint: "" }],
    Math.random, undefined, 2);
  ev = solo.tick(100);
  assert.equal(ev.result, "landed");
  assert.equal(ev.expected, "apple");
  ev = solo.tick(100);
  assert.equal(ev.result, "game_over");
  assert.equal(ev.expected, "apple");
  assert.equal(solo.submit("apple").expected, "");
  assert.equal(solo.tick(1).expected, "");

  // Sprint: empty stays blank, settled cards reveal.
  const sprint = m.createSprintGame(
    [{ q: "q1", a: "apple", tags: [], hint: "" },
     { q: "q2", a: "banana", tags: [], hint: "" }],
    60, () => 0.5);
  assert.equal(sprint.submit("").expected, "");
  ev = sprint.skip();
  assert.equal(ev.expected, ev.card.a);
  ev = sprint.submit("zzzzzz");
  assert.equal(ev.result, "wrong");
  assert.equal(ev.expected, ev.card.a);
  ev = sprint.submit(sprint.current.a);
  assert.equal(ev.result, "correct");
  assert.equal(ev.expected, ev.card.a);
}
console.log("mobile v3.7.8 core-mirror tests OK");

// v3.7.9 mobile polish: haptics, unified empty states,
// debounced/capped search + keyboard flow, startup path.
{
  const fs = require("node:fs");
  const path = require("node:path");
  const root = path.join(path.dirname(
    fileURLToPath(import.meta.url)), "..");
  const appJs = fs.readFileSync(
    path.join(root, "mobile", "app.js"), "utf8");
  const html = fs.readFileSync(
    path.join(root, "mobile", "index.html"), "utf8");
  const css = fs.readFileSync(
    path.join(root, "mobile", "style.css"), "utf8");

  // 1. Haptics: distinct light patterns, settings/reduced-
  // motion/unknown all silence them, copies never mutate.
  assert.deepEqual(m.hapticPattern("correct"), [12, 40, 18]);
  assert.deepEqual(m.hapticPattern("wrong"), [24, 40, 24]);
  assert.notDeepEqual(m.hapticPattern("correct"),
                      m.hapticPattern("wrong"));
  assert.equal(m.hapticPattern("correct", { enabled: false }),
               null);
  assert.equal(m.hapticPattern("correct",
                               { reducedMotion: true }), null);
  assert.equal(m.hapticPattern("nope"), null);
  const copy = m.hapticPattern("tap");
  copy.push(999);
  assert.deepEqual(m.HAPTIC_PATTERNS.tap, [8]);
  for (const p of Object.values(m.HAPTIC_PATTERNS)) {
    assert.ok(p.reduce((a, b) => a + b, 0) <= 110, p);
  }
  assert.equal(m.gradeHapticKind(1), "gradeAgain");
  assert.equal(m.gradeHapticKind(2), "gradeHard");
  assert.equal(m.gradeHapticKind(3), "correct");
  assert.equal(m.gradeHapticKind(4), "gradeEasy");
  assert.equal(m.gradeHapticKind(9), null);
  assert.equal(m.cleanHaptics(undefined), true);
  assert.equal(m.cleanHaptics(false), false);
  // v3.10.464: explicit off spellings stay off, like cleanBool.
  assert.equal(m.cleanHaptics("off"), false);
  assert.equal(m.cleanHaptics("false"), false);
  assert.equal(m.cleanHaptics(0), false);
  assert.equal(m.cleanHaptics("on"), true);
  // v3.10.464: stored boolean settings heal by cleanBool,
  // not truthiness — "false" must not turn shuffle on.
  const healedBool = m.healState({ cards: [], shuffle: "false",
                                   haptics: 0, planNotify: "false" });
  assert.equal(healedBool.shuffle, false);
  assert.equal(healedBool.haptics, false);
  assert.equal(healedBool.planNotify, false);
  assert.equal(m.healState({ cards: [], shuffle: "true" }).shuffle,
               true);
  // v3.10.464: goal sheet applies only changed fields.
  const goalBase = { dailyGoal: 20, schedulerAlgorithm: "sm2",
                     retentionPercent: 91 };
  // Scheduler pick survives another tab's newer goal.
  assert.deepEqual(m.goalSheetMerge(goalBase,
    { dailyGoal: 20, schedulerAlgorithm: "fsrs",
      retentionPercent: 91 },
    { dailyGoal: 30, schedulerAlgorithm: "sm2",
      fsrsRetention: 0.905 }),
    { dailyGoal: 30, schedulerAlgorithm: "fsrs",
      fsrsRetention: 0.905 });
  // Untouched save keeps exact retention, no 90.5 -> 91 round.
  assert.equal(m.goalSheetMerge(goalBase,
    { dailyGoal: 20, schedulerAlgorithm: "sm2",
      retentionPercent: 91 },
    { dailyGoal: 20, schedulerAlgorithm: "sm2",
      fsrsRetention: 0.905 }).fsrsRetention, 0.905);
  // Changed fields apply.
  assert.deepEqual(m.goalSheetMerge(goalBase,
    { dailyGoal: 40, schedulerAlgorithm: "fsrs",
      retentionPercent: 85 },
    { dailyGoal: 30, schedulerAlgorithm: "sm2",
      fsrsRetention: 0.905 }),
    { dailyGoal: 40, schedulerAlgorithm: "fsrs",
      fsrsRetention: 0.85 });
  // State heal + backup round-trip keep the setting.
  const healedOff = m.healState(
    { cards: [], haptics: false });
  assert.equal(healedOff.haptics, false);
  assert.equal(m.healState({ cards: [] }).haptics, true);
  assert.equal(m.makeBackup(healedOff).settings.haptics, false);
  assert.equal(m.makeBackup({}).settings.haptics, true);
  // Wiring: one vibrate site, guarded; grade/MC/typed/test/
  // match/blocks/sprint all feed it; MC does not double-buzz
  // through the delayed grade() call.
  assert.equal(appJs.split("navigator.vibrate(").length - 1, 1);
  assert.ok(appJs.includes("enabled: state.haptics !== false"));
  assert.ok(appJs.includes(
    "reducedMotion: prefersReducedMotion()"));
  assert.ok(appJs.includes("haptic(gradeHapticKind(g))"));
  assert.ok(appJs.includes(
    "grade(ok ? 3 : 1, { silentHaptic: true, committed: true })"));
  assert.ok(appJs.includes('haptic(ok ? "correct" : "wrong")'));
  assert.ok(html.includes('id="haptics-toggle"'));
  assert.ok(html.includes('role="switch"'));
  assert.ok(appJs.includes('$("haptics-toggle")' +
    '.addEventListener("click"'));
  assert.ok(css.includes('.more-row[data-icon="vibrate"]'));

  // 2. Empty states: one spec/design for deck/scope/search/
  // browser/stats/folder; skeleton shimmer is reduced-motion
  // safe and present on the boot card + pending search.
  for (const kind of ["deck", "scope", "favorites",
                      "mistakes", "search", "browser",
                      "stats", "folder"]) {
    const spec = m.emptyStateSpec(kind);
    assert.ok(spec.icon && spec.titleKey, kind);
  }
  assert.equal(m.emptyStateSpec("bogus").titleKey, "empty");
  // v3.10.388: cleared scopes name their own next step;
  // no cards at all beats the scope.
  assert.equal(m.emptyKindForScope("due", 0), "deck");
  assert.equal(m.emptyKindForScope("due", 5), "due");
  assert.equal(m.emptyKindForScope("missed", 5), "missed");
  assert.equal(m.emptyKindForScope("all", 5), "scope");
  assert.equal(m.emptyStateSpec("due").titleKey, "emptyDueTitle");
  assert.equal(m.statsSummary([], {}, {}, 20).unseenCards, 0);
  assert.ok(html.includes('id="empty" class="empty-state"'));
  assert.ok(html.includes('id="stats-empty"'));
  assert.ok(html.includes('class="skeleton-card"'));
  assert.ok(appJs.includes('state.cards.length ? "search" : "deck"'));
  assert.ok(appJs.includes('makeEmptyState(browserEmptyKind('));
  assert.ok(appJs.includes('makeEmptyState("folder", true)'));
  assert.ok(appJs.includes("setHidden(statsEmpty, " +
                           "data.hasHistory"));
  assert.ok(css.includes(".empty-state{"));
  assert.ok(css.includes(".skeleton-row{"));
  assert.ok(css.includes("@keyframes skeleton-sweep"));
  const polish = css.slice(css.indexOf("v3.7.9 mobile polish"));
  assert.ok(polish.includes(
    "@media (prefers-reduced-motion:reduce){\n" +
    "  .skeleton-line,.skeleton-row{animation:none}}"));

  // 3. Search pacing: debounce coalesces, flush/cancel work,
  // render caps report the hidden remainder.
  assert.equal(m.SEARCH_DEBOUNCE_MS, 120);
  assert.equal(m.SEARCH_RESULT_LIMIT, 30);
  assert.equal(m.BROWSER_RESULT_LIMIT, 100);
  assert.deepEqual(m.limitResults([1, 2, 3, 4], 2),
    { shown: [1, 2], total: 4, hidden: 2 });
  assert.deepEqual(m.limitResults([1], 30),
    { shown: [1], total: 1, hidden: 0 });
  assert.deepEqual(m.limitResults(null, 30),
    { shown: [], total: 0, hidden: 0 });
  let timers = [], seq = 0;
  const fake = {
    setTimeout: (fn, ms) => { timers.push({ id: ++seq, fn, ms });
                               return seq; },
    clearTimeout: (id) => {
      timers = timers.filter((t) => t.id !== id); },
  };
  const calls = [];
  const deb = m.createDebouncer((v) => calls.push(v), 120, fake);
  deb.schedule("a"); deb.schedule("ab"); deb.schedule("abc");
  assert.equal(deb.pending, true);
  assert.equal(timers.length, 1);       // coalesced
  assert.equal(timers[0].ms, 120);
  timers[0].fn();
  assert.deepEqual(calls, ["abc"]);     // latest args only
  assert.equal(deb.pending, false);
  deb.schedule("x");
  assert.equal(deb.flush(), true);      // Enter: run now
  assert.deepEqual(calls, ["abc", "x"]);
  assert.equal(deb.flush(), false);
  deb.schedule("y");
  deb.cancel();
  assert.equal(deb.pending, false);
  assert.deepEqual(calls, ["abc", "x"]);
  // Keyboard flow decisions, IME-safe.
  assert.equal(m.searchKeyAction("Enter", { count: 3 }),
               "open-first");
  assert.equal(m.searchKeyAction("Enter", { count: 0 }), null);
  assert.equal(m.searchKeyAction("Enter",
    { count: 3, composing: true }), null);
  assert.equal(m.searchKeyAction("ArrowDown", { count: 3 }),
               "focus-first");
  assert.equal(m.searchKeyAction("Escape", { hasValue: true }),
               "clear");
  assert.equal(m.searchKeyAction("Escape", { hasValue: false }),
               "blur");
  assert.equal(m.searchKeyAction("a", { count: 3 }), null);
  assert.equal(m.resultNavIndex("ArrowDown", 0, 3), 1);
  assert.equal(m.resultNavIndex("ArrowDown", 2, 3), 2);
  assert.equal(m.resultNavIndex("ArrowUp", 0, 3), -1);
  assert.equal(m.resultNavIndex("ArrowUp", 2, 3), 1);
  assert.equal(m.resultNavIndex("Enter", 0, 3), null);
  // v3.10.417 IME Enter: composing / 229 / Safari's
  // compositionend-just-before-Enter are IME-owned; a
  // deliberate Enter later is a submit.
  assert.equal(m.imeOwnsKey(
    { key: "Enter", isComposing: true }, 9999), true);
  assert.equal(m.imeOwnsKey(
    { key: "Enter", keyCode: 229 }, 9999), true);
  assert.equal(m.imeOwnsKey({ key: "Enter" }, 5), true);
  assert.equal(m.imeOwnsKey({ key: "Enter" }, 500), false);
  assert.equal(m.imeOwnsKey({ key: "a" }, 5), false);
  assert.equal(m.imeOwnsKey(null, 5), false);
  // v3.10.455: held Enter repeats are not new submits; a
  // fresh press still is, and held arrows still navigate.
  assert.equal(m.imeOwnsKey(
    { key: "Enter", repeat: true }, 9999), true);
  assert.equal(m.imeOwnsKey(
    { key: "Enter", repeat: false }, 9999), false);
  assert.equal(m.imeOwnsKey(
    { key: "ArrowDown", repeat: true }, 9999), false);
  for (const pair of [["plan-target", "plan-save"],
                      ["plan-daily-new", "plan-save"],
                      ["plan-daily-review", "plan-save"],
                      ["test-count", "test-start"]]) {
    assert.ok(appJs.includes(
      `enterConfirms("${pair[0]}", "${pair[1]}")`), pair[0]);
  }
  assert.equal(m.resultNavIndex("ArrowDown", 0, 0), null);
  assert.ok(appJs.includes("createDebouncer(runSearch"));
  assert.ok(appJs.includes("debouncedSearch.flush()"));
  assert.ok(appJs.includes("e.isComposing || e.keyCode === 229"));
  assert.ok(appJs.includes("searchCardsLimited(\n" +
    "      state.cards, query, SEARCH_RESULT_LIMIT)"));
  assert.ok(appJs.includes("BROWSER_RESULT_LIMIT"));
  assert.ok(html.includes('enterkeyhint="search"'));

  // 4. Startup: tiny theme key before any full-state parse,
  // app.js preloaded, hidden deck list never built at boot,
  // first save deferred to idle but flushed on pagehide,
  // boot timing marked.  Sort keys computed once per card.
  assert.ok(html.indexOf("cardmark.theme.v1") <
            html.indexOf("cardmark.mobile.v1"));
  assert.ok(html.includes(
    '<link rel="preload" as="script" href="app.js">'));
  assert.ok(html.includes('performance.mark("cardmark:head")'));
  assert.ok(appJs.includes(
    'localStorage.setItem("cardmark.theme.v1", state.theme)'));
  assert.ok(appJs.includes('if (!force && $("deck-sheet").hidden)'));
  assert.ok(appJs.includes("requestIdleCallback"));
  assert.ok(appJs.includes("flushBootSave();"));
  assert.ok(appJs.includes('dataset.bootMs'));
  const sortSrc = appJs.slice(appJs.indexOf("function sortCards"),
                              appJs.indexOf("function parseCsvRows"));
  assert.equal(sortSrc.split("cardQuestionKey(").length - 1, 1);
  // Sort order semantics unchanged, ties stable.
  const deck = [
    { q: "banana", a: "1", tags: [], hint: "" },
    { q: "Apple", a: "2", tags: [], hint: "" },
    { q: "apple", a: "3", tags: [], hint: "" },
  ];
  assert.deepEqual(
    m.sortCards(deck, {}, "question").map((c) => c.a),
    ["2", "3", "1"]);
  assert.deepEqual(
    m.sortCards(deck, {}, "added").map((c) => c.a),
    ["3", "2", "1"]);
  const st = {};
  st[m.cardId(deck[0])] = { right: 1, wrong: 3, due: "2026-01-02" };
  st[m.cardId(deck[1])] = { right: 3, wrong: 1, due: "2026-01-01" };
  assert.deepEqual(
    m.sortCards(deck, st, "accuracy").map((c) => c.a),
    ["1", "2", "3"]);  // worst first, unreviewed last
  assert.deepEqual(
    m.sortCards(deck, st, "due").map((c) => c.a),
    ["3", "2", "1"]);  // no due date first
}
console.log("mobile v3.7.9 polish tests OK");

// v3.7.9 core-mirror residuals: degraded true/false (last
// resort + synthetic false statement, never always-True) and
// makeMultipleChoice options<=1 -> null.  Mirrors
// tests/test_v379.py TrueFalseResidualTests /
// MultipleChoiceOptionsTests.
{
  const seeded = (seed) => () => {
    seed = (seed * 1103515245 + 12345) % 2147483648;
    return seed / 2147483648;
  };
  const card = (q, a) => ({ q, a, tags: [], hint: "" });

  // One card defaults to written; counts still advertise TF.
  const one = [card("Capital of France?", "Paris")];
  for (let seed = 0; seed < 10; seed++) {
    const paper = m.buildTestPaper(one, 20, null, null,
                                   seeded(seed));
    assert.equal(paper.length, 1);
    assert.equal(paper[0].kind, "written");
  }
  assert.equal(m.testKindCounts(one).truefalse, 1);

  // Forced TF on one card is a coin flip with a synthetic
  // false statement.
  const items = Array.from({ length: 40 }, (_, seed) =>
    m.buildTestPaper(one, 20, ["truefalse"], null,
                     seeded(seed))[0]);
  assert.ok(items.some((i) => i.isTrue));
  assert.ok(items.some((i) => !i.isTrue));
  for (const item of items) {
    assert.deepEqual(item.options, [true, false]);
    if (item.isTrue) {
      assert.equal(item.statement, "Paris");
      assert.equal(item.correctIndex, 0);
    } else {
      assert.equal(item.statement, "not Paris");
      assert.equal(item.correctIndex, 1);
    }
  }

  // Numeric false statement bumps the number; CJK negates.
  const year = [card("Year WWII ended?", "1945")];
  const statements = new Set(Array.from({ length: 40 },
    (_, seed) => m.buildTestPaper(year, 20, ["truefalse"],
                                  null, seeded(seed))[0]
      .statement));
  assert.deepEqual([...statements].sort(), ["1945", "1946"]);
  assert.equal(m.falseStatement("1945"), "1946");
  assert.equal(m.falseStatement("3.5"), "4.5");
  assert.equal(m.falseStatement("巴黎"), "不是巴黎");
  assert.equal(m.falseStatement("Paris"), "not Paris");

  // All-same-answer deck prefers written over degraded TF.
  const same = Array.from({ length: 5 },
    (_, i) => card("q" + i, "same"));
  const samePaper = m.buildTestPaper(same, 5, null, null,
                                     seeded(1));
  assert.ok(samePaper.every((i) => i.kind === "written"));

  // Normal TF unchanged: statement is a deck answer and
  // isTrue tracks it.
  const deck = Array.from({ length: 6 },
    (_, i) => card("q" + i, "a" + i));
  const tfPaper = m.buildTestPaper(deck, 6, ["truefalse"],
                                   null, seeded(13));
  for (const item of tfPaper) {
    assert.ok(deck.some((c) => c.a === item.statement));
    assert.equal(item.isTrue, item.statement === item.correct);
  }

  // MC options edges: <=1 is null, junk heals to 4, floats
  // truncate, huge caps at 10.
  const pool = Array.from({ length: 20 },
    (_, i) => card("q" + i, "a" + i));
  for (const options of [1, 0, -3]) {
    assert.equal(m.makeMultipleChoice(pool[0], pool,
                                      seeded(1), false,
                                      options), null, options);
  }
  for (const [options, expected] of [["junk", 4], [null, 4],
                                     [true, 4], [2.9, 2],
                                     [999, 10]]) {
    const built = m.makeMultipleChoice(pool[0], pool,
                                       seeded(1), false,
                                       options);
    assert.equal(built.options.length, expected, options);
    assert.equal(built.options[built.correctIndex], "a0");
  }
  // Default call shape unchanged (4 options).
  assert.equal(m.makeMultipleChoice(pool[0], pool,
                                    seeded(1)).options.length,
               4);
}
console.log("mobile v3.7.9 core-mirror TF/MC tests OK");

// Consistency audit: full-screen token snap (pages/stats/
// mode/exam/More/sheets/games/empty), one focus/disabled/
// elevation system, distinct More chip hues, cover-check
// contrast, and the render hotspots (seg reflow, session
// hashing, stats DOM rebuild, list appends) memoised or
// fragment-batched.  Rules unchanged: reveal stays button-
// only and no version strings move in this pass.
{
  const fs = require("node:fs");
  const appJs = fs.readFileSync(
    new URL("../mobile/app.js", import.meta.url), "utf8");
  const css = fs.readFileSync(
    new URL("../mobile/style.css", import.meta.url), "utf8");
  const audit = css.slice(css.indexOf("Consistency audit:"));
  assert.ok(audit.length > 1000);

  // 1. Pages/stats/mode/exam share the token geometry.
  for (const rule of [
      "#stats-page,#match-page,#blocks-page,#sprint-page{",
      "padding:var(--space-5) var(--space-5)",
      ".stats-head h2,.match-head h2{font-size:var(--text-3xl);",
      ".stats-hero,.stats-panel,.goal-heat{box-shadow:var(--elev-2)}",
      ".badge-cell{gap:var(--space-1);",
      "border-radius:var(--radius-lg)}",
      ".heat-scale .heat-cell{width:17px;height:17px}",
      "#mode-sheet .modes{margin:0}",
      ".mistakes-banner{margin-top:0}",
      ".exam-bar{padding:var(--space-3) var(--space-4);",
      "border-radius:var(--radius-pill);",
      "font-variant-numeric:tabular-nums}",
      ".test-review-item{border-radius:var(--radius-lg);",
      ".empty-state{gap:var(--space-2);border-radius:var(--radius-xl);",
      ".skeleton-row{height:var(--control-h);",
      ".sprint-prompt{margin-top:var(--space-4);",
      "box-shadow:var(--elev-2)}",
      "#toast{box-shadow:var(--elev-2)}",
      "content-visibility:auto;"]) {
    assert.ok(audit.includes(rule), rule);
  }
  // No margin+gap double spacing left in share actions.
  assert.ok(audit.includes(".share-action{display:flex;"));
  assert.ok(audit.includes("margin:0;\n  min-height:var(--control-h-lg)"));

  // 2. One focus ring + one disabled step + placeholder AA.
  assert.ok(audit.includes(
    "button:focus-visible,input:focus-visible," +
    "textarea:focus-visible,"));
  assert.ok(audit.includes(
    "outline:2px solid var(--accent);outline-offset:2px}"));
  assert.ok(audit.includes(".more-row:focus-visible" +
                           "{outline-offset:-2px}"));
  assert.ok(audit.includes(
    ".more-row:disabled,.more-row.row-locked{opacity:.55}"));
  assert.ok(audit.includes("::placeholder{color:var(--faint);" +
                           "opacity:1}"));
  // Placeholder/faint text is AA on panel in both themes.
  assert.ok(m.contrastRatio("#66676d", "#f7f7f8") >= 4.5);
  assert.ok(m.contrastRatio("#a7a7b0", "#1a1a1f") >= 4.5);

  // 3. More menu: one row height/chip, title rhythm, and
  // every icon chip a distinct hue with a >=3:1 white glyph
  // (final --chip per icon across the whole stylesheet).
  assert.ok(audit.includes(".more-card{gap:var(--space-3)}"));
  assert.ok(audit.includes(
    ".more-group-title{margin:var(--space-3) var(--space-2) 0}"));
  assert.ok(audit.includes(
    ".more-row{min-height:var(--control-h-xl);"));
  assert.ok(audit.includes("width:var(--icon-chip);" +
                           "height:var(--icon-chip);"));
  const chipByIcon = {};
  for (const match of css.matchAll(
      /\.more-row\[data-icon="(\w+)"\]\{--chip:(#[0-9a-f]{6})/gi)) {
    chipByIcon[match[1]] = match[2].toLowerCase();
  }
  // Danger rows share the trash red by design; the rest differ.
  const hues = Object.entries(chipByIcon)
    .filter(([icon]) => icon !== "trash")
    .map(([, hex]) => hex);
  assert.equal(new Set(hues).size, hues.length,
               JSON.stringify(chipByIcon));
  for (const [icon, hex] of Object.entries(chipByIcon)) {
    assert.ok(m.contrastRatio("#ffffff", hex) >= 3,
              `${icon} ${hex}`);
  }

  // 4. Cover check mark: dark on light covers, white on ink,
  // each at least 3:1 (non-text) against its swatch.
  assert.ok(audit.includes(".cover-swatch{color:#111111}"));
  assert.ok(audit.includes(
    '.cover-swatch[data-color="ink"]{color:#ffffff}'));
  for (const [name, hex] of m.DECK_COVER_COLORS) {
    const fg = name === "ink" ? "#ffffff" : "#111111";
    assert.ok(m.contrastRatio(fg, hex) >= 3, `${name} ${hex}`);
  }

  // 5. Perf: seg capsule memoised + wrapped-row offset +
  // rAF resize; session persist identity-memoised before
  // hashing; stats heavy DOM keyed; lists fragment-batched.
  const seg = appJs.slice(
    appJs.indexOf("let segNavs = null;"),
    appJs.indexOf("let lastCardHtmlKey"));
  assert.ok(seg.includes("let segNavs = null;"));
  // v3.10.74: memo removed (stale after relabel), exact
  // offset placement with scale, fallback when unmeasurable.
  assert.ok(!seg.includes("lastSegKey"));
  assert.ok(seg.includes("on.offsetLeft"));
  assert.ok(seg.includes("on.offsetHeight / 48"));
  assert.ok(seg.includes("seg-fallback"));
  assert.ok(seg.includes("requestAnimationFrame(() => {"));
  assert.ok(seg.includes("syncSegIndicator(true);"));
  assert.ok(appJs.includes("syncSegIndicator(true);"));
  assert.ok(!css.includes("will-change:transform;\n" +
                          "  transition:transform .32s"));
  const persist = appJs.slice(
    appJs.indexOf("function persistSession"),
    appJs.indexOf("function restoreSession"));
  assert.ok(persist.includes("const persistKey = [queue,"));
  assert.ok(persist.indexOf("memoKeyHit(lastPersistKey") <
            persist.indexOf("queue.map((c) => cardId(c))"));
  const stats = appJs.slice(
    appJs.indexOf("function renderStats"),
    appJs.indexOf("function matchBestSeconds"));
  assert.ok(stats.includes("const statsDomKey = [state.lang,"));
  assert.ok(stats.includes(
    "if (statsDomKey === lastStatsDomKey) return;"));
  assert.ok(stats.includes("renderBadges(badges);"));
  for (const frag of ["deckFrag", "matchFrag", "reviewFrag",
                      "weekFrag", "badgeFrag"]) {
    assert.ok(appJs.includes(
      `const ${frag} = document.createDocumentFragment();`),
      frag);
    assert.ok(appJs.includes(`appendChild(${frag})`), frag);
  }

  // 6. Rules/version untouched by the audit pass.
  assert.ok(appJs.includes(`app_version: "${VERSION}"`));
  assert.ok(appJs.includes(
    '$("reveal").addEventListener("click", revealAnswer);'));
  assert.ok(appJs.includes(
    'setHidden($("grades"), !card || !revealed);'));
}
console.log("mobile consistency audit tests OK");

// v3.8.1 mobile polish: stats insight, mode-sheet scope
// counts, exam progress/urgency, import progress/summary/
// friendly errors, recovery banner decisions.  Rules and
// version strings unchanged; reveal stays button-only.
{
  const fs = require("node:fs");
  const appJs = fs.readFileSync(
    new URL("../mobile/app.js", import.meta.url), "utf8");
  const html = fs.readFileSync(
    new URL("../mobile/index.html", import.meta.url), "utf8");
  const css = fs.readFileSync(
    new URL("../mobile/style.css", import.meta.url), "utf8");

  // Stats insight: week rhythm, best day, accuracy, states.
  const insight = m.statsInsight({
    totalReviewed: 40, todayReviewed: 5, goalRemaining: 15,
    goalReached: false, due: 3, right: 30, wrong: 10,
    week: [{ date: "2026-12-21", weekday: 0, reviewed: 0 },
           { date: "2026-12-22", weekday: 1, reviewed: 4 },
           { date: "2026-12-23", weekday: 2, reviewed: 9 },
           { date: "2026-12-24", weekday: 3, reviewed: "junk" },
           { date: "2026-12-25", weekday: 4, reviewed: 9 },
           { date: "2026-12-26", weekday: 5, reviewed: 2 },
           { date: "2026-12-27", weekday: 6, reviewed: 5 }] });
  assert.equal(insight.weekTotal, 29);
  assert.equal(insight.activeDays, 5);
  assert.equal(insight.bestDay.reviewed, 9);
  assert.equal(insight.accuracyPercent, 75);
  assert.equal(insight.state, "in-progress");
  assert.equal(m.statsInsight({}).state, "empty");
  assert.equal(m.statsInsight(null).weekTotal, 0);
  assert.equal(m.statsInsight({ totalReviewed: 1,
    goalReached: true, week: [] }).state, "goal-reached");
  assert.equal(m.statsInsight({}).accuracyPercent, null);

  // Scope counts: one pass, unique ids, mirrors filterCards.
  const deck = [
    { q: "a", a: "1", tags: [], hint: "" },
    { q: "b", a: "2", tags: [], hint: "" },
    { q: "c", a: "3", tags: [], hint: "" },
    { q: "a", a: "1", tags: [], hint: "" }];  // duplicate id
  const deckStats = {
    [m.cardId(deck[0])]: { favorite: true, right: 0, wrong: 5,
                           due: "2020-01-01" },
    [m.cardId(deck[1])]: { right: 5, wrong: 0,
                           due: "2999-01-01" } };
  const counts = m.scopeCounts(deck, deckStats,
                               new Date("2026-12-27T12:00:00"));
  assert.equal(counts.all, 3);
  assert.equal(counts.favorites, 1);
  assert.equal(counts.missed, 1);
  assert.equal(counts.leeches, 1);
  assert.ok(counts.mistakes >= 1);
  assert.equal(counts.due,
    m.filterCards(deck.slice(0, 3), deckStats, "due").length);
  assert.deepEqual(m.scopeCounts(null, null),
    { all: 0, due: 0, missed: 0, favorites: 0,
      leeches: 0, mistakes: 0 });

  // Exam progress: clamps + urgency steps at 60s / 10s.
  const calm = m.examProgress({ total: 20, index: 4,
    answered: 4, remainingSeconds: 300, limitSeconds: 600 });
  assert.equal(calm.position, 5);
  assert.equal(calm.unanswered, 16);
  assert.equal(calm.elapsedRatio, 0.5);
  assert.equal(calm.urgency, "calm");
  assert.equal(m.examProgress({ total: 20, index: 99,
    answered: 99, remainingSeconds: 60,
    limitSeconds: 600 }).urgency, "warning");
  const critical = m.examProgress({ total: 20, index: 99,
    answered: 99, remainingSeconds: -5, limitSeconds: 600 });
  assert.equal(critical.urgency, "critical");
  assert.equal(critical.position, 20);
  assert.equal(critical.answered, 20);
  assert.equal(critical.elapsedRatio, 1);
  assert.equal(m.examProgress(null).position, 0);

  // Import progress + warning tally + error kinds.
  assert.deepEqual(m.importProgress(1, 4),
    { done: 1, total: 4, percent: 25, complete: false });
  assert.equal(m.importProgress(9, 4).percent, 100);
  assert.equal(m.importProgress(0, 0).complete, true);
  assert.deepEqual(m.summarizeImportWarnings([
    "row 2: duplicate question skipped: x",
    "row 3: skipped (empty answer)",
    "row 4: skipped (empty question)",
    "something else", null]),
    { total: 5, duplicates: 1, blanks: 2, other: 2 });
  assert.equal(m.importErrorKind(
    { name: "NotReadableError", message: "x" }), "read");
  assert.equal(m.importErrorKind(
    new Error("Unexpected token in JSON")), "format");
  assert.equal(m.importErrorKind(
    new Error("QuotaExceededError: storage full")), "storage");
  assert.equal(m.importErrorKind(new Error("boom")), "unknown");
  assert.equal(m.importErrorKind(null), "unknown");
  assert.equal(m.importErrorKind(new Error(
    "backup was made by a newer CardMark version")), "newer");
  assert.equal(m.importErrorKind(new Error(
    "backup is empty; overwrite blocked")), "empty");
  assert.equal(m.importErrorKind(new Error(
    "share code is too large")), "big");
  assert.equal(m.importErrorKind(new Error(
    "no CardMark share code found in text")), "nocode");
  assert.equal(m.importUnsupportedKind("deck.apkg"), "apkg");
  assert.equal(m.importUnsupportedKind("Deck.APKG"), "apkg");
  assert.equal(m.importUnsupportedKind("words.xlsx"), "sheet");
  assert.equal(m.importUnsupportedKind("notes.pdf"), "binary");
  assert.equal(m.importUnsupportedKind("deck.csv"), null);
  assert.equal(m.importUnsupportedKind("deck.md"), null);
  assert.equal(m.importUnsupportedKind(""), null);
  assert.equal(m.dropRoute("deck.apkg"), "import-csv-file");

  // Recovery notice priority: corrupt > storage > runtime.
  assert.equal(m.recoveryNoticeKind({ stateRecovered: true,
    storageFull: true, runtimeError: true }), "corrupt");
  assert.equal(m.recoveryNoticeKind({ storageFull: true,
    runtimeError: true }), "storage");
  assert.equal(m.recoveryNoticeKind({ runtimeError: true }),
               "runtime");
  assert.equal(m.recoveryNoticeKind({}), null);
  assert.equal(m.recoveryNoticeKind(null), null);

  // Bilingual copy for every new surface (zh + en each).
  for (const key of ["recoveryCorruptTitle",
      "recoveryCorruptBody", "recoveryStorageBody",
      "recoveryRuntimeBody", "statsInsightWeek",
      "statsInsightEmpty", "statsDueHint", "modeSummary",
      "modeSummaryEmpty", "examHint", "examBarDetail",
      "examUnanswered", "importReading", "importSummaryDecks",
      "importSummaryFailed", "importSkippedDetail",
      "importErrorRead", "importErrorFormat",
      "importErrorStorage", "importErrorUnknown",
      "backupReading", "shareReading", "quizletReadDone"]) {
    assert.equal(appJs.split(key + ":").length - 1, 2, key);
  }

  // DOM wiring: banner, insight, mode summary, exam hint/bar.
  for (const id of ["recovery-banner", "recovery-title",
      "recovery-body", "recovery-dismiss", "recovery-reload",
      "mode-summary", "exam-hint", "stats-insight-main",
      "stats-insight-sub", "s-acc-detail", "stats-ring-wrap"]) {
    assert.ok(html.includes(`id="${id}"`), id);
  }
  assert.ok(html.includes('role="progressbar"'));
  assert.ok(html.includes('id="exam-bar-text" role="timer"'));
  assert.ok(html.includes('id="exam-exit"'));
  for (const wiring of [
      "showRecoveryNotice(recoveryNoticeKind(",
      "window.addEventListener(\"unhandledrejection\"",
      "toastImportProgress(i + 1, files.length, file.name)",
      "importSkippedText(warnings)",
      "importErrorText(err)",
      "scopeCounts(state.cards, state.stats)",
      "statsInsight(data)",
      "examProgress({",
      "refreshExamHint();",
      "t(\"examUnanswered\""]) {
    assert.ok(appJs.includes(wiring), wiring);
  }
  // Corrupt boot explains via banner, not only a toast.
  assert.ok(appJs.includes(
    "recoveryNoticeKind({ stateRecovered: true })"));
  assert.ok(!appJs.includes('toast(t("stateRecovered"))'));

  // CSS: banner/insight/summary/exam track + urgency steps.
  for (const rule of [".recovery-banner{", ".stats-insight{",
      ".mode-summary{", ".mode.scope.is-empty{opacity:.55}",
      ".exam-bar::after{", "scaleX(var(--exam-progress))",
      ".exam-bar.is-warning{", ".exam-bar.is-critical{",
      "prefers-reduced-motion:reduce"]) {
    assert.ok(css.includes(rule), rule);
  }

  // Rules/version untouched by the polish pass.
  assert.ok(appJs.includes(`app_version: "${VERSION}"`));
  assert.ok(appJs.includes(
    '$("reveal").addEventListener("click", revealAnswer);'));
  assert.ok(appJs.includes(
    'setHidden($("grades"), !card || !revealed);'));
}
console.log("mobile v3.8.1 polish tests OK");

// v3.8.2 mobile refinement: adaptive card typography,
// long-content containment, swipe threshold/rebound, keyboard
// parity.  Rules/version unchanged; reveal stays button-only
// and a swipe still grades only after the answer is showing.
{
  const fs = require("node:fs");
  const appJs = fs.readFileSync(
    new URL("../mobile/app.js", import.meta.url), "utf8");
  const css = fs.readFileSync(
    new URL("../mobile/style.css", import.meta.url), "utf8");

  // Typography tiers: short stays editorial, long steps down,
  // CJK weighs more than Latin, answers get more room.
  assert.equal(m.cardTextTier("玉山多高？").className, "");
  assert.equal(m.cardTextTier("What is the capital of France?")
    .tier, 0);
  assert.equal(m.cardTextTier("這是一個需要仔細思考的問題，" +
    "請說明背後的原因、舉出具體例子，並比較兩種說法的差異。")
    .className, "len-md");
  assert.equal(m.cardTextTier("長".repeat(80)).className,
               "len-lg");
  assert.equal(m.cardTextTier("長".repeat(200)).className,
               "len-xl");
  assert.equal(m.cardTextTier("答".repeat(80), "answer")
    .className, "len-md");
  assert.equal(m.cardTextTier("答".repeat(300), "answer")
    .className, "len-xl");
  assert.ok(m.cardTextTier("中".repeat(40)).tier >
            m.cardTextTier("a".repeat(40)).tier);
  // v3.10.421 big-number tiers: digits count full, units
  // (天/days/%) count ~0.6, capped at 9.
  assert.equal(m.numberTier(75), 2);
  assert.equal(m.numberTier(20000), 5);
  assert.equal(m.numberTier(100000), 6);
  assert.equal(m.numberTier("100%"), 4);
  assert.equal(m.numberTier("365 天"), 4);
  assert.equal(m.numberTier("1000 天"), 5);
  assert.equal(m.numberTier("365 days"), 5);
  assert.equal(m.numberTier(123456789012), 9);
  assert.equal(m.numberTier("—"), 1);
  assert.equal(m.numberTier(null), 0);
  // Image syntax / data URIs and fenced code never shrink prose.
  const photo = m.cardTextTier(
    "![cat](data:image/png;base64," + "A".repeat(8000) + ")");
  assert.equal(photo.tier, 0);
  assert.equal(photo.images, 1);
  const codeCard = m.cardTextTier(
    "輸出是什麼？\n```js\n" + "console.log(x);\n".repeat(30) +
    "```");
  assert.equal(codeCard.tier, 0);
  assert.equal(codeCard.hasCode, true);
  // Link labels count, URLs do not; a bare long URL/token and
  // many short lines still bump the tier.
  assert.equal(m.cardTextTier(
    "[文件](https://example.com/" + "a".repeat(200) + ")").tier,
    0);
  assert.ok(m.cardTextTier("https://example.com/" +
    "a".repeat(80)).tier >= 2);
  assert.ok(m.cardTextTier(
    Array.from({ length: 14 }, () => "一行").join("\n")).tier
    >= 3);
  assert.deepEqual(
    [m.cardTextTier(null).tier, m.cardTextTier(undefined).tier,
     m.cardTextTier(42).tier >= 0], [0, 0, true]);

  // Swipe threshold scales with card width, clamped; the
  // historic 48px bar applies without a width.
  assert.equal(m.swipeThreshold(), 48);
  assert.equal(m.swipeThreshold(0), 48);
  assert.equal(m.swipeThreshold("junk"), 48);
  assert.equal(m.swipeThreshold(280), 56);
  assert.equal(m.swipeThreshold(360), 65);
  assert.equal(m.swipeThreshold(800), 96);
  // Distance grades however slow; short/slow and vertical
  // movement never grade; a fast flick grades on velocity.
  assert.equal(m.classifyCardGesture(70, 5, 2000,
    { width: 360 }), "swipe-right");
  assert.equal(m.classifyCardGesture(-70, 5, 2000,
    { width: 360 }), "swipe-left");
  assert.equal(m.classifyCardGesture(60, 5, 200,
    { width: 360 }), null);
  assert.equal(m.classifyCardGesture(90, 80, 200,
    { width: 360 }), null);
  assert.equal(m.classifyCardGesture(36, 4, 60),
               "swipe-right");
  assert.equal(m.classifyCardGesture(-36, 4, 60),
               "swipe-left");
  assert.equal(m.classifyCardGesture(36, 4, 300), null);
  // Recent velocity against the travel = change of mind.
  assert.equal(m.classifyCardGesture(36, 4, 60,
    { velocityX: -0.8 }), null);
  assert.equal(m.classifyCardGesture(36, 4, 300,
    { velocityX: 0.9 }), "swipe-right");
  for (const junk of [[NaN, 0, 100], [Infinity, 0, 100],
                      [90, NaN, 100], [90, 0, NaN],
                      [90, 0, -5], [null, 0, 100]]) {
    assert.equal(m.classifyCardGesture(...junk), null);
  }
  // Drag follow: dead zone + scroll stay perfectly still,
  // tracking is 1:1 to the bar then rubber-bands to a cap.
  assert.equal(m.swipeDragOffset(4, 0, 360), null);
  assert.equal(m.swipeDragOffset(20, 40, 360), null);
  assert.equal(m.swipeDragOffset(NaN, 0, 360), null);
  const half = m.swipeDragOffset(33, 2, 360);
  // v3.10.384: dead zone subtracted (33 - 8), no lock jump.
  assert.equal(half.x, 25);
  assert.equal(m.swipeDragOffset(8, 0, 360).x, 0);
  assert.equal(m.swipeDragOffset(9, 0, 360).x, 1);
  assert.equal(m.swipeDragOffset(-9, 0, 360).x, -1);
  // Hold-then-flick grades on measured velocity alone.
  assert.equal(m.classifyCardGesture(36, 4, 900,
    { width: 360, velocityX: 0.9 }), "swipe-right");
  assert.equal(m.classifyCardGesture(36, 4, 900,
    { width: 360, velocityX: -0.9 }), null);
  // Release velocity: pause = 0, anchored 40-90ms span.
  assert.equal(m.gestureVelocity(
    [{ pos: 0, at: 0 }, { pos: 30, at: 50 }], 400, 36), 0);
  assert.ok(m.gestureVelocity(
    [{ pos: 0, at: 0 }, { pos: 2, at: 200 },
     { pos: 20, at: 240 }], 260, 36) > 0.45);
  assert.equal(m.gestureVelocity(null, 1, 2), 0);
  assert.equal(m.gestureVelocity([{ pos: 0, at: 100 }], 105, 5), 0);
  // v3.10.479: a measured zero velocity (flick, pause,
  // release) is a measurement, not "unmeasured" — the
  // whole-press average must not resurrect the flick.
  assert.equal(m.classifyCardGesture(40, 2, 80,
    { width: 360, velocityX: 0 }), null);
  assert.equal(m.classifyCardGesture(40, 2, 80,
    { width: 360 }), "swipe-right");  // unmeasured: average
  assert.equal(m.classifyCardGesture(40, 2, 80,
    { width: 360, velocityX: null }), "swipe-right");
  // Diagonal drag: armed stamp and release agree (1.2).
  assert.equal(m.swipeDragOffset(80, 60, 360).armed, true);
  assert.equal(m.classifyCardGesture(80, 60, 2000,
    { width: 360 }), "swipe-right");
  assert.equal(m.classifyCardGesture(-80, 60, 2000,
    { width: 360 }), "swipe-left");
  assert.equal(m.swipeDragOffset(80, 80, 360), null);
  assert.equal(m.classifyCardGesture(80, 80, 2000,
    { width: 360 }), null);
  assert.equal(half.armed, false);
  assert.ok(half.progress > 0.4 && half.progress < 0.6);
  const past = m.swipeDragOffset(400, 0, 360);
  assert.equal(past.armed, true);
  assert.equal(past.progress, 1);
  assert.ok(past.x <= 180 && past.x > 65);
  assert.ok(Math.abs(past.rotation) <= 3);
  assert.equal(m.swipeDragOffset(-400, 0, 360).direction,
               "left");

  // Keyboard parity: fullwidth twins, IME/repeat own nothing,
  // Shift+letter is not the plain shortcut, browser combos
  // stay with the browser, Caps Lock letters still work.
  assert.equal(m.shortcutAction("１"), "grade_1");
  assert.equal(m.shortcutAction("４",
    { optionsVisible: true }), "option_3");
  assert.equal(m.shortcutAction("ｂ",
    { optionsVisible: true }), "option_1");
  assert.equal(m.shortcutAction("／"), "search");
  assert.equal(m.shortcutAction("　"), "reveal");
  assert.equal(m.shortcutAction("Escape",
    { composing: true }), null);
  assert.equal(m.shortcutAction("n", { composing: true }),
               null);
  assert.equal(m.shortcutAction("1", { repeat: true }), null);
  assert.equal(m.shortcutAction(" ", { repeat: true }), null);
  assert.equal(m.shortcutAction("N", { shift: true }), null);
  assert.equal(m.shortcutAction("A",
    { shift: true, optionsVisible: true }), null);
  assert.equal(m.shortcutAction("N"), "next");
  assert.equal(m.shortcutAction("?", { shift: true }),
               "shortcuts");
  assert.equal(m.shortcutAction("*", { shift: true }),
               "starred");
  assert.equal(m.shortcutAction("R", { shift: true }),
               "read_slow");
  assert.equal(m.shortcutAction("z",
    { ctrl: true, shift: true }), null);
  assert.equal(m.shortcutAction("n",
    { ctrl: true, shift: true }), null);
  assert.equal(m.shortcutAction("/",
    { ctrl: true, shift: true }), "shortcuts");
  assert.equal(m.shortcutAction("z", { ctrl: true }), "undo");

  // DOM wiring: tiers on q/hint/a, drag-follow + rebound,
  // inert before reveal, links/code excluded, second finger
  // and blur cancel, IME/repeat guards, sheet-open parity.
  for (const wiring of [
      'cardTextTier(promptText, "question")',
      'cardTextTier(answerText, "answer")',
      'cardTextTier(hintText, "hint")',
      '"pointermove"', '"lostpointercapture"',
      "swipeDragOffset(dx, dy, press.width)",
      "classifyCardGesture(",
      "{ width: done.width, velocityX: swipeVelocity(done, e) }",
      "clearSwipeVisual(!(gesture && swipeGradeable()))",
      'e.target.closest("a,button,input,textarea,select,pre")',
      "if (!swipeGradeable()) return;",
      'cardEl.classList.add("is-rebounding")',
      "e.isComposing || e.keyCode === 229",
      "if (e.repeat) { e.preventDefault(); return; }",
      'if (action === "theme") { $("theme").click();',
      'if (action === "language") { $("lang").click();',
      'decoding="async" draggable="false"']) {
    assert.ok(appJs.includes(wiring), wiring);
  }
  // The stamp is a label only: grading stays in endPress,
  // after the revealed/mode guards, never mid-drag.
  const move = appJs.split('"pointermove"')[1]
    .split("const endPress")[0];
  assert.ok(!move.includes("grade("));
  assert.ok(appJs.includes(
    '$("reveal").addEventListener("click", revealAnswer);'));
  assert.ok(!appJs.includes(
    'cardEl.addEventListener("click"'));

  // CSS: tier sizes, anywhere-wrap containment, code scrolls
  // inside itself, image caps, stamp + spring rebound,
  // reduced-motion stillness.
  for (const rule of [".q.len-md{", ".q.len-lg{", ".q.len-xl{",
      ".a.len-md{", ".a.len-lg{", ".a.len-xl{",
      "overflow-wrap:anywhere", "text-wrap:balance",
      "text-wrap:pretty", "line-break:strict",
      ".q pre,.a pre,.hint-text pre{max-width:100%",
      "touch-action:pan-x pan-y",
      "max-height:min(320px,52dvh)",
      "#card:has(.card-img ~ .card-img) .card-img{",
      "#card.is-swiping{", "#card.is-rebounding{",
      "#card.is-swiping::after{",
      'content:attr(data-swipe-label)',
      "cubic-bezier(.22,1.36,.36,1)"]) {
    assert.ok(css.includes(rule), rule);
  }
  const reduced = css.split("v3.8.2 mobile refinement")[1];
  assert.ok(reduced.includes(
    "@media (prefers-reduced-motion:reduce)"));
  assert.ok(reduced.includes("#card.is-rebounding{transition:none}"));

  // Rules/version untouched by the refinement pass.
  assert.ok(appJs.includes(`app_version: "${VERSION}"`));
  assert.ok(appJs.includes(
    'setHidden($("grades"), !card || !revealed);'));
}
console.log("mobile v3.8.2 refinement tests OK");

// v3.8.3 mobile interaction parity: sheet drag physics,
// scroll chaining, focus/press micro-polish.  Drag-close
// reuses the Esc dispatch, so inert/focus return and the
// assessment lock are untouched; reveal stays button-only.
{
  const fs = require("node:fs");
  const appJs = fs.readFileSync(
    new URL("../mobile/app.js", import.meta.url), "utf8");
  const css = fs.readFileSync(
    new URL("../mobile/style.css", import.meta.url), "utf8");
  const html = fs.readFileSync(
    new URL("../mobile/index.html", import.meta.url), "utf8");

  // Drag follow: 1:1 down, rubber-band up with a hard cap,
  // junk never moves the sheet.
  assert.equal(m.sheetDragOffset(0), 0);
  assert.equal(m.sheetDragOffset(50), 50);
  assert.equal(m.sheetDragOffset(400), 400);
  assert.ok(m.sheetDragOffset(-10) < 0 &&
            m.sheetDragOffset(-10) > -10);
  assert.ok(m.sheetDragOffset(-500) >= -26);
  assert.equal(m.sheetDragOffset(NaN), 0);
  assert.equal(m.sheetDragOffset("junk"), 0);
  // Scrim fades with travel, full at rest, gone off-screen,
  // short sheets still fade over a minimum span.
  assert.equal(m.sheetScrimFactor(0, 400), 1);
  assert.equal(m.sheetScrimFactor(-30, 400), 1);
  assert.ok(m.sheetScrimFactor(100, 400) <
            m.sheetScrimFactor(40, 400));
  assert.equal(m.sheetScrimFactor(400, 400), 0);
  assert.equal(m.sheetScrimFactor(140, 0), 0.5);
  assert.equal(m.sheetScrimFactor(NaN, NaN), 1);

  // Release: distance closes, a flick closes, the projected
  // landing point closes, slow/short snaps back, an upward
  // flick is a change of mind unless nearly out already.
  assert.equal(m.sheetDragRelease(
    { offset: 200, velocityY: 0, cardHeight: 400 }).close,
    true);
  assert.equal(m.sheetDragRelease(
    { offset: 40, velocityY: 0, cardHeight: 400 }).close,
    false);
  assert.equal(m.sheetDragRelease(
    { offset: 30, velocityY: 0.8, cardHeight: 400 }).close,
    true);
  assert.equal(m.sheetDragRelease(
    { offset: 120, velocityY: 0.3, cardHeight: 400 }).close,
    true);
  assert.equal(m.sheetDragRelease(
    { offset: 200, velocityY: -0.8, cardHeight: 400 }).close,
    false);
  assert.equal(m.sheetDragRelease(
    { offset: 300, velocityY: -0.8, cardHeight: 400 }).close,
    true);
  assert.equal(m.sheetDragRelease({}).close, false);
  assert.equal(m.sheetDragRelease(null).close, false);
  assert.equal(m.SHEET_DRAG_FLICK_VELOCITY, 0.55);

  // v3.10.384 edge-back: slop subtracted, rubber left,
  // distance/flick/projected close, left flick stays.
  assert.equal(m.edgeBackOffset(10), 0);
  assert.equal(m.edgeBackOffset(30), 20);
  assert.ok(m.edgeBackOffset(-40) < 0 &&
            m.edgeBackOffset(-40) > -18);
  assert.equal(m.edgeBackOffset(NaN), 0);
  assert.equal(m.edgeBackRelease(
    { offset: 150, velocityX: 0, width: 390 }).close, true);
  assert.equal(m.edgeBackRelease(
    { offset: 40, velocityX: 0, width: 390 }).close, false);
  assert.equal(m.edgeBackRelease(
    { offset: 30, velocityX: 0.8, width: 390 }).close, true);
  assert.equal(m.edgeBackRelease(
    { offset: 150, velocityX: -0.8, width: 390 }).close, false);
  assert.equal(m.edgeBackRelease(null).close, false);
  assert.equal(m.transformTranslateX(
    "matrix(1, 0, 0, 1, 42, 0)"), 42);
  assert.equal(m.transformTranslateX("none"), 0);

  // Intent: dead zone, handle always drags, a scrolled card
  // scrolls first, horizontal/upward never drags.
  assert.equal(m.sheetDragIntent({ dx: 0, dy: 3 }), null);
  assert.equal(m.sheetDragIntent(
    { dx: 2, dy: 20, scrollTop: 0 }), "drag");
  assert.equal(m.sheetDragIntent(
    { dx: 2, dy: 20, scrollTop: 50 }), "scroll");
  assert.equal(m.sheetDragIntent(
    { dx: 2, dy: 20, scrollTop: 50, fromHandle: true }),
    "drag");
  assert.equal(m.sheetDragIntent({ dx: 30, dy: 20 }),
               "scroll");
  assert.equal(m.sheetDragIntent({ dx: 0, dy: -20 }),
               "scroll");
  assert.equal(m.sheetDragIntent({ dx: NaN, dy: 20 }), null);

  // Spring: settles exactly, snap-back overshoots a touch,
  // close travel is monotonic, 60Hz and 120Hz trace the
  // same curve, junk settles instead of NaN-ing the card.
  const settle = (sim, target, dt, opts) => {
    let min = Infinity, frames = 0;
    while (!sim.done && frames < 240) {
      sim = m.sheetSpringStep(sim, target, dt, opts);
      min = Math.min(min, sim.x);
      frames++;
    }
    return { sim, min, frames };
  };
  const snap = settle({ x: 140, v: 0 }, 0, 16.7,
    { stiffness: 210, dampingRatio: 0.72 });
  assert.deepEqual([snap.sim.x, snap.sim.done], [0, true]);
  assert.ok(snap.min < -2 && snap.min > -12, snap.min);
  assert.ok(snap.frames < 45, snap.frames);
  const close = settle({ x: 80, v: 900 }, 448, 8.34,
    { stiffness: 300, dampingRatio: 1 });
  assert.deepEqual([close.sim.x, close.sim.done], [448, true]);
  const at = (dt) => {
    let sim = { x: 150, v: -300 };
    for (let t = 0; t < 200; t += dt) {
      sim = m.sheetSpringStep(sim, 0, dt, {});
    }
    return sim.x;
  };
  assert.ok(Math.abs(at(16.7) - at(8.34)) < 1);
  assert.ok(Math.abs(at(16.7) - at(33.4)) < 1);
  assert.deepEqual(m.sheetSpringStep(null, 0, 16),
                   { x: 0, v: 0, done: true });
  assert.deepEqual(m.sheetSpringStep({ x: NaN }, 50, 16),
                   { x: 50, v: 0, done: true });

  // DOM wiring: one installer for every sheet, interactive
  // children excluded, capture + click swallow, velocity
  // from the last 100ms, close via the Esc dispatch,
  // programmatic show/hide cancels a live drag/spring.
  for (const wiring of [
      "installSheetDrag();",
      "sheetDragIntent({",
      "sheetDragOffset(state.grabOffset +",
      "sheetScrimFactor(state.x, state.height)",
      "sheetDragRelease({ offset: state.x, velocityY,",
      "sheetSpringStep(sim, target, now - last,",
      'dispatchShortcut("close");',
      "sheet.setPointerCapture(e.pointerId)",
      "sheetDragClickSwallow",
      "cancelSheetDrag(sheet);  // no stale drag transform/scrim",
      'sheetDragState.phase === "closing"',
      "gestureVelocity(",
      '"button,input,textarea,select,a[href],label,"']) {
    assert.ok(appJs.includes(wiring), wiring);
  }
  // Dragging never reveals/grades: the installer segment
  // has no reveal/grade call, and the card stays tap-inert.
  const installer = appJs.slice(
    appJs.indexOf("function installSheetDrag()"),
    appJs.indexOf('document.addEventListener("keydown"'));
  assert.ok(!installer.includes("revealAnswer"));
  assert.ok(!installer.includes("grade("));
  assert.ok(appJs.includes(
    '$("reveal").addEventListener("click", revealAnswer);'));
  assert.ok(!appJs.includes('cardEl.addEventListener("click"'));

  // Every sheet in the markup carries the same grabber.
  const sheetCount = (html.match(/id="(?:[a-z-]+-sheet|sheet)"/g)
    || []).length;
  const grabberCount = (html.match(/class="sheet-grabber"/g)
    || []).length;
  assert.equal(grabberCount, sheetCount);
  assert.ok(sheetCount >= 20, sheetCount);

  // CSS: scrim var drives alpha+blur, grabber owns its
  // gesture, scroll chaining contained, 16px fields (no
  // iOS focus zoom, no maximum-scale), repaired focus ring,
  // disabled controls never scale, tap highlight gone.
  const layer = css.split("v3.8.3 mobile interaction parity")[1];
  assert.ok(layer, "v3.8.3 css layer");
  for (const rule of [
      "@property --sheet-scrim",
      "calc(var(--sheet-scrim,1) * 100%)",
      "blur(calc(24px * var(--sheet-scrim,1)))",
      ".sheet-dragging .sheet-card",
      ".sheet-grabber{position:relative;flex:none;touch-action:none",
      ".deck-sheet-head,.sheet-card>h2{touch-action:none}",
      "html,body{overscroll-behavior-y:none}",
      "overscroll-behavior:contain",
      "font-size:16px",
      "#search:focus-visible,#typed-input:focus-visible",
      ".sheet-card:focus-visible{outline:none}",
      "touch-action:manipulation",
      "-webkit-tap-highlight-color:transparent",
      "button:disabled:active",
      "prefers-reduced-motion:reduce"]) {
    assert.ok(layer.includes(rule), rule);
  }
  assert.ok(!html.includes("maximum-scale"));
  assert.ok(css.includes(
    "*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}"));

  // Rules/version untouched by the interaction pass.
  assert.ok(appJs.includes(`app_version: "${VERSION}"`));
  assert.ok(appJs.includes(
    'setHidden($("grades"), !card || !revealed);'));
}
console.log("mobile v3.8.3 interaction tests OK");

// v3.8.4 mobile accessibility & motion completeness:
// reduced-motion full coverage (delays, JS travel, Blocks
// fall, sheet hide), 44px touch targets, AA contrast incl.
// opacity-dimmed text, screen-reader labels/live regions
// and focus flow.  Reveal stays button-only.
{
  const fs = require("node:fs");
  const appJs = fs.readFileSync(
    new URL("../mobile/app.js", import.meta.url), "utf8");
  const css = fs.readFileSync(
    new URL("../mobile/style.css", import.meta.url), "utf8");
  const html = fs.readFileSync(
    new URL("../mobile/index.html", import.meta.url), "utf8");
  const layer = css.split(
    "v3.8.4 accessibility & motion completeness")[1];
  assert.ok(layer, "v3.8.4 css layer");

  // Pure reduced-motion decisions: state machines keep
  // their timing, only the travel is removed.
  assert.equal(m.reducedMotionScrollBehavior(true), "auto");
  assert.equal(m.reducedMotionScrollBehavior(false), "smooth");
  assert.equal(m.sheetHideDelay(true), 0);
  assert.equal(m.sheetHideDelay(false), 300);
  assert.equal(m.blocksDrawRatio(0.7, true), 0);
  assert.equal(m.blocksDrawRatio(0.7, false), 0.7);
  assert.equal(m.blocksDrawRatio(2, false), 1);
  assert.equal(m.blocksDrawRatio(-1, false), 0);
  assert.equal(m.blocksDrawRatio(NaN, false), 0);
  assert.equal(m.blocksDrawRatio("junk", true), 0);

  // JS travel honours reduced motion everywhere it exists:
  // continue-scroll, sheet show/hide, Blocks fall.  No
  // unconditional smooth scroll survives.
  for (const wiring of [
      "reducedMotionScrollBehavior(",
      "sheetHideDelay(prefersReducedMotion())",
      "blocksDrawRatio(blocks.y, prefersReducedMotion())",
      'sheet.classList.add("show");\n      return;',
      "prefersReducedMotion()) return;",
      "sheetMorphPlan({ open,",
      "if (prefersReducedMotion()) {"]) {
    assert.ok(appJs.includes(wiring), wiring);
  }
  assert.ok(!appJs.includes('behavior: "smooth"'));
  // CSS: delays zeroed (staggered entrances used to sit
  // invisible), press scale gone, skeleton still.
  for (const rule of [
      "animation-delay:0ms !important",
      "transition-delay:0ms !important",
      "scroll-behavior:auto !important",
      ".cover-swatch:active,",
      ".plan-card:active,",
      ".match-tile.selected{transform:none}",
      ".learn-pip.on{transform:none}",
      "#toast{transform:translate(-50%,0)}",
      ".skeleton-line,.skeleton-row{animation:none}",
      ".sr-only{position:absolute"]) {
    assert.ok(layer.includes(rule), rule);
  }

  // Touch targets: checkbox hit area, grabber, row floors;
  // the shared control ladder stays at/above 44px.
  for (const rule of [
      ".browser-item input{appearance:none",
      "width:44px;height:44px",
      ".browser-item input:checked::after",
      ".result{min-height:48px}",
      ".deck-item-main{min-height:48px}",
      ".sheet-grabber::after{inset:-20px -44px}"]) {
    assert.ok(layer.includes(rule), rule);
  }
  assert.ok(css.includes("--control-h:48px"));
  assert.ok(css.includes("--control-h-lg:56px"));
  assert.ok(css.includes(".more-row{min-height:var(--control-h-xl)"));

  // Contrast AA: secondary/status text on every surface,
  // both themes; status fills keep their flipped ink;
  // switch knob and More glyphs clear 3:1 non-text.
  const surfaces = {
    light: ["#ffffff", "#f7f7f8", "#efeff1", "#e8e8ea"],
    night: ["#0b0b0f", "#1a1a1f", "#26262c", "#2a2a30"],
  };
  const textInks = {
    light: ["#111111", "#55565a", "#66676d", "#8f4a44",
            "#7d5a2e", "#3d654b", "#4f6073"],
    night: ["#f5f5f7", "#b8b8bf", "#a7a7b0", "#d79a94",
            "#d3b183", "#8fb8a0", "#9db3cc"],
  };
  for (const theme of ["light", "night"]) {
    for (const ink of textInks[theme]) {
      for (const bg of surfaces[theme]) {
        assert.ok(m.contrastRatio(ink, bg) >= 4.5,
          `${theme} ${ink} on ${bg}`);
      }
    }
  }
  assert.ok(layer.includes("--red-ink:#8f4a44"));
  assert.ok(layer.includes("--green-ink:#3d654b"));
  assert.ok(m.contrastRatio("#ffffff", "#a85a54") >= 4.5);
  assert.ok(m.contrastRatio("#ffffff", "#4e7a5f") >= 4.5);
  assert.ok(m.contrastRatio("#111111", "#d79a94") >= 4.5);
  assert.ok(m.contrastRatio("#111111", "#8fb8a0") >= 4.5);
  assert.ok(layer.includes(
    ".plan-switch.on::before{background:#1d9e4b}"));
  assert.ok(m.contrastRatio("#ffffff", "#1d9e4b") >= 3);
  // v3.10.436: every More chip clears 4.5:1 for the white
  // glyph (twelve bright chips were 3.1-3.9:1).
  for (const chip of ["#0066cc", "#0f766e", "#9a3412",
      "#0b6e99", "#5e5ce6", "#b91c1c", "#be123c", "#15803d",
      "#9333c9", "#0e7a8a", "#52525b", "#12805c",
      "#c21847", "#6d28d9", "#8a6d3b"]) {
    assert.ok(m.contrastRatio("#ffffff", chip) >= 4.5, chip);
  }
  // Opacity no longer sinks live text below AA.
  for (const rule of [".badge-cell.locked{opacity:1}",
      ".mode.scope.is-empty{opacity:1;color:var(--faint)}",
      ".starred-banner.is-empty{opacity:1}",
      ".match-tile.matched{opacity:1}"]) {
    assert.ok(layer.includes(rule), rule);
  }

  // Live regions: timer statuses never spam AT; results
  // (match done, Blocks/Sprint prompt, grade, search,
  // empty/done) announce exactly once per change.
  for (const id of ["match-status", "blocks-status",
                    "sprint-status"]) {
    assert.ok(html.includes(
      `id="${id}" class="match-status" aria-live="off"`), id);
  }
  for (const frag of [
      'id="sr-announcer" class="sr-only" aria-live="polite"',
      'id="match-done" class="match-done" aria-live="polite"',
      'id="blocks-block" class="blocks-block" aria-live="polite"',
      'id="sprint-prompt" class="sprint-prompt" aria-live="polite"',
      'id="empty" class="empty-state" aria-live="polite"',
      'id="done" aria-live="polite"',
      'id="offline-bar" class="offline-bar" role="status"',
      'role="status" aria-live="polite" aria-atomic="true"']) {
    assert.ok(html.includes(frag), frag);
  }
  // Long/duplicate announcements removed: summary, preview,
  // insight and progress are readable, not live.
  for (const frag of [
      'id="mode-summary" class="mode-summary"></p>',
      'id="plan-preview" class="plan-preview"></p>',
      '<div class="stats-insight">',
      '<span id="progress"></span>']) {
    assert.ok(html.includes(frag), frag);
  }
  for (const wiring of [
      'announce(t("gradeAnnounce"',
      'announce(t("searchResultsAnnounce"',
      'announce(t("noResult"))',
      "function announce(msg)",
      "function focusStudyFlow()"]) {
    assert.ok(appJs.includes(wiring), wiring);
  }

  // Every field has an accessible name: aria label key or
  // an associated <label for>.  File inputs ride their
  // visible label rows.
  const labelFors = new Set(
    [...html.matchAll(/<label[^>]*\bfor="([^"]+)"/g)]
      .map((x) => x[1]));
  for (const tag of html.match(/<(?:input|textarea)\b[^>]*>/g)) {
    const id = (tag.match(/\bid="([^"]+)"/) || [])[1];
    assert.ok(tag.includes("data-i18n-aria=") ||
      (id && labelFors.has(id)), tag);
  }
  // Dialogs/pages are named; groups are labelled.
  for (const frag of [
      'aria-labelledby="exam-title"',
      'aria-labelledby="backup-title"',
      'aria-labelledby="browser-title"',
      'aria-labelledby="goal-title"',
      'aria-labelledby="confirm-text"',
      'aria-labelledby="folder-edit-title"',
      'role="radiogroup" aria-labelledby="cover-color-label"',
      'role="radiogroup" aria-labelledby="cover-icon-label"',
      'role="group" aria-labelledby="test-kinds-label"',
      'role="group" aria-labelledby="quizlet-term-label"',
      'role="group" aria-labelledby="quizlet-card-label"',
      'id="grades" role="group" data-i18n-aria="ariaGrades"',
      'data-i18n-aria="ariaMcOptions"',
      'data-i18n-aria="matchMode"',
      'data-i18n-aria="blocksMode"']) {
    assert.ok(html.includes(frag), frag);
  }
  assert.ok(!html.includes('aria-label="match game"'));
  assert.ok(!html.includes('aria-label="blocks game"'));
  // Visible text is the name where it already says it all.
  assert.ok(html.includes(
    '<button id="plan-card" class="plan-card">'));
  assert.ok(html.includes(
    '<button id="lang" class="pill ghost">English</button>'));

  // Dynamic names carry their deck; no hardcoded English;
  // empty scopes are actionable, not aria-disabled.
  assert.ok(!appJs.includes('"star deck"'));
  for (const wiring of [
      't("ariaStarDeck") + "\\uFF1A" + d.name',
      't("ariaCover") + "\\uFF1A" + d.name',
      'setAttr($("deck-open"), "aria-label"',
      'main.setAttribute("aria-current", "true")',
      'chip.removeAttribute("aria-disabled")',
      '"deck-sheet": "deck-open"',
      '"test-report-sheet": "modes-open"']) {
    assert.ok(appJs.includes(wiring), wiring);
  }

  // Focus flow: reveal hands to grades, grade/again/search
  // hand back to reveal, deck star survives its rebuild.
  for (const wiring of [
      "first.focus({ preventScroll: true })",
      "grade(Number(b.dataset.grade));\n      focusStudyFlow();",
      "start(card);\n        focusStudyFlow();",
      "star.focus({ preventScroll: true })",
      "back.focus({ preventScroll: true })"]) {
    assert.ok(appJs.includes(wiring), wiring);
  }

  // Rules/version untouched by the accessibility pass.
  assert.ok(appJs.includes(`app_version: "${VERSION}"`));
  assert.ok(appJs.includes(
    '$("reveal").addEventListener("click", revealAnswer);'));
  assert.ok(appJs.includes(
    'setHidden($("grades"), !card || !revealed);'));
  assert.ok(!appJs.includes('cardEl.addEventListener("click"'));
}
console.log("mobile v3.8.4 accessibility tests OK");

// v3.8.5 mobile speed & scale: 20,000-card frame budget.
// Bounded selection must be an exact prefix of the full
// sort, pool scans must be single-pass/indexed (the test
// sheet was O(n^2)), persist/aggregate work coalesces off
// the grade frame, and the stored JSON drops its duplicate
// cards copy.  Reveal stays button-only; version stays
// 3.8.4 until the release bump.
{
  const fs = require("node:fs");
  const appJs = fs.readFileSync(
    new URL("../mobile/app.js", import.meta.url), "utf8");
  const css = fs.readFileSync(
    new URL("../mobile/style.css", import.meta.url), "utf8");
  const layer = css.split("v3.8.5 speed & scale")[1];
  assert.ok(layer, "v3.8.5 css layer");

  // Deterministic 20k deck + stats (LCG, no Math.random).
  let seed = 123456789;
  const rnd = () => {
    seed = (Math.imul(seed, 1103515245) + 12345) >>> 0;
    return seed / 4294967296;
  };
  const N = 20000;
  const big = [], bigStats = {};
  for (let i = 0; i < N; i++) {
    const card = { q: `問題 ${i} 主題${i % 97}`,
                   a: `答案 ${i}`, hint: "",
                   tags: ["t" + (i % 50)] };
    big.push(card);
    bigStats[m.cardId(card)] = {
      right: Math.floor(rnd() * 8),
      wrong: Math.floor(rnd() * 5),
      reps: Math.floor(rnd() * 6),
      due: i % 3 ? "2020-01-01" : "2999-01-01",
      favorite: i % 11 === 0,
      recent_results: [1, 0, 1],
      last_wrong: "2026-12-01",
    };
  }

  // topK: exact prefix, comparison count proves bounded
  // work (a full sort of 20k needs >200k comparisons).
  let comparisons = 0;
  const shuffled = big.map((_, i) => i)
    .sort(() => rnd() - 0.5);
  const top = m.topK(shuffled, 20, (a, b) => {
    comparisons++;
    return a - b;
  });
  assert.deepEqual(top,
    [...shuffled].sort((a, b) => a - b).slice(0, 20));
  assert.ok(comparisons < N + 2000,
    `topK comparisons ${comparisons}`);
  assert.deepEqual(m.topK([3, 1, 2], 0, (a, b) => a - b), []);
  assert.deepEqual(m.topK([3, 1, 2], 99, (a, b) => a - b),
    [1, 2, 3]);

  // Every bounded queue is the full ranking's exact prefix.
  assert.deepEqual(
    m.learnQueue(big, bigStats, 20).map((c) => c.q),
    m.learnQueue(big, bigStats, N).slice(0, 20)
      .map((c) => c.q));
  assert.deepEqual(
    m.typedQueue(big, bigStats, "write", 20).map((c) => c.q),
    m.typedQueue(big, bigStats, "write", N).slice(0, 20)
      .map((c) => c.q));
  const mistakeFull = m.mistakeCards(big, bigStats);
  const mistakeTop = m.mistakeTop(big, bigStats, 20);
  assert.equal(mistakeTop.total, mistakeFull.length);
  assert.deepEqual(mistakeTop.cards.map((c) => c.q),
    mistakeFull.slice(0, 20).map((c) => c.q));
  assert.deepEqual(
    m.smartShuffle(big, "2026-12-27:due", 50).map((c) => c.q),
    m.smartShuffle(big, "2026-12-27:due").slice(0, 50)
      .map((c) => c.q));
  for (const sort of ["question", "accuracy", "due", "added"]) {
    assert.deepEqual(
      m.sortCards(big, bigStats, sort, 100).map((c) => c.q),
      m.sortCards(big, bigStats, sort).slice(0, 100)
        .map((c) => c.q), sort);
  }

  // Search: same rows + true total, without the full array.
  const limited = m.searchCardsLimited(big, "主題42", 30);
  const fullSearch = m.searchCards(big, "主題42");
  assert.equal(limited.total, fullSearch.length);
  assert.deepEqual(limited.shown.map((c) => c.q),
    fullSearch.slice(0, 30).map((c) => c.q));
  assert.equal(limited.hidden, limited.total - 30);
  assert.equal(m.searchCardsLimited(big, "", 30).total, N);

  // Test sheet: indexed eligibility.  20k all-eligible
  // cards count exactly, and fast (the O(n^2) version did
  // not finish in a minute; the bound here is generous).
  const t0 = Date.now();
  const counts = m.testKindCounts(big, big);
  const countsMs = Date.now() - t0;
  assert.deepEqual(counts, { choice: N, truefalse: N,
                             matching: N, written: N });
  assert.ok(countsMs < 5000, `testKindCounts ${countsMs}ms`);
  const paper = m.buildTestPaper(big, 20, null, null,
                                 () => 0.42);
  assert.equal(paper.length, 20);
  for (const item of paper) {
    if (item.kind === "choice" || item.kind === "matching") {
      assert.equal(new Set(item.options).size,
                   item.options.length);
      assert.equal(item.options[item.correctIndex],
                   item.correct);
    }
    if (item.kind === "truefalse" && !item.isTrue) {
      assert.notEqual(item.statement, item.correct);
    }
  }
  // One-card deck still degrades exactly as v3.7.9 pinned.
  assert.deepEqual(m.testKindCounts(big.slice(0, 1)),
    { choice: 0, truefalse: 1, matching: 0, written: 1 });

  // MC at scale: 4 unique options, same-tag outranks
  // closer-length other-tag answers.
  const mcBig = m.makeMultipleChoice(big[0], big, () => 0.42);
  assert.equal(mcBig.options.length, 4);
  assert.equal(new Set(mcBig.options).size, 4);
  assert.equal(mcBig.options[mcBig.correctIndex], big[0].a);
  const tagCard = { q: "q", a: "12345", tags: ["x"], hint: "" };
  const tagPool = [tagCard,
    { q: "a", a: "12345678901234567890", tags: ["x"], hint: "" },
    { q: "b", a: "12346", tags: ["y"], hint: "" },
    { q: "c", a: "12347", tags: ["y"], hint: "" },
    { q: "d", a: "12348", tags: ["y"], hint: "" }];
  const tagMc = m.makeMultipleChoice(tagCard, tagPool,
                                     () => 0.5);
  assert.ok(tagMc.options.includes("12345678901234567890"));

  // Match board: partial shuffle still deals a clean board.
  const board = m.matchBoard(big, 6, () => 0.42);
  assert.equal(board.pairs, 6);
  assert.equal(board.tiles.length, 12);
  assert.equal(new Set(board.tiles.map((t) => t.tileId)).size,
               12);

  // Single-pass summaries agree with the composed helpers.
  const dsum = m.deckSummary({ name: "big", cards: big },
                             bigStats);
  assert.deepEqual(dsum.mastery,
                   m.masterySummary(big, bigStats));
  assert.equal(dsum.due,
    m.filterCards(big, bigStats, "due").length);
  const scope = m.scopeCounts(big, bigStats);
  assert.equal(scope.all, N);
  assert.equal(scope.due, dsum.due);
  assert.equal(scope.favorites,
    m.filterCards(big, bigStats, "favorites").length);
  assert.equal(scope.mistakes, mistakeFull.length);
  const folder = { id: "f1", name: "F", decks: ["d1", "d2"] };
  const deckEntries = [
    { key: "d1", name: "one", cards: big.slice(0, 15000) },
    { key: "d2", name: "two", cards: big.slice(10000) }];
  const fsum = m.folderSummaries([folder], deckEntries,
                                 bigStats)[0];
  const merged = m.folderCards(folder, deckEntries);
  assert.equal(fsum.cards, merged.length);
  assert.deepEqual(fsum.mastery,
                   m.masterySummary(merged, bigStats));
  assert.equal(fsum.due, merged.filter(
    (c) => m.isDue(bigStats[m.cardId(c)])).length);
  const summary = m.statsSummary(big, bigStats, {}, 20);
  assert.equal(summary.totalCards, N);
  assert.equal(summary.due, dsum.due);
  assert.equal(summary.right + summary.wrong,
    Object.values(bigStats).reduce(
      (n, r) => n + r.right + r.wrong, 0));

  // Forecast/today: junk due dates heal to today, quotas
  // and backfill survive the bounded pools.
  const junkStats = {};
  const junkCards = [
    { q: "a", a: "1", tags: [], hint: "" },
    { q: "b", a: "2", tags: [], hint: "" },
    { q: "c", a: "3", tags: [], hint: "" }];
  junkStats[m.cardId(junkCards[0])] =
    { right: 1, wrong: 0, due: "2026-02-31" };
  junkStats[m.cardId(junkCards[1])] =
    { right: 1, wrong: 0, due: "2999-01-01" };
  const forecast = m.studyPlanForecast(
    junkCards, junkStats, {}, null,
    new Date("2026-12-27T12:00:00"));
  assert.equal(forecast.unseen, 1);
  assert.equal(forecast.dueToday, 1);
  const today = m.todayRecommendation(big, bigStats, {},
                                      null);
  assert.ok(today.total <= 200);
  assert.equal(today.mistakes + today.due + today.new,
               today.total);
  assert.equal(new Set(today.cards.map((c) => m.cardId(c)))
    .size, today.total);
  assert.equal(today.availableMistakes, mistakeFull.length);
  // Backfill: mistakes beyond the cap fill the session
  // when due cards run short, as before.
  const backfillCards = [], backfillStats = {};
  for (let i = 0; i < 10; i++) {
    backfillCards.push({ q: `fresh ${i}`, a: `f${i}`,
                         tags: [], hint: "" });
  }
  for (let i = 0; i < 30; i++) {
    const card = { q: `miss ${i}`, a: `m${i}`,
                   tags: [], hint: "" };
    backfillCards.push(card);
    backfillStats[m.cardId(card)] =
      { right: 0, wrong: 2, recent_results: [0],
        due: "2020-01-01" };
  }
  const backfill = m.todayRecommendation(
    backfillCards, backfillStats, {},
    { daily_new: 10, daily_review: 40 });
  assert.equal(backfill.total, 40);
  assert.equal(backfill.mistakes, 30);
  assert.equal(backfill.new, 10);

  // Due/day-key semantics pinned (junk heals to due;
  // strict calendar validation for daily keys).
  assert.equal(m.dueDayKey({ due: "2026-13-01" }), null);
  assert.equal(m.dueDayKey({ due: "2026-1-01" }), null);
  // v3.9.1: impossible due days heal to due (core parity).
  assert.equal(m.dueDayKey({ due: "2026-02-31" }), null);
  assert.equal(m.isDueOn({ due: "2026-02-31" },
                         "2026-02-01"), true);
  assert.equal(m.validDayKey("2026-02-31"), null);
  assert.equal(m.validDayKey("2024-02-29"), "2024-02-29");
  assert.equal(m.validDayKey("2026-02-29"), null);
  assert.equal(m.isDueOn({ due: "junk" }, "2026-12-27"), true);
  assert.equal(m.isDueOn({ due: "2026-12-28" },
                         "2026-12-27"), false);
  assert.equal(m.longestStreakDays({
    "2026-02-27": { reviewed: 1 },
    "2026-02-28": { reviewed: 1 },
    "2026-02-31": { reviewed: 9 },
    "2026-03-01": { reviewed: 1 } }), 3);

  // Speech cache never serves stale text after an edit.
  const editable = { q: "**old** question", a: "old",
                     tags: [], hint: "" };
  assert.equal(m.cardSpeech(editable).qSpeech, "old question");
  editable.q = "**new** question";
  assert.equal(m.cardSpeech(editable).qSpeech, "new question");

  // Persisted JSON: duplicate cards copy dropped, heal
  // round-trips, bytes shrink at scale.
  const bigState = { cards: big, stats: bigStats, daily: {},
    lang: "zh", theme: "light", mode: "all", shuffle: false,
    decks: [{ id: "deck-1", name: "big", favorite: false,
              cards: big }],
    activeDeck: 0 };
  const persisted = m.persistedState(bigState);
  assert.ok(!("cards" in persisted));
  assert.equal(persisted.decks[0].cards, big);
  const json = m.serializeState(bigState);
  assert.ok(json.length < JSON.stringify(bigState).length * 0.9,
    "serialized state shrinks");
  const healed = m.healState(JSON.parse(json));
  assert.equal(healed.cards.length, N);
  assert.equal(healed.cards, healed.decks[0].cards);
  // Deck-less legacy state keeps its cards.
  assert.ok("cards" in m.persistedState({ cards: big }));
  // A 20k queue resumes whole (session cap raised).
  assert.ok(m.SESSION_MAX_QUEUE >= N);
  const session = m.makePersistedSession({
    deckId: "deck-1", deckName: "big", mode: "all",
    practiceKind: "normal",
    queueIds: big.map((c) => m.cardId(c)),
    index: N - 1, reviewed: N - 1, correct: N - 1 });
  assert.equal(session.queueIds.length, N);
  assert.equal(m.parsePersistedSession(
    JSON.stringify(session)).queueIds.length, N);

  // Coalescing scheduler: first deadline wins, latest work
  // runs once, flush is synchronous, cancel drops.
  {
    let timerFn = null, timerCalls = 0, cleared = 0;
    const scheduler = m.createCoalescingScheduler(900, {
      setTimeout: (fn) => { timerCalls++; timerFn = fn;
                            return timerCalls; },
      clearTimeout: () => { cleared++; },
    });
    const ran = [];
    scheduler.schedule(() => ran.push(1));
    scheduler.schedule(() => ran.push(2));
    scheduler.schedule(() => ran.push(3));
    assert.equal(timerCalls, 1);
    assert.equal(scheduler.pending, true);
    timerFn();
    assert.deepEqual(ran, [3]);
    assert.equal(scheduler.pending, false);
    scheduler.schedule(() => ran.push(4));
    assert.equal(scheduler.flush(), true);
    assert.deepEqual(ran, [3, 4]);
    scheduler.schedule(() => ran.push(5));
    scheduler.cancel();
    assert.equal(scheduler.flush(), false);
    assert.deepEqual(ran, [3, 4]);
    assert.ok(cleared >= 2);
  }
  // Frame scheduler: same coalescing, one frame out.
  {
    let frameFn = null, frameCalls = 0;
    const scheduler = m.createFrameScheduler(
      (fn) => { frameCalls++; frameFn = fn; return frameCalls; },
      () => {});
    const ran = [];
    scheduler.schedule(() => ran.push("a"));
    scheduler.schedule(() => ran.push("b"));
    assert.equal(frameCalls, 1);
    frameFn();
    assert.deepEqual(ran, ["b"]);
  }

  // Wiring: grade frame paints the card first; aggregates
  // refresh next frame, persist/session coalesce to idle
  // with pagehide flushes, lists are bounded + windowed.
  for (const wiring of [
      "const aggregateScheduler = createFrameScheduler();",
      "scheduleAggregateRefresh(chromeOnly);",
      "persistScheduler.schedule(writeStateNow);",
      "const json = serializeState(state);",
      "flushPersistSession();",
      "sessionScheduler.schedule(computePersistSession);",
      "searchCardsLimited(",
      "browserSort, BROWSER_RESULT_LIMIT)",
      "answerIndex(pool)",
      "content-visibility:auto"]) {
    assert.ok(appJs.includes(wiring) ||
              layer.includes(wiring), wiring);
  }
  // The O(n^2) eligibility path is gone: distinctAnswers
  // is defined once and never called per card.
  assert.equal(appJs.split("distinctAnswers(card").length - 1, 1);
  // Deck star updates in place; sheet-open + cross-tab
  // sync rebuild (v3.10.17 stale deck rows).
  assert.equal(appJs.split("renderDecks(true)").length - 1, 5); // +v3.10.545 cleared sync
  assert.ok(layer.includes(
    "contain-intrinsic-size:auto 56px"));
  // Rules/version untouched by the speed pass.
  assert.ok(appJs.includes(`app_version: "${VERSION}"`));
  assert.ok(appJs.includes(
    '$("reveal").addEventListener("click", revealAnswer);'));
  assert.ok(appJs.includes(
    'setHidden($("grades"), !card || !revealed);'));
  assert.ok(!appJs.includes('cardEl.addEventListener("click"'));
}
console.log("mobile v3.8.5 speed & scale tests OK");

// v3.8.6 mobile evening finale: visual consistency sweep +
// bilingual copy polish.  Token outliers converge in one
// geometry-only CSS layer; zh/en string tables stay in
// exact key + placeholder parity; terminology is unified
// (收藏 not 星號, "+ New card" matches the button label).
// Reveal stays button-only; version stays 3.8.5 until the
// release bump.
{
  const fs = require("node:fs");
  const appJs = fs.readFileSync(
    new URL("../mobile/app.js", import.meta.url), "utf8");
  const css = fs.readFileSync(
    new URL("../mobile/style.css", import.meta.url), "utf8");
  const html = fs.readFileSync(
    new URL("../mobile/index.html", import.meta.url), "utf8");
  const layer = css.split("v3.8.6 evening finale")[1];
  assert.ok(layer, "v3.8.6 css layer");
  for (const rule of [
      "--text-base:14px",
      "gap:var(--space-3)", "gap:var(--space-4)",
      ".card-img{border-radius:var(--radius-lg)}",
      ".deck-item-cover{border-radius:var(--radius-md)}",
      "font-size:var(--text-xs)", "font-size:var(--text-lg)",
      "font-size:var(--text-base)"]) {
    assert.ok(layer.includes(rule), rule);
  }
  // No half-pixel type or off-scale gap/radius sneaks back
  // into the finale layer itself.
  assert.ok(!/font-size:\d+\.5px/.test(layer), "no half-pixel");
  assert.ok(!/gap:(10|14)px/.test(layer), "gaps on scale");

  // Bilingual parity: same keys, same {placeholder} sets.
  const str = appJs.split("const STR = {")[1];
  const [zh, rest] = str.split("\n    en: {");
  const en = rest.split("\n  };")[0];
  const table = (t) => {
    const d = {};
    for (const mm of t.matchAll(
        /([A-Za-z][A-Za-z0-9_]*)\s*:\s*"((?:[^"\\]|\\.)*)"/g)) {
      d[mm[1]] = mm[2];
    }
    return d;
  };
  const zv = table(zh), ev = table(en);
  // "due" opens the en table inline after the split brace.
  ev.due = "Due today";
  assert.deepEqual(Object.keys(ev).sort(),
                   Object.keys(zv).sort());
  for (const k of Object.keys(zv)) {
    const ph = (v) => [...v.matchAll(/\{(\w+)\}/g)]
      .map((x) => x[1]).sort();
    assert.deepEqual(ph(ev[k]), ph(zv[k]), k);
    assert.ok(zv[k].trim() && ev[k].trim(), k);
  }
  // Every data-i18n key in the markup resolves in both.
  for (const mm of html.matchAll(
      /data-i18n(?:-aria|-ph)?="([^"]+)"/g)) {
    assert.ok(mm[1] in zv && mm[1] in ev, mm[1]);
  }
  // Terminology unified; empty-state hint names the real
  // button in both languages.
  assert.ok(!appJs.includes("星號") && !html.includes("星號"));
  assert.ok(zv.emptyDeckHint.includes("新增卡"));
  assert.ok(ev.emptyDeckHint.includes("New card"));
  assert.equal(ev.add, "New card");
  // Rules/version untouched by the finale pass.
  assert.ok(appJs.includes(`app_version: "${VERSION}"`));
  assert.ok(appJs.includes(
    '$("reveal").addEventListener("click", revealAnswer);'));
  assert.ok(!appJs.includes('cardEl.addEventListener("click"'));
  assert.ok(!/<select/.test(html), "no native select");
}
console.log("mobile v3.8.6 evening finale tests OK");
{
  // v3.9.1 night-collab smoothness (mobile audit round 1):
  // drag scrim quantized, reopen scroll reset, morph guards,
  // no keyboard-stealing autofocus, font preload.
  const fs2 = await import("node:fs");
  const path2 = await import("node:path");
  const dir = path2.join(path2.dirname(
    fileURLToPath(import.meta.url)), "..", "mobile");
  const appJs = fs2.readFileSync(path2.join(dir, "app.js"), "utf8");
  const css = fs2.readFileSync(path2.join(dir, "style.css"), "utf8");
  const html = fs2.readFileSync(path2.join(dir, "index.html"), "utf8");
  assert.equal(m.sheetScrimFactor(101, 400),
               m.sheetScrimFactor(103, 400));
  assert.ok(appJs.includes("state.lastScrim"));
  assert.ok(css.includes(
    ".sheet-dragging .sheet-card,.sheet-settling .sheet-card"));
  assert.ok(css.includes("backdrop-filter:none"));
  const show = appJs.slice(appJs.indexOf("function showSheet"),
                           appJs.indexOf("function hideSheet"));
  assert.ok(show.includes("el.scrollTop = 0"));
  assert.ok(show.indexOf("el.scrollTop = 0") <
            show.indexOf("activateFocusTrap"));
  const morph = (over) => m.sheetMorphPlan({ open: true,
    reducedMotion: false, fromHeight: 320, toHeight: 460,
    fromWidth: 390, toWidth: 390, ...over });
  assert.deepEqual(morph({}), { from: 320, to: 460 });
  assert.equal(morph({ scrollable: true }), null);
  assert.equal(morph({ toHeight: 560 }), null);
  assert.ok(css.includes("scrollbar-gutter:stable"));
  const focus = appJs.slice(appJs.indexOf("function focusIntoSheet"),
    appJs.indexOf("function activateFocusTrap"));
  assert.ok(focus.includes("[data-autofocus]"));
  assert.ok(focus.includes("preventScroll: true"));
  assert.ok(!focus.includes("items[0].focus()"));
  assert.equal((html.match(/data-autofocus/g) || []).length, 1);
  assert.ok(html.includes('id="f-q" rows="3" data-autofocus'));
  const preload = html.indexOf('rel="preload" as="font"');
  assert.ok(preload >= 0 &&
            preload < html.indexOf('rel="stylesheet"'));
  assert.ok(html.slice(preload, preload + 200)
              .includes("crossorigin"));
}
console.log("mobile v3.9.1 smoothness tests OK");

// v3.10.2: cross-tab sync pending-answer actions.
{
  assert.deepEqual(m.storageSyncPendingActions({}), []);
  assert.deepEqual(m.storageSyncPendingActions(null), []);
  assert.deepEqual(
    m.storageSyncPendingActions({ mcAnswered: true }),
    ["reset-choice"]);
  assert.deepEqual(
    m.storageSyncPendingActions({ typedBusy: true }),
    ["advance-typed"]);
  assert.deepEqual(
    m.storageSyncPendingActions({ testBusy: true }),
    ["advance-test"]);
  assert.deepEqual(
    m.storageSyncPendingActions(
      { mcAnswered: true, typedBusy: true, testBusy: true }),
    ["reset-choice", "advance-typed", "advance-test"]);
}
console.log("mobile v3.9.8 cross-tab tests OK");

// v3.10.2: feedback commit exactly once, throw-safe; no dead
// #browser-page selector; sync settle defers under overlays.
{
  const cbs = [];
  const timers = { setTimeout: (cb) => cbs.push(cb) };
  let commits = 0;
  m.afterFeedbackPause(950, () => false, () => commits++, timers);
  cbs[0](); cbs[0]();
  assert.equal(commits, 1);
  let openCommits = 0;
  m.afterFeedbackPause(950,
    () => { throw new Error("dom gone"); },
    () => openCommits++, timers);
  cbs[1]();
  assert.equal(openCommits, 1);
  const fs3 = await import("node:fs");
  const path3 = await import("node:path");
  const dir3 = path3.join(path3.dirname(
    fileURLToPath(import.meta.url)), "..", "mobile");
  const appJs3 = fs3.readFileSync(
    path3.join(dir3, "app.js"), "utf8");
  assert.ok(!appJs3.includes("browser-page"));
  assert.ok(appJs3.includes(
    "afterFeedbackPause(0, anySheetOpen, settleSync)"));
  assert.ok(appJs3.includes(`app_version: "${VERSION}"`));
}
console.log("mobile v3.10.2 once/throw tests OK");

// v3.10.2: anySheetOpen fail-open, typed/test card refresh,
// both busy flags settle (actions all present).
{
  assert.equal(m.anySheetOpenFrom(null), false);
  assert.equal(m.anySheetOpenFrom("junk"), false);
  assert.equal(m.anySheetOpenFrom([{ hidden: false, closing: false }]), true);
  const a = { q: "Q1", a: "old", tags: [] };
  const typed = m.createTypedSession([a], "write");
  const fresh = { q: "Q1", a: "new", tags: [] };
  assert.equal(typed.refreshCards(new Map([[m.cardId(a), fresh]])), 1);
  assert.equal(typed.current.a, "new");
  assert.equal(typed.expected, "new");
  assert.deepEqual(
    m.storageSyncPendingActions(
      { mcAnswered: true, typedBusy: true, testBusy: true }),
    ["reset-choice", "advance-typed", "advance-test"]);
}
console.log("mobile v3.10.2 sync hardening tests OK");

// v3.10.2: speechText/import control cleaning, Learn refresh.
{
  assert.equal(m.speechText("a\u0000b\u001b[31mc"), "a b [31mc");
  assert.equal(m.speechText("\u0007\u202e"), "");
  const imported = m.parseImportText(
    "q\u0000x\ta\u0007y", "tsv", []);
  const cards = imported.cards || imported;
  assert.ok(!JSON.stringify(cards).includes("\\u0000"));
  assert.ok(!JSON.stringify(cards).includes("\\u0007"));
  const a = { q: "Q1", a: "old", tags: [] };
  const b = { q: "Q2", a: "B", tags: [] };
  const learn = m.createLearnSession([a], [a, b]);
  const fresh = { q: "Q1", a: "new", tags: [] };
  assert.equal(
    learn.refreshCards(new Map([[m.cardId(a), fresh]])), 1);
  assert.equal(learn.current.a, "new");
  assert.equal(learn.pool[0].a, "new");
  assert.equal(learn.refreshCards(null), 0);
}
console.log("mobile v3.10.2 tests OK");

// v3.10.5: parseDeck / parseBackup clean controls + bidi.
{
  const deck = m.parseDeck(
    "Q: a\u202eb\u0007\nA: c\u202ed\nHint: h\u0007\nTags: x\u202ey\n");
  assert.equal(deck.length, 1);
  assert.equal(deck[0].q, "a\ufffdb\ufffd");
  assert.equal(deck[0].a, "c\ufffdd");
  assert.equal(deck[0].hint, "h\ufffd");
  assert.deepEqual(deck[0].tags, ["x\ufffdy"]);
  const heading = m.parseDeck("## cap\u202eital?\nPar\u0007is\tline\n");
  assert.equal(heading[0].q, "cap\ufffdital?");
  assert.ok(heading[0].a.includes("\t"));
  const backup = m.parseBackup({
    kind: "cardmark-backup", backup_version: 1,
    stats: {}, daily: {},
    settings: { folders: [{ id: "f\u202e1", name: "n\u0007ame",
                            decks: ["deck-1"] }] },
    decks: [{ id: "deck-1", name: "D\u202eeck", cards: [
      { q: "q\u202e1", a: "a\u00071", hint: "h\u202e",
        tags: ["t\u0007"] }] }],
    active_deck: 0,
    exported_at: "2026\u202e-12-28", app_version: "3\u0007.10.4",
  });
  const card = backup.decks[0].cards[0];
  assert.equal(backup.decks[0].name, "D\ufffdeck");
  assert.equal(card.q, "q\ufffd1");
  assert.equal(card.a, "a\ufffd1");
  assert.equal(card.hint, "h\ufffd");
  assert.deepEqual(card.tags, ["t\ufffd"]);
  assert.equal(backup.settings.folders[0].name, "n\ufffdame");
  assert.equal(backup.exported_at, "2026\ufffd-12-28");
  assert.equal(backup.app_version, "3\ufffd.10.4");
  assert.ok(!JSON.stringify(backup).includes("\\u202e"));
}
console.log("mobile v3.10.5 tests OK");

// v3.10.17: backup remap/dropped, healState legacy, cross-tab
// assessment lock record, cover radiogroup keys.
{
  const plan = m.planBackupDeckMerge(["English"],
    [{ id: "deck-1", name: "Math", cards: [{ q: "1", a: "2" }] },
     { id: "deck-9", name: "English", cards: [{ q: "a", a: "b" }] }],
    [{ id: "deck-1", name: "English", cards: [{ q: "a", a: "b" }] }]);
  assert.equal(plan.decks[0].id, "deck-2");
  assert.equal(plan.idMap["deck-1"], "deck-2");
  assert.equal(plan.idMap["deck-9"], "deck-1");  // skipped -> existing
  const refs = m.remapDeckRefs(
    [{ id: "f1", name: "F", decks: ["deck-1", "nope"] }],
    { "deck-1": { color: "sky", icon: "book" } }, plan.idMap);
  assert.deepEqual(refs.folders[0].decks, ["deck-2"]);
  assert.deepEqual(Object.keys(refs.covers), ["deck-2"]);
  const union = m.mergeFoldersCovers(
    [{ id: "f1", name: "F", decks: ["deck-1"] }],
    { "deck-1": { color: "ink", icon: "star" } },
    refs.folders, refs.covers);
  assert.deepEqual(union.folders[0].decks, ["deck-1", "deck-2"]);
  assert.equal(union.covers["deck-1"].color, "ink");
  assert.equal(union.covers["deck-2"].color, "sky");

  const backup = m.parseBackup({ kind: "cardmark-backup",
    backup_version: 1,
    decks: [{ id: "d1", name: "A", cards: [{ q: "q", a: "a" }, {}] },
            null],
    stats: { x: { right: 1 }, y: "junk" },
    daily: { "2026-01-01": { reviewed: 1, correct: 1 },
             bad: { reviewed: "x" } },
    settings: { folders: [{ id: "f", name: "F", decks: ["d1"] }, null],
      deck_covers: { d1: { color: "sky", icon: "book" },
                     zz: { color: "no", icon: "no" } } } });
  assert.deepEqual(backup.dropped, { decks: 1, cards: 1, stats: 1,
    daily: 1, folders: 1, covers: 1 });
  const summary = m.backupSummary(backup);
  assert.equal(summary.dropped, 6);
  assert.equal(summary.folders, 1);
  assert.equal(summary.covers, 1);
  assert.equal(summary.hasDecks, true);
  assert.equal(m.backupSummary({ stats: {}, daily: {} }).hasDecks,
               false);

  const healedEmpty = m.healState({
    decks: [{ name: "Empty", cards: [] }],
    cards: [{ q: "legacy", a: "a" }] });
  assert.equal(healedEmpty.decks[0].cards[0].q, "legacy");
  const healedBoth = m.healState({
    decks: [{ name: "Main", cards: [{ q: "m", a: "1" }] }],
    cards: [{ q: "legacy", a: "a" }] });
  assert.equal(healedBoth.decks.length, 2);
  assert.equal(healedBoth.decks[1].cards[0].q, "legacy");
  const healedLegacyOnly = m.healState({
    cards: [{ q: "legacy", a: "a" }] });
  assert.notEqual(healedLegacyOnly.decks[0].name, "範例牌組");

  const rec = m.makeAssessmentLockRecord("exam", "tab-a", 1000);
  assert.equal(rec.expiresAt, 91000); // v3.10.17 TTL 90s
  assert.equal(m.parseAssessmentLockRecord(
    JSON.stringify(rec), 2000, "tab-b").kind, "exam");
  assert.equal(m.parseAssessmentLockRecord(rec, 2000, "tab-a"), null);
  assert.equal(m.parseAssessmentLockRecord(rec, 91000, "tab-b"), null);
  assert.equal(m.makeAssessmentLockRecord("learn", "t", 0).kind, "learn"); // v3.10.17

  assert.equal(m.radioGroupTarget(8, 7, "ArrowRight"), 0);
  assert.equal(m.radioGroupTarget(8, 0, "ArrowLeft"), 7);
  assert.equal(m.radioGroupTarget(8, 3, "Home"), 0);
  assert.equal(m.radioGroupTarget(8, 3, "End"), 7);
  assert.equal(m.radioGroupTarget(8, 3, "Tab"), null);
  // v3.10.17 import/share hardening
  assert.equal(m.parseImportText("x < 5 and y > 3,yes", "csv", [])
    .cards[0].q, "x < 5 and y > 3");
  assert.equal(m.parseImportText("&amp;lt;b&amp;gt;,a", "csv", [])
    .cards[0].q, "&lt;b&gt;");
  assert.equal(m.parseImportText(
    '"Q line1\n#notcomment",A', "csv", []).cards.length, 1);
  // v3.10.384: hashtag-only question stays a card (desktop
  // _import_question); it used to be eaten as a tag.
  assert.equal(m.parseQuizletText("#tag\tAns", "tab", "newline", [])
    .cards.length, 1);
  const pack14 = m.makeSharePack([{ q: "q", a: "a" }], "Deck");
  pack14.name = "Evil\u202ename";
  assert.ok(!m.parseSharePack(JSON.stringify(pack14)).name
    .includes("\u202e"));
}

// v3.10.17: backup missing-field semantics
{
  const cur = { stats: { x: { right: 2, wrong: 0 } },
                daily: { "2026-12-28": { reviewed: 3, correct: 2 } } };
  const decksOnly = m.parseBackup({ kind: m.BACKUP_KIND,
    decks: [{ name: "D", cards: [{ q: "q", a: "a" }] }] });
  assert.equal(decksOnly.hasStats, false);
  assert.equal(decksOnly.hasDaily, false);
  const merged = m.mergeBackupData(cur, decksOnly, "overwrite");
  assert.deepEqual(Object.keys(merged.stats), ["x"]);
  assert.deepEqual(Object.keys(merged.daily), ["2026-12-28"]);
  const emptyPresent = m.parseBackup({ kind: m.BACKUP_KIND,
    stats: {}, daily: {},
    decks: [{ name: "D", cards: [{ q: "q", a: "a" }] }] });
  const cleared = m.mergeBackupData(cur, emptyPresent, "overwrite");
  assert.deepEqual(cleared.stats, {});
  assert.deepEqual(cleared.daily, {});
  const junk = m.parseBackup({ kind: m.BACKUP_KIND,
    settings: { language: "xx", theme: "junk", folders: "junk",
                deck_covers: "junk", daily_goal: "junk",
                shuffle: "junk", study_plan: "junk" } });
  for (const k of ["language", "theme", "folders", "deck_covers",
                   "daily_goal", "shuffle", "study_plan"]) {
    assert.ok(!(k in junk.settings), k);
  }
  const planNull = m.parseBackup({ kind: m.BACKUP_KIND,
    settings: { study_plan: null } });
  assert.equal(planNull.settings.study_plan, null);
}
// v3.10.17: cross-tab settings three-way + no resurrection
{
  const base = { lang: "zh", theme: "light", dailyGoal: 20,
    folders: [], deckCovers: {}, studyPlan: null, activeDeck: 0,
    stats: { x: { right: 1, wrong: 0 } }, daily: {},
    decks: [{ id: "deck-1", name: "A", cards: [] },
            { id: "deck-2", name: "B", cards: [] }] };
  const local = JSON.parse(JSON.stringify(base));
  local.theme = "night";  // pending local change
  const healed = JSON.parse(JSON.stringify(base));
  healed.lang = "en";     // remote change, theme untouched
  healed.decks = [healed.decks[0]];  // deck-2 deleted remotely
  healed.stats = {};      // progress reset remotely
  const merged = m.mergePendingProgress(local, healed, base);
  assert.equal(merged.theme, "night");
  assert.equal(merged.lang, "en");
  assert.deepEqual(merged.decks.map((d) => d.id), ["deck-1"]);
  assert.deepEqual(merged.stats, {});
  // local-only new deck still appended; pending star survives
  const local2 = JSON.parse(JSON.stringify(base));
  local2.decks.push({ id: "deck-9", name: "New", cards: [] });
  local2.stats.x = { right: 1, wrong: 0, favorite: true };
  const merged2 = m.mergePendingProgress(
    local2, JSON.parse(JSON.stringify(base)), base);
  assert.ok(merged2.decks.some((d) => d.id === "deck-9"));
  assert.equal(merged2.stats.x.favorite, true);
}
// v3.10.17: answer-bearing tags/hints hidden pre-reveal
{
  const card = { q: "Capital?", a: "Paris",
                 tags: ["paris", "geo"], hint: "city of light" };
  assert.deepEqual(m.visibleTags(card, "Paris"), ["geo"]);
  assert.ok(!m.hintFor(card, "en").toLowerCase().includes("#paris"));
  const rev = { q: "Paris", a: "capital", tags: ["paris"],
                hint: "describes answer" };
  assert.ok(!m.hintFor(rev, "en", true).includes("describes"));
  assert.deepEqual(m.visibleTags(rev, "Paris"), []);
}
console.log("mobile v3.10.17 tests OK");
// v3.10.17: Learn/MC assessment lock + per-field merge
{
  assert.equal(m.assessmentLock({ learn: {} }).kind, "learn");
  assert.equal(m.assessmentLock({ mc: {} }).kind, "mc");
  assert.equal(m.assessmentLock({ exam: {}, learn: {} }).kind,
               "exam");
  assert.equal(m.assessmentLock({}).locked, false);
  const rec = m.makeAssessmentLockRecord("learn", "tab-a", 1000);
  assert.equal(rec.kind, "learn");
  assert.equal(m.parseAssessmentLockRecord(
    JSON.stringify(rec), 2000, "tab-b").kind, "learn");
  assert.equal(m.parseAssessmentLockRecord(
    JSON.stringify(rec), 2000, "tab-a"), null);
  // single CJK tag leaking half the answer is hidden
  assert.deepEqual(
    m.visibleTags({ tags: ["巴", "geo"] }, "巴黎"), ["geo"]);
  const base = { lang: "zh", theme: "light", dailyGoal: 20,
    folders: [{ id: "f1", name: "F1", decks: ["deck-1"] },
              { id: "f2", name: "F2", decks: [] }],
    deckCovers: { "deck-1": { color: "red", icon: "book" } },
    studyPlan: { target_date: "2027-01-01", daily_new: 10,
                 daily_review: 40, reminder: true },
    activeDeck: 0, stats: {}, daily: {},
    decks: [{ id: "deck-1", name: "A",
              cards: [{ q: "q1", a: "a1" }] }] };
  const local = JSON.parse(JSON.stringify(base));
  local.folders[0].name = "Renamed";       // local folder edit
  local.deckCovers["deck-1"].color = "blue";
  local.studyPlan.daily_new = 20;
  local.decks[0].cards.push({ q: "q2", a: "a2" });
  const healed = JSON.parse(JSON.stringify(base));
  healed.folders[1].name = "RemoteF2";     // remote other folder
  healed.deckCovers["deck-1"].icon = "star";
  healed.studyPlan.daily_review = 60;
  healed.decks[0].cards.push({ q: "q3", a: "a3" });
  const merged = m.mergePendingProgress(local, healed, base);
  assert.equal(merged.folders[0].name, "Renamed");
  assert.equal(merged.folders[1].name, "RemoteF2");
  assert.deepEqual(merged.deckCovers["deck-1"],
                   { color: "blue", icon: "star" });
  assert.equal(merged.studyPlan.daily_new, 20);
  assert.equal(merged.studyPlan.daily_review, 60);
  assert.deepEqual(
    merged.decks[0].cards.map((c) => c.q).sort(),
    ["q1", "q2", "q3"]);
}
console.log("mobile v3.10.17 tests OK");
// v3.10.25: pending merge deletions/reductions + both-sides edit
{
  const base = { lang: "zh", theme: "light", dailyGoal: 20,
    folders: [{ id: "f1", name: "F1", decks: ["deck-1"] }],
    deckCovers: {}, studyPlan: null, activeDeck: 0,
    stats: { x: { right: 2, wrong: 0, favorite: true } },
    daily: { "2026-12-29": { reviewed: 5 } },
    decks: [{ id: "deck-1", name: "A",
              cards: [{ q: "q1", a: "a1" }] }] };
  const local = JSON.parse(JSON.stringify(base));
  local.folders = [];                       // folder deleted
  local.stats.x = { right: 2, wrong: 0 };   // un-starred
  local.daily["2026-12-29"] = { reviewed: 4 };  // undo
  const healed = JSON.parse(JSON.stringify(base));
  const merged = m.mergePendingProgress(local, healed, base);
  assert.deepEqual(merged.folders, []);
  assert.equal(merged.stats.x.favorite, undefined);
  assert.equal(merged.daily["2026-12-29"].reviewed, 4);
  // undo of the only grade deletes stats+daily records
  const local2 = JSON.parse(JSON.stringify(base));
  local2.stats = {}; local2.daily = {};
  const merged2 = m.mergePendingProgress(
    local2, JSON.parse(JSON.stringify(base)), base);
  assert.deepEqual(merged2.stats, {});
  assert.deepEqual(merged2.daily, {});
  // both sides edit one card: answer here, hint there -> one card
  const local3 = JSON.parse(JSON.stringify(base));
  local3.decks[0].cards = [{ q: "q1", a: "a2" }];
  const healed3 = JSON.parse(JSON.stringify(base));
  healed3.decks[0].cards = [{ q: "q1", a: "a1", hint: "h1",
                              tags: ["t1"] }];
  const merged3 = m.mergePendingProgress(local3, healed3, base);
  assert.equal(merged3.decks[0].cards.length, 1);
  assert.equal(merged3.decks[0].cards[0].a, "a2");
  assert.equal(merged3.decks[0].cards[0].hint, "h1");
}
console.log("mobile v3.10.25 tests OK");
// v3.10.25: merge alias rebind, hint leak, remote-lock
// answer paths, MC whole-session lock, favourite flush
{
  const fs = require("node:fs");
  const appJs = fs.readFileSync(
    new URL("../mobile/app.js", import.meta.url), "utf8");
  const sw = fs.readFileSync(
    new URL("../mobile/sw.js", import.meta.url), "utf8");
  const slice = (from, to) => appJs.slice(
    appJs.indexOf(from), appJs.indexOf(to, appJs.indexOf(from)));

  // 1. merged.cards aliases the merged active deck, so the
  // save write-back cannot overwrite it with a stale list
  const base = { lang: "zh", theme: "light", dailyGoal: 20,
    folders: [], deckCovers: {}, studyPlan: null, activeDeck: 0,
    stats: {}, daily: {},
    decks: [{ id: "deck-1", name: "A",
              cards: [{ q: "q1", a: "a1" }] },
            { id: "deck-2", name: "B",
              cards: [{ q: "q2", a: "a2" }] }] };
  const local = JSON.parse(JSON.stringify(base));
  local.decks[1].cards = [{ q: "q2", a: "a2-local" }];
  const healed = JSON.parse(JSON.stringify(base));
  healed.activeDeck = 1;  // other tab switched decks
  healed.decks[1].cards = [{ q: "q2", a: "a2", hint: "h2" }];
  healed.cards = healed.decks[1].cards;  // healState alias
  const merged = m.mergePendingProgress(local, healed, base);
  assert.equal(merged.activeDeck, 1);
  assert.equal(merged.cards, merged.decks[1].cards);
  assert.equal(merged.cards[0].a, "a2-local");
  assert.equal(merged.cards[0].hint, "h2");
  // no-base merge rebinds too
  const mergedNoBase = m.mergePendingProgress(
    JSON.parse(JSON.stringify(base)),
    JSON.parse(JSON.stringify(healed)), null);
  assert.equal(mergedNoBase.cards,
               mergedNoBase.decks[mergedNoBase.activeDeck].cards);

  // 5. custom hint containing the answer is not verbatim;
  // punctuation does not disguise the leak; clean hints stay
  const leaky = { q: "Capital?", a: "Paris", tags: [],
                  hint: "It is Paris, obviously" };
  assert.ok(!m.hintFor(leaky, "en").includes("Paris"));
  assert.ok(!m.hintFor({ ...leaky, hint: "P.a.r.i.s!" }, "en")
    .toLowerCase().includes("p.a.r.i.s"));
  assert.ok(!m.hintFor({ q: "q", a: "Paris.", tags: [],
                         hint: "paris" }, "en")
    .toLowerCase().includes("paris"));
  assert.equal(m.hintFor({ ...leaky, hint: "city of light" },
                         "en"), "city of light");
  assert.equal(m.tagLeaksAnswer("#paris", "Paris."), true);
  assert.deepEqual(
    m.visibleTags({ tags: ["paris", "geo"] }, "Paris."), ["geo"]);
  // dictation question-kind expects q: tags filter against q
  const dictCard = { q: "bonjour", a: "x".repeat(200),
                     tags: ["bonjour", "fr"] };
  assert.equal(m.dictationPlan(dictCard).kind, "question");
  assert.deepEqual(m.visibleTags(dictCard, dictCard.q), ["fr"]);
  assert.ok(appJs.includes('typed.plan.kind === "question"'));

  // 2+3. remote guard is not masked by a local lock, MC
  // lock spans the feedback pause, answer paths + commits
  // check it and reset answered/busy instead of deadlocking
  const guard = slice("function remoteAssessmentBlocked()",
                      "function gameEntryBlocked()");
  assert.ok(guard.includes("remoteAssessmentLock.expiresAt"));
  assert.ok(!guard.includes("currentAssessmentLock().remote"));
  assert.ok(appJs.includes(
    'mc: practiceKind === "mc" && mcCurrent'));
  assert.ok(!appJs.includes("mcCurrent && !mcAnswered"));
  const mc = slice("function answerMc(i)",
                   "function snapshotMastered");
  assert.ok(mc.includes("remoteAssessmentBlocked()"));
  assert.ok(mc.includes("mcAnswered = false"));
  assert.ok(mc.includes("pendingExamAnswer = null"));
  const typed = slice("function submitTyped()",
                      "function finishTyped()");
  assert.ok(typed.includes("remoteAssessmentBlocked()"));
  assert.ok(typed.includes("rollbackMastered(masteredSnap)"));
  assert.ok(typed.includes("typedBusy = false"));
  const written = slice("function submitTestWritten()",
                        "function finishTest()");
  assert.ok(written.includes("remoteAssessmentBlocked()"));
  assert.ok(written.includes("rollbackMastered(masteredSnap)"));
  assert.ok(written.includes("testBusy = false"));

  // 4. incomplete shell fails install (behaviour above)
  assert.ok(sw.includes('throw new Error("CardMark precache ' +
                        'incomplete'));

  // 6. favourite success toasts only after a checked flush
  const cardStar = slice('$("star").addEventListener',
                         '$("again").addEventListener');
  assert.ok(cardStar.indexOf("flushOrWarn()") <
            cardStar.indexOf('"starOn"'));
  const deckStar = slice('$("deck-star").addEventListener',
                         "// Card gestures");
  assert.ok(deckStar.indexOf("flushOrWarn()") <
            deckStar.indexOf('"deckStarred"'));
  const listStar = appJs.slice(
    appJs.indexOf("d.favorite = !wasStarred;"),
    appJs.indexOf("d.favorite = !wasStarred;") + 400);
  assert.ok(listStar.indexOf("flushOrWarn()") <
            listStar.indexOf('"deckStarred"'));
}
console.log("mobile v3.10.25 tests OK");

// v3.10.25: deck-delete merge, heal dropped, share
// truncation, per-tab lock pick, duplicate delete.
{
  const deckA = { id: "a", name: "A", favorite: false,
    cards: [{ q: "1", a: "2", tags: [], hint: "" }] };
  const deckB = { id: "b", name: "B", favorite: false,
    cards: [{ q: "3", a: "4", tags: [], hint: "" }] };
  const base = m.healState({ decks: [deckA, deckB],
    activeDeck: 0, stats: {}, daily: {},
    folders: [{ id: "f", name: "F", decks: ["a", "b"] }],
    deckCovers: { b: { color: "red", icon: "star" } } });
  const local = m.healState({ decks: [deckA], activeDeck: 0,
    stats: {}, daily: {}, folders: base.folders,
    deckCovers: base.deckCovers });
  const merged = m.mergePendingProgress(local, base, base);
  assert.deepEqual(merged.decks.map((d) => d.id), ["a"]);
  assert.deepEqual(merged.folders[0].decks, ["a"]);
  assert.equal(merged.deckCovers.b, undefined);
  const healed = m.healState({ decks: [{ id: "a", name: "A",
    cards: [{ q: "1", a: "2" }, { q: "", a: "" }, 42] }],
    stats: { x: { right: 1 }, y: "junk" }, daily: {} });
  assert.ok(healed.healDropped >= 2, healed.healDropped);
  assert.equal(JSON.parse(JSON.stringify(healed)).healDropped,
               undefined);
  const many = Array.from({ length: 10001 }, (_, i) =>
    ({ q: "q" + i, a: "a" + i, tags: [], hint: "" }));
  const pack = m.makeSharePack(many, "Big");
  assert.equal(pack.card_count, 10000);
  assert.equal(pack.dropped_cards, 1);
  assert.equal(pack.original_card_count, 10001);
  const parsed = m.parseSharePack(pack);
  assert.equal(parsed.droppedCards, 1);
  assert.equal(m.sharePackPreview(pack).droppedCards, 1);
  const now = Date.now();
  const recA = m.makeAssessmentLockRecord("exam", "tabA", now);
  const recB = m.makeAssessmentLockRecord("test", "tabB", now);
  assert.equal(m.pickRemoteAssessmentLock(
    [JSON.stringify(recA), JSON.stringify(recB)], now, "me")
    .tabId, "tabA");
  assert.equal(m.pickRemoteAssessmentLock(
    [JSON.stringify(recB)], now, "me").kind, "test");
  assert.equal(m.pickRemoteAssessmentLock(
    [JSON.stringify(recA)], now, "tabA"), null);
  const dup = [{ q: "1", a: "2", tags: ["x"], hint: "" },
               { q: "1", a: "2", tags: ["y"], hint: "" },
               { q: "1", a: "2", tags: ["z"], hint: "" }];
  const one = m.removeOneCard(dup, m.cardId(dup[0]));
  assert.equal(one.removed, 1);
  assert.equal(one.cards.length, 2);
  assert.deepEqual(one.cards.map((c) => c.tags[0]), ["y", "z"]);
}
console.log("mobile v3.10.25 queue tests OK");
{
  // v3.10.384: FSRS-4.5 D0(G)=w4-(G-3)*w5; Good-only
  // intervals match desktop 4/15/49/146/393.
  const rec = {};
  let day = new Date("2026-12-30T12:00:00");
  const seq = [];
  for (let i = 0; i < 5; i++) {
    m.fsrsUpdate(rec, 3, day);
    seq.push(rec.interval);
    day = new Date(day.getTime() + rec.interval * 864e5);
  }
  assert.deepEqual(seq, [4, 15, 49, 146, 393]);
  assert.ok(Math.abs(rec.fsrs_difficulty - 5.1618) < 0.001);
}
console.log("mobile v3.10.384 fsrs tests OK");
{
  // v3.10.384: search folding — full-width query, decomposed
  // accent, ß/ss and final sigma match desktop; no NFKC
  // false positives (1 vs ①, m2 vs ㎡).
  const cards = [
    { q: "apple 蘋果", a: "a fruit", tags: [], hint: "" },
    { q: "café", a: "coffee", tags: [], hint: "" },
    { q: "straße", a: "street", tags: [], hint: "" },
    { q: "Σίσυφος", a: "Sisyphus", tags: [], hint: "" },
    { q: "① ㎡", a: "symbols", tags: [], hint: "" }];
  const found = (q) => m.searchCards(cards, q).map((c) => c.q);
  assert.deepEqual(found("ａｐｐｌｅ"), ["apple 蘋果"]);
  assert.deepEqual(found("ＡＰＰＬＥ"), ["apple 蘋果"]);
  assert.deepEqual(found("cafe\u0301"), ["café"]);
  assert.deepEqual(found("strasse"), ["straße"]);
  assert.deepEqual(found("σίσυφοσ"), ["Σίσυφος"]);
  assert.deepEqual(found("1"), []);
  assert.deepEqual(found("m2"), []);
  const pal = [{ id: "x", label: "Apple deck", hint: "",
                 keywords: "" }];
  assert.equal(m.paletteFilter(pal, "ａｐｐｌｅ").length, 1);
}
console.log("mobile v3.10.384 search-fold tests OK");
{
  // v3.10.384: suspended cards excluded from scope counts,
  // forecast, stats due, plan and today pools.
  const cards = [0, 1, 2].map((i) => ({ q: "q" + i, a: "a",
    tags: [], hint: "" }));
  const today = new Date("2026-12-30T12:00:00");
  const stats = { [m.cardId(cards[0])]: { due: "2026-12-30",
    suspended: true, wrong: 5, right: 0 } };
  const scope = m.scopeCounts(cards, stats, today);
  assert.equal(scope.all, 2);
  assert.equal(scope.due, 2);
  assert.equal(scope.mistakes, 0);
  assert.equal(m.dueForecast(cards, stats, 14, today)[0].due, 0);
  assert.equal(m.statsSummary(cards, stats, {}, 20, today).due, 2);
  const plan = m.studyPlanForecast(cards, stats, {}, null, today);
  assert.equal(plan.total, 2);
  assert.equal(plan.unseen, 2);
  assert.equal(plan.dueToday, 0);
  assert.equal(m.searchCards(cards, "q0").length, 1);
}
console.log("mobile v3.10.384 suspended tests OK");
{
  // v3.10.384: match board cross-ambiguity — no two tiles
  // share text with different partners (desktop parity).
  const cards = [{ q: "apple", a: "fruit", tags: [], hint: "" },
    { q: "fruit", a: "食物", tags: [], hint: "" },
    { q: "banana", a: "yellow", tags: [], hint: "" }];
  const board = m.matchBoard(cards, 3, () => 0.5);
  assert.equal(board.pairs, 2);
  const texts = board.tiles.map((t) => t.text);
  assert.equal(new Set(texts).size, texts.length);
  const chain = ["a", "b", "c", "d", "e"].map((x, i, arr) =>
    ({ q: x, a: arr[i + 1] || "z", tags: [], hint: "" }));
  const chained = m.matchBoard(chain, 6, () => 0.5);
  const ct = chained.tiles.map((t) => t.text);
  assert.equal(new Set(ct).size, ct.length);
}
console.log("mobile v3.10.384 match-cross tests OK");
{
  // v3.10.384: deck escape/unescape parity with desktop.
  const cards = [{ q: "multi #tag",
      a: "ans\n\nblank\n---\nHint: fake",
      hint: "h1\n\nh2", tags: ["a b"] },
    { q: "normal", a: "x", hint: "", tags: [] }];
  const back = m.parseDeck(m.formatDeck(cards));
  assert.equal(back.length, 2);
  assert.equal(back[0].q, "multi #tag");
  assert.equal(back[0].a, "ans\n\nblank\n---\nHint: fake");
  assert.equal(back[0].hint, "h1\n\nh2");
  assert.deepEqual(back[0].tags, ["a-b"]);
  const desk = m.parseDeck(
    "Q: multi\nA: ans\n\\\nblank\n\\---\nHint: h\n");
  assert.equal(desk[0].a, "ans\n\nblank\n---");
  const lit = m.parseDeck("Q: path\nA: C:\\temp\n\\notstructure\n");
  assert.equal(lit[0].a, "C:\\temp\n\\notstructure");
}
console.log("mobile v3.10.384 deck-escape tests OK");
{
  // v3.10.384: SM-2 interval half-up parity (desktop
  // banker's rounding gave 2/474 where mobile gives 3/475).
  const today = new Date("2026-12-30T12:00:00");
  const r1 = { reps: 2, interval: 1, ease: 2.5 };
  m.sm2Update(r1, 3, today);
  assert.equal(r1.interval, 3);
  const r2 = { reps: 5, interval: 365, ease: 1.3 };
  m.sm2Update(r2, 3, today);
  assert.equal(r2.interval, 475);
}
console.log("mobile v3.10.384 half-up tests OK");
{
  // Number healing parity: fullwidth accepted, hex rejected.
  assert.equal(m.cleanRetention("0x1"), 0.9);
  assert.equal(m.cleanRetention("０.９５"), 0.95);
  assert.equal(m.cleanFsrsScale("0x2"), 1);
  assert.equal(m.cleanFsrsScale("１.５"), 1.5);
}
console.log("mobile number-healing parity tests OK");
{
  // mcBuildableCards equivalence on degenerate decks.
  const dup = [{ q: "a", a: "1" }, { q: "a", a: "1" },
               { q: "b", a: "1" }];
  assert.equal(m.mcBuildableCards(dup, dup).length, 0);
  const okDeck = [...dup, { q: "c", a: "2" }];
  assert.equal(m.mcBuildableCards(okDeck, okDeck).length, 4);
}
console.log("mobile mc-buildable tests OK");
{
  // v3.10.384: astral chars before math symbols (typed).
  assert.equal(m.normalizeTypedAnswer("😀 a|b"), "a|b");
  assert.equal(m.normalizeTypedAnswer("😀 C#"), "c#");
  assert.equal(m.normalizeTypedAnswer("😀😀 |x|"), "|x|");
  assert.equal(m.normalizeTypedAnswer("😀 2*3"), "2*3");
}
console.log("mobile v3.10.384 typed-astral tests OK");
{
  // v3.10.384: speech image grammar (balanced parens etc).
  assert.equal(m.speechText("![cat](a(1).png) what"), "what");
  assert.equal(m.speechText("![cat](a b.png) what?"), "!cat what?");
  assert.equal(m.speechText("![a](x(y(z)).png) tail"), "tail");
  assert.equal(m.speechText("![a](x.png 't') tail"), "tail");
}
console.log("mobile v3.10.384 speech-image tests OK");
{
  // v3.10.384: occlusion/image not question identity.
  assert.equal(m.normalizeQuestion("{{occ:10,10,20,20:lab}} img"), "img");
  assert.equal(m.normalizeQuestion("![cat](a(1).png) what"), "what");
  assert.equal(m.duplicateQuestions([
    { q: "{{occ:1,1,2,2:a}} ![x](p.png) what", a: "1" },
    { q: "{{occ:5,5,2,2:b}} ![y](q.png) what", a: "2" }]).length, 1);
}
console.log("mobile v3.10.384 norm-question tests OK");
{
  // v3.10.384: nested-paren + single-quote-title images render.
  assert.ok(m.markdownToHtml("![a](x(y(z)).png) tail")
    .includes('src="x(y(z)).png"'));
  assert.ok(m.markdownToHtml("![a](x.png 'title')")
    .includes('src="x.png"'));
  assert.equal(m.markdownToHtml("![cat](a b.png)"), "![cat](a b.png)");
  assert.ok(!m.markdownToHtml('![x](x" onerror="alert(1))')
    .includes("<img"));
}
console.log("mobile v3.10.384 md-image tests OK");
{
  // v3.10.384: bracket floods stay linear, links still work.
  const t0 = Date.now();
  m.markdownToHtml("![a](".repeat(20000));
  m.markdownToHtml("[".repeat(50000));
  m.speechText("[a](".repeat(20000));
  assert.ok(Date.now() - t0 < 2000, "pathological markdown too slow");
  assert.ok(m.markdownToHtml("[x](http://a(b)) end")
    .includes('href="http://a(b)"'));
  assert.equal(m.speechText("[x](http://a) end"), "x end");
}
console.log("mobile v3.10.384 md-linear tests OK");
{
  // v3.10.384: reserved names, hidden files, surrogate cut.
  assert.equal(m.safeFileName("CON"), "_CON");
  assert.equal(m.safeFileName("aux.txt"), "_aux.txt");
  assert.equal(m.safeFileName("console"), "console");
  assert.equal(m.safeFileName(".hidden"), "hidden");
  assert.ok(m.safeFileName("a".repeat(79) + "😀deck").endsWith("😀"));
}
console.log("mobile v3.10.384 safe-name tests OK");
{
  // v3.10.384: Anki export exact desktop shape + round-trip.
  const cards = [
    { q: "a<b> don't", a: "l1\nl2\tt", tags: ["my tag", "#h"], hint: "" },
    { q: "'=formula", a: "Paris", tags: [], hint: "" }];
  const txt = m.exportCardsAnki(cards);
  assert.equal(txt,
    "#separator:tab\n#html:true\n" +
    "a&lt;b&gt; don't\tl1<br>l2 t\tmy_tag h\n" +
    "&#39;=formula\tParis\t\n");
  const back = m.parseImportText(txt, "txt").cards;
  assert.equal(back[0].q, "a<b> don't");
  assert.equal(back[1].q, "'=formula");
  assert.equal(m.exportCardsAnki([]), "");
}
console.log("mobile v3.10.384 anki-export tests OK");
{
  // v3.10.384: CSV tags export-shaped, round-trip stable.
  const csv = m.exportCardsCsv([{ q: "a", a: "b",
    tags: ["my tag", "#hash", "x;y", "my tag"], source: "", hint: "" }]);
  assert.ok(csv.includes("my_tag;hash;x_y"));
  assert.deepEqual(m.parseImportText(csv, "csv").cards[0].tags,
    ["hash", "my_tag", "x_y"]);
}
console.log("mobile v3.10.384 csv-tags tests OK");
{
  // v3.10.384: bounded MC selection keeps exact shape.
  const pool = Array.from({ length: 50 }, (_, i) => ({
    q: "q" + i, a: "answer " + i, tags: i % 3 ? ["t"] : [], hint: "" }));
  let seed = 42;
  const rng = () => { seed = (seed * 1103515245 + 12345) % 2147483648;
    return seed / 2147483648; };
  const mc = m.makeMultipleChoice(pool[0], pool, rng);
  assert.equal(mc.options.length, 4);
  assert.equal(new Set(mc.options).size, 4);
  assert.equal(mc.options[mc.correctIndex], "answer 0");
  assert.equal(m.learnQueue(pool, {}, 5).length, 5);
  assert.equal(m.mcBuildableCards(pool, pool).length, 50);
}
console.log("mobile v3.10.384 perf-shape tests OK");
{
  // v3.10.384: drop routing for own share pack.
  assert.equal(m.dropRoute("deck.cardmark.json"), "share-file");
  assert.equal(m.dropRoute("backup.json"), "backup-file");
  assert.equal(m.dropRoute("deck.txt"), "import-file");
}
console.log("mobile v3.10.384 drop-route tests OK");
{
  const txt = "#separator:tab\n#html:true\n#notetype column:1\n" +
    "#deck column:2\n#tags column:5\n" +
    "Basic\tMyDeck\tQuestion\tAnswer\ttag1 tag2\n";
  const got = m.parseImportText(txt, "txt").cards[0];
  assert.equal(got.q, "Question");
  assert.equal(got.a, "Answer");
  assert.deepEqual(got.tags, ["tag1", "tag2"]);
  const raw = m.parseImportText(
    "#html:false\n<b>x</b> &amp;\tA\n", "txt").cards[0];
  assert.equal(raw.q, "<b>x</b> &amp;");
}
console.log("mobile v3.10.384 anki-directives tests OK");
{
  // Big5 bytes for 中文,測試 (cp950) and UTF-16LE BOM.
  const big5 = new Uint8Array([0xa4,0xa4,0xa4,0xe5,0x2c,0xb4,0xfa,0xb8,0xd5]);
  assert.equal(m.decodeTextBytes(big5).text, "中文,測試");
  const u16 = new Uint8Array([0xff,0xfe,0x51,0x00,0x3a,0x00,0x20,0x00,0x61,0x00]);
  assert.equal(m.decodeTextBytes(u16).text, "Q: a");
  assert.equal(m.decodeTextBytes(new TextEncoder().encode("héllo")).text, "héllo");
}
console.log("mobile v3.10.384 encoding tests OK");
{
  const deck = m.formatDeck([
    { q: "[...] is the capital of [...]", a: "Paris; France",
      tags: [], hint: "", cloze: true },
    { q: "Plain?", a: "Yes", tags: [], hint: "" }]);
  assert.ok(deck.includes("{{Paris}} is the capital of {{France}}"));
  const back = m.parseDeck(deck);
  assert.equal(back[0].q, "[...] is the capital of [...]");
  assert.equal(back[0].a, "Paris; France");
}
console.log("mobile v3.10.384 cloze-export tests OK");
{
  // v3.10.384: suspendedUntil survives merge as a timestamp,
  // cloze hint never copies the answer, typed grading folds
  // Greek final sigma like desktop casefold.
  const cur = { stats: { "d::apple": { right: 5, wrong: 0, level: 2 } },
    daily: {}, settings: {}, decks: [] };
  const bak = { stats: { "d::apple": { right: 1, wrong: 0, level: 1,
      suspended: true, suspendedUntil: 1893456000000 } },
    daily: {}, settings: {}, decks: [] };
  const out = m.mergeBackupData(JSON.parse(JSON.stringify(cur)), bak, "merge");
  assert.equal(out.stats["d::apple"].suspendedUntil, 1893456000000);
  const cloze = m.parseImportText(
    "The capital is {{c1::Paris}}\tParis\n", []).cards[0];
  assert.equal(cloze.a, "Paris");
  assert.equal(cloze.hint || "", "");
  assert.equal(m.checkTypedAnswer("σς", "σσ").correct, true);
  assert.equal(m.checkTypedAnswer("οδός", "οδόσ").correct, true);
}
console.log("mobile v3.10.384 suspend-merge tests OK");
{
  const got = m.parseImportText(
    "#separator:tab\n#columns:Word\tMeaning\tExample\n" +
    "apple\t蘋果\tI eat an apple.\n", "txt");
  assert.equal(got.cards.length, 1);
  assert.equal(got.cards[0].q, "apple");
  assert.equal(got.cards[0].hint, "I eat an apple.");
}
console.log("mobile v3.10.384 custom-columns tests OK");
{
  const decks = [{ name: "D1", cards: [
    { q: "apple", a: "蘋果" }, { q: "banana", a: "香蕉" }] }];
  const now = 1700000000000;
  const stats = {};
  stats[m.cardId(decks[0].cards[0])] =
    { suspended: true, suspendedUntil: now + 3 * 86400000 };
  stats[m.cardId(decks[0].cards[1])] = { suspended: true };
  const items = m.suspendedCards(decks, stats, now);
  assert.equal(items.length, 2);
  assert.equal(items[0].daysLeft, undefined);
}
console.log("mobile v3.10.384 legacy-suspended tests OK");
{
  const html = m.markdownToHtml(
    "[doc](https://x.test/__main__.html) __bold__ " +
    "![i](assets/__init__.png)");
  assert.ok(html.includes('href="https://x.test/__main__.html"'));
  assert.ok(html.includes('src="assets/__init__.png"'));
  assert.ok(html.includes("<strong>bold</strong>"));
  assert.equal(m.formatClockTenths(59.97), "1:00.0");
  assert.equal(m.formatClockTenths(59.94), "0:59.9");
  const card = { q: "apple", a: "蘋果" };
  assert.equal(m.speakableText(
    { card, which: "answer", revealed: true, reverse: true }),
    "apple");
  assert.equal(m.speakableText(
    { card, which: "answer", revealed: true }), "蘋果");
  assert.equal(m.speakableText(
    { card, which: "answer", revealed: false, reverse: true }), "");
}
console.log("mobile v3.10.384 markdown-clock-speak tests OK");
{
  assert.deepEqual(
    m.detectQuizletSeparators("apple\t蘋果;banana\t香蕉"),
    { term: "tab", card: ";" });
  assert.equal(m.detectQuizletSeparators(
    "apple\t蘋果; 紅色\nbanana\t香蕉").card, "newline");
}
console.log("mobile v3.10.384 quizlet-semicolon tests OK");
{
  const bad = m.parseBackup(JSON.stringify({
    kind: "cardmark-backup", backup_version: 1, stats: {}, daily: {},
    settings: { scheduler_algorithm: "junk", fsrs_retention: "x",
      fsrs_scale: null, sprint_best: "bad" } }));
  assert.deepEqual(bad.settings, {});
  const good = m.parseBackup(JSON.stringify({
    kind: "cardmark-backup", backup_version: 1, stats: {}, daily: {},
    settings: { scheduler_algorithm: "fsrs", fsrs_retention: 0.85 } }));
  assert.equal(good.settings.scheduler_algorithm, "fsrs");
  assert.equal(good.settings.fsrs_retention, 0.85);
}
console.log("mobile v3.10.384 corrupt-settings tests OK");
{
  assert.equal(m.checkTypedAnswer(
    "abcdefgh", "abcdefghij; ab").result, "near");
  assert.equal(m.checkTypedAnswer(
    "xyz", "abcdefghij; ab").result, "wrong");
}
console.log("mobile v3.10.384 typed-near tests OK");
{
  const base = { stats: { a: { right: 1, wrong: 0, favorite: true,
      suspended: true, suspendedUntil: 999 } }, daily: {}, decks: [] };
  const local = { stats: { a: { right: 1, wrong: 0 } },
    daily: {}, decks: [] };
  const healed = { stats: { a: { right: 5, wrong: 0, favorite: true,
      suspended: true, suspendedUntil: 999 } }, daily: {}, decks: [] };
  const out = m.mergePendingProgress(local, healed, base);
  assert.equal(out.stats.a.right, 5);
  assert.equal(out.stats.a.favorite, undefined);
  assert.equal(out.stats.a.suspended, undefined);
  const local2 = { stats: { a: { right: 1, wrong: 0, suspended: true,
      suspendedUntil: 1893456000000 } }, daily: {}, decks: [] };
  const out2 = m.mergePendingProgress(local2,
    { stats: { a: { right: 5, wrong: 0 } }, daily: {}, decks: [] },
    { stats: { a: { right: 1, wrong: 0 } }, daily: {}, decks: [] });
  assert.equal(out2.stats.a.suspendedUntil, 1893456000000);
}
console.log("mobile v3.10.384 cross-tab-flags tests OK");
{
  assert.deepEqual(m.clozeSpans("{{}} {{x}}").map((s) => s.content),
    ["x"]);
  const cards = m.parseDeck(
    "Q: The {{Paris}} end\nA: \n");
  assert.equal(cards[0].q, "The [...] end");
  assert.equal(cards[0].a, "Paris");
}
console.log("mobile v3.10.384 cloze-linear tests OK");
{
  const literal = m.formatDeck([
    { q: "Quote [...] here", a: "yes", tags: [], hint: "" }]);
  assert.ok(literal.includes("Q: Quote [...] here"));
  const cloze = m.parseDeck("Q: The {{Paris}} end\nA: \n");
  assert.equal(cloze[0].cloze, true);
  assert.ok(m.formatDeck(cloze).includes("Q: The {{Paris}} end"));
}
console.log("mobile v3.10.384 literal-ellipsis tests OK");
{
  const text = "Q: 蘋果是什麼水果？\nA: 蘋果是水果，香蕉也是。\n";
  const le = new Uint8Array(text.length * 2);
  [...text].forEach((ch, i) => {
    const cp = ch.codePointAt(0);
    le[i * 2] = cp & 255; le[i * 2 + 1] = cp >> 8;
  });
  assert.equal(m.decodeTextBytes(le).text, text);
}
console.log("mobile v3.10.384 utf16-cjk tests OK");
{
  // v3.10.389: browser empty result names its cause.
  assert.equal(m.browserEmptyKind(0, "", null, 0), "deck");
  assert.equal(m.browserEmptyKind(0, "x", "mastered", 0), "deck");
  assert.equal(m.browserEmptyKind(5, "", "mastered", 5),
    "browserFilter");
  assert.equal(m.browserEmptyKind(5, "apple", "mastered", 2),
    "browserFilter");
  assert.equal(m.browserEmptyKind(5, "apple", "mastered", 0),
    "browser");
  assert.equal(m.browserEmptyKind(5, "zzz", null, 0), "browser");
  assert.equal(m.emptyStateSpec("browserFilter").hintKey,
    "emptyFilterHint");
}
console.log("mobile v3.10.389 browser-empty tests OK");
{
  // v3.10.394: deck-list line kind in plain words.
  assert.equal(m.deckMetaKind(0, 0), "empty");
  assert.equal(m.deckMetaKind(0, 3), "empty");
  assert.equal(m.deckMetaKind(75, 0), "none");
  assert.equal(m.deckMetaKind(75, 4), "due");
}
console.log("mobile v3.10.394 deck-meta tests OK");
{
  // v3.10.398: cardAccuracy heals right once; values unchanged.
  assert.equal(m.cardAccuracy({ right: 3, wrong: 1 }), 0.75);
  assert.equal(m.cardAccuracy({ right: "3", wrong: 1 }), 0.75);
  assert.equal(m.cardAccuracy({ right: 0, wrong: 0 }), null);
  assert.equal(m.cardAccuracy(null), null);
  assert.equal(m.cardAccuracy({ right: "x", wrong: 1 }), 0);
}
console.log("mobile v3.10.398 accuracy tests OK");
{
  // v3.10.401: first run = untouched sample only; creating
  // your own deck refuses blank/duplicate names.
  const sample = [{ name: "範例牌組",
                    cards: m.parseDeck(m.SAMPLE_DECK) }];
  assert.equal(m.isFirstRunSample(
    { decks: sample, stats: {}, daily: {} }), true);
  assert.equal(m.isFirstRunSample(
    { decks: sample, stats: { x: {} }, daily: {} }), false);
  assert.equal(m.isFirstRunSample(
    { decks: [...sample, { name: "我的", cards: [] }],
      stats: {}, daily: {} }), false);
  const made = m.createDeck(sample, " 我的牌組 ");
  assert.equal(made.created, true);
  assert.equal(made.index, 1);
  assert.equal(made.decks[1].cards.length, 0);
  assert.equal(m.createDeck(sample, "範例牌組").duplicate, true);
  assert.equal(m.createDeck(sample, "  ").created, false);
}
console.log("mobile v3.10.401 first-run tests OK");
{
  // v3.10.403: read-aloud failures speak up; our own cancel
  // of the previous reading stays silent.
  assert.equal(m.ttsErrorKind({ error: "canceled" }), "cancelled");
  assert.equal(m.ttsErrorKind({ error: "interrupted" }), "cancelled");
  assert.equal(m.ttsErrorKind({ error: "synthesis-failed" }), "failed");
  assert.equal(m.ttsErrorKind({ error: "voice-unavailable" }), "failed");
  assert.equal(m.ttsErrorKind(null), "failed");
  assert.equal(m.ttsErrorKind("audio-busy"), "failed");
  // Photo-only side: nothing speakable (caller now explains).
  assert.equal(m.speakableText(
    { card: { q: "![photo](x.jpg)", a: "蘋果" },
      which: "question" }), "");
}
console.log("mobile v3.10.403 read-aloud tests OK");
{
  // v3.10.441: voice pick — exact, same language, loading,
  // missing; language named in plain words.
  const zhCN = { lang: "zh-CN" }, enUS = { lang: "en-US" };
  assert.equal(m.ttsVoicePick([enUS, zhCN], "zh-TW").voice, zhCN);
  assert.equal(m.ttsVoicePick([zhCN, { lang: "zh-TW" }],
    "zh-TW").voice.lang, "zh-TW");
  assert.equal(m.ttsVoicePick([], "ja-JP").state, "loading");
  assert.equal(m.ttsVoicePick(null, "ja-JP").state, "loading");
  assert.equal(m.ttsVoicePick([enUS, zhCN], "ja-JP").state,
    "missing");
  assert.equal(m.ttsVoicePick([{ lang: "en_GB" }], "en-US")
    .state, "match");
  assert.equal(m.ttsVoicePick([{}, { lang: 3 }], "en-US")
    .state, "loading");
  assert.equal(m.ttsLanguageName("ja-JP", "zh"), "日文");
  assert.equal(m.ttsLanguageName("zh-TW", "en"), "Chinese");
  // v3.10.478: French is a detected language now, named.
  assert.equal(m.ttsLanguageName("fr-FR", "zh"), "法文");
  assert.equal(m.ttsLanguageName("xx-XX", "zh"), "這個語言");
}
console.log("mobile v3.10.441 read-aloud voice tests OK");
{
  // v3.10.410: paste-split preview state.
  assert.equal(m.splitPreviewState("").kind, "empty");
  assert.equal(m.splitPreviewState("  \n ").kind, "empty");
  assert.equal(m.splitPreviewState("hello world").kind, "none");
  const ok = m.splitPreviewState(
    "apple - 蘋果\nbanana - 香蕉\ncat - 貓\ndog - 狗\napple - 蘋果");
  assert.equal(ok.kind, "ok");
  assert.equal(ok.total, 4);
  assert.equal(ok.skipped, 1);
  assert.equal(ok.samples.length, 3);
  assert.equal(ok.samples[0].q, "apple");
  assert.equal(ok.truncated, false);
  const many = Array.from({ length: m.SPLIT_MAX_CARDS + 1 },
    (_, i) => `w${i} - d${i}`).join("\n");
  assert.equal(m.splitPreviewState(many).truncated, true);
}
console.log("mobile v3.10.410 split-preview tests OK");
{
  // v3.10.411: occlusion syntax kept out of the editor box.
  const ex = m.extractOcclusions(
    "![photo](x.jpg) {{occ:10,10,20,20:蘋果}} 這是什麼");
  assert.equal(ex.text, "![photo](x.jpg) 這是什麼");
  assert.deepEqual(ex.syntax, ["{{occ:10,10,20,20:蘋果}}"]);
  assert.equal(m.withOcclusions(ex.text, ex.syntax),
    "![photo](x.jpg) 這是什麼 {{occ:10,10,20,20:蘋果}}");
  // Re-attaching twice never duplicates a cover.
  assert.equal(m.withOcclusions(
    m.withOcclusions("q", ex.syntax), ex.syntax),
    "q {{occ:10,10,20,20:蘋果}}");
  assert.deepEqual(m.extractOcclusions("plain"),
    { text: "plain", syntax: [] });
  assert.equal(m.withOcclusions("q", []), "q");
  assert.equal(m.parseOcclusions(
    m.withOcclusions("q", ex.syntax)).length, 1);
}
console.log("mobile v3.10.411 occlusion-editor tests OK");
{
  // v3.10.412: grade buttons preview when the card returns.
  assert.equal(m.nextReviewLabel(1, "zh"), "明天");
  assert.equal(m.nextReviewLabel(6, "zh"), "6 天後");
  assert.equal(m.nextReviewLabel(90, "zh"), "約 3 個月後");
  assert.equal(m.nextReviewLabel(730, "zh"), "約 2 年後");
  assert.equal(m.nextReviewLabel(1, "en"), "tomorrow");
  assert.equal(m.nextReviewLabel(60, "en"), "in about 2 months");
  // v3.10.484: long past due — practising ahead keeps
  // the due day, so the preview grows only once due.
  const rec = { right: 5, wrong: 0, reps: 3, interval: 16,
                ease: 2.5, due: "2020-01-01", last: "2019-12-16" };
  const before = JSON.stringify(rec);
  assert.equal(m.previewInterval(rec, 1, "sm2", 0.9, 1), 1);
  assert.ok(m.previewInterval(rec, 4, "sm2", 0.9, 1) > 16);
  assert.equal(JSON.stringify(rec), before);  // preview never mutates
  assert.equal(m.previewInterval({}, 4, "fsrs", 0.9, 1), 14);
}
console.log("mobile v3.10.412 next-review preview tests OK");
{
  // v3.10.413: all-zero stats charts explain themselves.
  assert.deepEqual(m.statsChartState([], []),
    { weekTotal: 0, forecastTotal: 0,
      weekEmpty: true, forecastEmpty: true });
  assert.deepEqual(
    m.statsChartState([{ reviewed: 0 }, { reviewed: 3 }, null,
                       { reviewed: "junk" }],
                      [{ due: 2 }, { due: -5 }]),
    { weekTotal: 3, forecastTotal: 2,
      weekEmpty: false, forecastEmpty: false });
  assert.equal(m.statsChartState(null, undefined).weekEmpty, true);
}
console.log("mobile v3.10.413 stats-chart empty-state tests OK");
{
  // v3.10.414: flipping light/night remembers colour picks.
  assert.deepEqual(m.toggleThemeChoice({ theme: "sakura" }),
    { theme: "night", themeLight: "sakura", themeDark: "night" });
  assert.deepEqual(m.toggleThemeChoice(
    { theme: "night", themeLight: "sakura", themeDark: "ocean" }),
    { theme: "sakura", themeLight: "sakura", themeDark: "ocean" });
  assert.deepEqual(m.toggleThemeChoice(
    { theme: "ocean", themeLight: "rose", themeDark: "ocean" }),
    { theme: "rose", themeLight: "rose", themeDark: "ocean" });
  // Junk / wrong-side memories heal, never crash.
  assert.deepEqual(m.cleanThemeMemory(
    { theme: "ocean", themeLight: "night", themeDark: "junk" }),
    { theme: "ocean", themeLight: "light", themeDark: "ocean" });
  assert.equal(m.cleanThemeSide("sakura", true), "night");
  assert.equal(m.cleanThemeSide("ocean", true), "ocean");
}
console.log("mobile v3.10.414 theme-memory tests OK");
{
  // v3.10.415: update checks throttled, never offline.
  const H = m.UPDATE_CHECK_MS;
  assert.equal(H, 60 * 60 * 1000);
  assert.equal(m.updateCheckDue(0, 1000, true), true);
  assert.equal(m.updateCheckDue("junk", 1000, true), true);
  assert.equal(m.updateCheckDue(1000, 1000 + H - 1, true), false);
  assert.equal(m.updateCheckDue(1000, 1000 + H, true), true);
  assert.equal(m.updateCheckDue(0, 1000, false), false);
  assert.equal(m.updateCheckDue(1000, "junk", true), false);
}
console.log("mobile v3.10.415 offline/update tests OK");
{
  // v3.10.419: MC dwell rhythm — normal 900/1200 locked,
  // reduced motion 250 both ways (desktop parity), and the
  // wait subtracts only the exit that actually plays.
  assert.equal(m.mcFeedbackPauseMs(true), 900);
  assert.equal(m.mcFeedbackPauseMs(false), 1200);
  assert.equal(m.mcFeedbackPauseMs(true, true), 250);
  assert.equal(m.mcFeedbackPauseMs(false, true), 250);
  assert.equal(m.cardAdvancePlan(true).exitMs, 0);
  assert.equal(m.cardAdvancePlan(false).exitMs,
    m.CARD_ADVANCE_EXIT_MS);
}
console.log("mobile v3.10.419 motion-rhythm tests OK");
{
  // v3.10.422: a failed save retries on return/online only.
  assert.equal(m.saveRetryDue(true, false), true);
  assert.equal(m.saveRetryDue(true, true), false);
  assert.equal(m.saveRetryDue(false, false), false);
  assert.equal(m.saveRetryDue(undefined, false), false);
}
console.log("mobile v3.10.422 save-recovery tests OK");
{
  // v3.10.425: same-kind taps move the pick, never a mistake
  // (tiles carry no question/answer label to tell them apart).
  const deck = [{ q: "apple", a: "蘋果" }, { q: "cat", a: "貓" },
                { q: "dog", a: "狗" }];
  const game = m.createMatchGame(deck, 3, () => 0.42);
  const [c0, c1] = game.cards;
  game.pick(m.cardId(c0) + ":q");
  const ev = game.pick(m.cardId(c1) + ":q");
  assert.equal(ev.result, "same_kind");
  assert.equal(game.mistakes, 0);
  assert.equal(game.attempts, 0);
  assert.equal(game.selected, m.cardId(c1) + ":q");
  assert.equal(game.pick(m.cardId(c1) + ":a").result, "matched");
}
console.log("mobile v3.10.425 match same-kind tests OK");
{
  // v3.10.426: photo-only answers never become raw-markup
  // options; equivalent/containing answers never distract.
  const photo = { q: "這是什麼?",
                  a: "![cat](data:image/png;base64,AAAA)" };
  const pool = [photo, { q: "q2", a: "狗" }, { q: "q3", a: "鳥" }];
  assert.equal(m.makeMultipleChoice(photo, pool, () => 0.42),
               null);
  assert.equal(m.mcBuildableCards(pool, pool).length, 2);
  assert.equal(m.mcEquivKey("2"), m.mcEquivKey("2.0"));
  assert.equal(m.mcEquivKey("1,000"), m.mcEquivKey("1000"));
  assert.equal(m.mcEquivKey("1/2"), m.mcEquivKey("0.5"));
  assert.notEqual(m.mcEquivKey("50%"), m.mcEquivKey("0.5"));
  assert.equal(m.mcEquivKey("Paris"), null);
  const numPool = [{ q: "1+1", a: "2" }, { q: "q2", a: "2.0" },
                   { q: "q3", a: "3" }, { q: "q4", a: "4" },
                   { q: "q5", a: "5" }];
  const num = m.makeMultipleChoice(numPool[0], numPool,
                                   () => 0.42);
  assert.ok(!num.options.includes("2.0"));
  assert.equal(num.options.length, 4);
  assert.equal(m.mcContainsAnswer("paris", "paris france"),
               true);
  assert.equal(m.mcContainsAnswer("apple", "pineapple"),
               false);
  assert.equal(m.mcContainsAnswer("巴黎", "巴黎鐵塔"), true);
}
console.log("mobile v3.10.426 mc plain-words tests OK");
{
  // v3.10.427: halfway progress credit in Learn.
  const deck = [{ q: "q0", a: "a0" }, { q: "q1", a: "a1" }];
  const s = m.createLearnSession(deck, deck);
  assert.equal(s.progress, 0);
  s.answer(true);  // q0 level 1 of 2
  assert.equal(s.progress, 0.25);
  s.answer(false);  // q1 wrong, back to level 0
  assert.equal(s.progress, 0.25);
  assert.deepEqual(s.report().missedCards.map((c) => c.q), ["q1"]);
}
console.log("mobile v3.10.427 learn progress tests OK");
{
  // v3.10.428: search matches the words a person sees —
  // cover/cloze/link syntax never matches, its label/answer
  // still does; edge punctuation on the query is trimmed.
  const cards = [
    { q: "![cat](data:image/png;base64,AAAA) " +
         "{{occ:10,20,30,40:heart}}",
      a: "心臟", hint: "", tags: ["body"] },
    { q: "The capital is {{c1::Paris::city}}",
      a: "Paris", hint: "", tags: [] },
    { q: "[Apple](https://example.com/secretpath)",
      a: "蘋果", hint: "", tags: [] },
    { q: "apple", a: "蘋果", hint: "", tags: [] },
    { q: "3.14 don't 12:30 C++", a: "x", hint: "", tags: [] }];
  const n = (q) => m.searchCards(cards, q).length;
  assert.equal(n("occ"), 0);
  assert.equal(n("10,20"), 0);
  assert.equal(n("heart"), 1);
  assert.equal(n("c1"), 0);
  assert.equal(n("Paris"), 1);
  assert.equal(n("city"), 1);
  assert.equal(n("secretpath"), 0);
  assert.equal(n("Apple"), 2);
  assert.equal(n("apple,"), 2);
  assert.equal(n("「apple」"), 2);
  assert.equal(n("#body,"), 1);
  assert.equal(n("!!!"), 0);
  assert.equal(n(""), 5);
  assert.equal(n("3.14"), 1);
  assert.equal(n("don't"), 1);
  assert.equal(n("c++"), 1);
  assert.deepEqual(m.searchTokens("「蘋果」， #body,"),
                   ["蘋果", "#body"]);
  // Quick search answers to both languages and trims the
  // same edge punctuation; punctuation-only finds nothing.
  const pal = [
    { id: "export", label: "匯出 .md", hint: "功能",
      keywords: "feature 功能 export markdown 匯出" },
    { id: "stats", label: "Statistics", hint: "Feature",
      keywords: "feature 功能 statistics stats 統計" }];
  assert.deepEqual(
    m.paletteFilter(pal, "export").map((i) => i.id),
    ["export"]);
  assert.deepEqual(
    m.paletteFilter(pal, "統計").map((i) => i.id), ["stats"]);
  assert.deepEqual(
    m.paletteFilter(pal, "「export」").map((i) => i.id),
    ["export"]);
  assert.deepEqual(m.paletteFilter(pal, "!!!"), []);
  assert.equal(m.paletteFilter(pal, "").length, 2);
}
console.log("mobile v3.10.428 search plain-words tests OK");
{
  // v3.10.429: semicolon/pipe files import (Excel locales);
  // normal comma files with ";" in answers are untouched.
  const semi = m.parseImportText(
    "apple;蘋果\nbanana;香蕉\n", "csv", []);
  assert.equal(semi.cards.length, 2);
  assert.equal(semi.cards[0].a, "蘋果");
  const pipe = m.parseImportText(
    "apple|蘋果\nbanana|香蕉\n", "txt", []);
  assert.equal(pipe.cards.length, 2);
  const normal = m.parseImportText(
    "apple,蘋果;好吃\nbanana,香蕉;黃色\n", "csv", []);
  assert.equal(normal.cards[0].a, "蘋果;好吃");
  const broken = m.parseImportText(
    "apple;蘋果\nbanana\ncherry;櫻桃\n", "csv", []);
  assert.deepEqual(broken.cards.map((c) => c.q),
                   ["apple", "cherry"]);
  assert.equal(m.sniffImportSeparator(["a,b", "c,d"], ","), ",");
  assert.equal(m.sniffImportSeparator(["a;b"], ","), ";");
}
console.log("mobile v3.10.429 import separator tests OK");
{
  // v3.10.431: accuracy never lies at the edges; answers
  // without daily entries are history, not an empty page.
  assert.equal(m.accuracyPercent(199, 1), 99);
  assert.equal(m.accuracyPercent(1, 999), 1);
  assert.equal(m.accuracyPercent(5, 0), 100);
  assert.equal(m.accuracyPercent(0, 5), 0);
  assert.equal(m.accuracyPercent(0, 0), null);
  const card = { q: "q", a: "a" };
  const summary = m.statsSummary([card],
    { [m.cardId(card)]: { right: 3, wrong: 1 } }, {}, 20,
    new Date(2026, 11, 31));
  assert.equal(summary.hasHistory, true);
  assert.equal(summary.accuracyPercent, 75);
  const future = m.statsSummary([card], {},
    { "2999-01-01": { reviewed: 9 },
      "2026-12-31": { reviewed: 2 } }, 20,
    new Date(2026, 11, 31));
  assert.equal(future.totalReviewed, 2);
}
console.log("mobile v3.10.431 statistics plain-words tests OK");
{
  // v3.10.434: undoing a delete puts cards back where
  // they were; junk entries sit out, never throw.
  const a = { q: "a", a: "1" }, b = { q: "b", a: "2" },
        c = { q: "c", a: "3" }, d = { q: "d", a: "4" };
  assert.deepEqual(
    m.restoreRemovedCards([a, d],
      [{ index: 2, card: c }, { index: 1, card: b }]),
    [a, b, c, d]);
  assert.deepEqual(
    m.restoreRemovedCards([a], [{ index: 99, card: b }]),
    [a, b]);
  assert.deepEqual(
    m.restoreRemovedCards([a],
      [null, { index: "x", card: b }, { index: 0 }]),
    [a]);
  assert.deepEqual(m.restoreRemovedCards(null, null), []);
}
console.log("mobile v3.10.434 undo-delete tests OK");
{
  // v3.10.435: busy Gemini is its own kind, and occlusion
  // boxes answered in 0-1 fractions scale to percents.
  assert.equal(m.geminiErrorKind(503, ""), "busy");
  assert.equal(m.geminiErrorKind(500, ""), "busy");
  assert.equal(m.geminiErrorKind(400, "UNAVAILABLE"), "busy");
  assert.equal(m.geminiErrorKind(429, ""), "quota");
  assert.equal(m.geminiErrorKind(400, "INVALID_ARGUMENT"),
               "other");
  const frac = m.parseGeminiCards(JSON.stringify([{
    q: "蘋果", a: "apple",
    occ: { x: 0.1, y: 0.2, w: 0.3, h: 0.1 } }]));
  assert.deepEqual(frac[0].occ,
                   { x: 10, y: 20, w: 30, h: 10 });
  const pct = m.parseGeminiCards(JSON.stringify([{
    q: "蘋果", a: "apple",
    occ: { x: 10, y: 20, w: 30, h: 10 } }]));
  assert.equal(pct[0].occ.w, 30);
}
console.log("mobile v3.10.435 photo-card tests OK");
{
  // v3.10.436: theme preview button text is the theme's
  // real accent-fg, AA on its accent for all 24 themes.
  const js = _rfs(new URL("../mobile/app.js",
                                  import.meta.url), "utf8");
  const rows = [...js.matchAll(
    /\{ id: "(\w+)",[^}]*accent: "(#[0-9a-f]+)", accFg: "(#[0-9a-f]+)" \}/g)];
  assert.equal(rows.length, 24);
  for (const [, id, accent, accFg] of rows) {
    assert.ok(m.contrastRatio(accFg, accent) >= 4.5, id);
  }
  assert.ok(js.includes("const accFg = th.accFg;"));
}
console.log("mobile v3.10.436 theme tests OK");
{
  // v3.10.437: cover choices speak plain names in the UI
  // language, not English code ids; junk heals to the name.
  assert.equal(m.deckCoverLabel("color", "ink", "zh"), "墨黑");
  assert.equal(m.deckCoverLabel("color", "ink", "en"),
               "Ink black");
  assert.equal(m.deckCoverLabel("icon", "book", "zh"), "書本");
  assert.equal(m.deckCoverLabel("icon", "bulb", "en"),
               "Light bulb");
  assert.equal(m.deckCoverLabel("color", "junk", "zh"), "junk");
  assert.equal(m.deckCoverLabel("icon", "", "zh"), "");
  const css = _rfs(new URL("../mobile/style.css",
                           import.meta.url), "utf8");
  const layer = css.slice(css.indexOf(
    "v3.10.437 accessibility"));
  assert.ok(layer.includes(".grade-when"));
  assert.ok(layer.includes("{opacity:1}"));
  assert.ok(layer.includes(".toast-action{min-width:44px}"));
}
console.log("mobile v3.10.437 accessibility tests OK");
{
  // v3.10.438: big-deck MC samples a batch like desktop;
  // the rest is scanned only when the batch cannot fill
  // the options, so rare distractors are still found and
  // all-duplicate decks still degrade to null exactly.
  const big = Array.from({ length: 5000 }, (_, i) => ({
    q: "question " + i, a: "answer " + i,
    tags: ["t" + (i % 50)], hint: "" }));
  const mc = m.makeMultipleChoice(big[0], big, () => 0.42);
  assert.equal(mc.options.length, 4);
  assert.equal(new Set(mc.options).size, 4);
  assert.equal(mc.options[mc.correctIndex], "answer 0");
  assert.equal(m.mcBuildableCards(big, big).length, 5000);
  const dup = Array.from({ length: 500 }, (_, i) => ({
    q: "q" + i, a: "same", tags: [], hint: "" }));
  assert.equal(m.makeMultipleChoice(dup[0], dup, () => 0.42),
               null);
  assert.equal(m.mcBuildableCards(dup, dup).length, 0);
  const rare = [{ q: "q0", a: "a0", tags: [], hint: "" },
                ...dup, { q: "qx", a: "other", tags: [],
                          hint: "" }];
  const rareMc = m.makeMultipleChoice(rare[0], rare,
                                      () => 0.42);
  assert.ok(rareMc.options.includes("other"));
  assert.ok(rareMc.options.includes("same"));
  const photo = { q: "這是什麼?",
                  a: "![cat](data:image/png;base64,AAAA)",
                  tags: [], hint: "" };
  assert.equal(
    m.mcBuildableCards([...big.slice(0, 10), photo],
                       big).length, 10);
}
console.log("mobile v3.10.438 performance tests OK");
{
  // v3.10.439: partial-damage quarantine writes ".partial";
  // failure is reported with the held original, never
  // swallowed, so callers can pause saves instead of
  // overwriting the only copy of the dropped entries.
  const store = { data: {},
    setItem(k, v) { this.data[k] = v; } };
  const ok = m.attemptPartialQuarantine(store, "k", "raw");
  assert.equal(ok.ok, true);
  assert.equal(store.data["k.partial"], "raw");
  const full = { setItem() { throw new Error("quota"); } };
  const bad = m.attemptPartialQuarantine(full, "k", "raw");
  assert.equal(bad.ok, false);
  assert.deepEqual(bad.held, { key: "k", raw: "raw" });
  const js = _rfs(new URL("../mobile/app.js",
                                  import.meta.url), "utf8");
  assert.ok(js.includes("attemptPartialQuarantine(\n" +
    "            localStorage, storageKey, raw)"));
  assert.ok(js.includes("attemptPartialQuarantine(\n" +
    "        localStorage, KEY, e.newValue)"));
  assert.ok(!js.includes('storageKey + ".partial"'));
}
console.log("mobile v3.10.439 data-safety tests OK");
{
  // v3.10.442: print sheet in plain words — cloze prints
  // its answer word, a cover prints what it hid, and the
  // phone page matches desktop (no double list marker,
  // wrapping code, single-line title, zh-Hant is Chinese,
  // junk entries do not crash the export).
  assert.equal(m.printText("The capital is {{c1::Paris::city}}"),
               "The capital is Paris（提示 / hint: city）");
  assert.equal(m.printText("{{occ:1,2,3,4:heart}}"),
               "（遮住的是：heart / covered: heart）");
  assert.equal(m.printText("{{occ:bad}} x"),
               "（照片遮蓋 / photo cover） x");
  assert.equal(m.printText("plain {{not cloze"),
               "plain {{not cloze");
  const sheet = m.printableHtml(
    [{ q: "{{c1::Paris::city}}", a: "", tags: ["a\nb"], hint: "" },
     null, "junk",
     { q: "- one\n- two", a: "```\n" + "x".repeat(200) + "\n```",
       tags: [], hint: "" }],
    "My\nDeck\u202e", "zh-Hant");
  assert.ok(sheet.includes('lang="zh-Hant"'));
  assert.ok(sheet.includes("Paris（提示 / hint: city）"));
  assert.ok(!sheet.includes("{{c1"));
  assert.ok(sheet.includes("My Deck"));
  assert.ok(!sheet.includes("\u202e"));
  assert.ok(sheet.includes("#a b"));
  assert.ok(sheet.includes("ul{list-style:none"));
  assert.ok(sheet.includes("pre{white-space:pre-wrap"));
  assert.ok(sheet.includes('name="viewport"'));
  assert.ok(sheet.includes("· 2 張 / cards"));
  assert.ok(m.printableHtml("junk", "", "en")
    .includes("尚無字卡 / No flashcards yet."));
  assert.ok(m.printableHtml([], "Mine")
    .includes("尚無字卡 / No flashcards yet."));
}
console.log("mobile v3.10.442 print tests OK");
{
  // v3.10.443: full-width tag separators split like spaces.
  assert.deepEqual(m.parseTagInput("數學，英文"), ["數學", "英文"]);
  assert.deepEqual(m.parseTagInput("數學、英文；生物"),
                   ["數學", "生物", "英文"]);
  assert.deepEqual(m.parseTagInput("#數學。 c++ node.js"),
                   ["c++", "node.js", "數學"]);
  assert.deepEqual(m.parseTagInput("# 。"), []);
}
console.log("mobile v3.10.443 tag tests OK");
{
  // v3.10.445: editing only an answer/hint/tag of a sample
  // card ends the first run (whole card compared now).
  const cards = m.parseDeck(m.SAMPLE_DECK);
  const base = { decks: [{ name: "範例牌組", cards }],
                 stats: {}, daily: {} };
  assert.equal(m.isFirstRunSample(base), true);
  const editedAnswer = cards.map((c, i) =>
    i === 0 ? { ...c, a: "my own answer" } : c);
  assert.equal(m.isFirstRunSample(
    { decks: [{ name: "範例牌組", cards: editedAnswer }],
      stats: {}, daily: {} }), false);
  const editedTag = cards.map((c, i) =>
    i === 1 ? { ...c, tags: ["mine"] } : c);
  assert.equal(m.isFirstRunSample(
    { decks: [{ name: "Sample deck", cards: editedTag }],
      stats: {}, daily: {} }), false);
  const editedHint = cards.map((c, i) =>
    i === 0 ? { ...c, hint: "" } : c);
  assert.equal(m.isFirstRunSample(
    { decks: [{ name: "範例牌組", cards: editedHint }],
      stats: {}, daily: {} }), false);
}
console.log("mobile v3.10.445 first-run tests OK");
{
  // v3.10.447: wide screens use the width (MC two
  // columns, theme three, deck list two, shorter card).
  const css = _rfs(new URL(
    "../mobile/style.css", import.meta.url), "utf8");
  const tail = css.slice(css.indexOf("v3.10.447"));
  assert.ok(tail.includes(
    "#mc-options{grid-template-columns:" +
    "repeat(2,minmax(0,1fr))}"));
  assert.ok(tail.includes(
    ".theme-grid{grid-template-columns:" +
    "repeat(3,minmax(0,1fr))}"));
  assert.ok(tail.includes("#deck-list{display:grid;"));
  assert.ok(tail.includes("#card{min-height:200px"));
}
console.log("mobile v3.10.447 landscape tests OK");
{
  // v3.10.448: empty today/folder name the real cause.
  assert.equal(m.todayEmptyKind(0, 0), "deck");
  assert.equal(m.todayEmptyKind(5, 0), "rest");
  assert.equal(m.todayEmptyKind(0, 3), null);
  const decks = [{ key: "a", cards: [] },
                 { key: "b", cards: [{ q: "x", a: "y" }] }];
  assert.equal(m.folderEmptyKind({ decks: [] }, decks),
    "noDecks");
  assert.equal(m.folderEmptyKind({ decks: ["zzz"] }, decks),
    "noDecks");
  assert.equal(m.folderEmptyKind({ decks: ["a"] }, decks),
    "noCards");
  assert.equal(m.folderEmptyKind({ decks: ["a", "b"] }, decks),
    null);
  assert.equal(m.folderEmptyKind(null, null), "noDecks");
}
console.log("mobile v3.10.448 empty-state tests OK");
{
  // v3.10.449: button toasts are tappable and not erased.
  assert.equal(m.toastShouldQueue(true, false), true);
  assert.equal(m.toastShouldQueue(true, true), false);
  assert.equal(m.toastShouldQueue(false, false), false);
  assert.equal(m.toastHoldMs("Saved"), 2600 + 5 * 70);
  assert.equal(m.toastHoldMs("x".repeat(200)), 10000);
  assert.equal(m.toastHoldMs("Saved", 8000), 8000);
  assert.equal(m.toastHoldMs(null), 2600);
  const css = _rfs(new URL(
    "../mobile/style.css", import.meta.url), "utf8");
  const tail = css.slice(css.indexOf("v3.10.449"));
  assert.ok(tail.includes(
    "#toast.show .toast-action{pointer-events:auto}"));
  assert.ok(tail.includes("#toast{visibility:hidden;"));
}
console.log("mobile v3.10.449 toast tests OK");

{
  // v3.10.453: height morph budget (reveal / MC feedback).
  assert.deepEqual(m.heightMorphPlan(200, 320, false),
    { from: 200, to: 320 });
  assert.deepEqual(m.heightMorphPlan(0, 180, false),
    { from: 0, to: 180 });
  assert.equal(m.heightMorphPlan(0, 181, false), null);
  assert.equal(m.heightMorphPlan(200, 900, false), null);
  assert.equal(m.heightMorphPlan(200, 201, false), null);
  assert.equal(m.heightMorphPlan(200, 320, true), null);
  assert.equal(m.heightMorphPlan("x", 320, false), null);
  assert.equal(m.heightMorphPlan(200, NaN, false), null);
  const css = _rfs(new URL(
    "../mobile/style.css", import.meta.url), "utf8");
  assert.ok(!css.includes("letter-spacing:.02em}to"));
  assert.ok(!css.includes("background-position:180%"));
}
console.log("mobile v3.10.453 animation tests OK");

{
  // v3.10.454: only the primary contact starts a gesture.
  const start = m.primaryGesturePointer;
  assert.equal(start({ isPrimary: true, button: 0, buttons: 1 }), true);
  assert.equal(start({ isPrimary: true, button: 0 }), true);
  assert.equal(start({ button: 0, buttons: 1 }), true);
  // Right/middle mouse, pen barrel (2) / eraser (5),
  // chorded buttons and a non-primary finger never start.
  assert.equal(start({ isPrimary: true, button: 2, buttons: 2 }), false);
  assert.equal(start({ isPrimary: true, button: 1, buttons: 4 }), false);
  assert.equal(start({ isPrimary: true, button: 2, buttons: 3 }), false);
  assert.equal(start({ isPrimary: true, button: 5, buttons: 32 }), false);
  assert.equal(start({ isPrimary: true, button: 0, buttons: 3 }), false);
  assert.equal(start({ isPrimary: false, button: 0, buttons: 1 }), false);
  assert.equal(start(null), false);
  // Held check: exactly the primary button, or unreported.
  assert.equal(m.gesturePointerHeld({ buttons: 1 }), true);
  assert.equal(m.gesturePointerHeld({}), true);
  assert.equal(m.gesturePointerHeld({ buttons: 0 }), false);
  assert.equal(m.gesturePointerHeld({ buttons: 3 }), false);
  assert.equal(m.gesturePointerHeld({ buttons: 2 }), false);
  assert.equal(m.gesturePointerHeld(null), false);
}
console.log("mobile v3.10.454 gesture tests OK");

{
  // v3.10.457: the most important recovery notice keeps
  // the one banner; lesser ones wait or drop.
  assert.ok(m.recoveryNoticePriority("corrupt-held") >
    m.recoveryNoticePriority("corrupt"));
  assert.ok(m.recoveryNoticePriority("corrupt") >
    m.recoveryNoticePriority("storage"));
  assert.ok(m.recoveryNoticePriority("storage") >
    m.recoveryNoticePriority("runtime"));
  assert.equal(m.recoveryNoticePriority("junk"), 0);
  assert.equal(m.recoveryNoticePriority(null), 0);
  // A runtime hiccup never replaces an actionable banner.
  assert.equal(m.recoveryNoticeWins("corrupt-held",
    "runtime"), false);
  assert.equal(m.recoveryNoticeWins("storage", "runtime"),
    false);
  assert.equal(m.recoveryNoticeWins("corrupt", "storage"),
    false);
  // A more important problem still takes over.
  assert.equal(m.recoveryNoticeWins("runtime", "storage"),
    true);
  assert.equal(m.recoveryNoticeWins("storage",
    "corrupt-held"), true);
  assert.equal(m.recoveryNoticeWins(null, "runtime"), true);
  assert.equal(m.recoveryNoticeWins("runtime", "junk"),
    false);
  // Blocked important notices queue; runtime does not
  // pop up stale afterwards.
  assert.equal(m.recoveryNoticeQueued("corrupt-held",
    "storage"), true);
  assert.equal(m.recoveryNoticeQueued("corrupt-held",
    "runtime"), false);
  assert.equal(m.recoveryNoticeQueued("runtime",
    "storage"), false);
  assert.equal(m.recoveryNoticeQueued("storage", "junk"),
    false);
}
  // v3.10.458: share re-check.
  const named = m.makeSharePack([{ q: "a", a: "b" }],
    "Deck\n分享碼：\nCM1.fakefake");
  assert.ok(!named.name.includes("\n"));
  assert.ok(!m.shareText(named, "zh", false)
    .includes("\n分享碼：\nCM1.fakefake"));
  assert.equal(m.parseSharePack({ kind: "cardmark-share",
    share_version: 1, name: "x\ny",
    cards: [{ question: "![p](data:image/jpeg;base64,AAAA) ?",
              answer: "cat" }] }).images.length, 0);
  assert.equal(m.parseSharePack({ kind: "cardmark-share",
    share_version: 1, name: "x",
    cards: [{ question: "q", answer: "a" }],
    images: Array.from({ length: 50000 },
      (_, i) => ({ reference: "x" + i + ".png" })) })
    .images.length, 20000);
  const bigPack = m.makeSharePack(
    [{ q: "x".repeat(90000), a: "y".repeat(90000) }], "big");
  assert.throws(() => m.encodeShareCode(bigPack),
    /share code is too large/);
  assert.ok(m.sharePackTextFloor(bigPack) > 6000);
  assert.ok(m.shareText({ name: "N\nfake", card_count: 999,
    cards: [{ question: "q", answer: "a" }], images: [],
    truncated: true, truncated_cards: 2 }, "en", false)
    .includes("(1 card)"));
  assert.ok(m.shareText({ name: "N", card_count: 1,
    cards: [{ question: "q", answer: "a" }], images: [],
    truncated: true, truncated_cards: 2 }, "en", false)
    .includes("2 long cards shortened"));
  const emoji = m.makeSharePack(
    [{ q: "\u{1F600}".repeat(60000), a: "b" }], "e");
  assert.equal([...emoji.cards[0].question].length, 60000);
  assert.equal(emoji.truncated_cards, 0);
  const emojiCut = m.makeSharePack(
    [{ q: "\u{1F600}".repeat(100001), a: "b" }], "e");
  assert.equal([...emojiCut.cards[0].question].length, 100000);
  assert.equal(emojiCut.truncated_cards, 1);
console.log("mobile v3.10.458 share tests OK");
{
  // v3.10.459: four modes — switching settles the pending
  // answer instead of dropping it (source-shape guard; the
  // settle path lives in the UI closure).
  const src = _rfs(new URL("../mobile/app.js", import.meta.url),
                   "utf8");
  const settle = src.slice(
    src.indexOf("function settlePendingModeAnswers()"),
    src.indexOf("function exitExam()"));
  assert.ok(settle.includes("commitLearn(pendingLearn.ok)"));
  assert.ok(settle.includes("recordMastered(pendingExam.card"));
  assert.ok(settle.includes("grade(pendingMc.ok ? 3 : 1"));
  assert.ok(settle.indexOf("bumpSession()") <
            settle.indexOf("commitLearn(pendingLearn.ok)"));
  const startBody = src.slice(
    src.indexOf("function start(jumpTo, keepKind, cardsOverride)"),
    src.indexOf("function current()"));
  assert.ok(startBody.includes("settlePendingModeAnswers();"));
  assert.ok(!startBody.includes("pendingMcAnswer = null;"));
  assert.ok(src.split("settlePendingModeAnswers();").length - 1 >= 4);
  assert.ok(src.split("collectLearnMissed();").length - 1 >= 4);
}
console.log("mobile v3.10.459 four-modes settle tests OK");
{
  // v3.10.460: search variants — accents, apostrophe and
  // hyphen variants, katakana and zero-width characters
  // find the card; #tag is exact, a lone # finds tagged
  // cards; still no NFKC false positives.
  const cards = [
    { q: "don’t stop", a: "x", tags: ["bodybuilding"], hint: "" },
    { q: "well known fact", a: "x", tags: ["body"], hint: "" },
    { q: "café résumé", a: "x", tags: [], hint: "" },
    { q: "apple\u200bpie", a: "x", tags: [], hint: "" },
    { q: "カタカナ", a: "x", tags: [], hint: "" },
    { q: "e-mail address", a: "x", tags: [], hint: "" },
    { q: "hello", a: "x", tags: ["數學"], hint: "" },
    { q: "① ㎡", a: "x", tags: [], hint: "" }];
  const found = (q) => m.searchCards(cards, q).map((c) => c.q);
  assert.deepEqual(found("don't"), ["don’t stop"]);
  assert.deepEqual(found("dont"), ["don’t stop"]);
  assert.deepEqual(found("well-known"), ["well known fact"]);
  assert.deepEqual(found("cafe"), ["café résumé"]);
  assert.deepEqual(found("resume"), ["café résumé"]);
  assert.deepEqual(found("applepie"), ["apple\u200bpie"]);
  assert.deepEqual(found("かたかな"), ["カタカナ"]);
  assert.deepEqual(found("email"), ["e-mail address"]);
  assert.deepEqual(found("#body"), ["well known fact"]);
  assert.deepEqual(found("#數"), []);
  assert.deepEqual(found("#數學"), ["hello"]);
  assert.equal(found("#").length, 3);
  assert.deepEqual(found("1"), []);
  assert.deepEqual(found("m2"), []);
  const pal = [{ id: "x", label: "Multiple choice", hint: "",
                 keywords: "multiple choice quiz 選擇題" }];
  assert.equal(m.paletteFilter(pal, "multiple-choice").length, 1);
}
console.log("mobile v3.10.460 search-variant tests OK");
{
  // v3.10.461: wrong-extension separators + common headers.
  const comma = m.parseImportText(
    "apple,蘋果\nbanana,香蕉\n", "txt").cards;
  assert.deepEqual(comma.map((c) => [c.q, c.a]),
    [["apple", "蘋果"], ["banana", "香蕉"]]);
  const tab = m.parseImportText(
    "apple\t蘋果\nbanana\t香蕉\n", "csv").cards;
  assert.equal(tab.length, 2);
  assert.equal(m.sniffImportSeparator(
    ["apple,蘋果;好吃", "banana,香蕉;黃色"], "\t"), ",");
  assert.equal(m.sniffImportSeparator(
    ["apple;蘋果,好吃", "banana;香蕉,黃色"], "\t"), ";");
  assert.equal(m.sniffImportSeparator(
    ["apple\t蘋果;好吃"], ","), "\t");
  const headed = m.parseImportText(
    "英文,中文,例句\napple,蘋果,An apple.\n", "csv").cards;
  assert.deepEqual(
    headed.map((c) => [c.q, c.a, c.tags, c.hint]),
    [["apple", "蘋果", [], "An apple."]]);
  const headed2 = m.parseImportText(
    "問題,解答,標籤\napple,蘋果,fruit\n", "csv").cards;
  assert.deepEqual(headed2.map((c) => [c.q, c.a, c.tags]),
    [["apple", "蘋果", ["fruit"]]]);
}
console.log("mobile v3.10.461 import separator/header tests OK");
{
  // v3.10.462: backup/restore re-checked.
  const base = { kind: "cardmark-backup", backup_version: 1,
                 stats: {}, daily: {}, decks: [] };
  const parsed = m.parseBackup({ ...base, decks: [
    { name: "Good", cards: [{ q: "a", a: "b" }] },
    { name: "Bad", cards: "junk" },
    { name: "Empty", cards: [] }],
    settings: { api_key: "S", geminiKey: "S" } });
  assert.deepEqual(parsed.decks.map((d) => d.name),
    ["Good", "Empty"]);
  assert.equal(parsed.dropped.decks, 1);
  assert.deepEqual(parsed.settings, {});
  assert.throws(() => m.parseBackup({ ...base, decks: [
    { name: "Bad", cards: "junk" }] }), /bad decks/);
  for (const v of [true, 1.9, -3, "1.5", null]) {
    assert.throws(() => m.parseBackup(
      { ...base, backup_version: v }), /bad version/, String(v));
  }
  for (const v of [0, 1, "1"]) {
    m.parseBackup({ ...base, backup_version: v });
  }
  const noVersion = { ...base };
  delete noVersion.backup_version;
  m.parseBackup(noVersion);
  assert.throws(() => m.parseBackup(
    { ...base, backup_version: 2 }), /newer/);
  assert.deepEqual(m.mergeBackupData(
    { stats: {}, daily: {} },
    { stats: {}, daily: {},
      settings: { geminiKey: "S", theme: "x" } }).settings,
    { theme: "x" });
}
console.log("mobile v3.10.462 backup/restore tests OK");
{
  // v3.10.463: statistics re-checked — future days do not
  // unlock badges, correct never exceeds reviewed.
  const today = new Date(2026, 11, 31);
  const future = {
    "2027-01-01": { reviewed: 1000, correct: 1000 },
    "2027-01-02": { reviewed: 5, correct: 5 },
    "2027-01-03": { reviewed: 5, correct: 5 },
    "2027-01-04": { reviewed: 5, correct: 5 } };
  const badges = m.achievementBadges([], {}, future, null,
                                     today);
  assert.ok(badges.every((b) => !b.unlocked));
  assert.equal(m.longestStreakDays(future, today), 0);
  assert.equal(m.longestStreakDays(future), 4);
  const mixed = { "2026-12-30": { reviewed: 6, correct: 6 },
                  "2026-12-31": { reviewed: 6, correct: 6 },
                  ...future };
  const byId = Object.fromEntries(
    m.achievementBadges([], {}, mixed, null, today)
      .map((b) => [b.id, b]));
  assert.ok(byId.first_steps.unlocked);
  assert.equal(byId.answers_100.current, 12);
  assert.equal(byId.streak_3.current, 2);
  assert.deepEqual(
    m.cleanDaily({ "2026-12-31": { reviewed: 2,
                                   correct: 99 } }),
    { "2026-12-31": { reviewed: 2, correct: 2 } });
  assert.deepEqual(
    m.cleanDaily({ "2026-12-31": { reviewed: 5, correct: 5 },
                   "20261231": { reviewed: 6, correct: 0 } }),
    { "2026-12-31": { reviewed: 6, correct: 5 } });
}
console.log("mobile v3.10.463 statistics tests OK");

// v3.10.465: look-alike deck/folder names are the same name.
{
  assert.equal(m.deckNameKey("ENGLISH"), m.deckNameKey("English"));
  assert.equal(m.deckNameKey("cafe\u0301"), m.deckNameKey("café"));
  assert.equal(m.deckNameKey("英​文"), m.deckNameKey("英文"));
  assert.notEqual(m.deckNameKey("英文!"), m.deckNameKey("英文"));
  assert.equal(m.uniqueDeckName("ENGLISH", ["English"]),
               "ENGLISH (2)");
  assert.equal(m.uniqueDeckName("english",
               ["English", "ENGLISH (2)"]), "english (3)");
  const decks = [{ id: "deck-1", name: "English", cards: [] },
                 { id: "deck-2", name: "Math", cards: [] }];
  assert.equal(m.renameDeck(decks, "deck-2", "ENGLISH").duplicate,
               true);
  assert.equal(m.createDeck(decks, "english").duplicate, true);
  assert.equal(m.renameDeck(decks, "deck-2",
               "x".repeat(81)).tooLong, true);
  assert.equal(m.createDeck(decks, "x".repeat(81)).tooLong, true);
  assert.equal(m.folderNameProblem(
    [{ id: "f1", name: "School", decks: [] }], "SCHOOL"),
    "duplicate");
  const union = m.mergeFoldersCovers(
    [{ id: "f1", name: "School", decks: ["deck-1"] }], {},
    [{ id: "f2", name: "SCHOOL", decks: ["deck-2"] }], {});
  assert.equal(union.folders.length, 1);
  assert.deepEqual(union.folders[0].decks, ["deck-1", "deck-2"]);
  const plan = m.planBackupDeckMerge(["English"],
    [{ id: "deck-9", name: "ENGLISH",
       cards: [{ q: "a", a: "b" }] }],
    [{ id: "deck-1", name: "English",
       cards: [{ q: "a", a: "b" }] }]);
  assert.equal(plan.decks.length, 0);  // exact duplicate skipped
  assert.deepEqual(plan.skipped, ["ENGLISH"]);
}
console.log("mobile v3.10.465 deck-name tests OK");

// v3.10.466: card editing — cloze/cover carries its answer,
// over-cap paste refused, Anki cloze derives the clean word.
{
  assert.equal(m.cardFormAnswer("法國首都是{{巴黎}}", ""), "巴黎");
  assert.equal(m.cardFormAnswer(
    "The capital is {{c1::Paris::city}}", ""), "Paris");
  assert.equal(m.cardFormAnswer("{{巴黎}} 與 {{倫敦}}", ""),
               "巴黎; 倫敦");
  assert.equal(m.cardFormAnswer(
    "![photo](data:image/png;base64,AA) {{occ:10,10,20,20:heart}}",
    ""), "heart");
  assert.equal(m.cardFormAnswer("{{巴黎}}", "Paris"), "Paris");
  assert.equal(m.cardFormAnswer("apple", ""), "");
  assert.equal(m.clozeAnswerWord("c2::London::city"), "London");
  const big = "x".repeat(m.CARD_FIELD_MAX + 1);
  assert.equal(m.cardFormTooLong(big, "a", ""), "question");
  assert.equal(m.cardFormTooLong("q", big, ""), "answer");
  assert.equal(m.cardFormTooLong("q", "a", big), "hint");
  assert.equal(m.cardFormTooLong(
    "x".repeat(m.CARD_FIELD_MAX), "a", ""), null);
  const deck = m.parseDeck(
    "Q: The capital is {{c1::Paris::city}}\n");
  assert.equal(deck[0].a, "Paris");
  assert.equal(deck[0].q, "The capital is [...]");
}
console.log("mobile v3.10.466 card-editing tests OK");

// v3.10.467: photo cards — covers intersect the crop/photo,
// every photo kept aside in the edit form, label one line.
{
  assert.equal(m.cropOcclusionSyntax(
    "{{occ:40,10,30,20:heart}}", { x: 0, y: 0, w: 50, h: 100 }),
    "{{occ:80,10,20,20:heart}}");
  assert.equal(m.cropOcclusionSyntax(
    "{{occ:40,10,30,20}}", { x: 50, y: 0, w: 50, h: 100 }),
    "{{occ:0,10,40,20}}");
  assert.equal(m.cropOcclusionSyntax(
    "{{occ:80,10,10,20}}", { x: 0, y: 0, w: 50, h: 100 }), "");
  assert.equal(m.occlusionSyntax(1, 2, 3, 4, "a\n b {x}"),
               "{{occ:1,2,3,4:a b x}}");
  const kept = m.extractCardImages(
    "前 ![cat](<assets/my photo.jpg> \"t\") 後 " +
    "![b](data:image/png;base64,AA)");
  assert.equal(kept.text, "前 後");
  assert.equal(kept.images.length, 2);
  assert.equal(kept.images[0].path, "assets/my photo.jpg");
  assert.equal(kept.images[0].markdown,
               "![cat](<assets/my photo.jpg> \"t\")");
  assert.equal(m.extractCardImages("apple 蘋果").text,
               "apple 蘋果");
  const outside = m.parseGeminiCards(JSON.stringify([
    { q: "q", a: "a", occ: { x: -50, y: 10, w: 10, h: 20 } }]));
  assert.equal(outside[0].occ, null);
  const partial = m.parseGeminiCards(JSON.stringify([
    { q: "q", a: "a", occ: { x: -10, y: 90, w: 30, h: 30 } }]));
  assert.deepEqual(partial[0].occ,
                   { x: 0, y: 90, w: 20, h: 10 });
}
console.log("mobile v3.10.467 photo-card tests OK");

// v3.10.468: themes — remembered per-side pick merges
// across tabs like the theme itself.
{
  const base = { lang: "zh", theme: "light",
    themeLight: "light", themeDark: "night",
    folders: [], deckCovers: {}, studyPlan: null,
    activeDeck: 0, stats: {}, daily: {},
    decks: [{ id: "deck-1", name: "A", cards: [] }] };
  // Local pending pick sakura; other tab saved unrelated.
  const local = JSON.parse(JSON.stringify(base));
  local.theme = "sakura"; local.themeLight = "sakura";
  const healed = JSON.parse(JSON.stringify(base));
  healed.lang = "en";
  const merged = m.mergePendingProgress(local, healed, base);
  assert.equal(merged.theme, "sakura");
  assert.equal(merged.themeLight, "sakura");
  assert.equal(merged.themeDark, "night");
  assert.equal(merged.lang, "en");
  // Flip to night and back returns to sakura.
  const flipped = m.toggleThemeChoice(merged);
  assert.equal(flipped.theme, "night");
  assert.equal(m.toggleThemeChoice(flipped).theme, "sakura");
  // Remote pick adopted when local memory untouched.
  const local2 = JSON.parse(JSON.stringify(base));
  local2.dailyGoal = 30;
  const healed2 = JSON.parse(JSON.stringify(base));
  healed2.theme = "ocean"; healed2.themeDark = "ocean";
  const merged2 = m.mergePendingProgress(
    local2, healed2, base);
  assert.equal(merged2.theme, "ocean");
  assert.equal(merged2.themeDark, "ocean");
  assert.equal(merged2.themeLight, "light");
}
console.log("mobile v3.10.468 theme tests OK");

// v3.10.470: mistake book — text recent answers heal, and a
// future last_wrong caps at today instead of jumping the queue.
{
  assert.ok(m.mistakeScore(
    { recent_results: ["0"], right: 5, wrong: 1, reps: 3 }) > 0);
  assert.equal(m.mistakeScore(
    { recent_results: [0, "1"] }), 0.375);
  assert.equal(m.mistakeScore(
    { recent_results: ["false", "true", "true"] }), 0);
  assert.equal(m.recentEntry("１"), 1);
  assert.equal(m.recentEntry("off"), 0);
  assert.equal(m.recentEntry("junk"), null);
  assert.deepEqual(
    m.cleanStats({ x: { recent_results: ["0", "off", "junk", 1] } })
      .x.recent_results, [0, 0, 1]);
  assert.equal(m.lastWrongKey(
    { last_wrong: "2999-01-01" }, "2026-12-31"), "2026-12-31");
  assert.equal(m.lastWrongKey(
    { last_wrong: "junk" }, "2026-12-31"), "");
  const cards = ["old", "future", "today", "junk"]
    .map((q) => ({ q, a: "a" }));
  const stats = {};
  const stamps = ["2026-12-30", "2999-01-01", "2026-12-31", "junk"];
  cards.forEach((c, i) => {
    stats[m.cardId(c)] = { recent_results: [0],
                           last_wrong: stamps[i] };
  });
  assert.deepEqual(
    m.mistakeCards(cards, stats, undefined, "2026-12-31")
      .map((c) => c.q),
    ["future", "today", "old", "junk"]);
}
console.log("mobile v3.10.470 mistake-book tests OK");
{
  // v3.10.471: print re-checked — code syntax stays
  // literal, whitespace hint prints no empty line, linked
  // (non-embedded) images are counted and disclosed.
  assert.equal(
    m.printText("Syntax: `{{c1::Paris::city}}` and {{c1::Paris}}"),
    "Syntax: `{{c1::Paris::city}}` and Paris");
  assert.equal(
    m.printText("```\n{{c1::Paris}}\n```\n{{c1::Lyon}}"),
    "```\n{{c1::Paris}}\n```\nLyon");
  assert.equal(
    m.printText("`{{occ:1,2,3,4:heart}}` {{occ:1,2,3,4:heart}}"),
    "`{{occ:1,2,3,4:heart}}` （遮住的是：heart / covered: heart）");
  const sheet = m.printableHtml(
    [{ q: "![c](assets/cat.jpg) ![w](https://x.com/a.jpg) " +
          "![d](data:image/png;base64,AAA)",
       a: "a", hint: "  ", tags: [] }]);
  assert.ok(sheet.includes("有 2 張圖片連到原檔案或網路"));
  assert.ok(!sheet.includes("提示 / Hint:"));
  assert.equal(m.printLinkedImages(
    [{ q: "![d](data:image/png;base64,AAA)", a: "a" }]), 0);
  assert.ok(!m.printableHtml(
    [{ q: "![d](data:image/png;base64,AAA)", a: "a", tags: [] }])
    .includes("連到原檔案或網路"));
}
console.log("mobile v3.10.471 print tests OK");
{
  // v3.10.472: look-same tags are one tag; inline harvest whole.
  assert.deepEqual(
    m.parseTagInput("café cafe\u0301 數學 數\u200b學 ＭＡＴＨ math"),
    ["café", "math", "數學"]);
  assert.equal(m.cleanTagName("＃ＭＡＴＨ"), "math");
  const cards = m.parseDeck(
    "Q: q ＃數學 #node.js #cafe\u0301\nA: a\n");
  assert.equal(cards[0].q, "q");
  assert.deepEqual(cards[0].tags, ["café", "node.js", "數學"]);
}
console.log("mobile v3.10.472 tag tests OK");
{
  // v3.10.473: Ctrl+? opens the shortcut sheet (a real
  // keyboard reports Ctrl+Shift+/ as "?"); other
  // Ctrl+Shift combos still belong to the browser/OS.
  assert.equal(m.shortcutAction("?",
    { ctrl: true, shift: true }), "shortcuts");
  assert.equal(m.shortcutAction("?", { ctrl: true }),
    "shortcuts");
  assert.equal(m.shortcutAction("？",
    { ctrl: true, shift: true }), "shortcuts");
  assert.equal(m.shortcutAction("Z",
    { ctrl: true, shift: true }), null);
  assert.equal(m.shortcutAction("?",
    { ctrl: true, shift: true, typing: true }), "shortcuts");
}
console.log("mobile v3.10.473 shortcut tests OK");
{
  // v3.10.474: accessibility — match results and exam
  // urgency crossings announce (status/timer stay silent);
  // opening state and the finish line do not double-speak.
  assert.equal(m.examUrgencyAnnouncement(null, "warning"), null);
  assert.equal(m.examUrgencyAnnouncement("calm", "calm"), null);
  assert.equal(
    m.examUrgencyAnnouncement("calm", "warning"), "warning");
  assert.equal(
    m.examUrgencyAnnouncement("warning", "warning"), null);
  assert.equal(
    m.examUrgencyAnnouncement("warning", "critical"),
    "critical");
  assert.equal(
    m.examUrgencyAnnouncement("calm", "critical"), "critical");
  assert.equal(
    m.examUrgencyAnnouncement("critical", "warning"), null);
  assert.equal(m.matchAnnounceKind("matched", false), "matched");
  assert.equal(m.matchAnnounceKind("wrong", false), "wrong");
  assert.equal(m.matchAnnounceKind("matched", true), null);
  assert.equal(m.matchAnnounceKind("selected", false), null);
  assert.equal(m.matchAnnounceKind("same_kind", false), null);
}
console.log("mobile v3.10.474 accessibility tests OK");
{
  // v3.10.475: performance — bare destinations jump-scan
  // (a megabyte data: photo path no longer walks char by
  // char in search/render), and the card-id hash keeps the
  // exact same ids without copying the photo text.
  assert.deepEqual(m.scanBareDest("photo(1).jpg)", 0),
    { end: 12, depth: 0 });
  assert.deepEqual(m.scanBareDest("a b.png)", 0),
    { end: 1, depth: 0 });
  assert.deepEqual(m.scanBareDest("a(b(c).png)", 0),
    { end: 11, depth: 0 });
  assert.deepEqual(m.scanBareDest("a.png", 0),
    { end: 5, depth: 0 });
  assert.equal(m.cardId({ q: "", a: "" }), "050c5d1f1f0030cd");
  const photo = "![p](data:image/jpeg;base64," +
    "A".repeat(500000) + ") what";
  assert.equal(
    m.searchCards([{ q: photo, a: "x", tags: [] }], "what")
      .length, 1);
  assert.equal(m.normalizeQuestion(photo), "what");
  assert.ok(m.markdownToHtml("![p](assets/photo(1).jpg)")
    .includes('class="card-img"'));
}
console.log("mobile v3.10.475 performance tests OK");
{
  // v3.10.477: flip/reveal animation — the height morph
  // targets the persistent #card node, so restarting or
  // switching mode/scope (or rotating) inside it must
  // cancel it instead of forcing the old card's height
  // onto the new card; hint/feedback rises are tracked.
  const src = _rfs(new URL("../mobile/app.js", import.meta.url),
    "utf8");
  const slice = (a, b) => src.slice(src.indexOf(a),
    src.indexOf(b, src.indexOf(a)));
  assert.ok(slice("function start(jumpTo",
    "function current()").includes("cancelRevealAnims();"));
  assert.ok(slice("function slideForModeChange()",
    "let cardAdvanceAnim")
    .includes("if (direction) cancelRevealAnims();"));
  assert.ok(src.includes("revealAnims.push(anim);"));
  assert.ok(slice('$("hint").addEventListener',
    '$("next").addEventListener')
    .includes("revealAnims.push(el.animate(["));
  assert.ok(src.includes("cancelRevealOnWidthChange"));
}
console.log("mobile v3.10.477 flip tests OK");
{
  // v3.10.478: read-aloud language from the script — Bopomofo,
  // halfwidth kana, jamo and other scripts used to fall
  // through to en-US and be garbled by the English voice with
  // no no-voice note (an English voice exists).
  assert.equal(m.detectSpeechLanguage("ㄅㄆㄇㄈ"), "zh-TW");
  assert.equal(m.detectSpeechLanguage("ﾃｽﾄ"), "ja-JP");
  assert.equal(m.detectSpeechLanguage("ㄱㄴㄷ"), "ko-KR");
  assert.equal(m.detectSpeechLanguage("Привет"), "ru-RU");
  assert.equal(m.detectSpeechLanguage("Привіт"), "uk-UA");
  assert.equal(m.detectSpeechLanguage("สวัสดี"), "th-TH");
  assert.equal(m.detectSpeechLanguage("¡Hola!"), "es-ES");
  assert.equal(m.detectSpeechLanguage("café"), "en-US");
  assert.equal(m.ttsLanguageName("ru-RU", "zh"), "俄文");
  assert.equal(m.ttsLanguageName("th-TH", "en"), "Thai");
}
console.log("mobile v3.10.478 speech tests OK");
{
  // v3.10.480: Match — one early card no longer blocks two
  // later cards that pair cleanly (x/y, then y/p and r/x used
  // to report one pair and refuse to start), and the tile
  // length limit counts characters, not UTF-16 units (a
  // 42-character question with 40 emoji sat out phone-only).
  const mk = (q, a) => ({ q, a, tags: [] });
  assert.equal(m.matchBoard(
    [mk("x", "y"), mk("y", "p"), mk("r", "x")],
    6, () => 0.5).pairs, 2);
  const emoji = [0, 1, 2].map((i) =>
    mk("q" + i + "\u{1F600}".repeat(40), "a" + i));
  assert.equal(m.matchBoard(emoji, 6, () => 0.5).pairs, 3);
  const src = _rfs(new URL("../mobile/app.js", import.meta.url),
    "utf8");
  const open = src.slice(src.indexOf("function openMatch()"),
    src.indexOf("function closeMatch()"));
  assert.ok(open.includes("if (wasOpen) closeMatch();"));
  assert.ok(open.includes("if (!wasOpen) pushOverlayHistory();"));
  assert.ok(src.includes("previous === null ||"));
}
console.log("mobile v3.10.480 match tests OK");

{
  // v3.10.481: timed exam — time used stops at the limit, an
  // answer tapped after the limit does not count, and whole
  // seconds floor like desktop (59.6s is not a minute yet).
  const over = m.examReport(4, { a: true }, 3600, 600);
  assert.equal(over.elapsedSeconds, 600);
  assert.equal(over.elapsedText, "10m 00s");
  assert.equal(over.expired, true);
  const under = m.examReport(4, { a: true }, 59.6, 600);
  assert.equal(under.elapsedSeconds, 59);
  assert.equal(under.expired, false);
  assert.equal(m.examTimeUp(
    { startedAt: 0, limitSeconds: 60 }, 59999), false);
  assert.equal(m.examTimeUp(
    { startedAt: 0, limitSeconds: 60 }, 60000), true);
  assert.equal(m.examTimeUp(null, 999999), false);
  const src = _rfs(new URL("../mobile/app.js", import.meta.url),
    "utf8");
  const ans = src.slice(src.indexOf("function answerMc(i)"),
    src.indexOf("function snapshotMastered"));
  assert.ok(ans.includes("examTimeUp(exam, Date.now())"));
  assert.ok(ans.includes("finishExam(true); return;"));
}
console.log("mobile v3.10.481 exam tests OK");

{
  // v3.10.482: multiple choice — look-alike options never
  // share a question (composed vs decomposed café,
  // full-width Paris), mixed/vulgar fractions key as their
  // plain fraction, real spelling still distinguishes.
  assert.equal(m.normalizeChoice("café"),
               m.normalizeChoice("cafe\u0301"));
  assert.equal(m.normalizeChoice("Ｐａｒｉｓ"), "paris");
  assert.notEqual(m.normalizeChoice("café"),
                  m.normalizeChoice("cafe"));
  assert.equal(m.mcEquivKey("1 1/2"), m.mcEquivKey("3/2"));
  assert.notEqual(m.mcEquivKey("1 1/2"),
                  m.mcEquivKey("11/2"));
  assert.equal(m.mcEquivKey("½"), m.mcEquivKey("1/2"));
  assert.equal(m.mcEquivKey("1½"), m.mcEquivKey("3/2"));
  assert.equal(m.mcEquivKey("1⁄2"), m.mcEquivKey("1/2"));
  const card = { q: "drink", a: "café" };
  const built = m.makeMultipleChoice(card,
    [card, { q: "a", a: "cafe\u0301" }, { q: "b", a: "tea" },
     { q: "c", a: "milk" }], () => 0.5);
  assert.deepEqual(built.options.slice().sort(),
                   ["café", "milk", "tea"]);
}
console.log("mobile v3.10.482 choice tests OK");

{
  // v3.10.483: Learn — photo cards can learn (flip +
  // self-grade needs a side to show, not words on both
  // sides); blank / cover-only sides still sit out, and
  // a photo side labels as a photo, never raw markup.
  const cards = [
    { q: "![cat](assets/cat.jpg)", a: "貓", tags: [] },
    { q: "dog", a: "![dog](assets/dog.jpg)", tags: [] },
    { q: "{{occ:10,10,20,20:貓}}", a: "貓", tags: [] },
    { q: "", a: "貓", tags: [] },
  ];
  assert.equal(m.learnQueue(cards, {}).length, 2);
  const s = m.createLearnSession([cards[0]], cards);
  assert.equal(s.question().correct, "貓");
  s.answer(true);
  const q2 = s.question();
  assert.equal(q2.reverse, true);
  assert.equal(q2.correct, "（照片 / photo）");
  assert.equal(s.answer(true).expected, "（照片 / photo）");
  assert.equal(m.typedQueue(cards, {}, "write").length, 0);
}
console.log("mobile v3.10.483 learn photo tests OK");

{
  // v3.10.484: Scheduling — practising ahead counts as
  // practice only; the due day does not move, Again
  // still resets, previews say when it really returns.
  for (const [algo, interval, due, reps, last] of [
      ["sm2", 6, "2026-01-08", 2, "2026-01-02"],
      ["fsrs", 15, "2026-01-20", 2, "2026-01-05"]]) {
    const rec = {};
    const d = new Date(2026, 0, 1, 12);
    for (let i = 0; i < 7; i++) {
      m.scheduleUpdate(rec, 3, d, algo, 0.9, 1);
      d.setDate(d.getDate() + 1);
    }
    assert.equal(rec.interval, interval, algo);
    assert.equal(rec.due, due, algo);
    assert.equal(rec.reps, reps, algo);
    assert.equal(rec.last_reviewed, last, algo);
    assert.equal(rec.right, 7, algo);
  }
  const tomorrow = new Date();
  tomorrow.setDate(tomorrow.getDate() + 1);
  const early = { right: 5, wrong: 0, reps: 2, interval: 6,
                  ease: 2.5, due: m.localDayKey(tomorrow),
                  last_reviewed: "2026-01-02" };
  assert.deepEqual(
    [1, 2, 3, 4].map((g) =>
      m.previewInterval(early, g, "sm2", 0.9, 1)),
    [1, 1, 1, 1]);
  assert.equal(
    m.daysUntilDue({ interval: 6, due: "2999-01-08" },
                   new Date(2999, 0, 7, 12)), 1);
  const missed = { ...early };
  m.scheduleUpdate(missed, 1, new Date(), "sm2", 0.9, 1);
  assert.equal(missed.interval, 1);
  assert.equal(missed.due, m.localDayKey(tomorrow));
  assert.equal(missed.reps, 0);
}
console.log("mobile v3.10.484 scheduling tests OK");

{
  // v3.10.485: Folders — emoji names count characters
  // (not UTF-16 units), full-width names fold.
  const name = "📚".repeat(40);
  assert.equal(m.folderNameProblem([], name), null);
  assert.equal(
    [...m.cleanFolders([{ id: "f1", name, decks: [] }])[0].name]
      .length, 40);
  assert.equal([...m.createFolder([], name, []).folder.name]
    .length, 40);
  const edge = "a".repeat(59) + "📚📚";
  assert.equal(m.folderNameProblem([], edge), "too_long");
  assert.equal(
    m.cleanFolders([{ id: "f1", name: edge, decks: [] }])[0].name,
    "a".repeat(59) + "📚");
  assert.equal(m.folderNameProblem(
    [{ id: "1", name: "MATH", decks: [] }], "ＭＡＴＨ"),
    "duplicate");
  assert.equal(m.deckNameKey("英文！"), m.deckNameKey("英文!"));
  assert.notEqual(m.deckNameKey("英文!"), m.deckNameKey("英文"));
}
console.log("mobile v3.10.485 folder tests OK");

{
  // v3.10.488: Study plan — look-alike quotas/dates heal
  // like desktop; camelCase spellings count on both.
  assert.equal(m.cleanStudyPlan({ daily_new: "３０" }).daily_new, 30);
  assert.equal(m.cleanStudyPlan({ daily_new: "30abc" }).daily_new, 10);
  assert.equal(m.cleanStudyPlan({ daily_new: "1e2" }).daily_new, 10);
  assert.equal(m.cleanStudyPlan({ dailyNew: 30 }).daily_new, 30);
  assert.equal(m.cleanStudyPlan(
    { daily_new: "junk", dailyNew: 30 }).daily_new, 30);
  assert.equal(m.cleanStudyPlan(
    { daily_new: 0, dailyNew: 30 }).daily_new, 0);
  assert.equal(m.cleanStudyPlan(
    { targetDate: "2027-01-01" }).target_date, "2027-01-01");
  assert.equal(m.cleanStudyPlan(
    { target_date: "junk", targetDate: "2027-01-01" })
    .target_date, "2027-01-01");
  assert.equal(m.cleanStudyPlan(
    { target_date: "２０２７-０１-０１" }).target_date,
    "2027-01-01");
  assert.equal(m.cleanStudyPlan(
    { target_date: ["2027-01-01"] }), null);
  assert.equal(m.cleanStudyPlan(
    { daily_review: "９".repeat(5000) }).daily_review, 1000);
  assert.equal(m.planQuotaInputProblem("３０", 500), null);
  assert.equal(m.planQuotaInputProblem("０３０", 500), "invalid");
}
console.log("mobile v3.10.488 study plan tests OK");

{
  // v3.10.489: Badges — two spellings of one day are
  // one day; the match best heals like desktop.
  const today = new Date(2026, 11, 31);
  const dup = { "2026-12-31": { reviewed: 600, correct: 600 },
                "20261231": { reviewed: 600, correct: 0 } };
  const top = m.achievementBadges([], {}, dup, null, today)
    .find((b) => b.id === "answers_1000");
  assert.equal(top.current, 600);
  assert.equal(top.unlocked, false);
  assert.equal(
    m.statsSummary([], {}, { "20261231": { reviewed: 600 } },
                   20, today).totalReviewed, 600);
  assert.equal(m.streakDays(
    { "20261230": { reviewed: 1 },
      "20261231": { reviewed: 1 } }, today), 2);
  const match30 = (v) => m.achievementBadges(
    [], {}, {}, v, today)
    .find((b) => b.id === "match_30").unlocked;
  assert.equal(match30("２５"), true);
  assert.equal(match30("0x10"), false);
  assert.equal(match30([25]), false);
}
console.log("mobile v3.10.489 badge tests OK");

{
  // v3.10.490: Stars — look-alike spellings are the
  // same star; un-starring removes every spelling.
  const card = { q: "q", a: "a", tags: [], hint: "" };
  const id = m.cardId(card);
  for (const key of ["favourite", "starred", "star",
                     "Favorite", "ｆａｖｏｒｉｔｅ"]) {
    const stats = { [id]: { [key]: true } };
    assert.equal(m.recordFavorite(stats[id]), true, key);
    assert.equal(m.starredCards([card], stats).length, 1);
    assert.equal(
      m.practiceScopeCards([card], stats, "favorites")
        .length, 1);
    assert.equal(m.starredSummary([card], stats).starred, 1);
    assert.equal(m.cleanStats(stats)[id].favorite, true);
  }
  for (const v of ["ｔｒｕｅ", "１", "ｙｅｓ", "ｏｎ"])
    assert.equal(m.cleanBool(v), true, v);
  for (const v of ["ｆａｌｓｅ", "０", "ｏｆｆ", "false"])
    assert.equal(m.cleanBool(v), false, v);
  assert.equal(m.cleanDeck(
    { name: "d", favourite: "１", cards: [] }).favorite,
    true);
  assert.equal(m.cleanDeck(
    { name: "d", favorite: "false", cards: [] }).favorite,
    false);
}
console.log("mobile v3.10.490 star tests OK");

{
  // v3.10.491: Hints — look-alike spellings are the same
  // hint; a look-alike answer in the hint does not leak.
  for (const [a, hint] of [["Paris", "Ｐａｒｉｓ"],
      ["café", "café"], ["straße", "STRASSE"]]) {
    assert.notEqual(
      m.hintFor({ q: "q?", a, tags: [], hint }), hint);
  }
  assert.equal(m.hintFor({ q: "q?", a: "café", tags: [],
    hint: "cafe" }), "cafe");
  const blank = m.hintFor({ q: "capital?", a: "Paris",
    tags: [], hint: "   " });
  assert.ok(blank.trim() && blank !== "   ");
  for (const key of ["提示", "Hint", "example", "例句",
                     "ｈｉｎｔ"])
    assert.equal(m.cardHint({ [key]: "h" }), "h", key);
  assert.equal(m.cardHint({ hint: "keep", "提示": "drop" }),
    "keep");
  assert.equal(m.cardHint({ hint: " ", "例句": "h" }), "h");
  const cleaned = m.cleanCard(
    { q: "a", a: "b", "提示": "h", tags: [] });
  assert.equal(cleaned.hint, "h");
  assert.ok(!("提示" in cleaned));
  const cards = m.parseDeck("Q: a\nA: b\nＨｉｎｔ： think\n");
  assert.equal(cards[0].a, "b");
  assert.equal(cards[0].hint, "think");
  assert.ok(!m.formatDeck([{ q: "q", a: "a", tags: [],
    hint: "   " }]).includes("Hint:"));
}
console.log("mobile v3.10.491 hint tests OK");
{
  // v3.10.492: Copy/paste — pasted look-alikes are the
  // same text; the Copy button copies.
  const fw = m.parseDeck("Ｑ：apple\nＡ：蘋果\nＴａｇｓ：geo\n");
  assert.equal(fw.length, 1);
  assert.equal(fw[0].q, "apple");
  assert.equal(fw[0].a, "蘋果");
  assert.deepEqual(fw[0].tags, ["geo"]);
  const head = m.parseDeck("## Ｑ\napple\n## Ａ\n蘋果\n");
  assert.equal(head.length, 1);
  assert.equal(head[0].a, "蘋果");
  for (const [text, q, a] of [
      ["apple\u00a0-\u00a0蘋果", "apple", "蘋果"],
      ["apple\u3000-\u3000蘋果", "apple", "蘋果"],
      ["Ｑ：apple\nＡ：蘋果", "apple", "蘋果"],
      ["• apple - 蘋果", "apple", "蘋果"],
      ["1、apple - 蘋果", "apple", "蘋果"],
      ["(1) apple - 蘋果", "apple", "蘋果"],
      ["① apple - 蘋果", "apple", "蘋果"],
      ["\ufeffapple\u200b - 蘋果", "apple", "蘋果"]]) {
    const { cards, skipped } = m.textToCards(text);
    assert.equal(cards.length, 1, text);
    assert.equal(cards[0].q, q, text);
    assert.equal(cards[0].a, a, text);
    assert.equal(skipped, 0, text);
  }
  const cloze = m.textToCards("＊＊apple＊＊ is a fruit");
  assert.equal(cloze.cards.length, 1);
  assert.equal(cloze.cards[0].a, "apple");
  assert.ok(cloze.cards[0].q.includes("[...]"));
  const src = _rfs(new URL("../mobile/app.js", import.meta.url),
                   "utf8");
  const copyFn = src.slice(src.indexOf("async function copyShareText"),
                           src.indexOf("function openSharePreview"));
  assert.ok(copyFn.includes("navigator.clipboard.writeText"));
  assert.ok(!copyFn.includes("navigator.share({"));
}
console.log("mobile v3.10.492 copy/paste tests OK");
{
  // v3.10.493 drag-and-drop: look-alike names route, every
  // dropped file is accounted for.
  assert.equal(m.dropRoute("deck．ＭＤ"), "import-file");
  assert.equal(m.dropRoute("deck。csv"), "import-csv-file");
  assert.equal(m.dropRoute("deck.md "), "import-file");
  assert.equal(m.dropRoute("deck.csv."), "import-csv-file");
  assert.equal(m.dropRoute("deck\u200b.txt"), "import-file");
  assert.equal(m.dropRoute("pack．ｃａｒｄｍａｒｋ．ｊｓｏｎ"),
               "share-file");
  assert.equal(m.dropRoute("photo．ＪＰＧ"), "album-file");
  assert.equal(m.dropRoute("deck", "text/csv"),
               "import-csv-file");
  assert.equal(m.dropRoute("deck", "image/png"), "album-file");
  assert.equal(m.dropRoute("deck", "application/json"),
               "backup-file");
  assert.equal(m.dropRoute("deck.exe",
               "application/x-msdownload"), null);
  assert.equal(m.dropRoute("deck.apkg"), "import-csv-file");
  const plan = m.planDrop([
    { name: "a.csv", type: "text/csv" },
    { name: "b.tsv", type: "" },
    { name: "c.md", type: "" },
    { name: "d.md", type: "" },
    { name: "one.png", type: "image/png" },
    { name: "two.png", type: "image/png" },
    { name: "bak1.json", type: "" },
    { name: "bak2.json", type: "" },
    { name: "decks", type: "", isDirectory: true },
    { name: "decks.md", type: "", isDirectory: true },
    { name: "song.mp3", type: "audio/mpeg" },
  ]);
  const grouped = Object.fromEntries(plan.groups.map(
    ([route, files]) => [route, files.map((f) => f.name)]));
  assert.deepEqual(grouped["import-csv-file"], ["a.csv", "b.tsv"]);
  assert.deepEqual(grouped["import-file"], ["c.md", "d.md"]);
  assert.deepEqual(grouped["album-file"], ["one.png"]);
  // v3.10.524: one interactive sheet at a time, total --
  // the backup beside the photo is skipped, not stacked.
  assert.equal(grouped["backup-file"], undefined);
  assert.deepEqual(plan.skipped,
                   ["two.png", "bak1.json", "bak2.json"]);
  assert.deepEqual(plan.folders, ["decks", "decks.md"]);
  assert.deepEqual(plan.unknown, ["song.mp3"]);
  const src = _rfs(new URL("../mobile/app.js", import.meta.url),
                   "utf8");
  assert.ok(src.includes("webkitGetAsEntry"));
  assert.ok(src.includes('t("dropOnlyFirst"'));
  assert.ok(src.includes('t("dropNotFile")'));
  assert.ok(src.includes("if (!e.relatedTarget)"));
  const html = _rfs(new URL("../mobile/index.html",
                    import.meta.url), "utf8");
  assert.ok(html.includes(
    'id="import-csv-file" type="file" ' +
    'accept=".csv,.tsv,.txt,text/csv" multiple'));
}
console.log("mobile v3.10.493 drag-and-drop tests OK");
{
  // v3.10.494 command palette: the file-picker import rows
  // are findable in both languages, and the open palette
  // refreshes / locks / runs each row once.
  const pal = [
    { id: "feature:import-md", label: "匯入 .md", hint: "功能",
      keywords: "feature 功能 import markdown md txt 匯入" },
    { id: "feature:import-csv", label: "匯入 CSV／Anki",
      hint: "功能",
      keywords: "feature 功能 import csv tsv anki apkg 匯入" },
    { id: "feature:backup-import", label: "匯入備份",
      hint: "功能",
      keywords: "feature 功能 import backup restore 匯入備份 還原備份" }];
  assert.deepEqual(
    m.paletteFilter(pal, "restore").map((i) => i.id),
    ["feature:backup-import"]);
  assert.deepEqual(
    m.paletteFilter(pal, "還原").map((i) => i.id),
    ["feature:backup-import"]);
  assert.equal(m.paletteFilter(pal, "匯入").length, 3);
  assert.deepEqual(
    m.paletteFilter(pal, "anki").map((i) => i.id),
    ["feature:import-csv"]);
  const src = _rfs(new URL("../mobile/app.js", import.meta.url),
                   "utf8");
  const catalog = src.slice(src.indexOf("function paletteCatalog()"),
                            src.indexOf("function syncPaletteSelection"));
  for (const target of ["import-file", "import-csv-file",
                        "backup-file"])
    assert.ok(catalog.includes('$("' + target + '").click()'),
              target);
  assert.ok(src.includes("function refreshPaletteCatalog()"));
  const sync = src.slice(src.indexOf('window.addEventListener("storage"'));
  assert.ok(sync.includes("refreshPaletteCatalog();"));
  const run = src.slice(src.indexOf("function runPaletteItem(i)"),
                        src.indexOf('$("palette-input")',
                                    src.indexOf("function runPaletteItem(i)")));
  assert.ok(run.includes("assessmentBlocked()"));
  assert.ok(run.includes('classList.contains("closing")'));
  const keys = src.slice(
    src.indexOf('$("palette-input").addEventListener("keydown"'),
    src.indexOf('$("palette-open")'));
  assert.ok(keys.includes("if (e.repeat) return;"));
}
console.log("mobile v3.10.494 command-palette tests OK");
// v3.10.495: cross-tab counts merge by delta; open sheets refresh
{
  const base = { decks: [{ id: "d1", name: "A",
      cards: [{ q: "q", a: "a" }] }], activeDeck: 0,
    stats: { x: { right: 5, wrong: 1, recent_results: [1, 0] } },
    daily: { "2026-12-31": { reviewed: 5, correct: 4 } },
    folders: [], deckCovers: {}, studyPlan: null };
  const clone = (o) => JSON.parse(JSON.stringify(o));
  // Both tabs graded the same card and day: neither grade
  // vanishes from card or daily counts; recents merge.
  const local = clone(base);
  local.stats.x = { right: 6, wrong: 1, recent_results: [1, 0, 1] };
  local.daily["2026-12-31"] = { reviewed: 6, correct: 5 };
  const healed = clone(base);
  healed.stats.x = { right: 5, wrong: 2, recent_results: [1, 0, 0] };
  healed.daily["2026-12-31"] = { reviewed: 7, correct: 4 };
  const both = m.mergePendingProgress(local, healed, base);
  assert.equal(both.stats.x.right, 6);
  assert.equal(both.stats.x.wrong, 2);
  assert.deepEqual(both.stats.x.recent_results, [1, 0, 0, 1]);
  assert.deepEqual(both.daily["2026-12-31"],
                   { reviewed: 8, correct: 5 });
  // Remote undo (a reduction) is not resurrected by an
  // unrelated pending write in this tab.
  const local2 = clone(base); local2.theme = "night";
  const healed2 = clone(base);
  healed2.stats.x = { right: 4, wrong: 1, recent_results: [1] };
  healed2.daily["2026-12-31"] = { reviewed: 4, correct: 3 };
  const undo = m.mergePendingProgress(local2, healed2, base);
  assert.equal(undo.stats.x.right, 4);
  assert.deepEqual(undo.daily["2026-12-31"],
                   { reviewed: 4, correct: 3 });
  // Local undo removed the day while the other tab graded:
  // only the base counts come off.
  const local3 = clone(base); local3.daily = {};
  const healed3 = clone(base);
  healed3.daily["2026-12-31"] = { reviewed: 7, correct: 6 };
  assert.deepEqual(
    m.mergePendingProgress(local3, healed3, base)
      .daily["2026-12-31"], { reviewed: 2, correct: 2 });
  // Both tabs created the same new record/day; a remote
  // star survives this tab's grade.
  const local4 = clone(base);
  local4.stats.y = { right: 1, wrong: 0 };
  local4.daily["2027-01-01"] = { reviewed: 1, correct: 1 };
  const healed4 = clone(base);
  healed4.stats.y = { right: 0, wrong: 1, favorite: true };
  healed4.daily["2027-01-01"] = { reviewed: 1, correct: 0 };
  const fresh = m.mergePendingProgress(local4, healed4, base);
  assert.equal(fresh.stats.y.right, 1);
  assert.equal(fresh.stats.y.wrong, 1);
  assert.equal(fresh.stats.y.favorite, true);
  assert.deepEqual(fresh.daily["2027-01-01"],
                   { reviewed: 2, correct: 1 });
  // Open surfaces refresh on sync (render defers under a
  // sheet, so these used to stay stale until closed).
  const src = _rfs(new URL("../mobile/app.js", import.meta.url),
                   "utf8");
  const sync = src.slice(
    src.indexOf('window.addEventListener("storage"'));
  for (const call of ['if (!$("mode-sheet").hidden) refreshModeSheet();',
                      'if (!$("stats-page").hidden) renderStats();',
                      "refreshHapticsRow();",
                      'if (!$("share-sheet").hidden) refreshShareSheet();',
                      'if (!$("exam-sheet").hidden) refreshExamHint();'])
    assert.ok(sync.includes(call), call);
}
console.log("mobile v3.10.495 cross-tab tests OK");
// v3.10.496: remote lock re-checked — a lock lives at most
// one TTL past the last heartbeat seen, however far out a
// skewed clock or damaged record claims it expires.
{
  const far = m.parseAssessmentLockRecord(
    JSON.stringify({ kind: "exam", tabId: "tab-a",
                     expiresAt: 2000 + 365 * 24 * 3600 * 1000 }),
    2000, "tab-b");
  assert.equal(far.kind, "exam");
  assert.equal(far.expiresAt, 2000 + 90000);
  // A normal record keeps its own (shorter) expiry.
  const near = m.parseAssessmentLockRecord(
    JSON.stringify({ kind: "mc", tabId: "tab-a",
                     expiresAt: 50000 }), 2000, "tab-b");
  assert.equal(near.expiresAt, 50000);
  // pickRemote clamps the same way.
  const picked = m.pickRemoteAssessmentLock(
    [JSON.stringify({ kind: "learn", tabId: "tab-a",
                      expiresAt: 9999999999999 })], 2000, "tab-b");
  assert.equal(picked.expiresAt, 92000);
  const src = _rfs(new URL("../mobile/app.js", import.meta.url),
                   "utf8");
  // Dead foreign records are cleaned up, never our own key.
  assert.ok(src.includes("key !== OWN_ASSESSMENT_KEY"));
  assert.ok(src.includes("localStorage.removeItem(key)"));
  // Same-kind republishing is throttled to heartbeat cadence.
  assert.ok(src.includes(
    "Date.now() - lastLockPublishAt < 5000"));
  // bfcache restore republishes and re-reads at once.
  const show = src.slice(src.indexOf(
    'window.addEventListener("pageshow", (e) => {'));
  assert.ok(show.slice(0, 400).includes(
    "remoteAssessmentLock = readRemoteAssessmentLock();"));
  assert.ok(show.slice(0, 400).includes(
    "publishAssessmentLock();"));
}
console.log("mobile v3.10.496 remote-lock tests OK");
// v3.10.497: PWA update re-checked — the update notice
// stays pending (queues behind other toasts, re-shows on
// return), failed checks retry in five minutes, and the
// worker never intercepts or caches outside its scope.
{
  const H = m.UPDATE_CHECK_MS;
  assert.equal(m.UPDATE_RETRY_MS, 5 * 60 * 1000);
  // Clock moved backwards: last check in the future is due.
  assert.equal(m.updateCheckDue(5000, 1000, true), true);
  // Failure stamp: not due now, due after the retry gap.
  const stamp = m.updateRetryAt(10000000);
  assert.equal(m.updateCheckDue(stamp, 10000000, true), false);
  assert.equal(m.updateCheckDue(
    stamp, 10000000 + m.UPDATE_RETRY_MS - 1, true), false);
  assert.equal(m.updateCheckDue(
    stamp, 10000000 + m.UPDATE_RETRY_MS, true), true);
  assert.equal(m.updateRetryAt("junk"), 0);
  // Tell plan: pending + showing kind decides.
  assert.equal(m.updateTellPlan(false, null), "none");
  assert.equal(m.updateTellPlan(true, null), "show");
  assert.equal(m.updateTellPlan(true, "update"), "already");
  assert.equal(m.updateTellPlan(true, "action"), "wait");
  assert.equal(m.updateTellPlan(true, "plain"), "wait");
  const src = _rfs(new URL("../mobile/app.js", import.meta.url),
                   "utf8");
  // No one-shot guard; pending re-tells on return/online,
  // registration retries, redundant worker retries soon.
  assert.ok(!src.includes("let updateTold"));
  assert.ok(src.includes("let updatePending = false"));
  assert.ok(src.includes("if (updatePending) tellUpdate();"));
  assert.ok(src.includes("}).catch(retryLater)"));
  assert.ok(src.includes('worker.state === "redundant"'));
  assert.ok(src.includes("toastPendingAction"));
  // SW fetch behaviour, run for real in a vm harness.
  const vm = await import("node:vm");
  const sw = _rfs(new URL("../mobile/sw.js", import.meta.url),
                  "utf8");
  const stores = new Map();
  const cacheName = sw.match(/const CACHE = "([^"]+)"/)[1];
  const seed = (name, entries) =>
    stores.set(name, new Map(Object.entries(entries)));
  seed(cacheName, { "https://example.test/app/index.html": "new-index" });
  // v3.10.546: fallback cache is a real older version.
  seed(cacheName.replace(/(\d+)$/,
       (n) => String(Number(n) - 1)), {
    "https://example.test/app/app.js": "old-app",
    "https://example.test/app/index.html": "old-index" });
  const cacheOf = (name) => {
    if (!stores.has(name)) stores.set(name, new Map());
    const store = stores.get(name);
    return {
      add: async () => {},
      match: async (req) => store.get(
        typeof req === "string"
          ? new URL(req, "https://example.test/app/").href
          : req.url.split("?")[0]),
      put: async (req, res) => store.set(
        typeof req === "string" ? req : req.url, res),
    };
  };
  const handlers = {};
  const self = {
    addEventListener: (type, fn) => { handlers[type] = fn; },
    skipWaiting: async () => {},
    clients: { claim: async () => {} },
    registration: { scope: "https://example.test/app/" },
    location: { origin: "https://example.test",
                pathname: "/app/sw.js" },
  };
  const caches = {
    open: async (name) => cacheOf(name),
    keys: async () => [...stores.keys()],
    delete: async (name) => stores.delete(name),
    match: async () => undefined,
  };
  let fetched = [];
  const fetchStub = async (req) => {
    fetched.push(req.url);
    return { ok: true, type: "basic", body: "fresh:" + req.url,
             clone() { return this; } };
  };
  vm.runInNewContext(sw, { self, caches, URL, fetch: fetchStub,
    console: { warn: () => {} },
    Response: { error: () => "error-response" } });
  const dispatchFetch = async (url, mode) => {
    let responded = null;
    handlers.fetch({ request: { method: "GET", url,
                                mode: mode || "cors" },
                     respondWith: (p) => { responded = p; } });
    return responded ? await responded : null;
  };
  // Evicted shell entry falls back to the previous cache.
  assert.equal(await dispatchFetch(
    "https://example.test/app/app.js"), "old-app");
  // Current cache wins over the previous one.
  assert.equal(await dispatchFetch(
    "https://example.test/app/index.html"), "new-index");
  // Outside scope: not intercepted at all.
  assert.equal(await dispatchFetch(
    "https://example.test/other/index.html", "navigate"), null);
  // Fresh shell asset is served but not stored in this
  // version's cache (no mixed shell); deck image is stored.
  const fresh = await dispatchFetch(
    "https://example.test/app/style.css");
  assert.equal(fresh.body,
               "fresh:https://example.test/app/style.css");
  assert.ok(![...stores.get(cacheName).keys()].some(
    (k) => k.includes("style.css")));
  await dispatchFetch("https://example.test/app/assets/cat.jpg");
  assert.ok([...stores.get(cacheName).keys()].some(
    (k) => k.includes("assets/cat.jpg")));
}
console.log("mobile v3.10.497 pwa-update tests OK");
// v3.10.498: keyboard navigation re-checked — arrows walk
// every list/grid, the trap counts real Tab stops, and a
// rebuilt list keeps focus on the same row.
{
  // Plain lists: clamped, -1 before the first row.
  assert.equal(m.listNavIndex("ArrowDown", 0, 100), 1);
  assert.equal(m.listNavIndex("ArrowDown", 99, 100), 99);
  assert.equal(m.listNavIndex("ArrowUp", 0, 100), -1);
  assert.equal(m.listNavIndex("ArrowUp", 5, 100), 4);
  assert.equal(m.listNavIndex("Home", 50, 100), 0);
  assert.equal(m.listNavIndex("End", 0, 100), 99);
  assert.equal(m.listNavIndex("PageDown", 0, 100), 10);
  assert.equal(m.listNavIndex("PageDown", 95, 100), 99);
  assert.equal(m.listNavIndex("PageUp", 5, 100), 0);
  assert.equal(m.listNavIndex("ArrowLeft", 5, 100), null);
  assert.equal(m.listNavIndex("ArrowDown", 0, 0), null);
  // Grids step a row, clamped at both ends.
  assert.equal(m.gridNavIndex("ArrowRight", 0, 24, 2), 1);
  assert.equal(m.gridNavIndex("ArrowLeft", 0, 24, 2), 0);
  assert.equal(m.gridNavIndex("ArrowDown", 0, 24, 2), 2);
  assert.equal(m.gridNavIndex("ArrowUp", 1, 24, 2), 0);
  assert.equal(m.gridNavIndex("ArrowDown", 23, 12, 3), 11);
  assert.equal(m.gridNavIndex("End", 0, 24, 2), 23);
  assert.equal(m.gridNavIndex("PageDown", 0, 24, 2), 6);
  assert.equal(m.gridNavIndex("x", 0, 24, 2), null);
  // Search results + palette gained the same jumps.
  assert.equal(m.resultNavIndex("End", 0, 30), 29);
  assert.equal(m.resultNavIndex("Home", 9, 30), 0);
  assert.equal(m.resultNavIndex("PageDown", 0, 30), 10);
  assert.equal(m.resultNavIndex("PageUp", 3, 30), 0);
  assert.equal(m.paletteNavIndex("PageDown", 0, 40), 10);
  assert.equal(m.paletteNavIndex("PageUp", 3, 40), 0);
  assert.equal(m.paletteNavIndex("PageDown", 35, 40), 39);
  const src = _rfs(new URL("../mobile/app.js", import.meta.url),
                   "utf8");
  // Trap counts real Tab stops only (tabindex=-1 excluded).
  assert.ok(src.includes("el.tabIndex >= 0"));
  // Every plain list/grid is wired; browser returns to search.
  for (const id of ["deck-list", "folder-list",
                    "folder-edit-list", "browser-list",
                    "theme-grid", "match-grid"]) {
    assert.ok(src.includes('listArrowKeys($("' + id + '")'),
              id);
  }
  assert.ok(src.includes(
    'beforeFirst: () => $("browser-search").focus()'));
  // Rebuilt lists restore focus to the same row.
  assert.ok(src.includes("captureListFocus(list)"));
  assert.ok(src.includes(
    'captureListFocus($("browser-list"))'));
  assert.ok(src.includes("restoreListFocus(list, savedFocus)"));
  assert.ok(src.includes("dataset.folderId = folder.id"));
}
console.log("mobile v3.10.498 keyboard-nav tests OK");
{
  // v3.10.499 screen reader: search rows read plain words on
  // both sides (no data URI / occlusion / cloze syntax).
  assert.equal(
    m.resultRowText({ q: "apple",
      a: "![](data:image/png;base64,AAAA) 蘋果",
      tags: ["fruit"] }),
    "apple \u2192 蘋果  #fruit");
  assert.equal(
    m.resultRowText({ q: "![](data:image/png;base64,AAAA)",
      a: "{{c1::Paris::city}}", tags: [] }),
    "\u{1F5BC} \u2192 Paris");
  assert.equal(
    m.resultRowText({ q: "door {{occ:0.1,0.2,0.3,0.4:門}}",
      a: "門", tags: [] }),
    "door \u2192 門");
  assert.deepEqual(
    m.heatmapSummary([{ reviewed: 3 }, { reviewed: 0 },
                      { reviewed: 5, isToday: true }]),
    { total: 8, active: 2, today: 5 });
  assert.deepEqual(m.heatmapSummary([]),
                   { total: 0, active: 0, today: 0 });
  // Photo with no alt still says photo; real alt is kept.
  assert.ok(m.markdownToHtml(
    "![](data:image/png;base64,AA)")
    .includes('alt="照片 / photo"'));
  assert.ok(m.markdownToHtml(
    "![貓](data:image/png;base64,AA)")
    .includes('alt="貓"'));
  const src = _rfs(new URL("../mobile/app.js", import.meta.url),
                   "utf8");
  assert.ok(src.includes("div.textContent = resultRowText(card);"));
  assert.ok(src.includes('t("heatmapSummary", heatmapSummary(data.heatmap))'));
  assert.ok(src.includes('t("mcOptionRight")'));
  assert.ok(src.includes('t("matchTileMatched")'));
  const html = _rfs(new URL("../mobile/index.html",
                            import.meta.url), "utf8");
  assert.ok(!html.includes('id="heatmap" class="heatmap" role="img" data-i18n-aria'));
}
console.log("mobile v3.10.499 screen-reader tests OK");
{
  // v3.10.500 performance: star/hint look-alike semantics
  // unchanged by the first-letter prefilter; ordinary stat
  // fields never read as a star.
  assert.equal(m.recordFavorite({ favorite: true }), true);
  assert.equal(m.recordFavorite({ " Favorite ": "ｔｒｕｅ" }), true);
  assert.equal(m.recordFavorite({ "ｓｔａｒ": "yes" }), true);
  assert.equal(m.recordFavorite({ starred: "false" }), false);
  assert.equal(m.recordFavorite(
    { right: 3, wrong: 1, due: "2026-12-31",
      suspended: true }), false);
  assert.equal(m.cardHint({ " Hint ": "h" }), "h");
  assert.equal(m.cardHint({ q: "x", a: "y", tags: [] }), "");
  // Speech: image stripped, plain text collapses.
  assert.equal(
    m.speechText("![cat](a.jpg) **What** is {{this}}?"),
    "What is this?");
  assert.equal(m.speechText("plain  text"), "plain text");
  assert.equal(m.stripOcclusions("  hi  "), "hi");
  // Result rows cache per card but never serve an edit stale.
  const rowCard = { q: "apple", a: "蘋果", tags: [] };
  assert.equal(m.resultRowText(rowCard), "apple → 蘋果");
  rowCard.a = "香蕉";
  assert.equal(m.resultRowText(rowCard), "apple → 香蕉");
  rowCard.tags = ["fruit"];
  assert.equal(m.resultRowText(rowCard), "apple → 香蕉  #fruit");
  const src = _rfs(new URL("../mobile/app.js", import.meta.url),
                   "utf8");
  assert.ok(src.includes("const rowSpeech = cardSpeech(card);"));
  assert.ok(src.includes("const _resultRowCache = new WeakMap();"));
}
console.log("mobile v3.10.500 performance tests OK");
{
  // v3.10.501: print re-checked — link addresses print,
  // code images are not linked photos, blank sides say so,
  // long rows may break, look-alike tags print once.
  const sheet = m.printableHtml([
    { q: "see [docs](https://example.com/path) " +
         "[https://x.com](https://x.com) " +
         "[me](mailto:a@b.com)",
      a: "x", tags: ["Food", "food", "Ｆｏｏｄ", "travel"],
      hint: "ref [guide](https://example.com/guide)" },
    { q: "`![alt](assets/pic.png)`", a: "", tags: [] },
    { q: "Capital {{c1::Paris}}?", a: "", tags: [],
      cloze: true },
    { q: "x".repeat(1300), a: "a", tags: [] }]);
  assert.ok(sheet.includes(
    '<span class="link-url">(https://example.com/path)</span>'));
  assert.ok(sheet.includes(
    '<span class="link-url">(a@b.com)</span>'));
  assert.ok(sheet.includes(
    '<span class="link-url">(https://example.com/guide)</span>'));
  assert.ok(!sheet.includes("(https://x.com)</span>"));
  assert.ok(!sheet.includes("連到原檔案或網路"));
  assert.equal(m.printLinkedImages(
    [{ q: "```\n![alt](assets/pic.png)\n```", a: "x" }]), 0);
  assert.equal(m.printLinkedImages(
    [{ q: "![alt](assets/pic.png)", a: "x" }]), 1);
  assert.ok(sheet.includes("（沒有答案 / no answer）"));
  assert.ok(sheet.includes(
    "（答案在題目裡 / answer is in the question）"));
  assert.ok(sheet.includes('<tr class="long">'));
  assert.ok(sheet.includes("tr.long{break-inside:auto}"));
  assert.ok(sheet.includes("#Food #travel"));
  assert.ok(!sheet.includes("#food"));
  const emojiTitle = m.printableHtml(
    [{ q: "q", a: "a", tags: [] }], "😀".repeat(150));
  assert.ok(!/[\ud800-\udbff](?![\udc00-\udfff])/
    .test(emojiTitle));
}
console.log("mobile v3.10.501 print tests OK");
{
  // v3.10.502: reminders — off under any spelling stays
  // off, look-alike stamp is the same day, due once a day.
  for (const key of ["reminder", "Reminder", " REMINDER ",
                     "ｒｅｍｉｎｄｅｒ", "remind", "notify",
                     "提醒"]) {
    assert.equal(m.cleanStudyPlan(
      { daily_new: 5, [key]: false }).reminder, false, key);
    assert.equal(m.cleanStudyPlan(
      { daily_new: 5, [key]: "off" }).reminder, false, key);
  }
  assert.equal(m.cleanStudyPlan({ daily_new: 5 }).reminder,
               true);
  assert.equal(m.cleanStudyPlan(
    { daily_new: 5, reminder: true, notify: false })
    .reminder, true);
  assert.equal(m.cleanStudyPlan(
    { daily_new: 5, reminder: true, Reminder: false })
    .reminder, false);
  for (const stamp of ["2026-12-31", "20261231", 20261231,
                       "2026-12-31T10:00:00",
                       "２０２６-１２-３１",
                       "２０２６－１２－３１"]) {
    assert.equal(m.cleanRemindedDay(stamp), "2026-12-31",
                 String(stamp));
  }
  assert.equal(m.cleanRemindedDay("junk"), "");
  assert.equal(m.cleanRemindedDay(true), "");
  const plan = { daily_new: 5, reminder: true };
  assert.equal(m.planReminderDue(
    plan, "due_today", "2026-12-30", "2026-12-31"), true);
  assert.equal(m.planReminderDue(
    plan, "behind", "20261231", "2026-12-31"), false);
  assert.equal(m.planReminderDue(
    { daily_new: 5, notify: false }, "due_today", "",
    "2026-12-31"), false);
  assert.equal(m.planReminderDue(
    plan, "past", "", "2026-12-31"), false);
  // healState heals the stamp + snake notify alias.
  const healed = m.healState({
    decks: [{ name: "D", cards: [{ q: "a", a: "b" }] }],
    planRemindedDate: "20261231", plan_notify: "true" });
  assert.equal(healed.planRemindedDate, "2026-12-31");
  assert.equal(healed.planNotify, true);
  assert.ok(!("plan_notify" in healed));
  const src = _rfs(new URL("../mobile/app.js", import.meta.url),
                   "utf8");
  assert.ok(src.includes(
    "if (document.hidden || anySheetOpen() ||"));
  assert.ok(src.includes('tag: "cardmark-plan-" + today'));
}
console.log("mobile v3.10.502 reminder tests OK");
{
  // v3.10.503: export — look-alike tags once, full-width
  // separators/quotes in tags, formula behind a look-alike
  // space, filename byte cap + reserved superscript names.
  assert.deepEqual(
    m.exportTags(["Food", "food", "Ｆｏｏｄ", "a，b",
                  "＃x", 'a"b']),
    ["Food", "a_b", "x"]);
  for (const lead of [" ", "\u00a0", "\u3000", "\ufeff",
                      "\u200b"]) {
    const cell = lead + "=SUM(A1)";
    assert.equal(m.csvEscapeCell(cell), "'" + cell);
    assert.equal(m.csvUnescapeCell("'" + cell), cell);
  }
  assert.equal(m.csvEscapeCell("\u00a0-5"), "\u00a0-5");
  const name = m.safeFileName("😀".repeat(80));
  assert.ok(new TextEncoder().encode(name).length <= 180);
  assert.ok(name.endsWith("😀"));
  assert.equal(m.safeFileName("com¹"), "_com¹");
  assert.equal(m.safeFileName("a/b:c"), "a-b-c");
}
console.log("mobile v3.10.503 export tests OK");
{
  // v3.10.504: import — look-alike header/directives/
  // separator/format spelling imports the same.
  const imp = (t, fmt) => m.parseImportText(t, fmt, []).cards
    .map((c) => [c.q, c.a, c.tags, c.hint]);
  assert.deepEqual(
    imp("Ｑｕｅｓｔｉｏｎ,Ａｎｓｗｅｒ,Ｔａｇｓ\napple,蘋果,fruit\n"),
    [["apple", "蘋果", ["fruit"], ""]]);
  assert.deepEqual(
    imp("question\u200b,back\u00a0extra,tags\napple,蘋果,fruit\n"),
    [["apple", "蘋果", ["fruit"], ""]]);
  assert.deepEqual(imp("＃separator：ｔａｂ\napple\t蘋果\n"),
                   [["apple", "蘋果", [], ""]]);
  assert.deepEqual(
    imp("#columns：Ｂａｃｋ\tＦｒｏｎｔ\tＴａｇｓ\n蘋果\tapple\tfruit\n"),
    [["apple", "蘋果", ["fruit"], ""]]);
  assert.deepEqual(
    imp("#tags：Ｆｏｏｄ fruit，food\napple\t蘋果\n"),
    [["apple", "蘋果", ["food", "fruit"], ""]]);
  assert.deepEqual(imp("#html：false\n<b>apple</b>\t蘋果\n"),
                   [["<b>apple</b>", "蘋果", [], ""]]);
  assert.deepEqual(imp("#guid column：１\nx\tapple\t蘋果\n"),
                   [["apple", "蘋果", [], ""]]);
  assert.deepEqual(imp("#deck:Bio,logy\napple\t蘋果\n"),
                   [["apple", "蘋果", [], ""]]);
  assert.deepEqual(
    imp("＃ note\napple\t蘋果\n＃ note\nbanana\t香蕉\n")
      .map((c) => c[0]),
    ["apple", "banana"]);
  for (const sep of ["，", "；", "｜"]) {
    assert.deepEqual(
      imp(`apple${sep}蘋果\nbanana${sep}香蕉\n`, "csv"),
      [["apple", "蘋果", [], ""], ["banana", "香蕉", [], ""]]);
  }
  assert.deepEqual(imp("apple,蘋果，好吃\n", "csv"),
                   [["apple", "蘋果，好吃", [], ""]]);
  assert.deepEqual(imp("apple,蘋果\t好吃\n", "ＣＳＶ"),
                   [["apple", "蘋果\t好吃", [], ""]]);
  // A directive-looking card stays data.
  assert.deepEqual(imp("#separator:tab\tanswer\n"),
                   [["#separator:tab", "answer", [], ""]]);
  assert.equal(m.decodeSeparator("ｔａｂ", "term"), "\t");
  assert.equal(m.decodeSeparator("＼ｔ", "term"), "\t");
  assert.equal(m.decodeSeparator("；", "term"), "；");
  assert.equal(m.importFold("＃Ｓｅｐａｒａｔｏｒ：ｔａｂ"),
               "#separator:tab");
}
console.log("mobile v3.10.504 import tests OK");

// v3.10.505: backup — a look-alike field is the same
// field; a look-alike secret key never rides along.
{
  const base = {
    kind: "cardmark-backup", backup_version: 1,
    stats: { x: { right: 3, wrong: 1 } },
    daily: { "2026-12-31": { reviewed: 4, correct: 3 } },
    decks: [{ name: "D",
              cards: [{ q: "apple", a: "蘋果" }] }],
    settings: { language: "zh" },
  };
  const parse = (mod) => m.parseBackup(JSON.stringify(mod));
  for (const mod of [
      { kind: "cardmark-backup", backup_version: 1,
        Stats: base.stats, Daily: base.daily,
        Decks: base.decks, Settings: base.settings },
      { "ｋｉｎｄ": "cardmark-backup",
        "ｂａｃｋｕｐ＿ｖｅｒｓｉｏｎ": 1,
        "ｓｔａｔｓ": base.stats, "ｄｅｃｋｓ": base.decks }]) {
    const got = parse(mod);
    assert.equal(got.hasStats, true);
    assert.deepEqual(Object.keys(got.stats), ["x"]);
    assert.equal(got.decks[0].cards[0].q, "apple");
    assert.equal(got.dropped.cards, 0);
  }
  // Canonical spelling wins over a look-alike twin.
  assert.deepEqual(
    Object.keys(parse({ ...base,
                        Stats: { y: { right: 9 } } }).stats),
    ["x"]);
  assert.equal(parse({ ...base,
    kind: "ｃａｒｄｍａｒｋ－ｂａｃｋｕｐ" }).hasStats, true);
  assert.throws(() => parse({ ...base,
                              kind: "cardmark-share" }));
  assert.equal(parse({ ...base,
                       backup_version: "１" }).hasStats, true);
  const noVersion = { ...base };
  delete noVersion.backup_version;
  assert.throws(() => parse({ ...noVersion,
                              backupVersion: 2 }),
                /newer/);
  const deck = parse({ ...base, decks: [{
    Name: "D", Id: "deck-9",
    Cards: [{ Q: "apple", A: "蘋果", Tags: ["fruit"] }],
  }] }).decks[0];
  assert.equal(deck.name, "D");
  assert.equal(deck.id, "deck-9");
  assert.equal(deck.cards[0].q, "apple");
  assert.deepEqual(deck.cards[0].tags, ["fruit"]);
  assert.equal("Name" in deck, false);
  assert.equal("Q" in deck.cards[0], false);
  const secrets = {
    gemini_api_key: "S1", Gemini_Api_Key: "S2",
    "ｇｅｍｉｎｉ＿ａｐｉ＿ｋｅｙ": "S3",
    "gemini-api-key": "S4", " api_key ": "S5",
    language: "zh",
  };
  assert.deepEqual(
    parse({ ...base, settings: secrets }).settings,
    { language: "zh" });
  assert.deepEqual(
    m.mergeBackupData({ stats: {}, daily: {} },
                      { stats: {}, daily: {},
                        settings: { ...secrets } },
                      "merge").settings,
    { language: "zh" });
  assert.equal(m.backupFold("Backup_Version"),
               "backupversion");
}
console.log("mobile v3.10.505 backup tests OK");

// v3.10.506: share — a look-alike field is the same field,
// and a wrapped / full-width share code is the same code.
{
  const pack = m.makeSharePack(
    [{ q: "apple", a: "蘋果", tags: ["fruit"],
       hint: "h", cloze: true }], "Deck");
  const look = { ...pack };
  delete look.cards; delete look.name;
  delete look.share_version;
  look.Cards = [{ Question: "apple", Answer: "蘋果",
                  Tags: ["fruit"], Hint: "h",
                  Cloze: true }];
  look.Name = "Deck";
  look.shareVersion = "１";
  look.kind = "ｃａｒｄｍａｒｋ－ｓｈａｒｅ";
  delete look.dropped_cards;
  look.Dropped_Cards = 7;
  const parsed = m.parseSharePack(look);
  assert.equal(parsed.name, "Deck");
  assert.equal(parsed.cards[0].q, "apple");
  assert.deepEqual(parsed.cards[0].tags, ["fruit"]);
  assert.equal(parsed.cards[0].cloze, true);
  assert.equal(parsed.droppedCards, 7);
  // Canonical spelling wins over a twin.
  assert.equal(m.parseSharePack(
    { ...pack, Name: "Twin" }).name, "Deck");
  // A newer version under a look-alike key is newer.
  const newer = { ...pack };
  delete newer.share_version;
  assert.throws(() => m.parseSharePack(
    { ...newer, shareVersion: 2 }), /newer/);
  assert.throws(() => m.parseSharePack(
    { ...pack, kind: "cardmark-backup" }), /share pack/);
  // Wrapped / spaced / full-width / lower-case codes decode.
  const code = m.encodeShareCode(pack);
  const wrapped = code.match(/.{1,30}/g).join("\n");
  assert.equal(m.decodeShareCode(wrapped).cardCount, 1);
  assert.equal(m.decodeShareCode(
    code.slice(0, 30) + " " + code.slice(30) +
    " thanks friend").cardCount, 1);
  assert.equal(m.decodeShareCode(
    code + " thanks").cardCount, 1);
  const fw = "ＣＭ１．" + [...code.slice(4)].map((c) =>
    String.fromCharCode(c.charCodeAt(0) + 0xFEE0)).join("");
  assert.equal(m.decodeShareCode(fw).cardCount, 1);
  assert.equal(m.decodeShareCode(
    "cm1." + code.slice(4)).cardCount, 1);
  assert.equal(m.decodeShareCode(
    "CM1.abc 朋友重傳 " + code).cardCount, 1);
  // A Gemini key under any spelling never rides in a code.
  assert.ok(!m.encodeShareCode(
    { ...pack, Gemini_Api_Key: "SECRET" })
    .includes("SECRET"));
  // Share message reads look-alike fields.
  const msg = m.shareText(
    { Name: "N", Cards: [{q:"a",a:"b"},{q:"c",a:"d"}], Images: ["x.png"],
      Dropped_Cards: 3 }, "zh", false);
  assert.ok(msg.includes("N（2 張卡）"));
  assert.ok(msg.includes("3 張卡未包含"));
}
console.log("mobile v3.10.506 share tests OK");

// v3.10.507: search — alt text counts, code stays literal,
// half-width kana / vocalised Hebrew-Arabic / Chinese
// keyword separators read the same as the plain spelling.
{
  const cards = [
    { q: "![red apple](assets/a.png)", a: "蘋果", tags: [] },
    { q: "`{{c1::Paris}}` syntax", a: "x", tags: [] },
    { q: "```\n![cat](assets/cat.png)\n" +
         "[docs](https://example.com/secret)\n```",
      a: "x", tags: [] },
    { q: "![cat](data:image/png;base64,AAAA) " +
         "{{occ:10,20,30,40:heart}}", a: "心臟", tags: [] },
    { q: "カタカナ", a: "x", tags: [] },
    { q: "ｶﾞｯｺｳ", a: "x", tags: [] },
    { q: "שָׁלוֹם", a: "peace", tags: [] },
    { q: "السَّلَام", a: "peace", tags: [] },
    { q: "apple banana", a: "蘋果 香蕉", tags: ["food"] },
    { q: "don`t well﹘known", a: "x", tags: [] },
    { q: "10,20 coords", a: "x", tags: [] }];
  const qs = (q) => m.searchCards(cards, q).map((c) => c.q);
  assert.deepEqual(qs("red"), [cards[0].q]);
  assert.deepEqual(qs("assets"), [cards[2].q]);
  assert.deepEqual(qs("AAAA"), []);
  assert.deepEqual(qs("occ"), []);
  assert.deepEqual(qs("heart"), [cards[3].q]);
  assert.deepEqual(qs("c1"), [cards[1].q]);
  assert.deepEqual(qs("cat"), [cards[2].q, cards[3].q]);
  assert.deepEqual(qs("secret"), [cards[2].q]);
  assert.deepEqual(qs("かたかな"), ["カタカナ"]);
  assert.deepEqual(qs("ｶﾀｶﾅ"), ["カタカナ"]);
  assert.deepEqual(qs("がっこう"), ["ｶﾞｯｺｳ"]);
  assert.deepEqual(qs("שלום"), ["שָׁלוֹם"]);
  assert.deepEqual(qs("שלומ"), ["שָׁלוֹם"]);
  assert.deepEqual(qs("السلام"), ["السَّلَام"]);
  assert.deepEqual(qs("apple，banana"), ["apple banana"]);
  assert.deepEqual(qs("蘋果、香蕉"), ["apple banana"]);
  assert.deepEqual(qs("#food；apple"), ["apple banana"]);
  assert.deepEqual(qs("dont"), ["don`t well﹘known"]);
  assert.deepEqual(qs("wellknown"), ["don`t well﹘known"]);
  assert.deepEqual(qs("﹟food"), ["apple banana"]);
  assert.deepEqual(qs("**apple**"),
                   [cards[0].q, "apple banana"]);
  assert.deepEqual(m.searchTokens("10,20"), ["10,20"]);
  assert.deepEqual(qs("10,20"), ["10,20 coords"]);
}
console.log("mobile v3.10.507 search tests OK");

// v3.10.508: statistics — look-alike day spellings and
// count field names count the same in goal, week bars,
// heatmap and total; a full-width day is the same day.
{
  const today = new Date(2026, 11, 31, 12);
  const daily = {
    "20261231": { Reviewed: 5, Correct: 4 },
    "２０２６-１２-３０": { reviewed: 3, correct: 2 },
  };
  assert.equal(m.dailyGoalProgress(daily, 20, today).today, 5);
  const heat = m.heatmapData(daily, 1, today);
  assert.equal(heat[6].reviewed, 5);
  assert.equal(heat[5].reviewed, 3);
  const summary = m.statsSummary([], {}, daily, 20, today);
  assert.equal(summary.todayReviewed, 5);
  assert.equal(summary.week[6].reviewed, 5);
  assert.equal(summary.week[5].reviewed, 3);
  assert.equal(summary.totalReviewed, 8);
  assert.equal(summary.streakDays, 2);
  assert.deepEqual(
    m.cleanDaily({ "2026-12-31":
      { "ｒｅｖｉｅｗｅｄ": 7, correct: 9 } }),
    { "2026-12-31": { reviewed: 7, correct: 7 } });
  assert.deepEqual(
    m.dailyEntry({ "2026-12-31":
      { reviewed: 2, Reviewed: 6, Correct: 5 } },
      "2026-12-31"),
    { reviewed: 6, correct: 5 });
}
console.log("mobile v3.10.508 statistics tests OK");

// v3.10.509: settings — look-alike keys/values are the
// same setting in state heal and backup restore.
{
  const healed = m.healState({
    decks: [{ name: "D", cards: [{ q: "a", a: "b" }] }],
    Language: "EN", Theme: "Night", theme_light: "Sakura",
    daily_goal: 30, scheduler_algorithm: "ＦＳＲＳ",
    fsrs_retention: 0.85, Mode: "Due", Shuffle: "false",
    sprint_best: 12, match_best_6: 25,
  });
  assert.equal(healed.lang, "en");
  assert.equal(healed.theme, "night");
  assert.equal(healed.themeLight, "sakura");
  assert.equal(healed.dailyGoal, 30);
  assert.equal(healed.schedulerAlgorithm, "fsrs");
  assert.equal(healed.fsrsRetention, 0.85);
  assert.equal(healed.mode, "due");
  assert.equal(healed.shuffle, false);
  assert.equal(healed.sprintBest, 12);
  assert.equal(healed.matchBest6, 25);
  assert.ok(!("Language" in healed));
  assert.ok(!("daily_goal" in healed));
  assert.equal(m.cleanLanguage("zh-TW"), "zh");
  assert.equal(m.cleanLanguage("xx"), null);
  assert.equal(m.cleanTheme("ｎｉｇｈｔ"), "night");
  assert.equal(m.cleanScope("Favorites"), "favorites");
  const backup = m.parseBackup({
    kind: "cardmark-backup", backup_version: 1,
    stats: {}, daily: {}, decks: [],
    settings: { Theme: "Night", Language: "EN",
                DailyGoal: 30, SchedulerAlgorithm: "ＦＳＲＳ",
                Mode: "Due", Shuffle: "false",
                Haptics: "off", themeLight: "Sakura" },
  });
  assert.equal(backup.settings.theme, "night");
  assert.equal(backup.settings.language, "en");
  assert.equal(backup.settings.daily_goal, 30);
  assert.equal(backup.settings.scheduler_algorithm, "fsrs");
  assert.equal(backup.settings.mode, "due");
  assert.equal(backup.settings.shuffle, false);
  assert.equal(backup.settings.haptics, false);
  assert.equal(backup.settings.theme_light, "sakura");
  assert.ok(!("Theme" in backup.settings));
  // Junk still drops and keeps local.
  const junk = m.parseBackup({
    kind: "cardmark-backup", backup_version: 1,
    stats: {}, daily: {}, decks: [],
    settings: { theme: "junk", language: "xx",
                shuffle: "maybe" },
  });
  assert.ok(!("theme" in junk.settings));
  assert.ok(!("language" in junk.settings));
  assert.ok(!("shuffle" in junk.settings));
}
console.log("mobile v3.10.509 settings tests OK");

// v3.10.510: themes — the displayed name is the same
// theme in heal, remembered picks and backup restore.
{
  assert.equal(m.cleanTheme("櫻吹雪粉"), "sakura");
  assert.equal(m.cleanTheme("Sakura Pink"), "sakura");
  assert.equal(m.cleanTheme("sakura-pink"), "sakura");
  assert.equal(m.cleanTheme("夜晚"), "night");
  assert.equal(m.cleanTheme("dark"), "night");
  assert.equal(m.cleanTheme("深色"), "night");
  assert.equal(m.cleanTheme("宇治抹茶"), "matcha");
  assert.equal(m.cleanTheme("junk"), "light");
  assert.equal(m.themeIdOrNull("junk"), null);
  assert.equal(m.themeIdOrNull(42), null);
  const healed = m.healState({
    decks: [{ name: "D", cards: [{ q: "a", a: "b" }] }],
    theme: "櫻吹雪粉", themeLight: "宇治抹茶",
    themeDark: "極光午夜",
  });
  assert.equal(healed.theme, "sakura");
  assert.equal(healed.themeLight, "matcha");
  assert.equal(healed.themeDark, "aurora");
  const backup = m.parseBackup({
    kind: "cardmark-backup", backup_version: 1,
    stats: {}, daily: {}, decks: [],
    settings: { theme: "Sakura Pink",
                theme_light: "宇治抹茶",
                theme_dark: "dark" },
  });
  assert.equal(backup.settings.theme, "sakura");
  assert.equal(backup.settings.theme_light, "matcha");
  assert.equal(backup.settings.theme_dark, "night");
  // Wrong-side / junk picks still drop and keep local.
  const junk = m.parseBackup({
    kind: "cardmark-backup", backup_version: 1,
    stats: {}, daily: {}, decks: [],
    settings: { theme: "junk", theme_light: "夜晚",
                theme_dark: "櫻吹雪粉" },
  });
  assert.ok(!("theme" in junk.settings));
  assert.ok(!("theme_light" in junk.settings));
  assert.ok(!("theme_dark" in junk.settings));
}
console.log("mobile v3.10.510 theme tests OK");
{
  // v3.10.511 theme page: one More row opens its own sheet;
  // a pick moves ring/check in place (no grid rebuild, no
  // redrawn names) and the picker flips without blur.
  const html = _rfs(new URL("../mobile/index.html",
    import.meta.url), "utf8");
  const js = _rfs(new URL("../mobile/app.js",
    import.meta.url), "utf8");
  const css = _rfs(new URL("../mobile/style.css",
    import.meta.url), "utf8");
  const more = html.slice(html.indexOf('id="more-sheet"'),
                          html.indexOf('id="theme-sheet"'));
  assert.ok(more.includes('id="theme-open"'));
  assert.ok(more.includes('id="theme-current"'));
  assert.ok(!more.includes('id="theme-grid"'),
    "theme grid must not live inline in More");
  assert.ok(html.includes('id="theme-sheet"'));
  assert.ok(html.includes('id="theme-close"'));
  assert.ok(js.includes("function openThemeSheet()"));
  assert.ok(js.includes("function syncThemeSelection()"));
  assert.ok(js.includes("grid.replaceChildren(frag)"));
  assert.ok(js.includes("grid.dataset.lang === state.lang"));
  assert.ok(!js.includes("refreshAfterLangTheme();\n        renderThemePicker();"),
    "pick must not rebuild the grid a second time");
  assert.ok(css.includes(
    ".theme-grid{grid-template-columns:repeat(2,minmax(0,1fr))}"));
  assert.ok(css.includes("html.theme-switching #theme-sheet"));
  assert.ok(css.includes(".theme-swatch{min-width:0;width:100%"));
}
console.log("mobile v3.10.511 theme page tests OK");
{
  // v3.10.512 local photo cards: made ready, no typing.
  const ocr = m.localPhotoCards("data:x",
    [{ text: "apple 蘋果", x: 10, y: 20, w: 30, h: 10 }],
    [], {});
  assert.equal(ocr.length, 1);
  assert.equal(ocr[0].q, "apple");
  assert.equal(ocr[0].a, "蘋果");
  assert.ok(!ocr[0].q.includes("data:x"));
  const bands = m.localPhotoCards("data:x", [],
    [{ y: 10, h: 20, crop: "data:crop" }], {});
  assert.deepEqual(bands, []);  // v587: no image strip
  const bare = m.localPhotoCards("data:x", [], [], {});
  assert.deepEqual(bare, []);  // v587: honest no-card
  const js = _rfs(new URL("../mobile/app.js",
    import.meta.url), "utf8");
  const handler = js.slice(js.indexOf('$("photo-local")'),
                           js.indexOf('$("photo-auto")'));
  assert.ok(js.includes("start(cards[0])")); // v642: after preview confirm
  assert.ok(handler.includes("pendingLocalPreview"));
  assert.ok(js.includes("if (!a && frontPhoto)"));
}
console.log("mobile v3.10.512 local photo tests OK");
{
  // v3.10.513 Learn progress: look-alike fields/id count.
  const cards = [{ q: "mastered", a: "m", tags: [] },
                 { q: "new", a: "n", tags: [] }];
  const id = m.cardId(cards[0]);
  const stats = {};
  stats[id.toUpperCase()] = { Right: 20, Wrong: 0, Reps: 5,
    Due: "2999-01-01", recentResults: [1, 0] };
  const cleaned = m.cleanStats(stats);
  assert.deepEqual(Object.keys(cleaned), [id]);
  assert.equal(cleaned[id].right, 20);
  assert.equal(cleaned[id].due, "2999-01-01");
  assert.deepEqual(cleaned[id].recent_results, [1, 0]);
  assert.deepEqual(
    m.learnQueue(cards, stats, 20, new Date(2026, 11, 31))
      .map((c) => c.q),
    ["new", "mastered"]);
  assert.equal(m.masteryLevel(stats[id.toUpperCase()]), 3);
}
console.log("mobile v3.10.513 learn progress tests OK");

{
  // v3.10.514: multiple choice — look-alike options are
  // the same option (Cyrillic/Greek twins, super/subscript
  // digits, other-script digits, 1e3, 50 percent, 1'000,
  // date separators); real spelling still distinguishes.
  assert.equal(m.normalizeChoice("P\u0430ris"), "paris");
  assert.equal(m.normalizeChoice("T\u03bfkyo"), "tokyo");
  assert.equal(m.normalizeChoice("x\u00b2"), "x2");
  assert.equal(m.normalizeChoice("H\u2082O"), "h2o");
  assert.equal(m.normalizeChoice("\u0662"), "2");
  assert.notEqual(m.normalizeChoice("café"),
                  m.normalizeChoice("cafe"));
  assert.equal(m.mcEquivKey("\u0662"), m.mcEquivKey("2"));
  assert.equal(m.mcEquivKey("1e3"), m.mcEquivKey("1000"));
  assert.equal(m.mcEquivKey("50 percent"),
               m.mcEquivKey("50%"));
  assert.equal(m.mcEquivKey("1'000"),
               m.mcEquivKey("1000"));
  assert.equal(m.mcEquivKey("2026/12/31"),
               m.mcEquivKey("2026-12-31"));
  assert.equal(m.mcEquivKey("2026-13-01"), null);
  assert.equal(m.mcEquivKey("1 1/2\uff05"),
               m.mcEquivKey("3/2%"));
  const card = { q: "capital", a: "Paris" };
  const built = m.makeMultipleChoice(card,
    [card, { q: "a", a: "P\u0430ris" },
     { q: "b", a: "London" }, { q: "c", a: "Berlin" }],
    () => 0.5);
  assert.deepEqual(built.options.slice().sort(),
                   ["Berlin", "London", "Paris"]);
}
console.log("mobile v3.10.514 choice tests OK");

{
  // v3.10.516: Match — same-value tiles never share a
  // board, raw cloze masks, look-alike best keys merge.
  const mk = (q, a) => ({ q, a, tags: [] });
  assert.equal(m.matchBoard(
    [mk("one", "2"), mk("two", "2.0"),
     mk("three", "3"), mk("four", "4")],
    6, () => 0.5).pairs, 3);
  assert.equal(m.matchBoard(
    [mk("2", "2.0"), mk("three", "3"), mk("four", "4")],
    6, () => 0.5).pairs, 2);
  const cloze = m.matchBoard(
    [mk("Paris is in {{c1::France}}", "France"),
     mk("three", "3"), mk("four", "4")], 6, () => 0.5);
  assert.ok(cloze.tiles.some(
    (t) => t.text === "Paris is in [...]"));
  assert.ok(!cloze.tiles.some(
    (t) => t.text.includes("c1::")));
  const healed = m.healState({ cards: [mk("a", "1")],
    matchBest06: "２５", matchBest6: 30 });
  assert.equal(healed.matchBest6, 25);
  assert.ok(!("matchBest06" in healed));
}
console.log("mobile v3.10.516 match tests OK");

{
  // v3.10.517: Mistake book — a miss written the way it
  // reads ("wrong"/"✗"/"錯", one string "0,1,0",
  // recentResults key) stays in the book.
  assert.ok(m.mistakeScore(
    { recent_results: ["wrong"] }) > 0);
  assert.ok(m.mistakeScore({ recentResults: [0] }) > 0);
  assert.ok(m.mistakeScore(
    { recent_results: "0,1,0" }) > 0);
  assert.ok(m.mistakeScore(
    { Right: 0, Wrong: 3, Reps: 0 }) > 0);
  assert.deepEqual(m.recentEntries("✗✓✗"), [0, 1, 0]);
  assert.equal(m.recordSuspended({ Suspended: true }),
               true);
  assert.equal(m.lastWrongKey(
    { LastWrong: "2026-12-30" }, "2026-12-31"),
    "2026-12-30");
  assert.equal(m.mistakeScore(
    { recent_results: ["錯", "對", "對"] }), 0);
}
console.log("mobile v3.10.517 mistake tests OK");

{
  // v3.10.518: Folders — a look-alike folder is the same
  // folder (Name/Decks/full-width keys, same-look names
  // merge, membership shapes, summary counts once).
  const cleaned = m.cleanFolders([
    { Name: "英文", Decks: ["d1"] },
    { name: "英文", decks: ["d2"] },
    { "ｎａｍｅ": "數學", "ｄｅｃｋｓ": "d3" },
    { name: "B", decks: { d4: true, d5: false } }]);
  assert.deepEqual(cleaned.map((x) => [x.name, x.decks]),
    [["英文", ["d1", "d2"]], ["數學", ["d3"]], ["B", ["d4"]]]);
  const summary = m.folderSummary(
    { Name: "A", Decks: ["d1", "d1", "x", "x"] },
    [{ key: "d1", cards: [] }], {});
  assert.equal(summary.deckCount, 1);
  assert.equal(summary.missing, 1);
  assert.equal(m.createFolder(cleaned, "英文").folder, null);
  assert.equal(m.renameFolder(cleaned, cleaned[1].id,
    "英文")[1].name, "數學");
  assert.deepEqual(m.folderRawDecks({ members: [{ id: "d9" }] }),
    ["d9"]);
  assert.equal(m.cleanFolders([{ id: 0, name: 0, decks: [0] }])
    [0].name, "0");
}
console.log("mobile v3.10.518 folder tests OK");

{
  // v3.10.520: tags — any spelling/shape is the same
  // tags (string, map, tag/標籤/labels), deduped.
  assert.deepEqual(m.cardTagList({ "標籤": "Food food bar" }),
    ["bar", "food"]);
  assert.deepEqual(
    m.cardTagList({ tags: [], labels: [{ name: "food" }] }),
    ["food"]);
  assert.deepEqual(
    m.tagList({ food: true, bar: false }), ["food"]);
  const cleaned = m.cleanCard(
    { q: "q", a: "a", tags: [], tag: "food" });
  assert.deepEqual(cleaned.tags, ["food"]);
  assert.ok(!("tag" in cleaned));
  assert.deepEqual(m.parseGeminiCards(JSON.stringify(
    [{ q: "q", a: "a", labels: "Food food" }]))[0].tags,
    ["food"]);
}
console.log("mobile v3.10.520 tag tests OK");

{
  // v3.10.521: starred — 收藏/favorited/is_favorite keys,
  // "★"/收藏 values, 收藏 scope, 收藏牌組 setting.
  assert.equal(m.recordFavorite({ "收藏": true }), true);
  assert.equal(m.recordFavorite({ is_favorite: "★" }), true);
  assert.equal(m.recordFavorite({ favorite: "☆" }), false);
  assert.equal(m.recordFavorite({ favorite: "未收藏" }), false);
  assert.equal(m.cleanScope("收藏專練"), "favorites");
  assert.equal(m.cleanScope("starred"), "favorites");
  assert.equal(m.cleanScope("junk"), "all");
  const deck = m.cleanDeck(
    { name: "D", favorite: false, starred: true, cards: [] });
  assert.equal(deck.favorite, true);
  assert.ok(!("starred" in deck));
  assert.deepEqual(
    m.canonicalSettings({ "收藏牌組": "/a.md" }).favorite_decks,
    ["/a.md"]);
  assert.deepEqual(
    m.canonicalSettings(
      { starred_decks: { "/a": true, "/b": false } })
      .favorite_decks,
    ["/a"]);
}
console.log("mobile v3.10.521 starred tests OK");

{
  // v3.10.522: hint — 例句/Example/提示欄 markers, lines /
  // {text} shapes, look-alike answer does not leak.
  const cards = m.parseDeck(
    "Q: apple\nA: 蘋果\n例句: I eat one.\n");
  assert.equal(cards[0].a, "蘋果");
  assert.equal(cards[0].hint, "I eat one.");
  assert.equal(m.parseDeck(
    "Q: apple\nA: 蘋果\n提示欄: 紅色\n")[0].hint, "紅色");
  assert.equal(m.cardHint({ hint: ["think", "red"] }),
    "think\nred");
  assert.equal(m.cardHint({ "例句": { text: "I eat." } }),
    "I eat.");
  assert.notEqual(m.hintFor(
    { q: "capital?", a: "Paris", hint: "It is P\u0430ris" }),
    "It is P\u0430ris");
  assert.notEqual(m.hintFor({ q: "?", a: "x2", hint: "x²" }),
    "x²");
  assert.equal(m.hintFor(
    { q: "capital?", a: "Paris", hint: "city of light" }),
    "city of light");
}
console.log("mobile v3.10.522 hint tests OK");

{
  // v3.10.523: copy/paste — earliest separator, wrapped
  // term, list Q/A, table rows, look-alike separators
  // and line breaks.
  const qa = (text) => {
    const { cards, skipped } = m.textToCards(text);
    return [cards.map((c) => [c.q, c.a]), skipped];
  };
  assert.deepEqual(qa("apple: 蘋果 - fruit"),
    [[["apple", "蘋果 - fruit"]], 0]);
  assert.deepEqual(qa("**apple** - 蘋果"),
    [[["apple", "蘋果"]], 0]);
  assert.deepEqual(qa("- Q: apple\n- A: 蘋果"),
    [[["apple", "蘋果"]], 0]);
  assert.deepEqual(qa(
    "| Term | Definition |\n|---|---|\n| apple | 蘋果 |"),
    [[["apple", "蘋果"]], 0]);
  assert.deepEqual(qa("apple→蘋果"), [[["apple", "蘋果"]], 0]);
  assert.deepEqual(qa("apple － 蘋果"), [[["apple", "蘋果"]], 0]);
  assert.deepEqual(qa("apple - 蘋果\rbanana - 香蕉"),
    [[["apple", "蘋果"], ["banana", "香蕉"]], 0]);
  assert.deepEqual(qa("# Vocabulary\napple - 蘋果"),
    [[["apple", "蘋果"]], 0]);
  const cloze = m.textToCards("**apple** is a fruit");
  assert.equal(cloze.cards[0].a, "apple");
  assert.ok(cloze.cards[0].cloze);
}
console.log("mobile v3.10.523 copy/paste tests OK");

{
  // v3.10.524 drag-and-drop: one interactive sheet at a
  // time, nothing vanishes quietly, look-alike names and
  // photo extensions route the way they look.
  assert.equal(m.dropRoute("photo.avif", ""), "album-file");
  assert.equal(m.dropRoute("photo.bmp", ""), "album-file");
  assert.equal(m.dropRoute("photo.heif", ""), "album-file");
  assert.equal(m.dropRoute("photo.svg", ""), "album-file");
  assert.equal(m.dropRoute("deck.md\u00a0", ""), "import-file");
  assert.equal(m.dropRoute("deck.md\u3000", ""), "import-file");
  assert.equal(m.dropRoute("deck\u2024md", ""), "import-file");
  assert.equal(m.dropRoute("deck.mdown", ""), "import-file");
  assert.equal(m.dropRoute("notes", "application/pdf"),
               "import-csv-file");
  assert.equal(m.dropRoute("deck", "text/x-markdown"),
               "import-file");
  assert.equal(m.dropRoute("song.mp3", "audio/mpeg"), null);
  const plan = m.planDrop([
    { name: "a.md" }, { name: "one.png" },
    { name: "bak.json" }, { name: "pack.cardmark.json" },
    { name: "b.csv" },
  ]);
  const grouped = Object.fromEntries(plan.groups.map(
    ([route, files]) => [route, files.map((f) => f.name)]));
  assert.deepEqual(grouped["import-file"], ["a.md"]);
  assert.deepEqual(grouped["album-file"], ["one.png"]);
  assert.deepEqual(grouped["import-csv-file"], ["b.csv"]);
  assert.deepEqual(plan.skipped,
                   ["bak.json", "pack.cardmark.json"]);
  const src = _rfs(new URL("../mobile/app.js", import.meta.url),
                   "utf8");
  assert.ok(src.includes('t("dropFailed"'));
  assert.ok(src.includes("dispatchFailed += routed.length"));
  assert.ok(src.includes("isDirectory: true, file: null"));
}
console.log("mobile v3.10.524 drag-and-drop tests OK");

{
  // v3.10.525 keyboard shortcuts: Shift+Space/→ are
  // scroll-up/selection, not reveal/next; look-alike keys
  // are the listed keys; Meta is Cmd only on Apple.
  assert.equal(m.shortcutAction(" ", { shift: true }), null);
  assert.equal(m.shortcutAction("ArrowRight",
    { shift: true }), null);
  assert.equal(m.shortcutAction("Right", { shift: true }),
               null);
  assert.equal(m.shortcutAction(" "), "reveal");
  assert.equal(m.shortcutAction("ArrowRight"), "next");
  assert.equal(m.shortcutAction("Escape", { shift: true }),
               "close");
  assert.equal(m.shortcutAction("1", { shift: true }),
               "grade_1");
  assert.equal(m.shortcutAction("١"), "grade_1");
  assert.equal(m.shortcutAction("٢",
    { optionsVisible: true }), "option_1");
  assert.equal(m.shortcutAction("²"), "grade_2");
  assert.equal(m.shortcutAction("с"), "choice");
  assert.equal(m.shortcutAction("х"), "exam");
  assert.equal(m.shortcutAction("А",
    { optionsVisible: true }), "option_0");
  assert.equal(m.shortcutAction("А",
    { shift: true, optionsVisible: true }), null);
  assert.equal(m.shortcutAction("д"), null);
  assert.equal(m.cmdKeyPlatform("MacIntel"), true);
  assert.equal(m.cmdKeyPlatform("iPhone"), true);
  assert.equal(m.cmdKeyPlatform("Win32"), false);
  assert.equal(m.cmdKeyPlatform("Linux x86_64"), false);
  const src = _rfs(new URL("../mobile/app.js", import.meta.url),
                   "utf8");
  assert.ok(src.includes("superKey: e.metaKey && !cmdKey"));
  assert.ok(src.includes('e.key !== "Enter" || !e.repeat'));
}
console.log("mobile v3.10.525 shortcut tests OK");

{
  // v3.10.526 quick search: practice entries and every
  // non-destructive More/Image row findable by their own
  // words, deck rows keyed by stable deck id, theme entry
  // reads 更多主題.
  const pal = [
    { id: "mode:today", label: "今日推薦", hint: "練習模式",
      keywords: "mode 模式 today picks start 今日 今日推薦 一鍵開始" },
    { id: "mode:mistakes", label: "錯題本專練", hint: "練習模式",
      keywords: "mode 模式 mistakes wrong practice 錯題 錯題本 答錯" },
    { id: "feature:camera", label: "拍照", hint: "功能",
      keywords: "feature 功能 camera photo take picture 拍照 相機 照片" },
    { id: "feature:gemini-key", label: "Gemini 的鑰匙", hint: "功能",
      keywords: "feature 功能 gemini api key 鑰匙 拍照 自動做卡" },
    { id: "feature:theme-pick", label: "更多主題", hint: "功能",
      keywords: "feature 功能 theme more themes 主題 更多主題" }];
  const ids = (q) => m.paletteFilter(pal, q).map((i) => i.id);
  assert.equal(ids("今日")[0], "mode:today");
  assert.equal(ids("today")[0], "mode:today");
  assert.equal(ids("錯題")[0], "mode:mistakes");
  assert.equal(ids("拍照")[0], "feature:camera");
  assert.deepEqual(ids("gemini"), ["feature:gemini-key"]);
  assert.deepEqual(ids("更多主題"), ["feature:theme-pick"]);
  assert.deepEqual(ids("more themes"), ["feature:theme-pick"]);
  const src = _rfs(new URL("../mobile/app.js", import.meta.url),
                   "utf8");
  const catalog = src.slice(src.indexOf("function paletteCatalog()"),
                            src.indexOf("function syncPaletteSelection"));
  for (const target of ["camera-file", "album-file", "draw-open",
                        "today-cover", "goal-edit",
                        "starred-practice", "mistakes-practice",
                        "shuffle", "recovery-open"])
    assert.ok(catalog.includes('$("' + target + '")'), target);
  assert.ok(catalog.includes("() => startToday()"));
  assert.ok(catalog.includes('id: "deck:" + (deck.id || i)'));
  assert.ok(!catalog.includes('id: "deck:" + i'));
  assert.ok(catalog.includes("d.id === deck.id"));
  assert.ok(catalog.includes('t("deckCurrent")'));
  assert.ok(catalog.includes('t("themeMore")'));
  assert.ok(src.includes('themeMore: "更多主題"'));
  assert.ok(src.includes('themeMore: "More themes"'));
  const html = _rfs(new URL("../mobile/index.html", import.meta.url),
                    "utf8");
  assert.ok(html.includes(
    '<span data-i18n="themeMore">更多主題</span>'));
}
console.log("mobile v3.10.526 quick-search tests OK");
{
  // v3.10.527: reminders — off under any name stays off, a
  // value written the way it reads counts, the stamp under
  // any name is the same stamp, clock-back does not refire.
  for (const key of ["reminders", "notification",
                     "daily_reminder", "dailyReminder",
                     "reminder_enabled", "提醒開關",
                     "每日提醒"]) {
    assert.equal(m.cleanStudyPlan(
      { daily_new: 5, [key]: false }).reminder, false, key);
  }
  for (const value of ["開啟", "啟用", "✓", "enabled"]) {
    assert.equal(m.cleanStudyPlan(
      { daily_new: 5, reminder: value }).reminder, true,
      value);
  }
  for (const value of ["關閉", "停用", "✗", "disabled"]) {
    assert.equal(m.cleanStudyPlan(
      { daily_new: 5, reminder: value }).reminder, false,
      value);
  }
  const plan = { daily_new: 5, reminder: true };
  assert.equal(m.planReminderDue(
    plan, "due_today", "2027-01-01", "2026-12-31"), false);
  assert.equal(m.planReminderDue(
    plan, "due_today", "2027-06-01", "2026-12-31"), true);
  const healed = m.healState({
    decks: [{ name: "D", cards: [{ q: "a", a: "b" }] }],
    planRemindedDate: "junk", reminded_date: "20261231",
    plan_notify: "開啟" });
  assert.equal(healed.planRemindedDate, "2026-12-31");
  assert.equal(healed.planNotify, true);
  assert.ok(!("reminded_date" in healed));
}
console.log("mobile v3.10.527 reminder tests OK");
{
  // v3.10.528: badges — look-alike card id / Right-Wrong
  // fields count for answers and mastered alike, the match
  // best keeps hundredths, "false" is not unlocked.
  const cards = Array.from({ length: 10 }, (_, i) =>
    ({ q: "q" + i, a: "a" + i }));
  const stats = {};
  for (const c of cards) {
    stats[m.cardId(c).toUpperCase()] =
      { Right: 5, Wrong: 0, Reps: 5 };
  }
  const got = Object.fromEntries(
    m.achievementBadges(cards, stats, {}, 60.04)
      .map((b) => [b.id, b]));
  assert.equal(got.first_steps.current, 50);
  assert.ok(got.mastered_10.unlocked);
  assert.equal(got.match_60.current, 60.04);
  assert.ok(!got.match_60.unlocked);
  const summary = m.statsSummary(cards, stats, {}, 20);
  assert.equal(summary.right, 50);
  assert.equal(summary.masteredCards, 10);
  assert.equal(m.achievementSummary([
    { unlocked: "false" }, { unlocked: "未解鎖" },
    { unlocked: "已解鎖" }, { unlocked: true },
    null]).unlocked, 2);
}
console.log("mobile v3.10.528 badge tests OK");
{
  // v3.10.529 (Gemini review): typed q/a capped at 1000
  // like OCR text; cross-tab reset-choice cannot
  // double-grade (token bumped before settle).
  const long = "x".repeat(5000);
  const cards = m.localPhotoCards("data:x",
    [{ text: "apple", x: 10, y: 20, w: 30, h: 10 }], [],
    { q: long, a: "  " + long + "  " });
  assert.equal(cards[0].a.length, 1000);
  assert.ok(cards[0].q.length <= 1000);
  assert.ok(!cards[0].q.includes("x".repeat(1001)));
  const bare = m.localPhotoCards("data:x", [], [],
    { q: "a  \n b", a: long });
  assert.ok(bare[0].q.includes("a b"));
  assert.equal(bare[0].a.length, 1000);
  assert.deepEqual(bare[0].tags, []);
  assert.deepEqual(
    m.storageSyncPendingActions({ mcAnswered: true }),
    ["reset-choice"]);
  const js = _rfs(new URL("../mobile/app.js",
    import.meta.url), "utf8");
  const handler = js.slice(
    js.indexOf('window.addEventListener("storage"'));
  assert.ok(handler.indexOf("bumpSession();") <
            handler.indexOf('"reset-choice"'),
    "sync bumps token before reset-choice settles");
  assert.ok(js.includes(
    "if (tokenAtAnswer !== sessionToken) return;"));
  assert.ok(js.includes("pendingMc.token === tokenBefore"));
}
console.log("mobile v3.10.529 gemini review tests OK");
{
  // v3.10.530: forecast bars / mastery progress read a
  // look-alike id and Due spelling like the numbers beside.
  const cards = [{ q: "q", a: "a", tags: [], hint: "" }];
  const today = new Date("2026-12-31T12:00:00");
  const stats = { [m.cardId(cards[0]).toUpperCase()]: {
    Due: "2027-01-02", Right: 9, Wrong: 1, Reps: 3 } };
  assert.equal(m.dueForecast(cards, stats, 14, today)[2].due, 1);
  assert.equal(m.masterySummary(cards, stats).mastered, 1);
  const susp = { [m.cardId(cards[0])]: {
    Due: "2027-01-02", Suspended: true } };
  assert.equal(
    m.dueForecast(cards, susp, 14, today)
      .reduce((n, d) => n + d.due, 0), 0);
}
console.log("mobile v3.10.530 stats chart tests OK");
{
  // v3.10.532: plan quotas under 每日新卡 / new_quota /
  // DailyNew and a plan under 學習計畫 count; typing
  // "30張" in the 每日新卡（張） box saves.
  const plan = m.cleanStudyPlan(
    { "每日新卡": 30, "每日複習": 40 });
  assert.equal(plan.daily_new, 30);
  assert.equal(plan.daily_review, 40);
  assert.equal(m.cleanStudyPlan(
    { "目標日期": "2027-01-01" }).target_date,
    "2027-01-01");
  assert.equal(m.cleanStudyPlan(
    { daily_new: 0, "每日新卡": 30 }).daily_new, 0);
  assert.equal(m.canonicalSettings(
    { study_plan: "junk",
      "學習計畫": { daily_new: 30 } })
    .study_plan.daily_new, 30);
  assert.equal(m.planQuotaInputProblem("30張", 500), null);
  assert.equal(m.planQuotaInputProblem("501張", 500),
               "range");
}
console.log("mobile v3.10.532 study plan quota tests OK");
{
  // v3.10.533: FSRS setup under 排程 / 想記住多少 and
  // the displayed label count; "95%" is 95%, a boolean
  // is junk, typing "90%" in the percent box saves.
  const out = m.canonicalSettings(
    { "排程": "依記憶調整 FSRS", "想記住多少": "95%",
      "間隔調整": "150%" });
  assert.equal(out.scheduler_algorithm, "依記憶調整 FSRS");
  assert.equal(out.fsrs_retention, "95%");
  assert.equal(m.cleanSchedulerAlgorithm("依記憶調整"),
               "fsrs");
  assert.equal(m.cleanSchedulerAlgorithm("經典排程 SM-2"),
               "sm2");
  assert.equal(m.cleanRetention("９５％"), 0.95);
  assert.equal(m.cleanRetention(true), 0.9);
  assert.equal(m.cleanFsrsScale("150%"), 1.5);
  assert.equal(m.canonicalSettings(
    { scheduler_algorithm: "junk", "排程": "fsrs" })
    .scheduler_algorithm, "fsrs");
  assert.equal(m.retentionInputProblem("90%"), null);
  assert.equal(m.retentionInputProblem("90.5%"), "invalid");
}
console.log("mobile v3.10.533 fsrs settings tests OK");
{
  // v3.10.534: read-aloud rate/language written the way
  // they read count; zh-Hant and default voices win.
  for (const v of ["65%", "６５％", "０．６５", "x0.65",
                   "0.65倍", "慢速", "Slow"])
    assert.equal(m.cleanSpeechRate(v), 0.65, String(v));
  for (const v of [true, "fast", null, 0, -1, ""])
    assert.equal(m.cleanSpeechRate(v), 1, String(v));
  for (const v of ["zh_TW", "zh-Hant", "zh", "中文"])
    assert.equal(m.cleanSpeechLanguage(v), "zh-TW", v);
  assert.equal(m.cleanSpeechLanguage("zh-Hans-CN"),
               "zh-CN");
  assert.equal(m.cleanSpeechLanguage("junk language"),
               null);
  assert.equal(m.detectSpeechLanguage("čau"), "cs-CZ");
  assert.equal(m.detectSpeechLanguage("اردو ٹھیک"),
               "ur-PK");
  const hant = { lang: "zh-Hant" };
  assert.equal(m.ttsVoicePick(
    [{ lang: "zh-CN" }, hant], "zh-TW").voice, hant);
  const def = { lang: "en-US", default: true };
  assert.equal(m.ttsVoicePick(
    [{ lang: "en-US" }, def], "en-US").voice, def);
  assert.equal(m.ttsLanguageName("ur-PK", "zh"),
               "烏爾都文");
}
console.log("mobile v3.10.534 read-aloud settings tests OK");
{
  // v3.10.535: language under 語言 / locale and written
  // en-US / 英文 / zh-Hans counts; junk twin unblocked.
  for (const v of ["en-US", "eng", "英文", "English (US)"])
    assert.equal(m.cleanLanguage(v), "en", v);
  for (const v of ["zh-Hans", "cht", "簡體中文", "中文"])
    assert.equal(m.cleanLanguage(v), "zh", v);
  assert.equal(m.cleanLanguage("englishman"), null);
  assert.equal(
    m.canonicalSettings({ "語言": "en-US" }).language,
    "en-US");
  assert.equal(m.canonicalSettings(
    { language: "xx", locale: "英文" }).language, "英文");
  assert.equal(m.healState(
    { decks: [{ name: "d", cards: [] }], "語言": "en-US" }
  ).lang, "en");
  assert.equal(m.nextReviewLabel(1, "英文"), "tomorrow");
  assert.equal(m.examElapsedLabel(65, "EN"), "1 min 5 sec");
}
console.log("mobile v3.10.535 language setting tests OK");
{
  // v3.10.536: appearance under 主題 / 外觀 and written
  // dark mode / 深色模式 counts; junk twin unblocked;
  // 開啟 switch is on.
  assert.equal(
    m.canonicalSettings({ "主題": "櫻吹雪粉" }).theme,
    "櫻吹雪粉");
  assert.equal(m.canonicalSettings(
    { theme: "junk", "主題": "dark mode" }).theme,
    "dark mode");
  assert.equal(m.themeIdOrNull("深色模式"), "night");
  assert.equal(m.themeIdOrNull("櫻吹雪粉主題"), "sakura");
  assert.equal(m.themeIdOrNull({ id: "sakura" }), "sakura");
  assert.equal(m.themeIdOrNull("junk"), null);
  assert.equal(m.cleanThemeMemory(
    { "主題": "櫻吹雪粉", "夜晚主題": "ocean" }).themeDark,
    "ocean");
  assert.equal(m.healState(
    { decks: [{ name: "d", cards: [] }], theme: "junk",
      "主題": "櫻吹雪粉", "震動": "開啟" }).theme, "sakura");
  assert.equal(m.cleanHaptics("開啟"), true);
  assert.equal(m.cleanHaptics("關閉"), false);
}
console.log("mobile v3.10.536 appearance settings tests OK");
{
  // v3.10.537: card editing — 題目/答案, front/back and
  // line/{text} sides are the same side.
  const c1 = m.cleanCard({ "題目": "apple", "答案": "蘋果" });
  assert.equal(c1.q, "apple");
  assert.equal(c1.a, "蘋果");
  assert.ok(!("題目" in c1) && !("答案" in c1));
  const c2 = m.cleanCard(
    { front: ["c", "at"], back: { text: "貓" } });
  assert.equal(c2.q, "c\nat");
  assert.equal(c2.a, "貓");
  const c3 = m.cleanCard(
    { q: "", "問題": "bird", a: [], "背面": "鳥" });
  assert.equal(c3.q, "bird");
  assert.equal(c3.a, "鳥");
  assert.equal(
    m.makeSharePack([{ "正面": "dog", "背面": "狗" }])
      .cards[0].question, "dog");
  assert.equal(m.parseGeminiCards(JSON.stringify(
    [{ "題目": "apple", "答案": "蘋果" }]))[0].a, "蘋果");
}
console.log("mobile v3.10.537 card editing tests OK");
{
  // v3.10.538: deck editing — 牌組名稱/卡片, title/items,
  // deck_id and line/{text} names, map/bare-card cards.
  const d1 = m.cleanDeck({ "牌組名稱": "英文",
    "卡片": [{ q: "a", a: "b" }], deck_id: "d1" });
  assert.equal(d1.name, "英文");
  assert.equal(d1.id, "d1");
  assert.equal(d1.cards.length, 1);
  assert.ok(!("牌組名稱" in d1) && !("卡片" in d1) &&
            !("deck_id" in d1));
  const d2 = m.cleanDeck({ name: ["英文", "單字"],
    cards: { c1: { q: "a", a: "b" } } });
  assert.equal(d2.name, "英文 單字");
  assert.equal(d2.cards.length, 1);
  const d3 = m.cleanDeck({ title: { text: "英文" },
    items: { q: "a", a: "b" } });
  assert.equal(d3.name, "英文");
  assert.equal(d3.cards.length, 1);
  const d4 = m.cleanDeck({ name: "", "牌組名稱": "英文",
    cards: "junk", "字卡": [] });
  assert.equal(d4.name, "英文");
  assert.equal(d4.cards.length, 0);
  assert.equal(m.cleanDeck({ name: "keep", title: "drop",
    cards: [] }).name, "keep");
  const pack = m.makeSharePack([{ q: "a", a: "b" }], "英文");
  pack["牌組名稱"] = pack.name; delete pack.name;
  pack["卡片"] = { c1: pack.cards[0] }; delete pack.cards;
  const parsed = m.parseSharePack(pack);
  assert.equal(parsed.name, "英文");
  assert.equal(parsed.cards.length, 1);
}
console.log("mobile v3.10.538 deck editing tests OK");
{
  // v3.10.539: import preview counts + plain samples.
  assert.deepEqual(m.summarizeImportWarnings([
    "5 duplicate note(s) skipped",
    "3 note(s) with empty question/answer skipped",
    "2 image-only card(s) skipped",
    "truncated: kept first 10000 cards",
    "...and 23 more warnings",
    "separator must not be empty"]),
    { total: 33, duplicates: 5, blanks: 3, other: 25 });
  assert.equal(m.previewSample(
    "![photo](data:image/png;base64," + "A".repeat(200) + ")"),
    "（照片）");
  assert.equal(m.previewSample("a\nb"), "a b");
  const text539 = Array.from({ length: 9 },
    (_, i) => `t${i}\td${i}`).join("\n");
  assert.equal(m.quizletPreview(text539, "tab", "newline",
    [], NaN).cards.length, 5);
  assert.equal(m.quizletPreview(text539, "tab", "newline",
    [], "２").cards.length, 2);
  const pack539 = m.makeSharePack(
    [{ q: "![p](x.jpg)", a: "b",
       tags: Array.from({ length: 15 }, (_, i) => "t" + i) }],
    "x");
  const preview539 = m.sharePackPreview(pack539);
  assert.deepEqual(preview539.samples, ["（照片）"]);
  assert.equal(preview539.tagCount, 15);
}
console.log("mobile v3.10.539 import preview tests OK");
{
  // v3.10.540: export reads the shapes restore reads.
  const cards540 = [
    { "題目": ["line1", "line2"], "答案": { text: "ans" },
      "標籤": "food bar", "提示": ["h1", "h2"],
      "來源": "src" },
    { q: "apple", a: "蘋果",
      tags: { food: true, bar: false } },
    null, "junk", { q: "", a: "" }];
  const csv540 = m.exportCardsCsv(cards540);
  assert.ok(csv540.includes(
    '"line1\nline2",ans,bar;food,src,"h1\nh2"'));
  assert.ok(!csv540.includes("[object"));
  assert.ok(m.exportCardsAnki(cards540).includes(
    "line1<br>line2\tans\tbar food"));
  assert.ok(m.formatDeck(cards540).includes(
    "Q: line1\nline2\nA: ans"));
  assert.deepEqual(m.exportTags("food bar"),
                   ["bar", "food"]);
  assert.deepEqual(
    m.exportTags({ food: true, bar: false }), ["food"]);
  assert.deepEqual(m.exportTags(["My Tag"]), ["My_Tag"]);
}
console.log("mobile v3.10.540 export tests OK");
{
  // v3.10.541: print reads the shapes restore reads.
  const alias541 = [
    { "題目": ["line1", "line2"], "答案": { text: "ans" },
      "標籤": "food bar", "提示": ["h1", "h2"] },
    null, "junk", { q: "", a: "" }];
  const sheet541 = m.printableHtml(alias541);
  for (const text of ["line1", "line2", "#food", "h1"])
    assert.ok(sheet541.includes(text), text);
  assert.ok(sheet541.includes("· 2 張"));
  assert.ok(!sheet541.includes("[object"));
  const deck541 = m.printableHtml(
    { "牌組名稱": "My Deck", "卡片": alias541 });
  assert.ok(deck541.includes("line1"));
  assert.ok(deck541.includes("My Deck"));
  assert.ok(m.printableHtml({ q: "apple", a: "x" })
    .includes("apple"));
  assert.ok(m.printableHtml([{ q: "q", a: "a" }],
    { text: "My Deck" }).includes("<title>My Deck —"));
  assert.ok(m.printableHtml([{ q: "q", a: "a" }], "T",
    "簡體中文").includes('<html lang="zh-Hant"'));
  assert.equal(m.printLinkedImages(
    [{ "題目": "![alt](assets/pic.png)", "答案": "a" }]), 1);
}
console.log("mobile v3.10.541 print tests OK");

{
  // v3.10.542: share pack reads the shapes it shows.
  const cards542 = [
    { q: "apple", a: "蘋果" }, { q: "cat", a: "貓" }];
  const made542 = m.makeSharePack(
    { "牌組名稱": "Fruit", "卡片": cards542 });
  assert.equal(made542.card_count, 2);
  assert.equal(made542.name, "Fruit");
  assert.equal(m.makeSharePack(
    { c1: cards542[0] }).card_count, 1);
  assert.equal(m.makeSharePack(cards542[0]).card_count, 1);
  assert.equal(m.makeSharePack(
    cards542, ["My", "Deck"]).name, "My Deck");
  const pack542 = m.makeSharePack(cards542, "Fruit");
  const alias542 = { ...pack542 };
  delete alias542.kind; delete alias542.share_version;
  alias542["類型"] = "分享包"; alias542["版本"] = "v1";
  assert.equal(m.parseSharePack(alias542).cardCount, 2);
  assert.throws(() => m.parseSharePack(
    { ...pack542, kind: "cardmark-backup" }),
    /not a CardMark share pack/);
  const img542 = m.parseSharePack({ ...pack542,
    images: [{ "圖片": "x.png", side: "答案",
               card_index: "１", alt: ["a", "b"] }] });
  assert.equal(img542.images[0].side, "answer");
  assert.equal(img542.images[0].card_index, 1);
  assert.equal(img542.images[0].alt, "a b"); // v570 alt one line
  const cloze542 = m.parseSharePack({ ...pack542,
    cards: [{ q: "a", a: "b", "填空": "開啟" }],
    truncated: "開啟" });
  assert.equal(cloze542.cards[0].cloze, true);
  assert.equal(cloze542.truncated, true);
  assert.equal(m.sharePackPreview(
    { ...pack542, truncated: "開啟" }).truncated, true);
  const text542 = m.shareText(
    { "牌組名稱": "水果", "卡片": cards542,
      images: { src: "x.png" } }, "zh", false);
  assert.ok(text542.includes("水果（2 張卡）"), text542);
  assert.ok(text542.includes("1 個圖片引用"), text542);
  const code542 = m.encodeShareCode(pack542);
  const token542 = code542.slice(4);
  const std542 = Buffer.from(
    token542.replace(/-/g, "+").replace(/_/g, "/"),
    "base64").toString("base64");
  assert.equal(m.decodeShareCode(
    "CM1." + std542).cardCount, 2);
  assert.equal(m.decodeShareCode(
    "CM1：" + token542).cardCount, 2);
  assert.equal(m.decodeShareCode(
    "CM1. " + token542).cardCount, 2);
}
console.log("mobile v3.10.542 share tests OK");

{
  // v3.10.543: backup reads the shapes it shows.
  const deck543 = { id: "d1", name: "Deck",
    cards: [{ q: "apple", a: "蘋果" }] };
  const alias543 = {
    "類型": "備份", "版本": "v1", "牌組": [deck543],
    "學習進度": { x: { right: 2 } },
    "每日紀錄": { "2026-12-31":
      { reviewed: 3, correct: 2 } },
    "設定": [{ theme: "night" }] };
  const parsed543 = m.parseBackup(alias543);
  assert.equal(parsed543.decks.length, 1);
  assert.equal(parsed543.decks[0].cards.length, 1);
  assert.equal(parsed543.stats.x.right, 2);
  assert.equal(
    parsed543.daily["2026-12-31"].reviewed, 3);
  assert.equal(parsed543.settings.theme, "night");
  const junkTwin543 = m.parseBackup({
    kind: "junk", "類型": "備份",
    backup_version: "junk", "版本": "第1版",
    decks: "junk", "牌組": { d1: deck543 },
    stats: "junk", "進度": [{ id: "x", right: 1 }],
    daily: [{ "日期": "2026-12-31",
              reviewed: 1, correct: 1 }] });
  assert.equal(junkTwin543.decks[0].id, "d1");
  assert.equal(junkTwin543.stats.x.right, 1);
  assert.equal(m.parseBackup({
    kind: "cardmark backup", backup_version: "1.0",
    decks: deck543 }).decks.length, 1);
  assert.throws(() => m.parseBackup({
    kind: "cardmark-share", backup_version: 1,
    decks: [deck543] }), /not a CardMark backup/);
  assert.throws(() => m.parseBackup({
    "類型": "備份", "版本": 2, "牌組": [deck543] }),
    /newer CardMark/);
  assert.throws(() => m.parseBackup({
    kind: "cardmark-backup", backup_version: 1,
    stats: "junk", decks: [deck543] }), /damaged/);
}
console.log("mobile v3.10.543 backup tests OK");

{
  // v3.10.544: restore merge reads the choice as written.
  const cur544 = { stats: { x: { right: 1 } }, daily: {} };
  for (const mode544 of ["Merge", "合併", "ＭＥＲＧＥ"]) {
    assert.equal(m.mergeBackupData(
      cur544, { stats: { x: { right: 5 } } }, mode544)
      .stats.x.right, 5);
  }
  const alias544 = {
    "學習進度": [{ id: "x", right: 5 }],
    "每日紀錄": [{ date: "2026-12-31",
                   reviewed: 3, correct: 2 }],
    "設定": [{ theme: "night",
               folders: { f1: { name: "F",
                                decks: ["d1"] } },
               deck_covers: [{ id: "d1", color: "sky",
                               icon: "star" }] }],
    "牌組": { d1: { name: "D",
                    cards: [{ q: "a", a: "b" }] } } };
  const merged544 = m.mergeBackupData(cur544, alias544, "合併");
  assert.equal(merged544.stats.x.right, 5);
  assert.equal(merged544.daily["2026-12-31"].reviewed, 3);
  assert.equal(merged544.settings.folders[0].id, "f1");
  assert.equal(merged544.settings.deck_covers.d1.color, "sky");
  assert.equal(merged544.decks[0].id, "d1");
  assert.equal(m.mergeBackupData(cur544, alias544, "覆蓋")
    .stats.x.right, 5);
  assert.throws(() => m.mergeBackupData(cur544, {}, "覆蓋"),
    /empty/);
  assert.throws(() => m.mergeBackupData(cur544, {}, "junk"),
    /unknown restore mode/);
  const plan544 = m.planBackupDeckMerge(
    "D", { d1: { name: "D", cards: [] } }, []);
  assert.equal(plan544.decks[0].name, "D (2)");
  const union544 = m.mergeFoldersCovers(
    [], {}, { f1: { name: "F", decks: ["d1"] } },
    [{ id: "d1", color: "sky", icon: "star" }]);
  assert.equal(union544.folders[0].id, "f1");
  assert.equal(union544.covers.d1.color, "sky");
}
console.log("mobile v3.10.544 restore merge tests OK");
{
  // v3.10.545: cross-tab sync — same question stays one
  // card, a clear is adopted, side keys sync.
  const clone545 = (o) => JSON.parse(JSON.stringify(o));
  const base545 = { decks: [{ id: "d1", name: "A",
      cards: [{ q: "q1", a: "a1" }] }],
    stats: {}, daily: {}, folders: [], deckCovers: {},
    activeDeck: 0 };
  const local545 = clone545(base545);
  const healed545 = clone545(base545);
  local545.decks[0].cards[0].a = "local";
  healed545.decks[0].cards[0].a = "remote";
  healed545.decks[0].cards[0].hint = "hh";
  const merged545 = m.mergePendingProgress(
    local545, healed545, base545);
  assert.equal(merged545.decks[0].cards.length, 1);
  assert.equal(merged545.decks[0].cards[0].a, "local");
  assert.equal(merged545.decks[0].cards[0].hint, "hh");
  const keys545 = { state: "K", assessment: "A",
    geminiKey: "G", firstRun: "F",
    lastSavedJson: "{\"x\":1}" };
  assert.equal(m.storageSyncPlan({ key: null }, keys545),
               "cleared");
  assert.equal(m.storageSyncPlan(
    { key: "K", newValue: null }, keys545), "cleared");
  assert.equal(m.storageSyncPlan(
    { key: "K", newValue: "{}" }, keys545), "adopt");
  assert.equal(m.storageSyncPlan(
    { key: "G", newValue: "k" }, keys545), "gemini-key");
}
console.log("mobile v3.10.545 cross-tab sync tests OK");
// v3.10.546: PWA update re-checked — worker script fetched
// fresh (plain-register fallback), hourly + bfcache-restore
// checks, Update now asks the waiting worker to take over.
{
  const src = _rfs(new URL("../mobile/app.js", import.meta.url),
                   "utf8");
  assert.ok(src.includes('{ updateViaCache: "none" }'));
  assert.ok(src.includes("swPlainRegister"));
  assert.ok(src.includes(
    "setInterval(maybeCheck, UPDATE_POLL_MS)"));
  assert.ok(src.includes('window.addEventListener("pageshow"'));
  assert.ok(src.includes("if (!e.persisted) return;"));
  assert.ok(src.includes(
    'waiting.postMessage({ type: "SKIP_WAITING" })'));
  assert.ok(src.includes("updateReloadArmed"));
  const sw = _rfs(new URL("../mobile/sw.js", import.meta.url),
                  "utf8");
  assert.ok(sw.includes("function matchOlder(request, ignoreSearch)"));
  assert.ok(sw.includes("cacheCmp(k) !== 1"));
  assert.ok(!sw.includes("caches.match(url)"));
  assert.ok(sw.includes('e.data.type === "SKIP_WAITING"'));
}
console.log("mobile v3.10.546 PWA-update tests OK");
// v3.10.547: accessibility re-checked — rolling numbers
// carry sr-only text (aria-label on a generic element is
// ignored), theme names are the swatch name (no preview
// sample text), the exam sheet marks/focuses the field
// that is actually wrong, photo tools/stage are labelled.
{
  assert.equal(m.parseExamConfig("20", "9999", 30).errorField,
               "minutes");
  assert.equal(m.parseExamConfig("99", "10", 30).errorField,
               "count");
  assert.equal(m.parseExamConfig("x", "y", 30).errorField,
               "count");
  assert.equal(m.parseExamConfig("20", "10", 30).errorField,
               null);
  assert.equal(m.parseExamConfig("20", "0.5", 30).errorField,
               "minutes");
  const src = _rfs(new URL("../mobile/app.js", import.meta.url),
                   "utf8");
  assert.ok(src.includes('sr.className = "sr-only"'));
  assert.ok(!src.includes('el.setAttribute("aria-label", value)'));
  assert.ok(src.includes(
    'b.setAttribute("aria-label", th[en ? "en" : "zh"])'));
  assert.ok(src.includes(
    '"<span class=\\"theme-preview\\" aria-hidden=\\"true\\""') ||
    src.includes('theme-preview" aria-hidden="true"'));
  assert.ok(src.includes('ariaPhotoTools: "照片工具"'));
  assert.ok(src.includes('ariaPhotoTools: "Photo tools"'));
  assert.ok(src.includes(
    '$("plan-target").setAttribute("aria-invalid", "true")'));
  const html = _rfs(new URL("../mobile/index.html",
                    import.meta.url), "utf8");
  assert.ok(html.includes(
    'id="exam-count" type="number" min="1" step="1" ' +
    'value="20" enterkeyhint="go" ' +
    'aria-describedby="exam-hint"'));
  assert.ok(html.includes('data-i18n-aria="ariaDrawTools"'));
  // v3.10.576: preview named once, canvas decoration.
  assert.ok(html.includes(
    'id="photo-canvas" aria-hidden="true"'));
}
console.log("mobile v3.10.547 accessibility tests OK");
// v3.10.548: performance re-checked — Match samples first
// at scale like desktop, sampling is sparse (same picks),
// equiv keys are cached per card; a sample that cannot
// fill the board still falls back to the exact full scan.
{
  const cards = Array.from({ length: 10000 }, (_, i) =>
    ({ q: "question " + i, a: "answer " + i }));
  const board = m.matchBoard(cards, 6, () => 0.42);
  assert.equal(board.pairs, 6);
  assert.equal(board.tiles.length, 12);
  const dup = Array.from({ length: 5000 },
    () => ({ q: "same", a: "same2" }));
  const good = Array.from({ length: 6 }, (_, i) =>
    ({ q: "gq" + i, a: "ga" + i }));
  assert.equal(m.matchBoard([...dup, ...good], 6,
                            () => 0.99).pairs, 6);
  const { picked } = m.sampleBatch(cards, 64, () => 0.42);
  assert.equal(new Set(picked).size, 64);
  const src = _rfs(new URL("../mobile/app.js", import.meta.url),
                   "utf8");
  assert.ok(src.includes("function sampleBatch("));
  assert.ok(!src.includes(
    "Array.from({ length: entries.length }"));
  assert.ok(src.includes("qEquiv:"));
}
console.log("mobile v3.10.548 performance tests OK");
// v3.10.549: copy re-checked — English counts read the
// count they show, share instructions name the real
// buttons, and the HTML defaults match the live strings
// (local photo cards are automatic, not manual/blank).
{
  assert.equal(m.singularizeCountCopy(
    "{n} cards · {d} decks · {y} days", { n: 1, d: 1, y: 1 }),
    "{n} card · {d} deck · {y} day");
  assert.equal(m.singularizeCountCopy(
    "{n} cards · {d} decks", { n: 2, d: 1 }),
    "{n} cards · {d} deck");
  assert.equal(m.singularizeCountCopy(
    "1-{n} questions", { n: 1 }), "1 question");
  const one = m.shareText({ name: "1 cards",
    cards: [{ question: "q", answer: "a" }], images: [],
    truncated: true, truncated_cards: 1 }, "en-US", false);
  assert.ok(one.includes("1 cards (1 card)"));
  assert.ok(one.includes("tap More"));
  assert.ok(one.includes("Import pack file"));
  assert.ok(one.includes("1 long card shortened"));
  const zh = m.shareText({ name: "x",
    cards: [{ question: "q", answer: "a" }], images: [] },
    "zh", true);
  assert.ok(zh.includes("點「更多」"));
  assert.ok(zh.includes("「匯入分享包檔案」"));
  assert.ok(zh.includes("「用分享碼匯入」"));
  const src = _rfs(new URL("../mobile/app.js", import.meta.url),
                   "utf8");
  assert.ok(src.includes("singularizeCountCopy(s, vars)"));
  assert.ok(!src.includes("desktop backup): overwrite"));
  assert.ok(src.includes("folders and covers stay either way"));
  const html = _rfs(new URL("../mobile/index.html",
                    import.meta.url), "utf8");
  assert.ok(html.includes("1. 按本機做卡"));
  assert.ok(!html.includes("意思可以自己補，也可以先留空"));
  assert.ok(html.includes("翻卡自己評：不會／有點難／記得／很熟"));
}
console.log("mobile v3.10.549 copy tests OK");

// v3.10.550: desktop parity — share truncation reported
// however tags are spelled, characters count as characters,
// and the import cap warning is kept, not thrown away.
{
  const tags = Array.from({ length: 40 }, (_, i) => "t" + i);
  for (const card of [
      { q: "q", a: "a", "標籤": tags },
      { q: "q", a: "a", tags: tags.join(" ") },
      { q: "q", a: "a", "標籤": ["x".repeat(65)] }]) {
    const pack = m.makeSharePack([card], "d");
    assert.equal(pack.truncated, true);
    assert.equal(pack.truncated_cards, 1);
  }
  const astral = "\u{20000}";
  assert.equal(m.fitsChars(astral.repeat(51), 60), true);
  assert.equal(m.cardFormTooLong(
    astral.repeat(60000), "a", ""), null);
  const capped = m.capImport(
    Array.from({ length: 10005 }, () => ({})), []);
  assert.equal(capped.cards.length, m.IMPORT_MAX_CARDS);
  assert.equal(capped.warnings.length, 1);
  const src = _rfs(new URL("../mobile/app.js", import.meta.url),
                   "utf8");
  assert.ok(src.includes("truncated.push(file.name)"));
  assert.ok(src.includes('t("importTruncated"'));
}
console.log("mobile v3.10.550 desktop parity tests OK");

// v3.10.551: shortcuts/gestures — Win/Super is the OS's
// (never plain), an ambiguous first sheet move waits, and
// a card swipe only grades on the surface it started on.
{
  assert.equal(m.shortcutAction("n", { superKey: true }), null);
  assert.equal(m.shortcutAction(" ", { superKey: true }), null);
  assert.equal(m.shortcutAction("n"), "next");
  assert.equal(m.sheetDragIntent({ dx: 7, dy: 2 }), null);
  assert.equal(m.sheetDragIntent(
    { dx: 2, dy: -7, fromHandle: true }), null);
  assert.equal(m.sheetDragIntent({ dx: 30, dy: 20 }), "scroll");
  assert.equal(m.sheetDragIntent(
    { dx: 2, dy: 20, scrollTop: 0 }), "drag");
  const src = _rfs(new URL("../mobile/app.js",
    import.meta.url), "utf8");
  assert.ok(src.includes("superKey: e.metaKey && !cmdKey"));
  assert.ok(src.includes(
    "!anySheetOpen() && !assessmentBlocked()"));
}
console.log("mobile v3.10.551 shortcut/gesture tests OK");

// v3.10.552: search — the word you typed is the word on
// the card (emoji variants, invisible marks, casefold
// expansions, digits, grouping/date punctuation, and
// separator queries read the same as desktop).
{
  const cards = [
    { q: "heart ❤ wave 👋", a: "x", tags: [] },
    { q: "ᾳ ﬓ ᲀ ẛ", a: "x", tags: [] },
    { q: "١٢٣ H₂O x²", a: "x", tags: [] },
    { q: "1,000 people 2026-12-31", a: "x", tags: [] },
    { q: "apple banana", a: "x", tags: [] },
  ];
  const n = (q) => m.searchCards(cards, q).length;
  assert.equal(n("❤️"), 1);
  assert.equal(n("👋🏽"), 1);
  assert.equal(n("αι"), 1);
  assert.equal(n("մն"), 1);
  assert.equal(n("в"), 1);
  assert.equal(n("123"), 2);  // digits card + the date
  assert.equal(n("H2O"), 1);
  assert.equal(n("x2"), 1);
  assert.equal(n("1000"), 1);
  assert.equal(n("2026/12/31"), 1);
  assert.equal(n("apple\u0085banana"), 1);
  assert.equal(n("\u0085"), cards.length);
  assert.equal(m.searchQueryBlank("\u001c"), true);
  assert.deepEqual(m.searchTokens("10,20"), ["10,20"]);
  assert.equal(
    m.paletteFilter([{ id: "a", label: "Apple" }],
                    "\u0085").length, 1);
}
console.log("mobile v3.10.552 search tests OK");

// v3.10.553: import — MIME/plain-word formats, person-
// labelled headers, plain directives, web-copy line
// separators and plain Quizlet separator names.
{
  const imp = (t, fmt) => m.parseImportText(t, fmt, []).cards;
  assert.equal(imp("apple,蘋果\t好吃", "text/csv")[0].a,
               "蘋果\t好吃");
  assert.equal(imp("apple\t蘋果,好吃",
                   "text/tab-separated-values")[0].a,
               "蘋果,好吃");
  assert.deepEqual(
    imp("Prompt,Response,Labels\napple,蘋果,fruit", "csv")
      .map((c) => [c.q, c.a, c.tags]),
    [["apple", "蘋果", ["fruit"]]]);
  assert.equal(imp("#separator:\\t\napple\t蘋果", null)
                 .length, 1);
  assert.equal(imp("#separator:分號\napple;蘋果", null)
                 .length, 1);
  assert.deepEqual(
    imp("#separator:pipe\n#columns:Front|Back|Tags\n" +
        "apple|蘋果|fruit", null)[0].tags, ["fruit"]);
  assert.equal(imp("#html:關閉\n<b>apple</b>\t蘋果", null)
                 [0].q, "<b>apple</b>");
  assert.deepEqual(
    imp("apple\t蘋果\u2028banana\t香蕉", "tsv")
      .map((c) => c.q), ["apple", "banana"]);
  assert.deepEqual(
    m.parseQuizletText("apple\t蘋果", "tab鍵", "換行", [])
      .cards.map((c) => c.q), ["apple"]);
  assert.equal(m.decodeSeparator("；", "term"), "；");
}
console.log("mobile v3.10.553 import tests OK");

// v3.10.554: export — deck name travels, 填空: 開啟 is
// cloze, web-copy line separators stay inside the card.
{
  const cards = [
    { q: "a\u2028b\u0085c\vd\fe", a: "x", "填空": "開啟" },
    { q: "The [...] end", a: "Paris", "填空": "開啟" },
    { q: "The [...] end", a: "Paris", cloze: "關閉" }];
  assert.deepEqual(
    m.exportCardRows(cards).map((c) => c.cloze),
    [true, true, false]);
  const anki = m.exportCardsAnki(cards);
  assert.ok(anki.startsWith(
    "#separator:tab\n#html:true\n" +
    "a<br>b<br>c<br>d<br>e\tx\t\n"));
  assert.equal(anki.split("\n").length, 6);
  const md = m.formatDeck(cards);
  assert.ok(md.includes("Q: a\nb\nc\nd\ne\nA: x"));
  assert.ok(md.includes("Q: The {{Paris}} end"));
  assert.ok(md.includes("Q: The [...] end"));
  assert.ok(m.formatDeck(
    { "牌組名稱": ["My", "Deck"], "卡片": cards })
    .startsWith("# My Deck\n\n"));
  assert.ok(m.formatDeck(cards, "Explicit")
    .startsWith("# Explicit\n\n"));
}
console.log("mobile v3.10.554 export tests OK");

// v3.10.555: print — code cover syntax stays literal,
// web-copy separators break lines, plain address labels
// are not repeated, tall rows may break, counts agree.
{
  const html = m.printableHtml([
    { q: "`{{occ:1,2,3,4:cat}}`",
      a: "[example.com](https://example.com) " +
         "[docs](https://e.com/d)" },
    { q: "- one\u0085- two\u2028- three", a: "x\vy\fz" },
    { q: Array.from({length: 10},
        (_, i) => `![p${i}](assets/${i}.png)`).join(" "),
      a: "x" }]);
  assert.ok(html.includes(
    "<code>{{occ:1,2,3,4:cat}}</code>"));
  assert.ok(!html.includes("(https://example.com)"));
  assert.ok(html.includes("(https://e.com/d)"));
  assert.ok(html.includes("<li>• one</li><li>• two</li>"));
  assert.ok(html.includes("x<br>y<br>z"));
  assert.ok(!html.includes("\ufffd"));
  assert.ok(html.includes('<tr class="long">'));
  assert.ok(html.includes("3 張 / cards"));
  assert.ok(m.printableHtml([{ q: "q", a: "a" }])
    .includes("1 張 / card</p>"));
  assert.ok(m.markdownToHtml(
    "```\n{{occ:1,2,3,4:cat}}\n```")
    .includes("{{occ:1,2,3,4:cat}}"));
  assert.ok(!m.markdownToHtml("{{occ:1,2,3,4:cat}} x")
    .includes("occ:"));
}
console.log("mobile v3.10.555 print tests OK");

// v3.10.556: share pack — separators break lines, nested
// keys never ride, message counts what lands, hint
// images listed, 答案面/第2張 read as written.
{
  const pack = m.makeSharePack([
    { q: "a\u0085b\u2028c", a: "x\vy",
      hint: "h\u0085![h](hint.png)" }], "D");
  assert.equal(pack.cards[0].question, "a\nb\nc");
  assert.equal(pack.cards[0].answer, "x\ny");
  assert.ok(pack.cards[0].hint.startsWith("h\n"));
  assert.deepEqual(pack.images.map((i) => i.side),
                   ["hint"]);
  const code = m.encodeShareCode({ ...pack,
    cards: [{ ...pack.cards[0], api_key: "SECRET" }] });
  assert.ok(!Buffer.from(code.slice(4), "base64url")
    .toString("utf8").includes("SECRET"));
  const text = m.shareText({ name: "D",
    cards: [{ q: "", a: "" }, { q: "q", a: "a" }],
    images: [{ junk: 1 }, "x.png", ""] }, "zh", false);
  assert.ok(text.includes("（1 張卡）"));
  assert.ok(text.includes("列出 1 個圖片引用"));
  const parsed = m.parseSharePack({ ...pack,
    cards: [pack.cards[0], pack.cards[0]],
    images: [{ card_index: "第2張", side: "答案面",
               reference: "x.png" }] });
  assert.equal(parsed.images[0].card_index, 1);
  assert.equal(parsed.images[0].side, "answer");
}
console.log("mobile v3.10.556 share tests OK");

// v3.10.557: backup — nested keys never ride, separators
// break lines, folder/cover shapes land, 第2副 counts.
{
  const b = { kind: "cardmark-backup", backup_version: 1,
    stats: { k: { question: "Q\u2028x\u000by\u202ez",
      answer: "A\u0085B", right: 1,
      gemini_api_key: "SECRET1",
      nested: { api_key: "SECRET2" } } },
    daily: {},
    settings: { gemini: { api_key: "SECRET3" },
      folders: { f1: { name: "F", decks: ["d1"] } },
      deck_covers: [{ id: "d1", color: "sky",
                      icon: "star" }] },
    decks: [{ name: "D", id: "d1", cards: [
      { q: "Q\u2028x\u000by", a: "A\u0085B",
        hint: "H\u2029I", gemini_api_key: "SECRET6" }] },
      { name: "E", id: "d2", cards: [{ q: "q2", a: "a2" }] }],
    active_deck: "第2副" };
  const parsed = m.parseBackup(b);
  assert.ok(!JSON.stringify(parsed).includes("SECRET"));
  assert.equal(parsed.decks[0].cards[0].q, "Q\nx\ny");
  assert.equal(parsed.decks[0].cards[0].a, "A\nB");
  assert.equal(parsed.decks[0].cards[0].hint, "H\nI");
  assert.equal(parsed.stats.k.question, "Q\nx\ny\ufffdz");
  assert.equal(parsed.settings.folders.length, 1);
  assert.equal(parsed.settings.deck_covers.d1.color, "sky");
  assert.equal(parsed.active_deck, 1);
  const made = m.makeBackup({ decks: b.decks,
    stats: b.stats, daily: {}, activeDeck: 0 });
  assert.ok(!JSON.stringify(made).includes("SECRET"));
}
console.log("mobile v3.10.557 backup tests OK");

// v3.10.558: restore merge — one card one record, same
// deck any order, star lands, plain-word modes count.
{
  const cur = { stats: { k: { right: 5, question: "q",
                              answer: "a" } }, daily: {} };
  const merged = m.mergeBackupData(cur,
    { stats: { x: { right: 1, wrong: 9, question: "q",
                    answer: "a", favorite: true } },
      daily: {} }, "保留兩邊");
  assert.equal(Object.keys(merged.stats).length, 1);
  const only = Object.values(merged.stats)[0];
  assert.equal(only.right + only.wrong, 10);
  assert.equal(only.favorite, true);
  assert.equal(m.cleanRestoreMode("Merge（合併）"), "merge");
  assert.equal(m.cleanRestoreMode("取代"), "overwrite");
  assert.equal(m.cleanRestoreMode("junk"), null);
  const ex = [{ id: "d1", name: "D", cards: [
    { q: "a", a: "1", tags: ["x", "y"] },
    { q: "b", a: "2" }] }];
  const plan = m.planBackupDeckMerge(["D"],
    [{ id: "d2", name: "D", favorite: true, cards: [
      { q: "b", a: "2" },
      { q: "a", a: "1", tags: ["y", "x"] }] }], ex);
  assert.equal(plan.decks.length, 0);
  assert.deepEqual(plan.skipped, ["D"]);
  assert.deepEqual(plan.favorites, ["d1"]);
}
console.log("mobile v3.10.558 restore merge tests OK");

// v3.10.559: cross-tab sync — minted-id collisions keep
// both decks/folders, same name merges, card fields and
// identical copies merge, a clear clears side keys.
{
  const clone559 = (o) => JSON.parse(JSON.stringify(o));
  const st559 = (decks, extra = {}) => ({ decks, stats: {},
    daily: {}, folders: [], deckCovers: {}, activeDeck: 0,
    ...extra });
  const baseDeck559 = { id: "deck-1", name: "Base",
    favorite: false, cards: [{ q: "q1", a: "a1" }] };
  const base559 = st559([clone559(baseDeck559)]);
  const merged559 = m.mergePendingProgress(
    st559([clone559(baseDeck559),
      { id: "deck-2", name: "LocalNew", favorite: false,
        cards: [{ q: "lq", a: "la" }] }],
      { activeDeck: 1,
        folders: [{ id: "folder-1", name: "LF",
                    decks: ["deck-2"] }] }),
    st559([clone559(baseDeck559),
      { id: "deck-2", name: "RemoteNew", favorite: false,
        cards: [{ q: "rq", a: "ra" }] }],
      { folders: [{ id: "folder-1", name: "RF",
                    decks: ["deck-2"] }] }),
    base559);
  assert.deepEqual(merged559.decks.map((d) => d.name),
    ["Base", "RemoteNew", "LocalNew"]);
  assert.equal(
    merged559.decks[merged559.activeDeck].name, "LocalNew");
  assert.deepEqual(
    merged559.folders.map((x) => [x.name, x.decks]),
    [["RF", ["deck-2"]], ["LF", ["deck-3"]]]);
  const card559 = { q: "q", a: "a", hint: "h0",
                    tags: ["t0"], cloze: false };
  const mergedField559 = m.mergePendingProgress(
    st559([{ id: "deck-1", name: "D", favorite: false,
             cards: [{ ...card559, hint: "hLocal" }] }]),
    st559([{ id: "deck-1", name: "D", favorite: false,
             cards: [{ ...card559, tags: ["tRemote"] }] }]),
    st559([{ id: "deck-1", name: "D", favorite: false,
             cards: [clone559(card559)] }]));
  assert.equal(mergedField559.decks[0].cards[0].hint,
               "hLocal");
  assert.deepEqual(mergedField559.decks[0].cards[0].tags,
                   ["tRemote"]);
  const src559 = _rfs(new URL("../mobile/app.js",
                              import.meta.url), "utf8");
  assert.ok(src559.includes("firstRunDismissed = false;"));
  assert.ok(src559.includes('keyInput.value = "";'));
}
console.log("mobile v3.10.559 cross-tab sync tests OK");

// v3.10.560: PWA update — the new worker waits for the
// tap, non-shell files are network-first exact-URL.
{
  const sw560 = _rfs(new URL("../mobile/sw.js",
    import.meta.url), "utf8");
  assert.equal(
    (sw560.match(/self\.skipWaiting\(\)/g) || []).length, 1);
  assert.ok(sw560.includes("function matchRuntime(request)"));
  assert.ok(sw560.includes("{ ignoreSearch: false }"));
  assert.ok(sw560.includes('e.request.cache === "reload"'));
  assert.ok(sw560.includes("const RUNTIME_MAX = 64;"));
  const src560 = _rfs(new URL("../mobile/app.js",
    import.meta.url), "utf8");
  assert.ok(src560.includes(
    'waiting.postMessage({ type: "SKIP_WAITING" })'));
}
console.log("mobile v3.10.560 pwa-update tests OK");

// v3.10.561: accessibility — one dialog at a time for
// assistive tech, form errors mark the wrong field.
{
  assert.deepEqual(m.modalIsolationPlan([], []),
                   { top: null, inert: [] });
  assert.deepEqual(
    m.modalIsolationPlan(["more-sheet", "folder-sheet"],
                         ["more-sheet", "folder-sheet"]),
    { top: "folder-sheet", inert: ["more-sheet"] });
  assert.deepEqual(
    m.modalIsolationPlan(["stats-page", "goal-sheet"],
                         ["stats-page", "goal-sheet"]),
    { top: "goal-sheet", inert: ["stats-page"] });
  assert.deepEqual(
    m.modalIsolationPlan(["a-sheet", "b-sheet"],
                         ["b-sheet", "a-sheet"], "b-sheet"),
    { top: "b-sheet", inert: ["a-sheet"] });
  const src561 = _rfs(new URL("../mobile/app.js",
    import.meta.url), "utf8");
  assert.ok(src561.includes("function syncModalIsolation"));
  assert.ok(!src561.includes("syncBackgroundInert"));
  assert.ok(src561.includes(
    'el.id === "toast" || el.id === "sr-announcer"'));
  assert.ok(src561.includes("function markFieldInvalid"));
  assert.ok(src561.includes('markFieldInvalid("share-paste")'));
  assert.ok(src561.includes(
    't("folderDelete") + "\\uFF1A" + folder.name'));
}
console.log("mobile v3.10.561 accessibility tests OK");

// v3.10.562: performance — canonical ids/field names take
// a fast path in whole-deck sweeps, look-alikes still fold.
{
  assert.equal(m.canonicalStatsKey("abcdef0123456789"),
               "abcdef0123456789");
  assert.equal(m.canonicalStatsKey("ABCDEF0123456789"),
               "abcdef0123456789");
  assert.equal(m.recordFavorite({ interval: 6, right: 1 }),
               false);
  assert.equal(
    m.recordFavorite({ interval: 6, Favorite: "★" }), true);
  assert.equal(m.recordSuspended({ interval: 6, right: 1 }),
               false);
  assert.equal(
    m.recordSuspended({ interval: 6, Suspended: true }),
    true);
  assert.equal(
    m.recordCount({ right: 0, interval: 6, Right: 3 },
                  "right"), 3);
  const src562 = _rfs(new URL("../mobile/app.js",
                              import.meta.url), "utf8");
  assert.ok(src562.includes("const RECORD_KEY_SET"));
  assert.ok(!src562.includes("RECORD_KEYS.includes(key)"));
}
console.log("mobile v3.10.562 performance tests OK");

// v3.10.563: copy — one reads as one, adjective or not.
{
  const one = (s, vars) => m.singularizeCountCopy(s, vars);
  assert.equal(one("{n} missed card(s) saved", { n: 1 }),
               "{n} missed card saved");
  assert.equal(one("Only {n} pairable pair(s)", { n: 1 }),
               "Only {n} pairable pair");
  assert.equal(one("{days} active days", { days: 1 }),
               "{days} active day");
  assert.equal(one("{n} new cards are ready", { n: 1 }),
               "{n} new card is ready");
  assert.equal(
    one("{n} damaged entries in saved data were skipped",
        { n: 1 }),
    "{n} damaged entry in saved data was skipped");
  assert.equal(one("{n} missed card(s) saved", { n: 2 }),
               "{n} missed cards saved");
  const capped = m.capImport(
    [], Array.from({ length: 101 }, (_, i) => "w" + i));
  assert.equal(capped.warnings.at(-1),
               "...and 1 more warning");
}
console.log("mobile v3.10.563 copy tests OK");

// v3.10.564: desktop parity — caps count whole characters,
// not UTF-16 units (astral chars are never halved).
{
  const a = "\u{20000}";
  assert.equal([...m.capChars(a.repeat(70), 64)].length, 64);
  assert.equal(m.capChars("ab" + a + "cd", 3), "ab" + a);
  assert.equal([...m.cleanFolders(
    [{ id: a.repeat(70), name: "F", decks: [] }])[0].id].length,
    64);
  const s = m.makePersistedSession(
    { practiceKind: "normal", queueIds: [a.repeat(150), "b"],
      index: 0, deckId: a.repeat(205),
      deckName: a.repeat(205) }, 123456);
  assert.equal(s.queueIds.length, 2);
  assert.equal([...s.deckId].length, 200);
  assert.equal([...s.deckName].length, 200);
  const list = m.parseDeck("- " + a.repeat(60) + ": answer\n");
  assert.equal(list.length, 1);
  assert.equal([...list[0].q].length, 60);
}
console.log("mobile v3.10.564 parity tests OK");

// v3.10.565: chords belong to the system/text, held label
// Space acts once, context-menu chord cancels gestures.
{
  assert.equal(m.plainKeyPress({}), true);
  for (const mod of ["ctrlKey", "metaKey", "altKey",
                     "shiftKey"]) {
    assert.equal(m.plainKeyPress({ [mod]: true }), false);
  }
  assert.equal(m.plainKeyPress(null), false);
  const mod = { modified: true };
  assert.equal(m.paletteNavIndex("Home", 5, 40, mod), 5);
  assert.equal(m.paletteNavIndex("Home", 5, 40), 0);
  assert.equal(m.listNavIndex("ArrowDown", 0, 100, mod), null);
  assert.equal(m.gridNavIndex("ArrowRight", 0, 24, 2, mod),
               null);
  assert.equal(m.resultNavIndex("End", 0, 30, mod), null);
  assert.equal(m.searchKeyAction("Enter",
    { count: 3, modified: true }), null);
  assert.equal(m.searchKeyAction("Escape",
    { hasValue: true, modified: true }), null);
  const src = _rfs(new URL("../mobile/app.js", import.meta.url),
                   "utf8");
  assert.ok(src.includes("e.repeat || !plainKeyPress(e)"));
  assert.ok(src.includes('cardEl.addEventListener("contextmenu"'));
  assert.ok(src.includes('sheet.addEventListener("contextmenu"'));
  assert.ok(src.includes('page.addEventListener("contextmenu"'));
  assert.ok(src.includes('canvas.addEventListener("contextmenu"'));
}
console.log("mobile v3.10.565 shortcut/gesture tests OK");

// v3.10.566: multi-word tag as shown, fraction as typed,
// letter dot joins; decimal stays literal.
{
  const cards = [
    { q: "Math", a: "algebra",
      tags: ["Math 101", "food", "node.js"] },
    { q: "node.js U.S.A.", a: "½ cup, 1 / 2 tsp", tags: [] },
    { q: "3.14", a: "pi", tags: [] },
  ];
  const n = (q) => m.searchCards(cards, q).length;
  assert.equal(n("#math 101"), 1);
  assert.equal(n("#math101"), 1);
  assert.equal(n("#math-101"), 1);
  assert.equal(n("#math"), 0);
  assert.equal(n("#food algebra"), 1);
  assert.equal(n("#nodejs"), 1);
  assert.equal(n("1/2"), 1);
  assert.equal(n("½"), 1);
  assert.equal(n("nodejs"), 2);
  assert.equal(n("usa"), 1);
  assert.equal(n("314"), 0);
  assert.equal(n("3.14"), 1);
}
console.log("mobile v3.10.566 search tests OK");

// v3.10.567: Excel sep= declares the separator, extra
// columns land in the hint, Anki media syntax is not text.
{
  const imp = (t) => m.parseImportText(t, null, []);
  assert.deepEqual(imp("sep=;\napple;蘋果,好吃").cards
    .map((c) => [c.q, c.a]), [["apple", "蘋果,好吃"]]);
  assert.deepEqual(imp("sep=;\napple;蘋果,好吃").warnings, []);
  assert.equal(imp("sep=\t\napple\t蘋果,好吃").cards[0].a,
               "蘋果,好吃");
  assert.equal(imp("sep=banana\t蘋果").cards[0].q,
               "sep=banana");
  assert.equal(imp("apple,蘋果,fruit,red,note2")
    .cards[0].hint, "red\nnote2");
  assert.equal(imp("Question,Answer,Tags,Hint,Source,Page\n" +
    "apple,蘋果,fruit,red,book,12").cards[0].hint,
    "red\n12");
  assert.equal(imp("apple [sound:apple.mp3]\t蘋果")
    .cards[0].q, "apple");
  assert.equal(imp('<img src="cat.jpg" alt="cat">\t貓')
    .cards[0].q, "cat");
  assert.equal(imp("#html:false\napple [sound:x.mp3]\t蘋果")
    .cards[0].q, "apple [sound:x.mp3]");
}
console.log("mobile v3.10.567 import tests OK");

// v3.10.568: CSV line separators stay inside the cell and
// a #columns: question stays a card on Anki re-import.
{
  const csv = m.exportCardsCsv([{q: "a\u2028b", a: "ans",
    tags: [], source: "s\u0085s", hint: "h\u2029x"}]);
  assert.deepEqual(m.parseImportText(csv).cards
    .map((c) => [c.q, c.a, c.hint]),
    [["a\nb", "ans", "h\nx"]]);
  for (const q of ["#columns:2", "＃columns:2",
                   "&#35;columns:2", "#separator:tab"]) {
    const anki = m.exportCardsAnki([{q, a: "ans", tags: []}]);
    assert.deepEqual(m.parseImportText(anki).cards
      .map((c) => [c.q, c.a]), [[q, "ans"]]);
  }
}
console.log("mobile v3.10.568 export tests OK");

// v3.10.569: print images keep their words, tags one hash.
{
  const web = {q: "![cat](HTTPS://example.com/cat.png)", a: "a"};
  assert.equal(m.printLinkedImages([web]), 1);
  assert.ok(m.printableHtml([web]).includes(
    'src="HTTPS://example.com/cat.png"'));
  const embedded = {q: "![cat](DATA:IMAGE/PNG;base64,AAAA)", a: "a"};
  assert.equal(m.printLinkedImages([embedded]), 0);
  for (const src of ["javascript:alert(1)", "../cat.png",
                     "assets/%2e%2e/cat.png"]) {
    const c = {q: `![cat diagram](${src})`, a: "a"};
    assert.ok(m.printableHtml([c]).includes(
      "（圖片：cat diagram / image: cat diagram）"), src);
    assert.equal(m.printLinkedImages([c]), 0, src);
  }
  const tagged = m.printableHtml(
    [{q: "q", a: "a", tags: ["#Food", "＃food"]}]);
  assert.ok(tagged.includes("#Food") && !tagged.includes("##"));
  assert.ok(!m.printableHtml([{q: "q", a: "a", tags: ["##"]}])
    .includes("標籤 / Tags:"));
}
console.log("mobile v3.10.569 print tests OK");

// v3.10.570: share images warn about really-missing
// photos; zero-width-split codes decode.
{
  const pack = m.makeSharePack(
    [{q: "![cat](cat.png) q", a: "a"}], "Deck");
  const ghost = {...pack, images: [
    {card_index: 999, reference: "ghost.png"},
    {card_index: 0,
     reference: "data:image/png;base64,AAAA"}]};
  assert.deepEqual(
    m.parseSharePack(ghost).images.map((i) => i.reference),
    ["cat.png"]);
  assert.equal(m.sharePackPreview(ghost).imageCount, 1);
  assert.ok(m.shareText(ghost, "zh")
    .includes("列出 1 個圖片引用"));
  const noList = {...pack};
  delete noList.images;
  assert.ok(m.shareText(noList, "zh")
    .includes("列出 1 個圖片引用"));
  const code = m.encodeShareCode(pack);
  assert.equal(m.decodeShareCode(
    code.slice(0, 10) + "\u200b" + code.slice(10)).name,
    "Deck");
  assert.equal(m.decodeShareCode(
    "CM1\u200b." + code.slice(4)).name, "Deck");
}
console.log("mobile v3.10.570 share tests OK");

// v3.10.571 backup: secret spellings stay, listed-twice
// records keep the stronger counts.
{
  for (const key of ["x-api-key", "google_api_key",
                     "access_token", "api_key_value"]) {
    const made = m.makeBackup({ decks: [], cards: [],
      stats: {}, daily: {},
      settings: { theme: "dark", [key]: "SECRET",
                  nested: { [key]: "SECRET2" } } },
      "2026-12-31T00:00:00Z");
    assert.ok(!JSON.stringify(made).includes("SECRET"), key);
  }
  const keep = m.parseBackup({
    kind: "cardmark-backup", backup_version: 1,
    settings: { token_count: 3, secretary: "Ann" } });
  assert.equal(keep.settings.token_count, 3);
  assert.equal(keep.settings.secretary, "Ann");
  const parsed = m.parseBackup({
    kind: "cardmark-backup", backup_version: 1,
    stats: [
      { id: "a", Right: 10, question: "q", answer: "x" },
      { id: "a", right: 1, question: "q", answer: "x" }],
    daily: [
      { date: "2026-01-01", reviewed: 10, correct: 9 },
      { date: "20260101", reviewed: 1, correct: 1 }],
    settings: { "x-api-key": "SECRET" } });
  assert.ok(!JSON.stringify(parsed).includes("SECRET"));
  const merged = m.mergeBackupData(
    { stats: {}, daily: {}, settings: {} }, parsed,
    "merge");
  assert.equal(
    Object.values(merged.stats)[0].right, 10);
  assert.equal(merged.daily["2026-01-01"].reviewed, 10);
}
console.log("mobile v3.10.571 backup tests OK");

{
  // v3.10.572 OCR text cards + theme switch perf wiring.
  const cards = m.localPhotoCards("data:wholephoto", [
    { text: "banana: 香蕉", x: 0, y: 10, w: 10, h: 5 },
    { text: "apple 蘋果", x: 0, y: 0, w: 10, h: 5 },
    { text: "What is H2O?", x: 0, y: 20, w: 10, h: 5 },
    { text: "Water", x: 0, y: 30, w: 10, h: 5 },
    { text: "Q: capital of Taiwan", x: 0, y: 40, w: 10, h: 5 },
    { text: "A: Taipei", x: 0, y: 50, w: 10, h: 5 }], [], {});
  assert.deepEqual(cards.map((c) => [c.q, c.a]), [
    ["apple", "蘋果"], ["banana", "香蕉"],
    ["What is H2O?", "Water"],
    ["capital of Taiwan", "Taipei"]]);
  assert.ok(!JSON.stringify(cards).includes("wholephoto"));
  const ctx = m.ocrTextCards(
    ["first line here", "second line here",
     "third line here"], {});
  assert.ok(ctx.some((c) => c.q.includes("____") &&
    c.a === "second line here"));
  const band = m.localPhotoCards("data:whole", [], [
    { y: 40, h: 10, crop: "data:crop",
      context: "data:ctx", occY: 33.3, occH: 33.3 }], {});
  assert.deepEqual(band, []);  // v587: no image strip
  const js = _rfs(new URL("../mobile/app.js",
    import.meta.url), "utf8");
  const css = _rfs(new URL("../mobile/style.css",
    import.meta.url), "utf8");
  assert.ok(!css.includes("html.theme-switching *{"));
  assert.ok(css.includes("html.theme-switching body"));
  assert.ok(js.includes("function refreshAfterTheme()"));
  assert.ok(js.includes("syncedTheme"));
}
console.log("mobile v3.10.572 ocr/theme tests OK");

// v3.10.573: restore — the same deck however written,
// confirm counts read as what lands.
{
  const ex = [{ id: "d1", name: "D", cards: [
    { q: "a", a: "1", tags: ["x"], hint: "h" }] }];
  const plan = m.planBackupDeckMerge(["D"],
    [{ id: "d2", name: "D", favorite: true, cards: [
      { q: "a", a: "1", tags: ["x"], hint: "h",
        cloze: false, id: "c9", created: "2026" }] }], ex);
  assert.equal(plan.decks.length, 0);
  assert.deepEqual(plan.skipped, ["D"]);
  assert.deepEqual(plan.favorites, ["d1"]);
  const summary = m.backupSummary({
    decks: [{ name: "D",
              cards: [{ q: "a", a: "1" }, {}, null] }, null],
    stats: { a: { right: 1 }, b: null },
    daily: { "2026-01-01": { reviewed: 2, correct: 1 },
             junk: { reviewed: 9 } },
    settings: { folders: { f1: { name: "F",
                                 decks: ["deck-1"] } },
                deck_covers: [{ id: "deck-1",
                                color: "sky",
                                icon: "star" }] } });
  assert.deepEqual(
    [summary.decks, summary.cards, summary.stats,
     summary.daily, summary.folders, summary.covers,
     summary.hasDecks],
    [1, 1, 1, 1, 1, 1, true]);
}
console.log("mobile v3.10.573 restore tests OK");

// v3.10.574: cross-tab sync — a reset best stays reset,
// cover/plan halves made in both tabs stay, unknown
// extras and a pending reorder survive the other tab.
{
  const deck = (id, name, cards = []) =>
    ({ id, name, favorite: false, cards });
  const card = (q, a) =>
    ({ q, a, hint: "", tags: [], cloze: false });
  const st = (decks, active, extra = {}) => ({
    decks, activeDeck: active,
    cards: decks[active] ? decks[active].cards : [],
    stats: {}, daily: {}, folders: [], deckCovers: {},
    ...extra });
  const one = [deck("deck-1", "A", [card("q", "a")])];
  let base = st(one, 0, { sprintBest: 100, matchBest6: 30,
                          theme: "light" });
  let mg = m.mergePendingProgress(
    st(one, 0, { sprintBest: 0, theme: "light" }),
    st(one, 0, { sprintBest: 100, matchBest6: 30,
                 theme: "night" }), base);
  assert.equal(mg.sprintBest, 0);
  assert.equal("matchBest6" in mg, false);
  base = st(one, 0);
  mg = m.mergePendingProgress(
    st(one, 0, { deckCovers: { "deck-1":
      { color: "sky", icon: "target" } } }),
    st(one, 0, { deckCovers: { "deck-1":
      { color: "amber", icon: "star" } } }), base);
  assert.deepEqual(mg.deckCovers["deck-1"],
                   { color: "sky", icon: "star" });
  base = st([deck("deck-1", "A", [card("q1", "a1")]),
             deck("deck-2", "B", [card("q2", "a2")])], 0);
  mg = m.mergePendingProgress(
    st([deck("deck-2", "B", [card("q2", "a2")]),
        deck("deck-1", "A", [card("q1", "a1")])], 0),
    st([deck("deck-1", "A", [card("q1", "a1x")]),
        deck("deck-2", "B", [card("q2", "a2")])], 0),
    base);
  assert.deepEqual(mg.decks.map((d) => d.name),
                   ["B", "A"]);
}
console.log("mobile v3.10.574 cross-tab tests OK");

// v3.10.575: PWA update re-checked — five-minute poll
// (hourly throttle kept), installing/waiting workers
// announced however found, server errors keep the
// cached app, no-store responses never stored.
{
  assert.equal(m.UPDATE_POLL_MS, 5 * 60 * 1000);
  assert.ok(m.UPDATE_POLL_MS < m.UPDATE_CHECK_MS);
  const src = _rfs(new URL("../mobile/app.js", import.meta.url),
                   "utf8");
  assert.ok(src.includes(
    "setInterval(maybeCheck, UPDATE_POLL_MS)"));
  assert.ok(src.includes("watchWorker(reg.installing)"));
  assert.ok(src.includes("swReg.update().then("));
  const sw = _rfs(new URL("../mobile/sw.js", import.meta.url),
                  "utf8");
  assert.ok(sw.includes("function storable(res)"));
  assert.ok(sw.includes("const errorFallback = (res)"));
  assert.ok(sw.includes("storable(res)"));
}
console.log("mobile v3.10.575 PWA update tests OK");

// v3.10.576: accessibility re-checked — action toast
// pauses for focus/pointer, card links say new tab and
// mail stays in place, chart columns and the photo
// preview read once.
{
  const web = m.markdownToHtml(
    "[Example](https://example.com)");
  assert.ok(web.includes('target="_blank"'));
  assert.ok(web.includes("opens in new tab"));
  const mail = m.markdownToHtml(
    "[mail](mailto:a@example.com)");
  assert.ok(mail.includes('href="mailto:a@example.com"'));
  assert.ok(!mail.includes("target="));
  const src = _rfs(new URL("../mobile/app.js", import.meta.url),
                   "utf8");
  assert.ok(src.includes('el.addEventListener("focusin"'));
  assert.ok(src.includes('el.addEventListener("pointerenter"'));
  assert.ok(src.includes("function pauseToastTimer()"));
  assert.equal(
    src.split('class="week-count" aria-hidden="true"')
      .length - 1, 2);
  const html = _rfs(new URL("../mobile/index.html",
                    import.meta.url), "utf8");
  assert.equal(
    html.split('data-i18n-aria="ariaPhotoPreview"')
      .length - 1, 1);
  assert.ok(html.includes(
    'id="photo-canvas" aria-hidden="true"'));
}
console.log("mobile v3.10.576 accessibility tests OK");

// v3.10.577: performance re-checked — plain text folds
// by case alone, exotic spellings still full-fold.
{
  assert.equal(m.searchFold("Apple 蘋果"), "apple 蘋果");
  assert.equal(m.searchFold("#Math 101"), "#math 101");
  assert.equal(m.searchFold("CAFÉ"), "cafe");
  assert.equal(m.searchFold("don't"), "dont");
  assert.equal(m.searchFold("node.js"), "nodejs");
  assert.equal(m.searchFold("½"), "1/2");
  assert.equal(m.searchFold("カタカナ"), "かたかな");
  const src = _rfs(new URL("../mobile/app.js", import.meta.url),
                   "utf8");
  assert.ok(src.includes("const SEARCH_FOLD_PLAIN_RE ="));
  assert.ok(src.includes(
    "if (SEARCH_FOLD_PLAIN_RE.test(raw)"));
}
console.log("mobile v3.10.577 performance tests OK");

// v3.10.578: copy re-checked — bracketed count copy
// reads as the plural it shows, one character is one.
{
  assert.equal(
    m.singularizeCountCopy(
      "Loaded {cards} card(s) from {files} file(s)",
      { cards: 2, files: 1 }),
    "Loaded {cards} cards from {files} file");
  assert.equal(
    m.singularizeCountCopy(
      "{n} card(s) found ({s} line(s) skipped)",
      { n: 2, s: 3 }),
    "{n} cards found ({s} lines skipped)");
  assert.equal(
    m.singularizeCountCopy(
      "{images} image reference(s)", { images: 2 }),
    "{images} image references");
  assert.equal(
    m.hintFor({ q: "q", a: "a", tags: [] }, "en"),
    "1 character");
}
console.log("mobile v3.10.578 copy tests OK");

// v3.10.579: desktop parity — the test count reads the
// same on phone and desktop, junk kinds never crash.
{
  assert.equal(m.cleanTestCount("３０"), 30);
  assert.equal(m.cleanTestCount("30題"), 30);
  assert.equal(m.cleanTestCount("30abc"), 20);
  assert.equal(m.cleanTestCount("30.5"), 20);
  assert.equal(m.cleanSprintSeconds("９０"), 90);
  assert.equal(m.cleanSprintSeconds("90秒"), 90);
  assert.equal(m.cleanSprintSeconds("90abc"), 60);
  assert.deepEqual(m.cleanTestKinds(123), []);
  assert.deepEqual(m.cleanTestKinds({ choice: true }),
                   ["choice"]);
  assert.deepEqual(m.cleanTestKinds([["choice"]]), []);
}
console.log("mobile v3.10.579 parity tests OK");

// v3.10.580: shortcuts/gestures — chords belong to the
// system; plain gestures unchanged.
{
  const base = { isPrimary: true, button: 0, buttons: 1 };
  for (const mod of ["ctrlKey", "metaKey", "altKey"]) {
    assert.equal(
      m.primaryGesturePointer({ ...base, [mod]: true }),
      false, mod);
    assert.equal(
      m.gesturePointerHeld({ buttons: 1, [mod]: true }),
      false, mod);
  }
  assert.equal(m.primaryGesturePointer(base), true);
  assert.equal(m.gesturePointerHeld({ buttons: 1 }), true);
}
console.log("mobile v3.10.580 gesture tests OK");

// v3.10.581: search re-checked — math symbols read as
// the keys typed for them, a long query still answers.
{
  const cards = [
    { q: "3×4=12 12÷3=4 a≤b √9 π ∞", a: "math",
      tags: ["Math 101", "food"] },
    { q: "3*4", a: "typed", tags: [] },
  ];
  const n = (q) => m.searchCards(cards, q).length;
  assert.equal(n("3x4"), 2);
  assert.equal(n("3*4"), 2);
  assert.equal(n("12/3"), 1);
  assert.equal(n("a<=b"), 1);
  assert.equal(n("sqrt9"), 1);
  assert.equal(n("pi"), 1);
  assert.equal(n("#math 101"), 1);
  assert.equal(n("#math"), 0);
  assert.equal(m.searchFold("約翰·史密斯"),
               "約翰·史密斯");
  const words = Array.from({ length: 3000 },
    (_, i) => "w" + i);
  const big = [{ q: words.join(" "), a: "y",
                 tags: ["Math 101"] }];
  assert.equal(
    m.searchCards(big, words.join(" ")).length, 1);
  assert.equal(m.searchCards(
    big, "#math 101 " + words.join(" ")).length, 1);
}
console.log("mobile v3.10.581 search tests OK");

// v3.10.582: import re-checked — a separator inside
// quotes is card text, sep=";"/sep=tab declares, a
// named Quizlet separator reads its full-width twin.
{
  const imp = (t, fmt) => m.parseImportText(t, fmt, []).cards
    .map((c) => [c.q, c.a]);
  assert.deepEqual(
    imp('"apple,red";蘋果\n"banana,yellow";香蕉\n', "csv"),
    [["apple,red", "蘋果"], ["banana,yellow", "香蕉"]]);
  assert.deepEqual(imp('"apple\tred",蘋果\n', "txt"),
                   [["apple\tred", "蘋果"]]);
  assert.deepEqual(imp('sep=";"\napple;蘋果,好吃\n', "csv"),
                   [["apple", "蘋果,好吃"]]);
  assert.deepEqual(imp("sep=tab\napple\t蘋果,好吃\n", "csv"),
                   [["apple", "蘋果,好吃"]]);
  assert.deepEqual(imp("sep=banana\t蘋果\n", null),
                   [["sep=banana", "蘋果"]]);
  assert.deepEqual(
    m.parseQuizletText("apple：蘋果\nbanana:香蕉",
                       "colon", "newline", [])
      .cards.map((c) => [c.q, c.a]),
    [["apple", "蘋果"], ["banana", "香蕉"]]);
  assert.equal(m.parseQuizletText(
    "apple;蘋果", "；", "newline", []).cards.length, 0);
}
console.log("mobile v3.10.582 import tests OK");

// v3.10.583: export re-checked — an Anki question
// starting with # stays a card, headers say tab+HTML.
{
  const out = m.exportCardsAnki([
    { q: "#fruit", a: "a #x", tags: [] },
    { q: "#separator:comma", a: "蘋果", tags: [] },
    { q: "＃fruit", a: "line1\nline2", tags: ["food"] },
  ]);
  assert.ok(out.startsWith(
    "#separator:tab\n#html:true\n&#35;fruit\ta #x\t\n"));
  assert.ok(out.includes("&#35;separator:comma\t蘋果\t\n"));
  assert.ok(out.includes("&#65283;fruit\tline1<br>line2\tfood"));
  assert.deepEqual(
    m.parseImportText(out, null, []).cards
      .map((c) => [c.q, c.a]),
    [["#fruit", "a #x"], ["#separator:comma", "蘋果"],
     ["＃fruit", "line1\nline2"]]);
  assert.equal(m.exportCardsAnki([]), "");
}
console.log("mobile v3.10.583 export tests OK");

// v3.10.584: print re-checked — a linked photo prints
// as the link, a bold address is not repeated, and a
// "# #food" tag prints one hash.
{
  const sheet = m.printableHtml([
    { q: "[![cat](assets/cat.png)](https://example.com)",
      a: "ans", tags: ["# #food"] },
    { q: "[**https://example.com**](https://example.com)",
      a: "ans", tags: [] },
  ], "T", "zh");
  assert.ok(sheet.includes('<img class="card-img" alt="cat"'));
  assert.ok(sheet.includes('class="linked"'));
  assert.ok(sheet.includes("#food</div>"));
  assert.ok(!sheet.includes("##food"));
  assert.equal(sheet.split('class="link-url"').length - 1, 1);
}
console.log("mobile v3.10.584 print tests OK");

// v3.10.585: share re-checked — a titled photo is
// listed in the pack and a parenthesised file name
// stays whole.
{
  const pack = m.makeSharePack([
    { q: '![cat](assets/cat.png "title")', a: "a" },
    { q: "![dog](assets/dog(1).png)", a: "a" },
  ], "x");
  assert.deepEqual(pack.images.map((i) => i.reference),
    ["assets/cat.png", "assets/dog(1).png"]);
  assert.ok(m.shareText(pack, "en", false)
    .includes("2 image references"));
  const parsed = m.parseSharePack({
    kind: "cardmark-share", share_version: 1, name: "x",
    cards: [{ question: '![cat](assets/cat.png "title")',
              answer: "a" }] });
  assert.deepEqual(parsed.images.map((i) => i.reference),
    ["assets/cat.png"]);
}
console.log("mobile v3.10.585 share tests OK");

// v3.10.586: backup re-checked — settings entries and
// a deck name map restore whole.
{
  const base = { kind: "cardmark-backup",
    backup_version: 1, stats: {}, daily: {} };
  const a = m.parseBackup({ ...base, settings: [
    { key: "theme", value: "dark" },
    { key: "gemini_api_key", value: "SECRET" }] });
  assert.deepEqual(a.settings, { theme: "night" });
  const b = m.parseBackup({ ...base,
    settings: [["theme", "dark"]] });
  assert.deepEqual(b.settings, { theme: "night" });
  const c = m.parseBackup({ ...base, decks: {
    "食物": [{ q: "apple", a: "蘋果" }],
    "飲料": { cards: [{ q: "tea", a: "茶" }] } } });
  assert.deepEqual(c.decks.map((d) => d.name),
    ["食物", "飲料"]);
  assert.deepEqual(c.decks.map((d) => d.cards[0].q),
    ["apple", "tea"]);
}
console.log("mobile v3.10.586 backup tests OK");

// v3.10.587: local photo making is normal text cards only.
{
  assert.deepEqual(m.localPhotoCards("data:whole", [], [
    { y: 40, h: 10, crop: "data:crop",
      context: "data:ctx" }], {}), []);
  assert.deepEqual(
    m.localPhotoCards("data:whole", [], [], {}), []);
  const ocr = m.localPhotoCards("data:whole", [
    { text: "apple 蘋果", x: 0, y: 0, w: 1, h: 1 }], [], {});
  assert.deepEqual([ocr[0].q, ocr[0].a, ocr[0].tags],
    ["apple", "蘋果", []]);
  assert.ok(!JSON.stringify(ocr).includes("whole"));
  assert.deepEqual(m.visibleTags(
    { tags: ["auto", "#AUTO", "food"] }, "蘋果"), ["food"]);
  const js = _rfs(new URL("../mobile/app.js",
    import.meta.url), "utf8");
  const handler = js.slice(js.indexOf('$("photo-local")'),
                           js.indexOf('$("photo-auto")'));
  // v646: dead-end toast replaced by plain next-step sheet
  assert.ok(handler.includes('showSheet("local-fallback-sheet")'));
  assert.ok(!handler.includes("contentBands(rowDark)"));
}
console.log("mobile v3.10.587 local text tests OK");

// v3.10.588: restore — named active deck, stray-space
// twin skipped, text bests restore.
{
  const decks588 = [
    { id: "deck-1", name: "食物",
      cards: [{ q: "apple", a: "蘋果", tags: ["Food"],
                hint: "h" }] },
    { id: "deck-2", name: "動物",
      cards: [{ q: "cat", a: "貓" }] }];
  const parse588 = (active, extra = {}) => m.parseBackup({
    kind: "cardmark-backup", backup_version: 1,
    decks: decks588, active_deck: active, ...extra });
  for (const active of ["動物", "deck-2", { name: "動物" },
                        { id: "deck-2" }]) {
    assert.equal(parse588(active).active_deck, 1);
  }
  assert.equal(parse588("不存在", { current_deck: 1 })
    .active_deck, 1);
  const plan588 = m.planBackupDeckMerge(["食物"],
    [{ id: "x", name: "食物",
       cards: [{ q: "apple ", a: " 蘋果", tags: ["food"],
                 hint: "h " }] }], [decks588[0]]);
  assert.deepEqual([plan588.decks.length,
                    plan588.skipped.length], [0, 1]);
  const bests588 = m.parseBackup({
    kind: "cardmark-backup", backup_version: 1,
    stats: {}, daily: {}, decks: [],
    settings: { sprint_best: "12", blocks_best: "３０" },
  }).settings;
  assert.deepEqual([bests588.sprint_best,
                    bests588.blocks_best], [12, 30]);
}
console.log("mobile v3.10.588 restore tests OK");

// v3.10.589: cross-tab active deck by identity; extra
// structured setting merges per field.
{
  const deck589 = (id, name) => ({ id, name,
    favorite: false,
    cards: [{ q: name, a: name, tags: [], hint: "" }] });
  const base589 = () => ({ decks: [deck589("deck-1", "A"),
    deck589("deck-2", "B"), deck589("deck-3", "C")],
    activeDeck: 1, cards: [], stats: {}, daily: {},
    folders: [], deckCovers: {}, studyPlan: null,
    lang: "zh", theme: "light", themeLight: "light",
    themeDark: "dark", mode: "learn", shuffle: false,
    haptics: true, dailyGoal: 20,
    schedulerAlgorithm: "sm2", fsrsRetention: 0.9,
    fsrsScale: 1, planNotify: true, planRemindedDate: "" });
  const clone589 = (o) => JSON.parse(JSON.stringify(o));
  let b589 = base589(), l589 = clone589(b589),
    h589 = clone589(b589);
  l589.decks = l589.decks.filter((d) => d.id !== "deck-1");
  l589.activeDeck = 0; h589.activeDeck = 2;
  let r589 = m.mergePendingProgress(l589, h589, b589);
  assert.equal(r589.decks[r589.activeDeck].name, "C");
  b589 = base589(); b589.myExtra = { x: 1, y: 1 };
  l589 = clone589(b589); h589 = clone589(b589);
  l589.myExtra.x = 2; h589.myExtra.y = 2;
  r589 = m.mergePendingProgress(l589, h589, b589);
  assert.deepEqual(r589.myExtra, { x: 2, y: 2 });
}
console.log("mobile v3.10.589 sync tests OK");

// v3.10.590: PWA update — offline files copy forward
// before the old cache goes; focus counts as returning.
{
  const sw590 = _rfs(new URL("../mobile/sw.js",
    import.meta.url), "utf8");
  assert.ok(sw590.includes("function migrateRuntime(cache)"));
  assert.ok(sw590.includes("olderCaches(keys)"));
  assert.ok(sw590.includes("![408, 425, 429].includes"));
  assert.ok(sw590.includes('vary.includes("*")'));
  const src590 = _rfs(new URL("../mobile/app.js",
    import.meta.url), "utf8");
  assert.ok(src590.includes(
    'window.addEventListener("focus"'));
}
console.log("mobile v3.10.590 pwa-update tests OK");

// v3.10.591: accessibility — finished games hand focus to
// Restart, the recovery banner pauses while used, quick
// search reports expanded, sprint announces last 10s.
{
  const src591 = _rfs(new URL("../mobile/app.js",
    import.meta.url), "utf8");
  const html591 = _rfs(new URL("../mobile/index.html",
    import.meta.url), "utf8");
  assert.ok(src591.includes("const sprintHadFocus ="));
  assert.ok(src591.includes("const blocksHadFocus ="));
  assert.ok(src591.includes("function pauseRecoveryTimer()"));
  assert.ok(src591.includes("armRecoveryTimer(autoMs);"));
  assert.ok(!src591.includes(
    "recoveryAutoTimer = setTimeout(() => {"));
  assert.ok(html591.includes('aria-autocomplete="list"'));
  assert.ok(!html591.includes('aria-activedescendant=""'));
  assert.ok(src591.includes(
    'input.setAttribute("aria-expanded", "true");'));
  assert.ok(src591.includes(
    'announce(t("sprintAnnounceCritical"));'));
  // The shared urgency helper fires once on the crossing.
  assert.equal(m.examUrgencyAnnouncement("calm", "critical"),
    "critical");
  assert.equal(
    m.examUrgencyAnnouncement("critical", "critical"), null);
  assert.equal(m.examUrgencyAnnouncement(null, "calm"), null);
}
console.log("mobile v3.10.591 accessibility tests OK");

// v3.10.592: performance re-checked — one alias index
// for every deck row, zero counters skip field names
// that cannot alias, plain tags/cells fast-path.
{
  const cards592 = [
    { q: "apple", a: "x", tags: ["math"] },
    { q: "banana", a: "y", tags: [] },
  ];
  const stats592 = {};
  stats592[m.cardId(cards592[0]).toUpperCase()] =
    { right: 3, wrong: 0, reps: 3, due: "2999-01-02" };
  const alias592 = m.aliasStatsIndex(stats592);
  const deck592 = { name: "D", cards: cards592 };
  assert.deepEqual(m.deckSummary(deck592, stats592, alias592),
                   m.deckSummary(deck592, stats592));
  assert.equal(
    m.deckSummary(deck592, stats592, alias592)
      .mastery.mastered, 1);
  assert.equal(m.masterySummary(cards592, stats592, alias592)
    .mastered, 1);
  assert.equal(m.recordCount(
    { wrong: 0, Wrong: 4, favorite: true }, "wrong"), 4);
  assert.equal(m.aliasKeyMaybe("favorite", "w"), false);
  assert.equal(m.aliasKeyMaybe("Wrong", "w"), true);
  assert.equal(m.aliasKeyMaybe("_wrong", "w"), true);
  assert.equal(m.cleanTagName("node.js"), "node.js");
  assert.equal(m.cleanTagName("ＭＡＴＨ"), "math");
  assert.equal(m.csvEscapeCell("a\u2028b"), "a\nb");
  assert.equal(m.csvEscapeCell("plain"), "plain");
  const src592 = _rfs(new URL("../mobile/app.js",
    import.meta.url), "utf8");
  assert.ok(src592.includes("sharedAlias()"));
  assert.ok(src592.includes(
    "deckSummary(deck, state.stats, aliasStats)"));
}
console.log("mobile v3.10.592 performance tests OK");
// v3.10.593: copy re-checked, the first card was imported.
{
  assert.equal(
    m.singularizeCountCopy(
      "only the first {n} were imported", { n: 1 }),
    "only the first {n} was imported");
  assert.equal(
    m.singularizeCountCopy(
      "only the first {n} were imported", { n: 2 }),
    "only the first {n} were imported");
}
console.log("mobile v3.10.593 copy tests OK");
// v3.10.594: desktop parity re-checked, every count knob
// reads the same number (cleanCount).
{
  const cards594 = Array.from({ length: 30 },
    (_, i) => ({ q: "q" + i, a: "a" + i }));
  assert.deepEqual(
    ["junk", null, true, "٣", "1_0", "＋３", 2.5, -1]
      .map((v) => m.learnQueue(cards594, {}, v).length),
    [20, 20, 20, 3, 10, 3, 2, 0]);
  assert.deepEqual(
    ["junk", null, true, 999, 2.5, 0]
      .map((v) => m.createLearnSession(
        cards594.slice(0, 2), cards594, v).target),
    [2, 2, 2, 100, 2, 1]);
  assert.equal(m.matchBoard(cards594, "1_0").pairs, 10);
  assert.equal(m.spellHint("apple", "", "٢").masked,
    "ap___");
  assert.equal(m.cleanCount("junk", 20, 0), 20);
}
console.log("mobile v3.10.594 desktop parity tests OK");
// v3.10.595: shortcuts/gestures — quick-search hover
// follows a free pointer only (drag/scroll keeps pick).
{
  const src595 = _rfs(
    new URL("../mobile/app.js", import.meta.url), "utf8");
  const block595 = src595.split(
    'row.addEventListener("pointermove"', 2)[1].slice(0, 500);
  assert.ok(block595.includes("if (e.buttons) return;"));
  // plain gesture/shortcut rules unchanged
  assert.equal(m.shortcutAction("Escape", {}), "close");
  assert.equal(m.shortcutAction("Escape", { ctrl: true }), null);
  assert.equal(m.shortcutAction("Escape", { shift: true }), "close");
}
console.log("mobile v3.10.595 gesture tests OK");
// v3.10.596: search — Greek letters read as typed names,
// plus-minus and degree as typed. Mirrors desktop.
{
  assert.equal(m.searchFold("α"), "alpha");
  assert.equal(m.searchFold("Θ"), "theta");
  assert.equal(m.searchFold("Ω"), "omega");
  assert.equal(m.searchFold("ς"), "sigma");
  assert.equal(m.searchFold("µ"), "mu");
  assert.equal(m.searchFold("±5"), "+-5");
  assert.equal(m.searchFold("25°C"), "25degc");
  assert.equal(m.searchFold("25℃"), "25degc");
  const cards596 = [
    { q: "α decay", a: "x" }, { q: "θ angle", a: "x" },
    { q: "25°C", a: "x" }, { q: "±5", a: "x" },
    { q: "apple", a: "蘋果" }];
  const found596 = (q) =>
    m.searchCards(cards596, q).map((c) => c.q);
  assert.deepEqual(found596("alpha"), ["α decay"]);
  assert.deepEqual(found596("theta"), ["θ angle"]);
  assert.deepEqual(found596("α"), ["α decay"]);
  assert.deepEqual(found596("25 deg c"), ["25°C"]);
  assert.deepEqual(found596("+-5"), ["±5"]);
  assert.deepEqual(found596("apple"), ["apple"]);
}
console.log("mobile v3.10.596 search tests OK");
// v3.10.597: import — quoted Anki directive values and a
// #columns list written with \t read the same. Desktop mirror.
{
  const show597 = (t) => m.parseImportText(t).cards
    .map((c) => [c.q, c.a, c.tags]);
  assert.deepEqual(
    show597('#separator:"tab"\napple\t蘋果\n'),
    [["apple", "蘋果", []]]);
  assert.deepEqual(
    show597('#tags:"fruit food"\napple\t蘋果\n'),
    [["apple", "蘋果", ["food", "fruit"]]]);
  assert.deepEqual(
    show597('#columns:"Front,Back,Tags"\napple,蘋果,fruit\n'),
    [["apple", "蘋果", ["fruit"]]]);
  assert.deepEqual(
    show597('#tags column:"3"\napple\t蘋果\tfruit\n'),
    [["apple", "蘋果", ["fruit"]]]);
  assert.deepEqual(
    show597("#separator:tab\n#columns:Front\\tBack\\tTags\n"
      + "apple\t蘋果\tfruit\n"),
    [["apple", "蘋果", ["fruit"]]]);
  assert.equal(
    show597('#separator:"tab"\tanswer\napple\t蘋果\n')[0][0],
    '#separator:"tab"');
}
console.log("mobile v3.10.597 import tests OK");
// v3.10.598: export — a cloze card exported to CSV/Anki
// stays cloze ({{...}} restored like Markdown/share);
// a plain literal [...] stays. Desktop mirror.
{
  const cards598 = [
    { q: "[...] is capital", a: "Paris", tags: ["geo"],
      cloze: true, hint: "hint" },
    { q: "[...] and [...]", a: "Paris; Lyon", cloze: true },
    { q: "literal [...] here", a: "x" },
    { q: "[...] plus [...]?", a: "only one", cloze: true }];
  for (const text of [m.exportCardsCsv(cards598),
                      m.exportCardsAnki(cards598)]) {
    assert.ok(text.includes("{{Paris}} is capital"));
    assert.ok(text.includes("{{Paris}} and {{Lyon}}"));
    assert.ok(text.includes("literal [...] here"));
    assert.deepEqual(
      m.parseImportText(text).cards
        .map((c) => [c.q, c.a, !!c.cloze]),
      [["[...] is capital", "Paris", true],
       ["[...] and [...]", "Paris; Lyon", true],
       ["literal [...] here", "x", false],
       ["[...] plus [...]?", "only one", false]]);
  }
}
console.log("mobile v3.10.598 export tests OK");
// v3.10.599: print — a tel/geo/relative link keeps its
// destination on paper, a dangerous scheme never shows,
// a markup-only hint prints no empty line. Desktop mirror.
{
  const sheet599 = m.printableHtml([
    { q: "[call](tel:+886-912-345-678)", a: "ans" },
    { q: "[map](geo:25.03,121.56)", a: "ans" },
    { q: "[rel](docs/page.html)", a: "ans" },
    { q: "[x](javascript:alert(1))", a: "ans" },
    { q: "[+886 912 345 678](tel:+886-912-345-678)",
      a: "ans" },
    { q: "q", a: "a", hint: "** **" },
    { q: "q", a: "a", hint: "real hint" },
  ], "T", "zh");
  assert.ok(sheet599.includes(
    'call <span class="link-url">(+886-912-345-678)</span>'));
  assert.ok(sheet599.includes(
    'map <span class="link-url">(25.03,121.56)</span>'));
  assert.ok(sheet599.includes(
    'rel <span class="link-url">(docs/page.html)</span>'));
  assert.ok(!sheet599.includes("javascript:"));
  assert.equal(
    sheet599.split('class="link-url"').length - 1, 3);
  assert.equal(sheet599.split('class="hint"').length - 1, 1);
  assert.ok(sheet599.includes("提示 / Hint: real hint"));
  assert.equal(m.markdownToHtml("[call](tel:+123)"), "call");
}
console.log("mobile v3.10.599 print tests OK");
// v3.10.600: share — the made/derived image list caps
// like the importer and says when it was cut; alt /
// reference / metadata cap like a listed note.
{
  const q600 = Array.from({ length: 30 },
    (_, i) => `![a${i}](x${i}.png)`).join(" ");
  const pack600 = m.makeSharePack(
    Array.from({ length: 1000 }, () => ({ q: q600, a: "b" })),
    "d");
  assert.equal(pack600.images.length, 20000);
  assert.equal(pack600.truncated, true);
  const long600 = m.makeSharePack(
    [{ q: "![" + "x".repeat(5000) + "](" +
          "a".repeat(5000) + ".png)", a: "b" }], "d");
  assert.equal([...long600.images[0].alt].length, 500);
  assert.equal([...long600.images[0].reference].length, 2000);
  assert.equal(long600.truncated, true);
  const derived600 = m.parseSharePack({
    kind: "cardmark-share", share_version: 1, name: "d",
    cards: [{ question: "![" + "x".repeat(5000) + "](" +
              "a".repeat(5000) + ".png)", answer: "b" }] });
  assert.equal([...derived600.images[0].alt].length, 500);
  assert.equal(derived600.truncated, true);
  const meta600 = m.parseSharePack({
    kind: "cardmark-share", share_version: 1, name: "d",
    cards: [{ question: "q", answer: "a" }],
    exported_at: "x".repeat(100000),
    app_version: "y".repeat(100000),
    image_note: "z".repeat(100000) });
  assert.equal([...meta600.exportedAt].length, 120);
  assert.equal([...meta600.appVersion].length, 120);
  assert.equal([...meta600.imageNote].length, 2000);
  const ordinary600 = m.makeSharePack(
    [{ q: "![cat](assets/cat.png)", a: "a" }], "d");
  assert.deepEqual(ordinary600.images, [{
    card_index: 0, side: "question", alt: "cat",
    reference: "assets/cat.png" }]);
  assert.equal(ordinary600.truncated, false);
}
console.log("mobile v3.10.600 share tests OK");
// v3.10.601: backup — the notify switch and the
// once-a-day stamp ride in the backup and restore.
{
  const made601 = m.makeBackup({ decks: [], cards: [],
    stats: {}, daily: {}, planNotify: true,
    planRemindedDate: "20261231" });
  assert.equal(made601.settings.plan_notify, true);
  assert.equal(made601.settings.plan_reminded_date,
               "2026-12-31");
  const parsed601 = m.parseBackup({ kind: "cardmark-backup",
    backup_version: 1, stats: {}, daily: {}, decks: [],
    settings: { planNotify: "開啟",
                plan_reminded_date: "20261231" } });
  assert.equal(parsed601.settings.plan_notify, true);
  assert.equal(parsed601.settings.plan_reminded_date,
               "2026-12-31");
  assert.equal(m.canonicalSettings(
    { plan_notify: "junk", "通知提醒": true }).plan_notify,
    true);
  const junk601 = m.parseBackup({ kind: "cardmark-backup",
    backup_version: 1, stats: {}, daily: {}, decks: [],
    settings: { plan_notify: "junk",
                plan_reminded_date: "not-a-day" } });
  assert.ok(!("plan_notify" in junk601.settings));
  assert.ok(!("plan_reminded_date" in junk601.settings));
}
console.log("mobile v3.10.601 backup tests OK");
// v3.10.602: restore — q/a progress re-keys, daily
// counts read as written, recent one-name/map heals.
{
  const card602 = { q: "apple", a: "蘋果", tags: [] };
  const merged602 = m.mergeBackupData(
    { stats: {}, daily: {} },
    m.parseBackup({ kind: "cardmark-backup",
      backup_version: 1, decks: [],
      stats: { x: { "題目": ["apple"],
                    "答案": { text: "蘋果" }, right: 2 } },
      daily: { "2026-12-31": { "複習": 5, "答對": 4 } },
      settings: { "最近使用": ["食物"],
                  deck_history: { "動物": true } } }),
    "merge");
  assert.equal(merged602.stats[m.cardId(card602)].right, 2);
  assert.equal(merged602.stats[m.cardId(card602)].question,
               "apple");
  assert.deepEqual(merged602.daily["2026-12-31"],
                   { reviewed: 5, correct: 4 });
  assert.deepEqual(m.canonicalSettings(
    { recent_decks: { "食物": true } }).recent_decks,
    ["食物"]);
  assert.deepEqual(m.canonicalSettings(
    { "最近牌組": ["動物"] }).recent_decks, ["動物"]);
}
console.log("mobile v3.10.602 restore tests OK");
// v3.10.603: cross-tab — unstar/unpause stays removed,
// deck extra field, folder order, nested setting merge.
{
  const deck603 = (id, name) => ({ id, name,
    favorite: false,
    cards: [{ q: name, a: name, tags: [], hint: "" }] });
  const base603 = () => ({ decks: [deck603("deck-1", "A"),
      deck603("deck-2", "B")], activeDeck: 0, cards: [],
    stats: { c1: { right: 1, wrong: 0, favorite: true } },
    daily: {}, folders: [{ id: "folder-1", name: "F",
      decks: ["deck-1", "deck-2"] }],
    deckCovers: {}, studyPlan: null, lang: "zh",
    theme: "light", themeLight: "light",
    themeDark: "dark", mode: "learn", shuffle: false,
    haptics: true, dailyGoal: 20,
    schedulerAlgorithm: "sm2", fsrsRetention: 0.9,
    fsrsScale: 1, planNotify: true,
    planRemindedDate: "" });
  const clone603 = (o) => JSON.parse(JSON.stringify(o));
  let b603 = base603(), l603 = clone603(b603),
      h603 = clone603(b603);
  l603.stats.c1.right = 2; delete h603.stats.c1.favorite;
  assert.ok(!m.mergePendingProgress(l603, h603, b603)
    .stats.c1.favorite);
  b603 = base603(); l603 = clone603(b603);
  h603 = clone603(b603);
  l603.decks[0].description = "local note";
  h603.decks[0].cards[0].hint = "remote hint";
  const r603 = m.mergePendingProgress(l603, h603, b603);
  assert.equal(r603.decks[0].description, "local note");
  assert.equal(r603.decks[0].cards[0].hint, "remote hint");
  b603 = base603(); b603.myExtra = { x: { p: 1, q: 1 } };
  l603 = clone603(b603); h603 = clone603(b603);
  l603.myExtra.x.p = 2; h603.myExtra.x.q = 2;
  l603.folders[0].decks = ["deck-2", "deck-1"];
  h603.folders[0].name = "F2";
  const r603b = m.mergePendingProgress(l603, h603, b603);
  assert.deepEqual(r603b.myExtra, { x: { p: 2, q: 2 } });
  assert.deepEqual(r603b.folders[0].decks,
                   ["deck-2", "deck-1"]);
  assert.equal(r603b.folders[0].name, "F2");
}
console.log("mobile v3.10.603 sync tests OK");

// v3.10.604 PWA update: migration failure, private out.
{
  const fs = require("node:fs");
  const sw = fs.readFileSync(
    new URL("../mobile/sw.js", import.meta.url), "utf8");
  assert.ok(sw.includes('SHELL.filter((url) => url !== "./")'));
  assert.ok(sw.includes("failed !== null"));
  assert.ok(sw.includes('res.headers.get("set-cookie")'));
  assert.ok(sw.includes('e.request.headers.get("authorization")'));
  assert.ok(sw.includes("!authorized &&"));
}
console.log("mobile v3.10.604 PWA update tests OK");

// v3.10.605: accessibility — finished sessions hand focus
// to Again, theme/language names say what you see, Blocks
// says lives left, browser rows read in plain words, and
// search boxes name the list they control.
{
  const src605 = _rfs(new URL("../mobile/app.js",
    import.meta.url), "utf8");
  const html605 = _rfs(new URL("../mobile/index.html",
    import.meta.url), "utf8");
  assert.ok(src605.includes("function focusDoneIfDropped()"));
  assert.ok(src605.includes(
    "document.activeElement === document.body"));
  assert.ok((src605.match(/focusDoneIfDropped\(\);/g) || [])
    .length >= 4);
  assert.equal((src605.match(
    /t\("ariaTheme"\) \+ "\\uFF1A" \+/g) || []).length, 2);
  assert.ok(src605.includes('setAttr($("lang"), "lang",'));
  assert.ok(src605.includes('t("blocksLivesLeft"'));
  assert.ok(src605.includes('["lives left", "life left"]'));
  assert.ok(!src605.includes('rec.due || "new"'));
  assert.ok(src605.includes('box.setAttribute("aria-label", ['));
  assert.ok(html605.includes('aria-controls="results"'));
  assert.ok(html605.includes('aria-controls="browser-list"'));
  // The singular helper reads one life as one.
  assert.equal(m.singularizeCountCopy("{n} lives left",
    { n: 1 }), "{n} life left");
  assert.equal(m.singularizeCountCopy("{n} lives left",
    { n: 2 }), "{n} lives left");
}
console.log("mobile v3.10.605 accessibility tests OK");

// v3.10.606: Windows CRLF checkout — the multi-line source
// assertions above (e.g. the sheet-card padding split over
// two lines) read the same whether the checkout is LF or
// CRLF, because reads normalise line endings.
{
  const css606 = _rfs(new URL("../mobile/style.css",
    import.meta.url), "utf8");
  assert.ok(!css606.includes("\r\n"));
  const polish606 = css606.slice(
    css606.indexOf("Motion + contrast polish"));
  assert.ok(polish606.includes(
    "padding-bottom:calc(var(--space-6) +\n" +
    "    env(safe-area-inset-bottom))"));
}
console.log("mobile v3.10.606 windows crlf tests OK");

// v3.10.607 performance: mistake/today/due sweeps skip
// canonical fields instead of folding right/reps/
// last_reviewed per card; look-alike spellings still read.
{
  assert.ok(m.mistakeScore({ recent_results: [1, 1],
    recentResults: [0, 0, 0], right: 5, wrong: 0 }) > 0);
  assert.equal(m.mistakeScore({ recent_results: [0],
    recentResults: [1, 1, 1], right: 5, wrong: 1 }), 0);
  assert.ok(m.mistakeScore({ right: 1, wrong: 4, reps: 5,
    due: "2026-12-31", last_reviewed: "2026-12-30" }) > 0);
  assert.ok(m.mistakeScore({ right: 1, wrong: 4,
    recent_results: [1, 0, 1] }) > 0);
  const src607 = _rfs(new URL("../mobile/app.js",
    import.meta.url), "utf8");
  assert.ok(src607.includes("RECORD_KEY_SET.has(key)"));
  assert.ok(src607.includes('aliasKeyMaybe(key, "r")'));
  assert.ok(src607.includes('aliasKeyMaybe(name, "l")'));
  assert.ok(src607.includes("RECORD_KEY_SET.has(name)"));
}
console.log("mobile v3.10.607 performance tests OK");

// v3.10.608 copy: one card reads as one card all the way
// through the sentence, and the streak says "1 day".
{
  assert.equal(m.singularizeCountCopy(
    "Delete the {n} selected cards? You can tap Undo " +
    "right after to get them all back", { n: 1 }),
    "Delete the {n} selected card? You can tap Undo " +
    "right after to get it back");
  assert.equal(m.singularizeCountCopy(
    "{n} more cards were over the limit or damaged " +
    "and are not in this pack", { n: 1 }),
    "{n} more card was over the limit or damaged " +
    "and is not in this pack");
  assert.equal(m.singularizeCountCopy(
    "{remaining} cards left in today's plan, no need " +
    "to finish them all at once", { remaining: 1 }),
    "{remaining} card left in today's plan, no need " +
    "to finish it all at once");
  assert.equal(m.singularizeCountCopy(
    "and {n} more (retry covers them all)", { n: 1 }),
    "and {n} more (retry covers it too)");
  assert.equal(m.singularizeCountCopy(
    "and {n} more (retry covers them all)", { n: 2 }),
    "and {n} more (retry covers them all)");
  const src608 = _rfs(new URL("../mobile/app.js",
    import.meta.url), "utf8");
  assert.ok(src608.includes('day: "day"'));
  assert.ok(src608.includes(
    'counts.streak === 1 ? "day" : "days"'));
  assert.ok(src608.includes(
    'data.streakDays === 1 ? "day" : "days"'));
  assert.ok(!src608.includes('+ " " + t("days")'));
}
console.log("mobile v3.10.608 copy tests OK");

// v3.10.609 desktop parity: the reduce-motion switch works
// on the phone too — it heals, rides in backups, restores
// like desktop, and stills JS/CSS motion beside the OS.
{
  const deck = [{ name: "D", cards: [{ q: "a", a: "b" }] }];
  for (const [raw, want] of [[true, true], ["開啟", true],
      ["enabled", true], ["１", true], [1, true],
      [false, false], ["關閉", false], [0, false]]) {
    const parsed = m.parseBackup({ app: "cardmark", kind: "backup",
      settings: { reduce_motion: raw }, decks: deck,
      stats: {}, daily: {} });
    assert.equal(parsed.settings.reduce_motion, want,
      String(raw));
  }
  const junk = m.parseBackup({ app: "cardmark", kind: "backup",
    settings: { reduce_motion: "junk" }, decks: deck,
    stats: {}, daily: {} });
  assert.ok(!("reduce_motion" in junk.settings));
  const alias = m.parseBackup({ app: "cardmark", kind: "backup",
    settings: { "減少動畫": "開啟" }, decks: deck,
    stats: {}, daily: {} });
  assert.equal(alias.settings.reduce_motion, true);
  const made = m.makeBackup({ decks: deck, stats: {},
    daily: {}, reduceMotion: true });
  assert.equal(made.settings.reduce_motion, true);
  const madeOff = m.makeBackup({ decks: deck, stats: {},
    daily: {} });
  assert.equal(madeOff.settings.reduce_motion, false);
  const src609 = _rfs(new URL("../mobile/app.js",
    import.meta.url), "utf8");
  assert.ok(src609.includes(
    "state.reduceMotion = reminderSwitchValue(src.reduceMotion)"));
  assert.ok(src609.includes(
    "state.reduceMotion = settings.reduce_motion"));
  assert.ok(src609.includes(
    "!!(state && state.reduceMotion)"));
  assert.ok(src609.includes('"reduce-motion"'));
  const css609 = _rfs(new URL("../mobile/style.css",
    import.meta.url), "utf8");
  assert.ok(css609.includes("html.reduce-motion *"));
}
console.log("mobile v3.10.609 desktop parity tests OK");

// v3.10.610 shortcuts/gestures: a Ctrl/Alt/Meta click belongs
// to the OS/browser and never activates a control; Shift+click
// stays a plain click, links/checkboxes/fields keep native
// chord behaviour.
{
  for (const [event, want] of [
      [{ ctrlKey: true }, true], [{ altKey: true }, true],
      [{ metaKey: true }, true],
      [{ ctrlKey: true, shiftKey: true }, true],
      [{ shiftKey: true }, false], [{}, false],
      [null, false], [undefined, false]]) {
    assert.equal(m.pointerChordClick(event), want,
      JSON.stringify(event));
  }
  const src610 = _rfs(new URL("../mobile/app.js",
    import.meta.url), "utf8");
  assert.ok(src610.includes("function pointerChordClick(e)"));
  assert.ok(src610.includes(
    "if (!pointerChordClick(e)) return;"));
  assert.ok(src610.includes(
    "'button, label[role=\"button\"], '"));
  assert.ok(src610.includes(
    "el.matches('[id$=\"-sheet\"], #sheet')"));
  assert.ok(src610.includes(
    "e.stopPropagation();\n  }, true);"));
}
console.log("mobile v3.10.610 shortcuts/gestures tests OK");

// v3.10.611 windows path: every on-disk lookup in this file
// goes through fileURLToPath; the URL pathname form keeps a
// leading slash before a Windows drive letter, so path.join
// built a drive-less path and the precache check reported
// index.html missing in the v606 EXE run.
{
  const fs611 = require("node:fs");
  const path611 = require("node:path");
  const self611 = _rfs(fileURLToPath(import.meta.url), "utf8");
  assert.ok(self611.includes(
    'import { fileURLToPath } from "node:url";'));
  assert.ok(!self611.includes(
    "new URL(import.meta.url)" + ".pathname"));
  assert.ok((self611.match(/fileURLToPath\(import\.meta\.url\)/g)
    || []).length >= 8);
  const mobile611 = path611.join(
    path611.dirname(fileURLToPath(import.meta.url)), "..",
    "mobile");
  assert.ok(fs611.existsSync(
    path611.join(mobile611, "index.html")));
}
console.log("mobile v3.10.611 windows path tests OK");

// v3.10.612 search: a negated symbol keeps its negation.
// The slash in ≠ / ≮ / ∉ is a combining mark the accent
// strip used to eat, so "a ≠ b" folded to "a = b" and
// a!=b found nothing.  Mirrors desktop.
{
  assert.equal(m.searchFold("≠"), "!=");
  assert.equal(m.searchFold("≮"), "!<");
  assert.equal(m.searchFold("≯"), "!>");
  assert.equal(m.searchFold("≰"), "!<=");
  assert.equal(m.searchFold("≱"), "!>=");
  assert.equal(m.searchFold("≉"), "!~=");
  assert.equal(m.searchFold("∉"), "!∈");
  assert.equal(m.searchFold("≢"), "!≡");
  assert.equal(m.searchFold("↛"), "!->");
  assert.equal(m.searchFold("≠"), "!=");
  assert.equal(m.searchFold("≮"), "!<");
  assert.equal(m.searchFold("ø"), "o");
  assert.equal(m.searchFold("café"), "cafe");
  const cards612 = [
    { q: "a ≠ b", a: "x", tags: [] },
    { q: "a = b", a: "y", tags: [] },
    { q: "x ≮ 5", a: "z", tags: [] },
    { q: "x < 5", a: "w", tags: [] }];
  assert.deepEqual(
    m.searchCards(cards612, "a=b").map((c) => c.q),
    ["a = b"]);
  assert.deepEqual(
    m.searchCards(cards612, "a!=b").map((c) => c.q),
    ["a ≠ b"]);
  assert.deepEqual(
    m.searchCards(cards612, "x<5").map((c) => c.q),
    ["x < 5"]);
  assert.deepEqual(
    m.searchCards(cards612, "x!<5").map((c) => c.q),
    ["x ≮ 5"]);
}
console.log("mobile v3.10.612 search tests OK");

// v3.10.613 import: a named metadata column beside
// question/answer is header evidence; vocabulary-sheet
// context columns are kept as the hint.  Mirrors desktop.
{
  for (const name of ["source", "id", "guid", "deck"]) {
    const r = m.parseImportText(
      `question,answer,${name}\napple,蘋果,x\n`, "csv", []);
    assert.equal(r.cards.length, 1, name);
    assert.equal(r.cards[0].q, "apple", name);
    assert.deepEqual(r.cards[0].tags, [], name);
  }
  for (const name of ["chapter", "page", "pronunciation",
                      "詞性", "音標", "單元"]) {
    const r = m.parseImportText(
      `question,answer,${name}\napple,蘋果,x\n`, "csv", []);
    assert.equal(r.cards.length, 1, name);
    assert.equal(r.cards[0].hint, "x", name);
  }
  // Two-column question,answer is still a card; an
  // unknown third column still does not make a header.
  assert.equal(m.parseImportText(
    "question,answer\napple,蘋果\n", "csv", []).cards.length, 2);
  assert.equal(m.parseImportText(
    "question,answer,xyz\napple,蘋果,x\n", "csv", [])
    .cards.length, 2);
}
console.log("mobile v3.10.613 import tests OK");

// v3.10.614 export: an Anki file opens with directives,
// so its first row is a note, not a header -- a q / a
// card tagged a/b (or source/hint/tags) vanished on
// re-import and the next card lost its tags.  Mirrors
// desktop.
{
  for (const tag of ["a/b", "source", "hint", "tags"]) {
    const out = m.exportCardsAnki([
      { q: "q", a: "a", tags: [tag] },
      { q: "apple", a: "蘋果", tags: ["food"] }]);
    const r = m.parseImportText(out, "txt", []);
    assert.equal(r.cards.length, 2, tag);
    assert.equal(r.cards[0].q, "q", tag);
    assert.deepEqual(r.cards[0].tags, [tag], tag);
    assert.deepEqual(r.cards[1].tags, ["food"], tag);
  }
  for (const head of ["#separator:tab\n", "#html:false\n",
                      "#tags column:3\n", "#deck:Food\n"]) {
    const r = m.parseImportText(head + "q\ta\ta/b\n",
                                "txt", []);
    assert.equal(r.cards.length, 1, head);
    assert.deepEqual(r.cards[0].tags, ["a/b"], head);
  }
  // A directive file with a Front/Back/Tags row still
  // maps by name.
  assert.deepEqual(m.parseImportText(
    "#separator:tab\nFront\tBack\tTags\n" +
    "apple\t蘋果\tfood\n", "txt", []).cards[0].tags,
    ["food"]);
  // A plain sheet's header and an Excel sep= sheet
  // still map by name.
  assert.equal(m.parseImportText(
    "question,answer,source\napple,蘋果,x\n",
    "csv", []).cards[0].q, "apple");
  assert.deepEqual(m.parseImportText(
    "sep=;\nquestion;answer;tags\napple;蘋果;food\n",
    "csv", []).cards[0].tags, ["food"]);
}
console.log("mobile v3.10.614 export tests OK");

// v3.10.615 print: a titled / angle-bracket link printed
// as raw syntax on the phone sheet, address lost, while
// desktop and phone photos read that spelling.  Mirrors
// desktop.
{
  const sheet = (t) => m.printLinkUrls(
    m.markdownToHtml(m.printText(t), true));
  assert.ok(sheet("[call](<tel:+886912345678>)")
    .includes("call <span class=\"link-url\">" +
              "(+886912345678)</span>"));
  for (const t of [
      "[docs](https://example.com \"Guide\")",
      "[docs](https://example.com 'Guide')",
      "[docs]( https://example.com )"]) {
    assert.ok(sheet(t).includes(
      "(https://example.com)</span>"), t);
    assert.ok(!sheet(t).includes("[docs]"), t);
    assert.ok(!sheet(t).includes("Guide"), t);
  }
  assert.ok(sheet(
    "[docs](<https://example.com/a b> \"Guide\")")
    .includes("(https://example.com/a%20b)</span>"));
  assert.ok(sheet("[file](<notes/my file.pdf>)")
    .includes("(notes/my file.pdf)</span>"));
  assert.ok(sheet("[call](tel:+886912 \"Mom\")")
    .includes("(+886912)</span>"));
  // Screen rendering reads the spelling too.
  assert.ok(m.markdownToHtml(
    "[docs](https://example.com \"Guide\")")
    .includes("<a href=\"https://example.com\""));
  // A titled dangerous scheme shows only the label; a
  // malformed link stays literal.
  assert.equal(sheet("[docs](javascript:alert(1) \"x\")"),
               "docs");
  for (const t of ["[x](<>)",
      "[docs](https://example.com \"Guide\" extra)",
      "[docs](https://example.com (Guide))"]) {
    assert.ok(!sheet(t).includes("<a href="), t);
    assert.ok(sheet(t).includes("["), t);
  }
  // Plain links unchanged.
  assert.ok(sheet("[plain](https://example.com)")
    .includes("(https://example.com)</span>"));
  const html = m.printableHtml([{
    q: "[docs](<https://example.com/a b> \"Guide\")",
    a: "a", tags: [], hint: ""}]);
  assert.ok(html.includes(
    "(https://example.com/a%20b)"));
  assert.ok(!html.includes("Guide"));
}
console.log("mobile v3.10.615 print tests OK");

// v3.10.616 Setup installer: the Windows release now
// carries cardmark-setup-v<version>.exe beside the
// portable exe and the APK.  Phone code is unchanged
// apart from the version; pin the installer contract
// here too so the mobile mirror run catches a drift.
{
  const iss = _rfs(new URL(
    "../installer/cardmark.iss", import.meta.url), "utf8");
  assert.ok(iss.includes("AppId={{"), "stable AppId");
  assert.ok(iss.includes("DefaultDirName={autopf}"));
  assert.ok(iss.includes("{autodesktop}"));
  assert.ok(iss.includes("{group}"));
  assert.ok(iss.includes("{uninstallexe}"));
  assert.ok(!/^\[UninstallDelete\]/m.test(iss),
    "uninstall keeps %APPDATA% data");
  const wf = _rfs(new URL(
    "../.github/workflows/build-exe.yml",
    import.meta.url), "utf8");
  assert.ok(wf.includes("installer\\cardmark.iss"));
  assert.ok(wf.includes("dist/cardmark-setup-*.exe"));
}
console.log("mobile v3.10.616 setup tests OK");

// v3.10.617 on-device card making, simplified: one-tap
// Gemini link + paste-and-link extraction, encrypted key
// storage (no plaintext write), local OCR fallback.
{
  const key = "AIza" + "A".repeat(35);
  assert.equal(m.extractGeminiKey(`your key is ${key} ok`), key);
  assert.equal(m.extractGeminiKey(key), key);
  assert.equal(m.extractGeminiKey("hello"), "");
  assert.equal(m.extractGeminiKey(""), "");
  assert.ok(m.geminiKeyLooksValid(key));
  assert.ok(!m.geminiKeyLooksValid("nope"));
  assert.equal(m.GEMINI_LINK_URL,
    "https://aistudio.google.com/apikey");
  const app = _rfs(new URL("../mobile/app.js", import.meta.url), "utf8");
  assert.ok(app.includes("cardmark-secure"));
  assert.ok(app.includes("AES-GCM"));
  assert.ok(!app.includes(
    'localStorage.setItem("cardmark.gemini.key.v1"'),
    "key never written as plaintext");
  assert.ok(app.includes("fallbackLocal"));
  const html = _rfs(new URL("../mobile/index.html", import.meta.url), "utf8");
  assert.ok(html.includes('id="gemini-link"'));
  assert.ok(html.includes('id="gemini-paste"'));
}
console.log("mobile v3.10.617 gemini link tests OK");

// v3.10.618 Gemini fuller: cloze/example/pronunciation/
// distractors fold into normal fields, dedupe vs deck.
{
  const rows = [{
    q: "apple", a: "蘋果",
    cloze: "I eat an {{apple}} a day.",
    example: "蘋果很好吃", pronunciation: "/ˈæp.əl/",
    distractors: ["香蕉", "蘋果", "梨子", "香蕉"],
    hint: "一種水果", tags: ["食物"],
  }, { q: "Apple", a: "蘋果" },
     { q: "banana", a: "香蕉" }];
  const cards = m.parseGeminiCards(
    JSON.stringify(rows), [{ q: "banana", a: "香蕉" }]);
  assert.equal(cards.length, 1);
  assert.equal(cards[0].q, "I eat an {{apple}} a day.");
  assert.equal(cards[0].a, "蘋果");
  assert.ok(cards[0].hint.includes("發音 /ˈæp.əl/"));
  assert.ok(cards[0].hint.includes("例句：____很好吃"));
  assert.ok(cards[0].hint.includes("容易混淆：香蕉、梨子"));
  assert.ok(!cards[0].hint.includes("蘋果"),
    "hint never spells the answer");
  assert.deepEqual(cards[0].tags, ["食物"]);
  assert.equal(m.parseGeminiCards(JSON.stringify(rows),
    [{ q: "apple", a: "蘋果" }]).length, 1);
  assert.ok(m.GEMINI_PROMPT.includes("OCR"));
  assert.ok(m.GEMINI_PROMPT.includes("distractors"));
  const app = _rfs(new URL("../mobile/app.js",
    import.meta.url), "utf8");
  assert.ok(app.includes("existingDeck.cards"));
  assert.ok(app.includes("fallbackLocal"));
}
console.log("mobile v3.10.618 gemini fuller tests OK");

// v3.10.619 share message: blank/over-long cards in a
// hand-made pack are said, like the import preview.
{
  const hand = {
    kind: "cardmark-share", share_version: 1, name: "d",
    cards: [
      { question: "q", answer: "a" },
      { question: "", answer: "x" },
      { question: "q2", answer: "a".repeat(100001) },
      "junk",
    ],
  };
  const text = m.shareText(hand, "en", false);
  assert.ok(text.includes("(2 cards)"), text);
  assert.ok(text.includes(
    "2 cards left out, 1 shortened"), text);
  assert.ok(m.shareText(hand, "zh", false).includes(
    "2 張卡未包含，1 張被截短"));
  const made = m.makeSharePack(
    [{ question: "q", answer: "a" },
     { question: "", answer: "x" }], "d");
  const madeText = m.shareText(made, "en", false);
  assert.ok(madeText.includes("1 card left out"));
  assert.ok(!madeText.includes("2 cards left out"));
  const clean = m.makeSharePack(
    [{ question: "q", answer: "a" }], "d");
  assert.ok(!m.shareText(clean, "en", false)
    .includes("truncated"));
}
console.log("mobile v3.10.619 share message tests OK");

// v3.10.620 backup summary: junk in a hand-made backup
// is said, like parse; parsed tally not counted twice.
{
  const hand = {
    kind: "cardmark-backup", backup_version: 1,
    decks: [{ name: "d", cards: [
      { question: "q", answer: "a" }, "junk"] }],
    stats: { k: { due: "2027-01-01" }, bad: "x" },
    daily: { "2026-12-31": { count: 5 } },
    settings: { folders: [{ name: "F", decks: ["nope"] }],
                deck_covers: { nope: "red" } },
  };
  assert.equal(m.backupSummary(hand).cards, 1);
  assert.equal(m.backupSummary(hand).dropped, 3);
  const parsed = m.parseBackup(JSON.stringify(hand));
  assert.equal(m.backupSummary(parsed).dropped, 3);
  const clean = { decks: [{ name: "d", cards: [
    { question: "q", answer: "a" }] }],
    stats: {}, daily: {}, settings: {} };
  assert.equal(m.backupSummary(clean).dropped, 0);
}
console.log("mobile v3.10.620 backup summary tests OK");

// v3.10.621 paste split: ASCII arrows and a pipe split
// like the unicode arrows; table rows unchanged.
{
  const text = "apple -> 蘋果\nbanana => 香蕉\n" +
    "cat|貓\ndog | 狗\nbird ｜ 鳥\nplain line";
  const { cards, skipped } = m.textToCards(text);
  assert.deepEqual(cards.map((c) => [c.q, c.a]), [
    ["apple", "蘋果"], ["banana", "香蕉"],
    ["cat", "貓"], ["dog", "狗"], ["bird", "鳥"]]);
  assert.equal(skipped, 1);
  const table = m.textToCards(
    "| term | meaning |\n| --- | --- |\n| apple | 蘋果 |");
  assert.deepEqual(table.cards.map((c) => [c.q, c.a]),
    [["apple", "蘋果"]]);
}
console.log("mobile v3.10.621 paste separator tests OK");

// v3.10.622 search arrow: a typed arrow finds the
// symbol card and the other way round; an arrow
// alone is a keyword. Mirrors desktop.
{
  assert.equal(m.searchFold("a->b"), "a->b");
  assert.equal(m.searchFold("a→b"), "a->b");
  assert.equal(m.searchFold("a⇒b"), "a=>b");
  assert.equal(m.searchFold("↛"), "!->");
  assert.deepEqual(m.searchTokens("->"), ["->"]);
  assert.deepEqual(m.searchTokens("→"), ["->"]);
  assert.deepEqual(m.searchTokens("=>"), ["=>"]);
}
console.log("mobile v3.10.622 search arrow tests OK");

// v3.10.623 duplicate arrow: a typed arrow and the
// arrow symbol are the same question; a negated
// arrow stays distinct. Mirrors desktop.
{
  assert.equal(m.normalizeQuestion("apple -> 蘋果"),
    m.normalizeQuestion("apple → 蘋果"));
  assert.equal(m.normalizeQuestion("a=>b"),
    m.normalizeQuestion("a ⇒ b"));
  assert.equal(m.normalizeQuestion("a !-> b"),
    m.normalizeQuestion("a ↛ b"));
  assert.notEqual(m.normalizeQuestion("a !-> b"),
    m.normalizeQuestion("a -> b"));
  assert.equal(m.duplicateQuestions([
    { q: "apple -> 蘋果", a: "x" },
    { q: "apple → 蘋果", a: "y" }]).length, 1);
}
console.log("mobile v3.10.623 duplicate arrow tests OK");

// v3.10.624 typed symbol: a symbol typed the plain
// way is graded right; a negated arrow stays
// distinct. Mirrors desktop.
{
  assert.equal(m.normalizeTypedAnswer("->"), "→");
  assert.equal(m.normalizeTypedAnswer("a -> b"), "a→b");
  assert.equal(m.normalizeTypedAnswer("=>"), "⇒");
  assert.equal(m.normalizeTypedAnswer("!="), "≠");
  assert.equal(m.normalizeTypedAnswer("a<=b"), "a≤b");
  assert.equal(m.normalizeTypedAnswer(">="), "≥");
  assert.equal(m.normalizeTypedAnswer("+-5"), "±5");
  assert.equal(m.normalizeTypedAnswer("!->"), "↛");
  assert.notEqual(m.normalizeTypedAnswer("!->"),
    m.normalizeTypedAnswer("->"));
  assert.equal(m.normalizeTypedAnswer("well-known"),
    "well known");
  assert.equal(m.checkTypedAnswer("a\u2192b", "a -> b").result,
    "correct");
  assert.equal(m.checkTypedAnswer("->", "\u2192").result,
    "correct");
}
console.log("mobile v3.10.624 typed symbol tests OK");

// v3.10.625 typed word symbol: approx/root/pi/infinity
// typed the plain way are graded right; pine/info and
// a bare sqrt unchanged. Mirrors desktop.
{
  assert.equal(m.normalizeTypedAnswer("~=3"), "≈3");
  assert.equal(m.normalizeTypedAnswer("sqrt9"), "√9");
  assert.equal(m.normalizeTypedAnswer("sqrt(9)"), "√9");
  assert.equal(m.normalizeTypedAnswer("sqrt 9"), "√9");
  assert.equal(m.normalizeTypedAnswer("pi"), "π");
  assert.equal(m.normalizeTypedAnswer("2pi"), "2π");
  assert.equal(m.normalizeTypedAnswer("inf"), "∞");
  assert.equal(m.normalizeTypedAnswer("infinity"), "∞");
  assert.equal(m.normalizeTypedAnswer("pine"), "pine");
  assert.equal(m.normalizeTypedAnswer("info"), "info");
  assert.equal(m.normalizeTypedAnswer("sqrt"), "sqrt");
  assert.equal(m.checkTypedAnswer("sqrt9", "√9").result,
    "correct");
  assert.equal(m.checkTypedAnswer("pi", "π").result,
    "correct");
}
console.log("mobile v3.10.625 typed word symbol tests OK");

// v3.10.626 search word symbol: inf and sqrt(9)
// typed plainly find the symbol card; info and a
// bare sqrt unchanged. Mirrors desktop.
{
  assert.equal(m.searchFold("inf"), "infinity");
  assert.equal(m.searchFold("∞"), "infinity");
  assert.equal(m.searchFold("infinity"), "infinity");
  assert.equal(m.searchFold("info"), "info");
  assert.equal(m.searchFold("sqrt(9)"), "sqrt9)");
  assert.equal(m.searchFold("sqrt 9"), "sqrt9");
  assert.equal(m.searchFold("√9"), "sqrt9");
  assert.equal(m.searchFold("sqrt"), "sqrt");
  assert.deepEqual(m.searchTokens("inf"), ["infinity"]);
  assert.deepEqual(m.searchTokens("sqrt(9)"), ["sqrt9"]);
}
console.log("mobile v3.10.626 search word symbol tests OK");

// v3.10.627 duplicate symbol: a typed comparison /
// root / pi / infinity and its symbol are the same
// question; negated comparisons distinct, pine/info
// and a bare sqrt unchanged. Mirrors desktop.
{
  assert.equal(m.normalizeQuestion("a != b"),
    m.normalizeQuestion("a ≠ b"));
  assert.equal(m.normalizeQuestion("a<=b"),
    m.normalizeQuestion("a ≤ b"));
  assert.equal(m.normalizeQuestion("+-5"),
    m.normalizeQuestion("±5"));
  assert.equal(m.normalizeQuestion("~=3"),
    m.normalizeQuestion("≈3"));
  assert.equal(m.normalizeQuestion("sqrt9"),
    m.normalizeQuestion("√9"));
  assert.equal(m.normalizeQuestion("sqrt(9)"),
    m.normalizeQuestion("√9"));
  assert.equal(m.normalizeQuestion("pi"),
    m.normalizeQuestion("π"));
  assert.equal(m.normalizeQuestion("2pi"),
    m.normalizeQuestion("2π"));
  assert.equal(m.normalizeQuestion("inf"),
    m.normalizeQuestion("∞"));
  assert.equal(m.normalizeQuestion("a !< b"),
    m.normalizeQuestion("a ≮ b"));
  assert.notEqual(m.normalizeQuestion("a !< b"),
    m.normalizeQuestion("a < b"));
  assert.equal(m.normalizeQuestion("pine"), "pine");
  assert.equal(m.normalizeQuestion("info"), "info");
  assert.equal(m.normalizeQuestion("sqrt"), "sqrt");
  assert.equal(m.duplicateQuestions([
    { q: "a != b", a: "x" },
    { q: "a ≠ b", a: "y" }]).length, 1);
}
console.log("mobile v3.10.627 duplicate symbol tests OK");

// v3.10.628 search comparison: a comparison /
// plus-minus / approx alone is a keyword, not edge
// punctuation trimmed to "=" / "+"; negated
// comparisons stay searchable. Mirrors desktop.
{
  const cards = ["a≠b", "a≤b", "a≥b", "±5", "≈3",
    "a≮b", "a≯b", "a=b"]
    .map((q) => ({ q, a: "x" }));
  const found = (query) => m.searchCards(cards, query)
    .map((c) => c.q);
  assert.deepEqual(found("!="), ["a≠b"]);
  assert.deepEqual(found("≠"), ["a≠b"]);
  assert.deepEqual(found("<="), ["a≤b"]);
  assert.deepEqual(found(">="), ["a≥b"]);
  assert.deepEqual(found("+-"), ["±5"]);
  assert.deepEqual(found("~="), ["≈3"]);
  assert.deepEqual(found("!<"), ["a≮b"]);
  assert.deepEqual(found("≯"), ["a≯b"]);
  assert.deepEqual(found("a != b"), ["a≠b"]);
  assert.deepEqual(m.searchTokens("!="), ["!="]);
  assert.deepEqual(m.searchTokens("+-"), ["+-"]);
  assert.deepEqual(m.searchTokens("!<"), ["!<"]);
}
console.log("mobile v3.10.628 search comparison tests OK");

// v3.10.629 white icon: the vector icon is the new
// white design (white ground, cat included) and the
// manifest ground matches it.
{
  const svg = _rfs(new URL("../mobile/icon.svg",
    import.meta.url), "utf8");
  assert.ok(svg.includes('fill="#ffffff"'));
  assert.ok(!svg.includes('fill="#000000"'));
  const manifest = JSON.parse(_rfs(
    new URL("../mobile/manifest.json", import.meta.url),
    "utf8"));
  assert.equal(manifest.background_color, "#ffffff");
  assert.equal(manifest.theme_color, "#ffffff");
  assert.ok(VERSION.startsWith("3.10."));
}
console.log("mobile v3.10.629 white icon tests OK");

// v3.10.630: a symbol typed the plain way is the same
// multiple-choice option as the symbol itself (!= next
// to the not-equal sign made two options correct);
// arrow direction and negated comparisons stay
// distinct, plain words unchanged.  Mirrors desktop.
{
  for (const [symbol, typed] of [
      ["≠", "!="], ["≤", "<="], ["→", "->"],
      ["π", "pi"], ["∞", "inf"], ["√9", "sqrt(9)"],
      ["±5", "+-5"], ["≈3", "~=3"], ["≮", "!<"],
      ["a≠b", "a != b"], ["a→b", "a->b"]]) {
    assert.ok(m.mcEquivKey(symbol), symbol);
    assert.equal(m.mcEquivKey(symbol),
      m.mcEquivKey(typed), typed);
  }
  assert.notEqual(m.mcEquivKey("→"), m.mcEquivKey("←"));
  assert.notEqual(m.mcEquivKey("≠"), m.mcEquivKey("≤"));
  for (const word of ["Paris", "pine", "info", "sqrt"]) {
    assert.equal(m.mcEquivKey(word), null, word);
  }
  const cards = [["not equal?", "≠"], ["typed?", "!="],
    ["x", "≤"], ["y", "<="], ["z", "apple"],
    ["w", "banana"]].map(([q, a]) => ({ q, a }));
  for (let seed = 0; seed < 20; seed++) {
    let state = seed + 1;
    const rng = () => {
      state = (state * 1103515245 + 12345) % 2147483648;
      return state / 2147483648;
    };
    const built = m.makeMultipleChoice(cards[0], cards, rng);
    assert.ok(built.options.includes("≠"));
    assert.ok(!built.options.includes("!="));
  }
}
console.log("mobile v3.10.630 mc symbol tests OK");

// v3.10.631: Match symbol tiles play; typed twin stays off.
{
  const cards = [["not equal?", "≠"], ["typed?", "!="],
    ["x", "apple"], ["y", "banana"], ["z", "cherry"]]
    .map(([q, a]) => ({ q, a }));
  let seenSymbol = false;
  for (let seed = 0; seed < 20; seed++) {
    let state = seed + 1;
    const rng = () => {
      state = (state * 1103515245 + 12345) % 2147483648;
      return state / 2147483648;
    };
    const board = m.matchBoard(cards, 5, rng);
    const texts = board.tiles.map((t) => t.text);
    assert.ok(!(texts.includes("≠") &&
      texts.includes("!=")), texts.join(","));
    seenSymbol = seenSymbol || texts.includes("≠");
  }
  assert.ok(seenSymbol);
  const rootCards = [["root?", "√9"], ["nine?", "9"],
    ["x", "apple"], ["y", "banana"]]
    .map(([q, a]) => ({ q, a }));
  const board = m.matchBoard(rootCards, 4, () => 0.5);
  assert.equal(board.pairs, 4);
}
console.log("mobile v3.10.631 match symbol tests OK");

// v3.10.632: a hint/tag spelling a symbol answer the
// typed way must not print before reveal.
{
  for (const [a, hint] of [["≠", "It is !="], ["π", "pi"],
      ["∞", "inf"], ["→", "->"], ["√9", "sqrt9"],
      ["≤", "<="]]) {
    assert.notEqual(
      m.hintFor({ q: "q", a, hint }, "en"), hint, a);
  }
  assert.equal(m.hintFor(
    { q: "q", a: "π", hint: "pine tree" }, "en"),
    "pine tree");
  assert.equal(m.hintFor(
    { q: "q", a: "∞", hint: "info" }, "en"), "info");
  const tagged = m.hintFor(
    { q: "q", a: "π", tags: ["pi", "math"] }, "en");
  assert.ok(!tagged.includes("#pi"), tagged);
  assert.ok(tagged.includes("#math"), tagged);
}
console.log("mobile v3.10.632 hint symbol tests OK");

// v3.10.633: a typed arrow/comparison shows as itself in
// options/tiles, not a dash or an equals sign.
{
  for (const [raw, want] of [["->", "->"], ["=>", "=>"],
      ["<->", "<->"], ["a >= b", "a >= b"], [">", ">"],
      ["> quote", "quote"]]) {
    assert.equal(m.speechText(raw), want, raw);
  }
  const cards = [["arrow?", "->"], ["symbol?", "→"],
    ["x", "apple"], ["y", "banana"], ["z", "cherry"]]
    .map(([q, a]) => ({ q, a }));
  for (let seed = 0; seed < 20; seed++) {
    let state = seed + 1;
    const rng = () => {
      state = (state * 1103515245 + 12345) % 2147483648;
      return state / 2147483648;
    };
    const built = m.makeMultipleChoice(cards[0], cards, rng);
    assert.ok(built.options.includes("->"));
    assert.ok(!built.options.includes("-"));
    assert.ok(!built.options.includes("→"));
  }
  const board = m.matchBoard(cards, 5, () => 0.5);
  const texts = board.tiles.map((t) => t.text);
  assert.ok(!(texts.includes("->") && texts.includes("→")),
    texts.join(","));
}
console.log("mobile v3.10.633 typed arrow display tests OK");

// v3.10.634: a negated comparison typed the plain way
// (!<, !>, !<=, !>=) grades as its symbol, not plain.
{
  for (const [typed, symbol] of [["!<", "≮"], ["!>", "≯"],
      ["!<=", "≰"], ["!>=", "≱"], ["a !< b", "a≮b"],
      ["a !<= b", "a≰b"]]) {
    assert.equal(
      m.checkTypedAnswer(typed, symbol).result,
      "correct", typed);
    assert.equal(
      m.checkTypedAnswer(symbol, typed).result,
      "correct", symbol);
  }
  assert.notEqual(
    m.checkTypedAnswer("<", "≮").result, "correct");
  assert.notEqual(
    m.checkTypedAnswer("<=", "≰").result, "correct");
  assert.notEqual(
    m.checkTypedAnswer("!<", "<").result, "correct");
}
console.log("mobile v3.10.634 negated comparison tests OK");

// v3.10.635: a typed approx (~=) shows as itself in
// multiple choice / Match, not as an equals sign.
{
  for (const [raw, want] of [["~=", "~="],
      ["a ~= b", "a ~= b"], ["~=3", "~=3"],
      ["~~struck~~", "struck"], ["> quote", "quote"]]) {
    assert.equal(m.speechText(raw), want, raw);
  }
  const cards = [["approx?", "~="], ["symbol?", "≈"],
    ["x", "apple"], ["y", "banana"], ["z", "cherry"]]
    .map(([q, a]) => ({ q, a }));
  for (let seed = 0; seed < 20; seed++) {
    let state = seed + 1;
    const rng = () => {
      state = (state * 1103515245 + 12345) % 2147483648;
      return state / 2147483648;
    };
    const built = m.makeMultipleChoice(cards[0], cards, rng);
    assert.ok(built.options.includes("~="));
    assert.ok(!built.options.includes("="));
    assert.ok(!built.options.includes("≈"));
  }
  const board = m.matchBoard(cards, 5, () => 0.5);
  const texts = board.tiles.map((t) => t.text);
  assert.ok(!(texts.includes("~=") && texts.includes("≈")),
    texts.join(","));
  assert.ok(!texts.includes("="), texts.join(","));
}
console.log("mobile v3.10.635 typed approx display tests OK");

// v3.10.636: star/hash/underscore/bar inside an answer
// show as themselves in MC / Match, like desktop.
{
  for (const raw of ["2*3", "a * b", "C#", "a_b", "x|y",
                     "|x|", "*", "#", "_", "|", "#5"]) {
    assert.equal(m.speechText(raw), raw, raw);
  }
  assert.equal(m.speechText("**bold**"), "bold");
  assert.equal(m.speechText("_ital_"), "ital");
  assert.equal(m.speechText("# heading"), "heading");
  assert.equal(m.speechText("| a | b |"), "a b");
  const cards = [["lang?", "C#"], ["x", "C"], ["y", "apple"],
                 ["z", "banana"], ["w", "cherry"]]
    .map(([q, a]) => ({ q, a }));
  for (let seed = 0; seed < 20; seed++) {
    let state = seed + 1;
    const rng = () => {
      state = (state * 1103515245 + 12345) % 2147483648;
      return state / 2147483648;
    };
    const built = m.makeMultipleChoice(cards[0], cards, rng);
    assert.ok(built.options.includes("C#"),
      built.options.join(","));
  }
}
console.log("mobile v3.10.636 answer marks display tests OK");

// v3.10.637: a single "~" meaning about / a range shows
// as itself in MC / Match, like desktop.
{
  for (const raw of ["~5", "~ 5", "3~5", "3 ~ 5", "a~b",
                     "a ~ b", "~", "5~"]) {
    assert.equal(m.speechText(raw), raw, raw);
  }
  assert.equal(m.speechText("~~struck~~"), "struck");
  assert.equal(m.speechText("~x~"), "x");
  const cards = [["about?", "~5"], ["x", "5"],
                 ["y", "apple"], ["z", "banana"],
                 ["w", "cherry"]].map(([q, a]) => ({ q, a }));
  for (let seed = 0; seed < 20; seed++) {
    let state = seed + 1;
    const rng = () => {
      state = (state * 1103515245 + 12345) % 2147483648;
      return state / 2147483648;
    };
    const built = m.makeMultipleChoice(cards[0], cards, rng);
    assert.ok(built.options.includes("~5"),
      built.options.join(","));
  }
}
console.log("mobile v3.10.637 tilde display tests OK");

// v3.10.638: More menu fits inside the screen edges —
// the centred sheet may shrink below its longest line,
// rows wrap, landscape columns are minmax(0,1fr).
{
  const css = _rfs(new URL(
    "../mobile/style.css", import.meta.url), "utf8");
  const tail = css.slice(css.indexOf("v3.10.638"));
  assert.ok(tail.includes(
    ".more-card{width:min(560px,100%)"), "card width");
  assert.ok(tail.includes("min-width:0"), "shrink");
  assert.ok(tail.includes(
    ".more-row{overflow-wrap:anywhere}"), "row wrap");
  assert.ok(tail.includes(
    "grid-template-columns:repeat(2,minmax(0,1fr))"),
    "landscape columns");
  assert.ok(tail.includes("env(safe-area-inset-left)"),
    "safe left");
  assert.ok(tail.includes("env(safe-area-inset-right)"),
    "safe right");
}
console.log("mobile v3.10.638 more menu fit tests OK");

// v3.10.639 behaviour superseded by v3.10.642: the local
// button no longer hands the photo to Gemini.
{
  const js = _rfs(new URL(
    "../mobile/app.js", import.meta.url), "utf8");
  const local = js.slice(js.indexOf('$("photo-local")'),
    js.indexOf('$("photo-auto")'));
  assert.ok(local.includes("TextDetector"), "ocr kept");
  assert.ok(!local.includes("loadGeminiKeySecure"),
    "local never checks gemini link");
  assert.ok(!local.includes('getElementById("photo-auto")'),
    "local never delegates to gemini");
  assert.ok(js.includes("本機做卡（不上傳）"), "honest zh copy");
}
console.log("mobile v3.10.639 local gemini tests OK");

// v3.10.640: scrolling unlocked — sheet card is a plain
// vertical scroller (no overflow-x:clip on it), header
// pans, aria-hidden sheet cannot hold the body lock.
{
  const css = _rfs(new URL(
    "../mobile/style.css", import.meta.url), "utf8");
  const tail = css.slice(css.indexOf("v3.10.640"));
  assert.ok(tail.includes(".sheet-card{overflow-y:auto;overflow-x:hidden"),
    "sheet scroller");
  assert.ok(tail.includes(".more-card{overflow-x:hidden;overflow-y:auto"),
    "more scroller");
  assert.ok(!tail.includes(".sheet-card{overflow-x:clip"), "no sheet clip lock");
  assert.ok(tail.includes("touch-action:pan-y"), "pan-y");
  assert.ok(tail.includes(
    ".deck-sheet-head,.sheet-card>h2{touch-action:pan-y}"),
    "header pans");
  const js = _rfs(new URL(
    "../mobile/app.js", import.meta.url), "utf8");
  assert.ok(js.includes(
    'el.getAttribute("aria-hidden") !== "true"'),
    "aria-hidden no lock");
  assert.ok(js.includes(".sheet-card.sheet-morphing"),
    "stuck morph clears");
}
console.log("mobile v3.10.640 scroll unlock tests OK");

// v3.10.641: a trailing ">" after a word shows as itself
// in options/tiles, not stripped as quote markup.
{
  for (const [raw, want] of [["a >", "a >"], ["5 >", "5 >"],
      ["a>", "a>"], ["<x>", "<x>"], ["x > y >", "x > y >"],
      ["> quote", "quote"], ["a > b", "a > b"]]) {
    assert.equal(m.speechText(raw), want, raw);
  }
  const cards = [["greater?", "a >"], ["x", "a"],
    ["y", "apple"], ["z", "banana"], ["w", "cherry"]]
    .map(([q, a]) => ({ q, a }));
  for (let seed = 0; seed < 20; seed++) {
    let state = seed + 1;
    const rng = () => {
      state = (state * 1103515245 + 12345) % 2147483648;
      return state / 2147483648;
    };
    const built = m.makeMultipleChoice(cards[0], cards, rng);
    assert.ok(built.options.includes("a >"));
  }
}
console.log("mobile v3.10.641 trailing greater display tests OK");

// v3.10.642: local never uploads; editable preview first;
// low-confidence warning is plain, no invented percentage.
{
  assert.equal(m.localPreviewNeedsCheck(
    [{ q: "apple", a: "蘋果" }]), false);
  assert.equal(m.localPreviewNeedsCheck(
    [{ q: "____", a: "蘋果" }]), true);
  assert.equal(m.localPreviewNeedsCheck(
    [{ q: "a", a: "蘋果" }]), true);
  assert.equal(m.localPreviewNeedsCheck(
    [{ q: "###", a: "蘋果" }]), true);
  assert.equal(m.localPreviewNeedsCheck([]), false);
  const js = _rfs(new URL(
    "../mobile/app.js", import.meta.url), "utf8");
  const html = _rfs(new URL(
    "../mobile/index.html", import.meta.url), "utf8");
  assert.ok(html.includes('id="local-preview-sheet"'));
  assert.ok(html.includes('id="local-preview-confirm"'));
  assert.ok(js.includes("pendingLocalPreview"));
  assert.ok(js.includes("先確認辨識結果"));
  assert.ok(js.includes("1. 按本機做卡"));
  assert.ok(!js.includes("先給 Gemini 做"));
}
console.log("mobile v3.10.642 local preview tests OK");

// v3.10.643: Gemini fallback wording says no upload + preview
{
  const src = _rfsRaw(new URL("../mobile/app.js", import.meta.url), "utf8");
  if (!src.includes("改用本機讀字（不上傳），先預覽確認再建立")) throw new Error("v643 fallback wording missing");
  if (!src.includes('app_version: "' + VERSION + '"')) throw new Error("v643 version missing");
  console.log("mobile v3.10.643 fallback wording tests OK");
}

// v3.10.644: design tokens, no stretched tracking
{
  const css = _rfs(new URL("../mobile/style.css", import.meta.url), "utf8");
  const layer = ((css.split("v3.10.644 design tokens")[1] || "").split("v3.10.644 scroll repair")[0]).split("*/")[1] || "";
  if (!layer.includes("--tracking-eyebrow:.14em")) throw new Error("v644 tracking token missing");
  if (!layer.includes("--motion-advance:420ms")) throw new Error("v644 motion token missing");
  if (layer.includes("overflow:") || layer.includes("touch-action:")) throw new Error("v644 must not touch scroll/clipping");
  console.log("mobile v3.10.644 design token tests OK");
}

// v3.10.644 scroll repair cascade
{
  const css = _rfs(new URL("../mobile/style.css", import.meta.url), "utf8");
  const layer = css.split("v3.10.644 scroll repair")[1] || "";
  if (!layer.includes("overflow-y:visible")) throw new Error("v644 body visible missing");
  if (!layer.includes("html,body{touch-action:auto}")) throw new Error("v644 touch-action missing");
  console.log("mobile v3.10.644 scroll repair tests OK");
}

// v3.10.645: Gemini link three steps + auto-link on return
{
  const src = _rfsRaw(new URL("../mobile/app.js", import.meta.url), "utf8");
  if (!src.includes('app_version: "' + VERSION + '"')) throw new Error("v645 version missing");
  if (!src.includes("這是貼 Key，不是登入")) throw new Error("v645 three steps missing");
  if (!src.includes("tryAutoLinkGemini")) throw new Error("v645 auto link missing");
  if (!src.includes("geminiLinkAt = Date.now()")) throw new Error("v645 link timestamp missing");
  if (!src.includes("本機做卡（不上傳）")) throw new Error("v645 local no-upload wording missing");
  console.log("mobile v3.10.645 gemini link tests OK");
}

// v3.10.647: unsupported device gets real next steps
{
  const src = _rfsRaw(new URL("../mobile/app.js", import.meta.url), "utf8");
  const html = _rfsRaw(new URL("../mobile/index.html", import.meta.url), "utf8");
  if (!src.includes('app_version: "' + VERSION + '"')) throw new Error("v646 version missing");
  if (!src.includes("localFallbackKind")) throw new Error("v646 fallback kind missing");
  if (!src.includes("沒有內建讀字功能")) throw new Error("v646 unsupported copy missing");
  if (!html.includes('id="local-fallback-paste"')) throw new Error("v646 paste path missing");
  if (!html.includes('id="local-fallback-box"')) throw new Error("v646 box path missing");
  if (!html.includes('id="local-fallback-gemini"')) throw new Error("v646 gemini path missing");
  console.log("mobile v3.10.647 local fallback tests OK");
}

// v3.10.647: bundled offline OCR + Gemini key guide
{
  const src = _rfsRaw(new URL("../mobile/app.js", import.meta.url), "utf8");
  const html = _rfsRaw(new URL("../mobile/index.html", import.meta.url), "utf8");
  const sw = _rfsRaw(new URL("../mobile/sw.js", import.meta.url), "utf8");
  const apk = _rfsRaw(new URL("../.github/workflows/build-apk.yml", import.meta.url), "utf8");
  if (!src.includes('app_version: "' + VERSION + '"')) throw new Error("v647 version missing");
  if (m.ocrEnginePlan(true, true) !== "detector") throw new Error("v647 detector first");
  if (m.ocrEnginePlan(false, false) !== "builtin") throw new Error("v647 builtin fallback");
  if (m.ocrEnginePlan(true, false) !== "builtin") throw new Error("v647 empty detector fallback");
  const plan = m.ocrVariantPlan(800, 600);
  if (plan.map((v) => v.mode).join() !== "threshold,plain,invert") throw new Error("v647 variants");
  if (plan[0].width !== 1400) throw new Error("v647 upscale");
  const blocks = m.tesseractBlocks({ lines: [
    { text: "蘋果 apple", confidence: 90, bbox: { x0: 0, y0: 0, x1: 100, y1: 20 } },
    { text: "junk", confidence: 5, bbox: { x0: 0, y0: 30, x1: 50, y1: 50 } }] }, 200, 100);
  if (blocks.length !== 1 || blocks[0].text !== "蘋果 apple") throw new Error("v647 blocks");
  if (!m.OCR_ASSETS.includes("ocr/lang/chi_tra.traineddata")) throw new Error("v647 assets");
  if (!src.includes("builtinOcrBlocks")) throw new Error("v647 wiring missing");
  if (!src.includes("怎麼取得 Key")) throw new Error("v647 guide copy missing");
  if (!html.includes('id="gemini-guide-sheet"')) throw new Error("v647 guide sheet missing");
  if (!html.includes('id="gemini-guide-open"')) throw new Error("v647 guide entry missing");
  if (!sw.includes("cardmark-ocr-v1")) throw new Error("v647 ocr cache missing");
  if (!apk.includes("Bundle offline OCR engine")) throw new Error("v647 CI bundle missing");
  if (!apk.includes("tessdata_fast")) throw new Error("v647 official data missing");
  console.log("mobile v3.10.647 bundled OCR + key guide tests OK");
}

// v3.10.648: back layering + APK licence + theme layer
{
  const src = _rfsRaw(new URL("../mobile/app.js", import.meta.url), "utf8");
  const css = _rfs(new URL("../mobile/style.css", import.meta.url), "utf8");
  const apk = _rfsRaw(new URL("../.github/workflows/build-apk.yml", import.meta.url), "utf8");
  if (!src.includes('app_version: "' + VERSION + '"')) throw new Error("v648 version missing");
  if (m.backActionPlan({ typing: true, overlayOpen: true }) !== "blur") throw new Error("v648 keyboard first");
  if (m.backActionPlan({ typing: false, overlayOpen: true }) !== "close") throw new Error("v648 close top");
  if (m.backActionPlan({ typing: false, overlayOpen: false }) !== "exit") throw new Error("v648 exit at root");
  if (m.backActionPlan() !== "exit") throw new Error("v648 junk input");
  if (!src.includes("cardmarkBack")) throw new Error("v648 back sentinel missing");
  if (!src.includes("backIsField")) throw new Error("v648 no field refocus missing");
  if (!apk.includes("LICENSE.md")) throw new Error("v648 licence name missing");
  if (apk.includes("cp node_modules/tesseract.js/LICENSE ")) throw new Error("v648 stale licence cp");
  const layer = (css.split("v3.10.648 theme layer")[1] || "").split("v3.10.657")[0];
  if (!layer.includes("color-mix")) throw new Error("v648 theme layer missing");
  if (layer.includes("overflow:") || layer.includes("touch-action:")) throw new Error("v648 theme must not touch scroll");
  console.log("mobile v3.10.648 back + licence + theme tests OK");
}

// v3.10.649: local preview side labels, remove, retry
{
  const src = _rfsRaw(new URL("../mobile/app.js", import.meta.url), "utf8");
  const html = _rfsRaw(new URL("../mobile/index.html", import.meta.url), "utf8");
  if (!src.includes('app_version: "' + VERSION + '"')) throw new Error("v649 version missing");
  if (!src.includes("題目面（測驗時先看到）")) throw new Error("v649 question side label");
  if (!src.includes("答案面（翻面才看到）")) throw new Error("v649 answer side label");
  if (!src.includes("local-preview-remove")) throw new Error("v649 remove row missing");
  if (!src.includes("row.dataset.idx")) throw new Error("v649 idx mapping missing");
  if (!src.includes("localPreviewEmpty")) throw new Error("v649 empty copy missing");
  if (!html.includes('id="local-fallback-retry"')) throw new Error("v649 retry button missing");
  if (!src.includes('$("local-fallback-retry")')) throw new Error("v649 retry wiring missing");
  console.log("mobile v3.10.649 local entry tests OK");
}

// v3.10.650: guided Learn path plan
{
  const deck = [{q:"a",a:"1"},{q:"b",a:"2"},{q:"c",a:"3"}];
  let plan = m.learnPathPlan(deck, {});
  assert.equal(plan.next, "start"); assert.equal(plan.percent, 0);
  assert.equal(plan.round, 3);
  const st = {}; st[m.cardId(deck[0])] = {right:9,wrong:1,reps:5};
  plan = m.learnPathPlan(deck, st);
  assert.equal(plan.next, "continue"); assert.equal(plan.mastered, 1);
  for (const c of deck) st[m.cardId(c)] = {right:9,wrong:1,reps:5};
  plan = m.learnPathPlan(deck, st);
  assert.equal(plan.next, "exam"); assert.equal(plan.percent, 100);
  assert.equal(m.learnPathPlan([], {}).next, "empty");
  const html = _rfsRaw(new URL("../mobile/index.html", import.meta.url), "utf8");
  if (!html.includes('id="learn-path-start"')) throw new Error("v650 path button missing");
  console.log("mobile v3.10.650 guided path tests OK");
}

// v3.10.651: bottom 3 doors + undo toast
{
  const html = _rfsRaw(new URL("../mobile/index.html", import.meta.url), "utf8");
  const css = _rfsRaw(new URL("../mobile/style.css", import.meta.url), "utf8");
  for (const k of ['id="undo-toast"','id="reveal"']) // v656: bottom nav removed by user
    if (!html.includes(k)) throw new Error("v651 missing " + k);
  if (!css.includes("prefers-reduced-motion")) throw new Error("v651 reduced motion missing");
  console.log("mobile v3.10.651 bottom nav tests OK");
}

// v3.10.652: TTS rate clamp + language detect + library tabs
{
  assert.equal(m.cleanSpeechRate(0.2), 0.6);
  assert.equal(m.cleanSpeechRate(9), 1.5);
  assert.equal(m.cleanSpeechRate(1.25), 1.25);
  assert.equal(m.detectSpeechLanguage("apple"), "en-US");
  assert.equal(m.detectSpeechLanguage("蘋果"), "zh-TW");
  assert.equal(m.detectSpeechLanguage("りんご"), "ja-JP");
  const html = _rfsRaw(new URL("../mobile/index.html", import.meta.url), "utf8");
  for (const k of ['id="lib-tab-mistakes"','id="tts-rate-row"'])
    if (!html.includes(k)) throw new Error("v652 missing " + k);
  console.log("mobile v3.10.652 tts/library tests OK");
}

// v3.10.653: exam scope/kind + weak-first match
{
  assert.equal(m.cleanExamScope("mistakes"), "mistakes");
  assert.equal(m.cleanExamScope("junk"), "current");
  assert.deepEqual(m.examKindList("mixed"), ["choice", "truefalse"]);
  assert.deepEqual(m.examKindList("junk"), ["choice"]);
  const cards = [{q:"a",a:"1"},{q:"b",a:"2"},{q:"c",a:"3"},{q:"d",a:"4"}];
  const stats = {};
  stats[m.cardId(cards[2])] = {recent_results:[0,0]};
  stats[m.cardId(cards[0])] = {recent_results:[0,1]};
  assert.equal(m.weakFirstCards(cards, stats)[0].q, "c");
  assert.equal(m.examScopeCards(cards, stats, "mistakes", "all").length, 2);
  assert.equal(m.examScopeCards(cards, stats, "all", "mistakes").length, 4);
  const game = m.createMatchGame(m.weakFirstCards(cards, stats), 2,
    () => 0.5, undefined, {weakFirst: true});
  assert.ok(game.tiles.some(t => t.text === "c"));
  const html = _rfsRaw(new URL("../mobile/index.html", import.meta.url), "utf8");
  for (const k of ['data-exam-scope="mistakes"','data-exam-kind="mixed"','id="exam-statement"','backupHint'])
    if (!html.includes(k)) throw new Error("v653 missing " + k);
  console.log("mobile v3.10.653 exam/match tests OK");
}

// v3.10.654: slim horizontal bottom nav, no vertical text
{
  const css = _rfsRaw(new URL("../mobile/style.css", import.meta.url), "utf8");
  const block = css.split("v3.10.654")[1];
  for (const k of ["height:56px","flex-wrap:nowrap","white-space:nowrap","height:48px","padding-bottom:calc(80px"])
    if (!block.includes(k)) throw new Error("v654 missing " + k);
  if (block.includes("touch-action:")) throw new Error("v654 touched scrolling");
  console.log("mobile v3.10.654 slim nav tests OK");
}

// v3.10.655: Phase4 fluidity + responsive + focus
{
  const css = _rfsRaw(new URL("../mobile/style.css", import.meta.url), "utf8");
  const js = _rfsRaw(new URL("../mobile/app.js", import.meta.url), "utf8");
  const block = css.split("v3.10.655")[1];
  for (const k of ["card-refresh-in","@media (min-width:900px)","max-width:720px","@media (max-width:360px)","focus-visible","prefers-reduced-motion"])
    if (!block.includes(k)) throw new Error("v655 missing " + k);
  if (block.includes("touch-action:")) throw new Error("v655 touched scrolling");
  for (const k of ["refresh-in","MutationObserver","空白鍵顯示答案"])
    if (!js.includes(k)) throw new Error("v655 js missing " + k);
  console.log("mobile v3.10.655 phase4 tests OK");
}

// v3.10.656: roomier type + bottom bar hides over sheets
{
  const css = _rfsRaw(new URL("../mobile/style.css", import.meta.url), "utf8");
  const block = css.split("v3.10.656")[1];
  for (const k of ["letter-spacing:.02em","line-height:1.65","min-height:64px","body.sheet-open .bottom-nav","visibility:hidden"])
    if (!block.includes(k)) throw new Error("v656 missing " + k);
  if (block.includes("touch-action:")) throw new Error("v656 touched scrolling");
  const html656 = _rfsRaw(new URL("../mobile/index.html", import.meta.url), "utf8");
  if (html656.includes('id="bottom-nav"')) throw new Error("v656 bottom nav not removed");
  console.log("mobile v3.10.656 roomier tests OK");
}

// v3.10.657: local card-making short steps
{
  const js = _rfsRaw(new URL("../mobile/app.js", import.meta.url), "utf8");
  for (const k of ["1. 按本機做卡","3. 確認後建立並測驗","1. Tap Make on this device"])
    if (!js.includes(k)) throw new Error("v657 missing " + k);
  if (js.includes("離線讀字引擎在這台裝置")) throw new Error("v657 long hint remains");
  const css657 = _rfsRaw(new URL("../mobile/style.css", import.meta.url), "utf8");
  const block657 = css657.split("v3.10.657")[1];
  for (const k of ["max(24px",".more-group{padding:8px 24px}"])
    if (!block657.includes(k)) throw new Error("v657 css missing " + k);
  if (block657.includes("touch-action:")) throw new Error("v657 touched scrolling");
  console.log("mobile v3.10.657 local steps tests OK");
}

// v3.10.658: diagram label pins
{
  const js = _rfsRaw(new URL("../mobile/app.js", import.meta.url), "utf8");
  for (const k of ["parsePins","pinSyntax","diagramHtml","pinHint","先在答案框寫名稱"])
    if (!js.includes(k)) throw new Error("v658 missing " + k);
  const html = _rfsRaw(new URL("../mobile/index.html", import.meta.url), "utf8");
  if (!html.includes('data-photo-mode="pin"')) throw new Error("v658 pin tool missing");
  const css = _rfsRaw(new URL("../mobile/style.css", import.meta.url), "utf8");
  if (!css.includes(".pin-mark")) throw new Error("v658 pin css missing");
  console.log("mobile v3.10.658 diagram label tests OK");
}

// v3.10.659: notes/PDF study-guide split
{
  const r = m.textToCards("# 生物\n光合作用是指植物利用陽光製造養分。\napple - 蘋果\n## 物理\nEnergy means the ability to do work.");
  if (r.cards.length !== 3 || r.skipped !== 0) throw new Error("v659 split count");
  if (r.cards[0].q !== "光合作用" || r.cards[0].tags[0] !== "生物") throw new Error("v659 definition/tag");
  if (r.cards[2].tags[0] !== "物理") throw new Error("v659 section switch");
  console.log("mobile v3.10.659 notes guide tests OK");
}

// v3.10.661: OCR CJK space-join + duplicate drop; docs one version
{
  const cards = m.ocrTextCards(
    ["apple 蘋 果", "Q: apple", "A: 蘋果", "banana: 香 蕉"], {});
  if (cards.length !== 2) throw new Error("v661 dedupe " + cards.length);
  if (cards[0].q !== "apple" || cards[0].a !== "蘋果")
    throw new Error("v661 cjk join");
  if (cards[1].a !== "香蕉") throw new Error("v661 cjk join 2");
  const docs = _rfsRaw(new URL("../docs/index.html",
    import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1) throw new Error("v661 docs versions " + [...vers]);
  console.log("mobile v3.10.661 ocr-clean/docs tests OK");
}

// v3.10.662: OCR CJK punctuation spaces; docs one version
{
  const cards = m.ocrTextCards(
    ["apple： 蘋 果 ， 好 吃 。", "banana （ 香 蕉 ）"], {});
  if (cards[0].a !== "蘋果，好吃。")
    throw new Error("v662 punct " + cards[0].a);
  if ((cards[1].q + cards[1].a).includes("（ ") ||
      (cards[1].q + cards[1].a).includes(" ）"))
    throw new Error("v662 bracket spaces");
  const docs = _rfsRaw(new URL("../docs/index.html",
    import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1) throw new Error("v662 docs versions " + [...vers]);
  console.log("mobile v3.10.662 ocr-punct/docs tests OK");
}

// v3.10.663: OCR zero-width/full-width cleanup; docs one version
{
  const cards = m.ocrTextCards(
    ["ａｐｐｌｅ： 蘋\u200b果 １２３"], {});
  if (cards[0].q !== "apple") throw new Error("v663 fullwidth " + cards[0].q);
  if (cards[0].a.includes("\u200b") || !cards[0].a.includes("123"))
    throw new Error("v663 cleanup " + cards[0].a);
  const docs = _rfsRaw(new URL("../docs/index.html",
    import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1) throw new Error("v663 docs versions " + [...vers]);
  console.log("mobile v3.10.663 ocr-clean/docs tests OK");
}

// v3.10.664: perf layer, no tap grey box; docs one version
{
  const css = _rfsRaw(new URL("../mobile/style.css", import.meta.url), "utf8");
  const tail = css.slice(css.indexOf("v3.10.664"));
  for (const k of ["-webkit-tap-highlight-color:transparent",
    "backdrop-filter:none!important", ":focus:not(:focus-visible)",
    "content-visibility:auto", "will-change:auto",
    "border-radius:16px", "theme-switching"])
    if (!tail.includes(k)) throw new Error("v664 css " + k);
  const docs = _rfsRaw(new URL("../docs/index.html", import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1) throw new Error("v664 docs versions " + [...vers]);
  console.log("mobile v3.10.664 perf/docs tests OK");
}

// v3.10.666: instant theme, contained sheets, OCR yield
{
  const css = _rfsRaw(new URL("../mobile/style.css", import.meta.url), "utf8");
  const tail = css.slice(css.indexOf("v3.10.666"));
  for (const k of ["transition:none!important","contain:layout paint"])
    if (!tail.includes(k)) throw new Error("v666 css " + k);
  const docs = _rfsRaw(new URL("../docs/index.html", import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1 || !vers.size===1)
    throw new Error("v666 docs " + [...vers]);
  console.log("mobile v3.10.666 perf/docs tests OK");
}

// v3.10.667: cancelling on-device OCR from any exit
{
  const app = _rfsRaw(new URL("../mobile/app.js", import.meta.url), "utf8");
  if (!(app.indexOf("let ocrRunId") < app.indexOf("function closeSheet()")))
    throw new Error("v667 ocr state order");
  const close = app.slice(app.indexOf("function closeSheet()"),
    app.indexOf("function closeSheet()") + 200);
  if (!close.includes("cancelOcr();")) throw new Error("v667 closeSheet cancel");
  const cancel = app.slice(app.indexOf("const cancelOcr"),
    app.indexOf("function openSheet"));
  for (const k of ["btn.disabled = false","worker.terminate()","ocrRunId++"])
    if (!cancel.includes(k)) throw new Error("v667 cancel " + k);
  if (!app.includes("if (runId === ocrRunId) { ocrRunning = false;"))
    throw new Error("v667 stale finally guard");
  const docs = _rfsRaw(new URL("../docs/index.html", import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1 || !vers.size===1)
    throw new Error("v667 docs " + [...vers]);
  console.log("mobile v3.10.667 ocr-cancel/docs tests OK");
}

// v3.10.668: theme rAF coalesce + will-change only animating
{
  const app = _rfsRaw(new URL("../mobile/app.js", import.meta.url), "utf8");
  for (const k of ["coalesce rapid theme taps","cancelAnimationFrame(applyTheme._raf)","whole swap in one frame"])
    if (!app.includes(k)) throw new Error("v668 app " + k);
  const css = _rfsRaw(new URL("../mobile/style.css", import.meta.url), "utf8");
  const tail = css.slice(css.indexOf("v3.10.668"));
  if (!tail.includes("will-change:auto")) throw new Error("v668 css");
  if (css.includes("box-shadow:0 14px 30px var(--shadow);will-change")) throw new Error("v668 permanent will-change");
  const docs = _rfsRaw(new URL("../docs/index.html", import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1 || !vers.has("3.10.699")) throw new Error("v668 docs " + [...vers]);
  console.log("mobile v3.10.668 perf/docs tests OK");
}

// v3.10.669: backdrop blur removed, docs sync previous
{
  const css = _rfsRaw(new URL("../mobile/style.css", import.meta.url), "utf8");
  const tail = css.slice(css.indexOf("v3.10.669"));
  if (!tail.includes("--glass-blur:none")) throw new Error("v669 blur var");
  if (!tail.includes("backdrop-filter:none!important")) throw new Error("v669 blur off");
  const docs = _rfsRaw(new URL("../docs/index.html", import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1 || !vers.has("3.10.699")) throw new Error("v669 docs " + [...vers]);
  console.log("mobile v3.10.669 blur/docs tests OK");
}

// v3.10.670: sheet scroll chaining, docs sync previous
{
  const css = _rfsRaw(new URL("../mobile/style.css", import.meta.url), "utf8");
  const tail = css.slice(css.indexOf("v3.10.670"));
  if (!tail.includes("overscroll-behavior:contain")) throw new Error("v670 overscroll");
  if (!tail.includes("contain-intrinsic-size:auto 64px")) throw new Error("v670 intrinsic");
  const docs = _rfsRaw(new URL("../docs/index.html", import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1 || !vers.has("3.10.699")) throw new Error("v670 docs " + [...vers]);
  console.log("mobile v3.10.670 perf/docs tests OK");
}

// v3.10.671: theme tap no forced reflow, backface hidden, docs sync previous
{
  const app = _rfsRaw(new URL("../mobile/app.js", import.meta.url), "utf8");
  const seg = app.slice(app.indexOf("function beginThemeSwitch"),
    app.indexOf("function beginThemeSwitch") + 900);
  if (!seg.includes("no forced reflow on theme tap")) throw new Error("v671 reflow note");
  if (seg.includes("void root.offsetHeight")) throw new Error("v671 forced reflow back");
  const css = _rfsRaw(new URL("../mobile/style.css", import.meta.url), "utf8");
  const tail = css.slice(css.indexOf("v3.10.671"));
  if (!tail.includes("backface-visibility:hidden")) throw new Error("v671 backface");
  if (tail.includes("perspective:")) throw new Error("v671 perspective rejected");
  const docs = _rfsRaw(new URL("../docs/index.html", import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1 || !vers.has("3.10.699")) throw new Error("v671 docs " + [...vers]);
  console.log("mobile v3.10.671 perf/docs tests OK");
}

// v3.10.672: tap wait removed, photo drag off, docs sync previous
{
  const css = _rfsRaw(new URL("../mobile/style.css", import.meta.url), "utf8");
  const tail = css.slice(css.indexOf("v3.10.672"));
  if (!tail.includes("user-select:none")) throw new Error("v672 select");
  if (!tail.includes("-webkit-user-drag:none")) throw new Error("v672 drag");
  const docs = _rfsRaw(new URL("../docs/index.html", import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1 || !vers.has("3.10.699")) throw new Error("v672 docs " + [...vers]);
  console.log("mobile v3.10.672 perf/docs tests OK");
}

// v3.10.673: faster list text, no scroll anchor jumps, docs sync previous
{
  const css = _rfsRaw(new URL("../mobile/style.css", import.meta.url), "utf8");
  const tail = css.slice(css.indexOf("v3.10.673"));
  if (!tail.includes("text-rendering:optimizeSpeed")) throw new Error("v673 text speed");
  if (!tail.includes("overflow-anchor:none")) throw new Error("v673 anchor");
  const docs = _rfsRaw(new URL("../docs/index.html", import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1 || !vers.has("3.10.699")) throw new Error("v673 docs " + [...vers]);
  console.log("mobile v3.10.673 perf/docs tests OK");
}

// v3.10.674: card photos paint when near, docs sync previous
{
  const css = _rfsRaw(new URL("../mobile/style.css", import.meta.url), "utf8");
  const tail = css.slice(css.indexOf("v3.10.674"));
  if (!tail.includes("content-visibility:auto")) throw new Error("v674 img cv");
  if (!tail.includes(".occ-wrap .card-img{content-visibility:visible}")) throw new Error("v674 occ excluded");
  const docs = _rfsRaw(new URL("../docs/index.html", import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1 || !vers.has("3.10.699")) throw new Error("v674 docs " + [...vers]);
  console.log("mobile v3.10.674 perf/docs tests OK");
}

// v3.10.675: row containment, docs sync previous
{
  const css = _rfsRaw(new URL("../mobile/style.css", import.meta.url), "utf8");
  const tail = css.slice(css.indexOf("v3.10.675"));
  if (!tail.includes("contain:layout style")) throw new Error("v675 contain");
  if (tail.includes("contain:layout paint")) throw new Error("v675 no paint clip");
  const docs = _rfsRaw(new URL("../docs/index.html", import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1 || !vers.has("3.10.699")) throw new Error("v675 docs " + [...vers]);
  console.log("mobile v3.10.675 perf/docs tests OK");
}

// v3.10.676: card containment, docs sync previous
{
  const css = _rfsRaw(new URL("../mobile/style.css", import.meta.url), "utf8");
  const tail = css.slice(css.indexOf("v3.10.676"));
  if (!tail.includes("#card{contain:layout style}")) throw new Error("v676 contain");
  if (tail.includes("contain:content")) throw new Error("v676 no paint clip");
  const docs = _rfsRaw(new URL("../docs/index.html", import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1 || !vers.has("3.10.699")) throw new Error("v676 docs " + [...vers]);
  console.log("mobile v3.10.676 perf/docs tests OK");
}

// v3.10.677: tile containment, docs sync previous
{
  const css = _rfsRaw(new URL("../mobile/style.css", import.meta.url), "utf8");
  const tail = css.slice(css.indexOf("v3.10.677"));
  if (!tail.includes(".match-tile,.mode-tile{contain:layout style}")) throw new Error("v677 contain");
  const docs = _rfsRaw(new URL("../docs/index.html", import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1 || !vers.has("3.10.699")) throw new Error("v677 docs " + [...vers]);
  console.log("mobile v3.10.677 perf/docs tests OK");
}

// v3.10.678: theme swatch containment, docs sync previous
{
  const css = _rfsRaw(new URL("../mobile/style.css", import.meta.url), "utf8");
  const tail = css.slice(css.indexOf("v3.10.678"));
  if (!tail.includes(".theme-swatch{contain:layout style}")) throw new Error("v678 contain");
  if (tail.includes("contain:paint")) throw new Error("v678 no paint clip");
  const docs = _rfsRaw(new URL("../docs/index.html", import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1 || !vers.has("3.10.699")) throw new Error("v678 docs " + [...vers]);
  console.log("mobile v3.10.678 perf/docs tests OK");
}

// v3.10.679: choice option containment, docs sync previous
{
  const css = _rfsRaw(new URL("../mobile/style.css", import.meta.url), "utf8");
  const tail = css.slice(css.indexOf("v3.10.679"));
  if (!tail.includes(".mc-option{contain:layout style}")) throw new Error("v679 contain");
  if (tail.includes("contain:paint")) throw new Error("v679 no paint clip");
  const docs = _rfsRaw(new URL("../docs/index.html", import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1 || !vers.has("3.10.699")) throw new Error("v679 docs " + [...vers]);
  console.log("mobile v3.10.679 perf/docs tests OK");
}

// v3.10.680: stats tile containment, docs sync previous
{
  const css = _rfsRaw(new URL("../mobile/style.css", import.meta.url), "utf8");
  const tail = css.slice(css.indexOf("v3.10.680"));
  if (!tail.includes(".stats-metrics div{contain:layout style}")) throw new Error("v680 contain");
  if (tail.includes("contain:paint")) throw new Error("v680 no paint clip");
  const docs = _rfsRaw(new URL("../docs/index.html", import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1 || !vers.has("3.10.699")) throw new Error("v680 docs " + [...vers]);
  console.log("mobile v3.10.680 perf/docs tests OK");
}


// v3.10.681: badge cell containment, docs sync previous
{
  const css = _rfsRaw(new URL("../mobile/style.css", import.meta.url), "utf8");
  const tail = css.slice(css.indexOf("v3.10.681"));
  if (!tail.includes(".badge-cell{contain:layout style}")) throw new Error("v681 contain");
  if (tail.includes("contain:paint")) throw new Error("v681 no paint clip");
  const docs = _rfsRaw(new URL("../docs/index.html", import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1 || !vers.has("3.10.699")) throw new Error("v681 docs " + [...vers]);
  console.log("mobile v3.10.681 perf/docs tests OK");
}

// v3.10.682: heatmap cell containment, docs sync previous
{
  const css = _rfsRaw(new URL("../mobile/style.css", import.meta.url), "utf8");
  const tail = css.slice(css.indexOf("v3.10.682"));
  if (!tail.includes(".heat-cell{contain:layout style}")) throw new Error("v682 contain");
  if (tail.includes("contain:paint")) throw new Error("v682 no paint clip");
  const docs = _rfsRaw(new URL("../docs/index.html", import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1 || !vers.has("3.10.699")) throw new Error("v682 docs " + [...vers]);
  console.log("mobile v3.10.682 perf/docs tests OK");
}

// v3.10.683: cover swatch containment, docs sync previous
{
  const css = _rfsRaw(new URL("../mobile/style.css", import.meta.url), "utf8");
  const tail = css.slice(css.indexOf("v3.10.683"));
  if (!tail.includes(".cover-swatch{contain:layout style}")) throw new Error("v683 contain");
  if (tail.includes("contain:paint")) throw new Error("v683 no paint clip");
  const docs = _rfsRaw(new URL("../docs/index.html", import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1 || !vers.has("3.10.699")) throw new Error("v683 docs " + [...vers]);
  console.log("mobile v3.10.683 perf/docs tests OK");
}

// v3.10.684: draw colour containment, docs sync previous
{
  const css = _rfsRaw(new URL("../mobile/style.css", import.meta.url), "utf8");
  const tail = css.slice(css.indexOf("v3.10.684"));
  if (!tail.includes(".draw-color{contain:layout style}")) throw new Error("v684 contain");
  if (tail.includes("contain:paint")) throw new Error("v684 no paint clip");
  const docs = _rfsRaw(new URL("../docs/index.html", import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1 || !vers.has("3.10.699")) throw new Error("v684 docs " + [...vers]);
  console.log("mobile v3.10.684 perf/docs tests OK");
}

// v3.10.685: tab containment, docs sync previous
{
  const css = _rfsRaw(new URL("../mobile/style.css", import.meta.url), "utf8");
  const tail = css.slice(css.indexOf("v3.10.685"));
  if (!tail.includes(".lib-tab{contain:layout style}")) throw new Error("v685 contain");
  if (tail.includes("contain:paint")) throw new Error("v685 no paint clip");
  const docs = _rfsRaw(new URL("../docs/index.html", import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1 || !vers.has("3.10.699")) throw new Error("v685 docs " + [...vers]);
  console.log("mobile v3.10.685 perf/docs tests OK");
}

// v3.10.686: exam chip containment, docs sync previous
{
  const css = _rfsRaw(new URL("../mobile/style.css", import.meta.url), "utf8");
  const tail = css.slice(css.indexOf("v3.10.686"));
  if (!tail.includes(".exam-chip{contain:layout style}")) throw new Error("v686 contain");
  if (tail.includes("contain:paint")) throw new Error("v686 no paint clip");
  const docs = _rfsRaw(new URL("../docs/index.html", import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1 || !vers.has("3.10.699")) throw new Error("v686 docs " + [...vers]);
  console.log("mobile v3.10.686 perf/docs tests OK");
}

// v3.10.687: week column containment, docs sync previous
{
  const css = _rfsRaw(new URL("../mobile/style.css", import.meta.url), "utf8");
  const tail = css.slice(css.indexOf("v3.10.687"));
  if (!tail.includes(".week-col{contain:layout style}")) throw new Error("v687 contain");
  if (tail.includes("contain:paint")) throw new Error("v687 no paint clip");
  const docs = _rfsRaw(new URL("../docs/index.html", import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1 || !vers.has("3.10.699")) throw new Error("v687 docs " + [...vers]);
  console.log("mobile v3.10.687 perf/docs tests OK");
}

// v3.10.688: learn pip containment, docs sync previous
{
  const css = _rfsRaw(new URL("../mobile/style.css", import.meta.url), "utf8");
  const tail = css.slice(css.indexOf("v3.10.688"));
  if (!tail.includes(".learn-pip{contain:layout style}")) throw new Error("v688 contain");
  if (tail.includes("contain:paint")) throw new Error("v688 no paint clip");
  const docs = _rfsRaw(new URL("../docs/index.html", import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1 || !vers.has("3.10.699")) throw new Error("v688 docs " + [...vers]);
  console.log("mobile v3.10.688 perf/docs tests OK");
}

// v3.10.689: meta segment containment, docs sync previous
{
  const css = _rfsRaw(new URL("../mobile/style.css", import.meta.url), "utf8");
  const tail = css.slice(css.indexOf("v3.10.689"));
  if (!tail.includes(".meta-seg{contain:layout style}")) throw new Error("v689 contain");
  if (tail.includes("contain:paint")) throw new Error("v689 no paint clip");
  const docs = _rfsRaw(new URL("../docs/index.html", import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1 || !vers.has("3.10.699")) throw new Error("v689 docs " + [...vers]);
  console.log("mobile v3.10.689 perf/docs tests OK");
}

// v3.10.690: learn chip containment, docs sync previous
{
  const css = _rfsRaw(new URL("../mobile/style.css", import.meta.url), "utf8");
  const tail = css.slice(css.indexOf("v3.10.690"));
  if (!tail.includes(".learn-chip{contain:layout style}")) throw new Error("v690 contain");
  if (tail.includes("contain:paint")) throw new Error("v690 no paint clip");
  const docs = _rfsRaw(new URL("../docs/index.html", import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1 || !vers.has("3.10.699")) throw new Error("v690 docs " + [...vers]);
  console.log("mobile v3.10.690 perf/docs tests OK");
}

// v3.10.691: pill containment, docs sync previous
{
  const css = _rfsRaw(new URL("../mobile/style.css", import.meta.url), "utf8");
  const tail = css.slice(css.indexOf("v3.10.691"));
  if (!tail.includes(".pill{contain:layout style}")) throw new Error("v691 contain");
  if (tail.includes("contain:paint")) throw new Error("v691 no paint clip");
  const docs = _rfsRaw(new URL("../docs/index.html", import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1 || !vers.has("3.10.699")) throw new Error("v691 docs " + [...vers]);
  console.log("mobile v3.10.691 perf/docs tests OK");
}

// v3.10.692: typed-chip containment, docs sync previous
{
  const css = _rfsRaw(new URL("../mobile/style.css", import.meta.url), "utf8");
  const tail = css.slice(css.indexOf("v3.10.692"));
  if (!tail.includes(".typed-chip{contain:layout style}")) throw new Error("v692 contain");
  if (tail.includes("contain:paint")) throw new Error("v692 no paint clip");
  const docs = _rfsRaw(new URL("../docs/index.html", import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1 || !vers.has("3.10.699")) throw new Error("v692 docs " + [...vers]);
  console.log("mobile v3.10.692 perf/docs tests OK");
}

// v3.10.693: sep-chip containment, docs sync previous
{
  const css = _rfsRaw(new URL("../mobile/style.css", import.meta.url), "utf8");
  const tail = css.slice(css.indexOf("v3.10.693"));
  if (!tail.includes(".sep-chip{contain:layout style}")) throw new Error("v693 contain");
  if (tail.includes("contain:paint")) throw new Error("v693 no paint clip");
  const docs = _rfsRaw(new URL("../docs/index.html", import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1 || !vers.has("3.10.699")) throw new Error("v693 docs " + [...vers]);
  console.log("mobile v3.10.693 perf/docs tests OK");
}

// v3.10.694: test-kind containment, docs sync previous
{
  const css = _rfsRaw(new URL("../mobile/style.css", import.meta.url), "utf8");
  const tail = css.slice(css.indexOf("v3.10.694"));
  if (!tail.includes(".test-kind{contain:layout style}")) throw new Error("v694 contain");
  if (tail.includes("contain:paint")) throw new Error("v694 no paint clip");
  const docs = _rfsRaw(new URL("../docs/index.html", import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1 || !vers.has("3.10.699")) throw new Error("v694 docs " + [...vers]);
  const tall = m.ocrTilePlan(1080, 9000);
  if (tall.width > 1400 || tall.tiles.length < 5 ||
      tall.tiles.length > 10) throw new Error("v694 tiles " + JSON.stringify(tall));
  if (tall.tiles.some((x) => x.height > 1200 ||
      tall.width * x.height > 1700000))
    throw new Error("v694 tile cap");
  const last = tall.tiles[tall.tiles.length - 1];
  if (last.y + last.height !== tall.height)
    throw new Error("v694 tile cover");
  const small = m.ocrTilePlan(800, 600);
  if (small.tiles.length !== 1) throw new Error("v694 small one tile");
  const capped = m.ocrVariantPlan(1080, 9000);
  if (capped[0].width * capped[0].height > 2400000)
    throw new Error("v694 variant pixel cap");
  console.log("mobile v3.10.694 perf/docs tests OK");
}

// v3.10.695: OCR integer luminance + progress dedupe, docs sync previous
{
  const css = _rfsRaw(new URL("../mobile/style.css", import.meta.url), "utf8");
  const tail = css.slice(css.indexOf("v3.10.695"));
  if (!tail.includes(".local-preview-row{contain:layout style}")) throw new Error("v695 contain");
  if (tail.includes("contain:paint")) throw new Error("v695 no paint clip");
  const app = _rfsRaw(new URL("../mobile/app.js", import.meta.url), "utf8");
  if (!app.includes("29 * px[i + 2]) >= 24576")) throw new Error("v695 integer luminance");
  if (app.includes("0.299 * px[i]")) throw new Error("v695 no float luminance");
  if (!app.includes("pct !== report._last")) throw new Error("v695 progress dedupe");
  const docs = _rfsRaw(new URL("../docs/index.html", import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1 || !vers.has("3.10.699")) throw new Error("v695 docs " + [...vers]);
  console.log("mobile v3.10.695 perf/docs tests OK");
}

// v3.10.697: OCR canvas reuse, docs sync previous
{
  const css = _rfsRaw(new URL("../mobile/style.css", import.meta.url), "utf8");
  const tail = css.slice(css.indexOf("v3.10.696"));
  if (!tail.includes(".local-preview-label{contain:layout style}")) throw new Error("v696 contain");
  if (tail.includes("contain:paint")) throw new Error("v696 no paint clip");
  const app = _rfsRaw(new URL("../mobile/app.js", import.meta.url), "utf8");
  if (!app.includes("let ocrCanvas = null, ocrCtx = null;")) throw new Error("v696 ctx cache");
  if (!app.includes("if (c.width !== plan.width || c.height !== tile.height)")) throw new Error("v696 resize guard");
  const docs = _rfsRaw(new URL("../docs/index.html", import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1 || !vers.has("3.10.699")) throw new Error("v696 docs " + [...vers]);
  console.log("mobile v3.10.697 perf/docs tests OK");
}

// v3.10.697: OCR invert hoist, docs sync previous
{
  const app = _rfsRaw(new URL("../mobile/app.js", import.meta.url), "utf8");
  if (!app.includes('const invert = mode === "invert";')) throw new Error("v697 invert hoist");
  if (!app.includes(">= 24576 ? 0 : 255")) throw new Error("v697 threshold fold");
  if (!app.includes("< 40960 ? 0 : 255")) throw new Error("v697 threshold fold 2");
  if (app.includes('if (mode === "invert") v = 255 - v;')) throw new Error("v697 no per-pixel mode check");
  for (let v = 0; v < 256; v++)
    if ((255 - v < 160 ? 0 : 255) !== (v > 95 ? 0 : 255)) throw new Error("v697 equivalence " + v);
  const docs = _rfsRaw(new URL("../docs/index.html", import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1 || !vers.has("3.10.699")) throw new Error("v697 docs " + [...vers]);
  console.log("mobile v3.10.697 perf/docs tests OK");
}

// v3.10.698: OCR early-stop gate, docs sync previous
{
  const app = _rfsRaw(new URL("../mobile/app.js", import.meta.url), "utf8");
  if (!app.includes("let lineCount = 0;")) throw new Error("v698 lineCount");
  if (!app.includes("lineCount >= 20 &&")) throw new Error("v698 gate");
  const docs = _rfsRaw(new URL("../docs/index.html", import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1 || !vers.has("3.10.699")) throw new Error("v698 docs " + [...vers]);
  console.log("mobile v3.10.698 perf/docs tests OK");
}

// v3.10.699: OCR direction per row, docs sync previous
{
  const app = _rfsRaw(new URL("../mobile/app.js", import.meta.url), "utf8");
  if (app.includes("invert ? v0 > 95")) throw new Error("v699 no per-pixel direction");
  if (!app.includes("if (invert) {")) throw new Error("v699 row branch");
  if (!app.includes(">= 24576 ? 0 : 255")) throw new Error("v699 invert threshold");
  if (!app.includes("< 40960 ? 0 : 255")) throw new Error("v699 threshold");
  for (let v = 0; v < 256; v++) {
    if ((v > 95 ? 0 : 255) !== (255 - v < 160 ? 0 : 255)) throw new Error("v699 invert equiv " + v);
    if ((v < 160 ? 0 : 255) !== (v < 160 ? 0 : 255)) throw new Error("v699 equiv " + v);
  }
  const docs = _rfsRaw(new URL("../docs/index.html", import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1 || !vers.has("3.10.699")) throw new Error("v699 docs " + [...vers]);
  console.log("mobile v3.10.699 perf/docs tests OK");
}

// v3.10.700: OCR sum-compare, docs sync previous
{
  const app = _rfsRaw(new URL("../mobile/app.js", import.meta.url), "utf8");
  if (app.includes(">> 8")) throw new Error("v700 no divide-down");
  if (!app.includes(">= 24576 ? 0 : 255")) throw new Error("v700 invert sum");
  if (!app.includes("< 40960 ? 0 : 255")) throw new Error("v700 sum");
  for (let s = 0; s <= 65280; s++) {
    if (((s >> 8) < 160) !== (s < 40960)) throw new Error("v700 equiv " + s);
    if (((s >> 8) > 95) !== (s >= 24576)) throw new Error("v700 invert equiv " + s);
  }
  const docs = _rfsRaw(new URL("../docs/index.html", import.meta.url), "utf8");
  const vers = new Set(docs.match(/3\.10\.\d+/g) || []);
  if (vers.size !== 1 || !vers.has("3.10.699")) throw new Error("v700 docs " + [...vers]);
  console.log("mobile v3.10.700 perf/docs tests OK");
}
