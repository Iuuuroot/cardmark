// Real-browser elementFromPoint hit-test proof (v3.10.25).
// Serves mobile/ locally, drives headless Chrome over CDP, and
// verifies a closing sheet intercepts taps for its exit fade
// instead of letting them fall through to the UI behind it.
// Usage: CHROME_BIN=/path/to/chrome node tests/hit_test.mjs
import { spawn } from "node:child_process";
import { createServer } from "node:http";
import { readFile } from "node:fs/promises";
import { extname, join, normalize } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(fileURLToPath(new URL(".", import.meta.url)), "..", "mobile");
const types = { ".html": "text/html", ".js": "text/javascript",
  ".css": "text/css", ".json": "application/json", ".png": "image/png",
  ".svg": "image/svg+xml" };
const server = createServer(async (req, res) => {
  const path = normalize(join(root, req.url === "/" ? "index.html"
    : decodeURIComponent(req.url.split("?")[0])));
  try {
    const body = await readFile(path);
    res.writeHead(200, { "content-type": types[extname(path)] || "text/plain" });
    res.end(body);
  } catch { res.writeHead(404); res.end(); }
});
await new Promise((r) => server.listen(0, "127.0.0.1", r));
const port = server.address().port;

const chromeBin = process.env.CHROME_BIN;
if (!chromeBin) { console.error("CHROME_BIN not set"); process.exit(2); }
const chrome = spawn(chromeBin, ["--headless", "--no-sandbox",
  "--disable-gpu", "--remote-debugging-port=0",
  "--window-size=390,844", "about:blank"],
  { stdio: ["ignore", "pipe", "pipe"] });
let wsUrl = null;
chrome.stderr.on("data", (d) => {
  const m = String(d).match(/DevTools listening on (ws:\/\/\S+)/);
  if (m) wsUrl = m[1];
});
for (let i = 0; i < 100 && !wsUrl; i++)
  await new Promise((r) => setTimeout(r, 100));
if (!wsUrl) { console.error("no DevTools ws"); process.exit(2); }

// Browser-level WS -> create target -> session via flat protocol.
const ws = new WebSocket(wsUrl);
await new Promise((r) => ws.addEventListener("open", r, { once: true }));
let seq = 0; const pending = new Map();
ws.addEventListener("message", (ev) => {
  const msg = JSON.parse(ev.data);
  if (msg.id && pending.has(msg.id)) {
    pending.get(msg.id)(msg); pending.delete(msg.id);
  }
});
const send = (method, params = {}, sessionId) => new Promise((resolve) => {
  const id = ++seq; pending.set(id, resolve);
  ws.send(JSON.stringify({ id, method, params, sessionId }));
});
const { result: { targetId } } = await send("Target.createTarget",
  { url: `http://127.0.0.1:${port}/` });
const { result: { sessionId } } = await send("Target.attachToTarget",
  { targetId, flatten: true });
await send("Runtime.enable", {}, sessionId);
const evaluate = async (expression) => {
  const { result } = await send("Runtime.evaluate",
    { expression, awaitPromise: true, returnByValue: true }, sessionId);
  if (result.exceptionDetails)
    throw new Error(JSON.stringify(result.exceptionDetails));
  return result.result.value;
};
await new Promise((r) => setTimeout(r, 1500));

const proof = await evaluate(`(async () => {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const sheet = document.getElementById("deck-sheet");
  document.getElementById("deck-open").click();
  await sleep(450);
  const opened = !sheet.hidden;
  // Close via backdrop tap, then hit-test during the exit fade.
  sheet.dispatchEvent(new MouseEvent("click", { bubbles: true }));
  await sleep(60);
  const during = document.elementFromPoint(195, 120);
  const duringId = during ? (during.id || during.className || during.tagName) : null;
  const closing = sheet.classList.contains("closing");
  await sleep(500);
  const after = document.elementFromPoint(195, 120);
  const afterId = after ? (after.id || after.className || after.tagName) : null;
  return { opened, closing, duringId, afterId, hiddenAfter: sheet.hidden };
})()`);
console.log("hit-test proof:", JSON.stringify(proof));
chrome.kill(); server.close();
const ok = proof.opened && proof.closing &&
  proof.duringId === "deck-sheet" && proof.hiddenAfter &&
  proof.afterId !== "deck-sheet";
console.log(ok ? "hit-test OK" : "hit-test FAILED");
process.exit(ok ? 0 : 1);
