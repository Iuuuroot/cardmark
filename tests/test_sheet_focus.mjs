// Browser check: closing 更多 returns focus to #more-open
// across repeated close paths, including a reopen while the
// previous close is still restoring focus. Skips when Chrome
// is not installed, so the unit runners stay dependency-free.
import { spawn } from "node:child_process";
import { createServer } from "node:http";
import { readFileSync, existsSync } from "node:fs";
import { dirname, join, extname } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..", "mobile");
const chrome = [
  process.env.CHROME,
  "/usr/bin/google-chrome",
  "/usr/bin/google-chrome-stable",
  "/usr/bin/chromium",
  "/usr/bin/chromium-browser",
].find((p) => p && existsSync(p));

if (!chrome) {
  console.log("sheet focus browser test skipped: Chrome not found");
  process.exit(0);
}

const types = {
  ".html": "text/html", ".js": "text/javascript", ".css": "text/css",
  ".json": "application/json", ".png": "image/png", ".svg": "image/svg+xml",
  ".woff2": "font/woff2", ".txt": "text/plain",
};
const server = createServer((req, res) => {
  const url = decodeURIComponent((req.url || "/").split("?")[0]);
  const file = join(root, url === "/" ? "index.html" : url.slice(1));
  if (!file.startsWith(root) || !existsSync(file)) {
    res.writeHead(404); res.end(); return;
  }
  res.writeHead(200, { "content-type": types[extname(file)] || "application/octet-stream" });
  res.end(readFileSync(file));
});
await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
const port = server.address().port;
const debugPort = 9300 + Math.floor(Math.random() * 200);
const child = spawn(chrome, [
  "--headless=new", "--disable-gpu", "--no-sandbox",
  `--remote-debugging-port=${debugPort}`,
  `--user-data-dir=/tmp/cardmark-focus-${process.pid}`,
  "about:blank",
], { stdio: "ignore" });

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function waitChrome() {
  for (let i = 0; i < 40; i++) {
    try {
      const tabs = await fetch(`http://127.0.0.1:${debugPort}/json/list`).then((r) => r.json());
      if (tabs.length) return tabs.find((t) => t.type === "page") || tabs[0];
    } catch {}
    await sleep(100);
  }
  throw new Error("Chrome debug port did not open");
}

try {
  const page = await waitChrome();
  const ws = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((res, rej) => {
    ws.addEventListener("open", res);
    ws.addEventListener("error", rej);
  });
  let id = 0;
  const pending = new Map();
  ws.addEventListener("message", (ev) => {
    const msg = JSON.parse(ev.data);
    if (msg.id && pending.has(msg.id)) {
      pending.get(msg.id)(msg);
      pending.delete(msg.id);
    }
  });
  const send = (method, params = {}) => new Promise((res) => {
    const i = ++id;
    pending.set(i, res);
    ws.send(JSON.stringify({ id: i, method, params }));
  });
  await send("Page.enable");
  await send("Runtime.enable");
  const ev = async (expression) => {
    const r = await send("Runtime.evaluate", {
      expression, returnByValue: true, awaitPromise: true,
    });
    if (r.result.exceptionDetails) {
      throw new Error(r.result.exceptionDetails.exception.description);
    }
    return r.result.result.value;
  };
  await send("Emulation.setDeviceMetricsOverride", {
    width: 390, height: 844, deviceScaleFactor: 1, mobile: true,
  });

  const failures = [];
  for (const reduced of [false, true]) {
    await send("Emulation.setEmulatedMedia", {
      features: [{ name: "prefers-reduced-motion", value: reduced ? "reduce" : "no-preference" }],
    });
    await send("Page.navigate", {
      url: `http://127.0.0.1:${port}/index.html?focus=${reduced ? "r" : "n"}`,
    });
    await sleep(1200);
    const rows = await ev(`(async () => {
      const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
      const sheet = document.getElementById("more-sheet");
      const openBtn = document.getElementById("more-open");
      const closeBtn = document.getElementById("more-close");
      const active = () => document.activeElement && (document.activeElement.id || document.activeElement.tagName);
      const open = async () => {
        openBtn.scrollIntoView({ block: "center" });
        openBtn.focus();
        openBtn.click();
        await sleep(${reduced ? 60 : 340});
        if (sheet.hidden) throw new Error("sheet did not open");
      };
      const settle = async () => {
        for (let i = 0; i < 40 && !sheet.hidden; i++) await sleep(25);
        await sleep(60);
      };
      const closes = {
        button: async () => { closeBtn.click(); await settle(); },
        esc: async () => {
          document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", code: "Escape", bubbles: true }));
          await settle();
        },
        backdrop: async () => { sheet.click(); await settle(); },
        back: async () => { history.back(); await settle(); },
      };
      const out = [];
      for (const [name, close] of Object.entries(closes)) {
        for (let i = 1; i <= 3; i++) {
          await open();
          await close();
          out.push({ name, i, active: active(), hidden: sheet.hidden });
        }
      }
      for (let i = 1; i <= 3; i++) {
        await open();
        const hiddenNow = new Promise((resolve) => {
          const obs = new MutationObserver(() => {
            if (sheet.hidden) { obs.disconnect(); resolve(); }
          });
          obs.observe(sheet, { attributes: true, attributeFilter: ["hidden"] });
        });
        document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", code: "Escape", bubbles: true }));
        await hiddenNow;
        openBtn.click();
        await sleep(${reduced ? 60 : 340});
        document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", code: "Escape", bubbles: true }));
        await settle();
        out.push({ name: "same-turn-reopen", i, active: active(), hidden: sheet.hidden });
      }
      await open();
      const toast = document.getElementById("toast");
      toast.textContent = "分享碼無效";
      toast.classList.add("show");
      out.push({
        name: "toast",
        active: "more-open",
        hidden: false,
        toastZ: Number(getComputedStyle(toast).zIndex),
        sheetZ: Number(getComputedStyle(sheet).zIndex),
        toastVis: getComputedStyle(toast).visibility,
      });
      return out;
    })()`);
    for (const row of rows) {
      if (row.name === "toast") {
        if (!(row.toastZ > row.sheetZ && row.toastVis === "visible")) failures.push({ reduced, row });
      } else if (row.active !== "more-open" || row.hidden !== true) {
        failures.push({ reduced, row });
      }
    }
  }
  ws.close();
  if (failures.length) {
    console.error(JSON.stringify(failures, null, 2));
    process.exitCode = 1;
  } else {
    console.log("sheet focus browser test OK");
  }
} finally {
  child.kill("SIGKILL");
  server.close();
}
