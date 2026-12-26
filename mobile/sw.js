// CardMark service worker — full offline shell (v3.7.2).
// SHELL must list every static asset the app needs offline
// (HTML/CSS/JS, manifest, icons, rounded font + its licence).
// tests/test_v360.py + tests/test_mobile.mjs cross-check this
// list against mobile/ on disk and OFFLINE_SHELL in app.js, so
// a new asset can never silently miss the precache.
const CACHE = "cardmark-v3.7.3";
const SHELL = ["./", "index.html", "style.css", "app.js",
               "manifest.json", "icon-192.png", "icon-512.png",
               "icon.svg", "fonts/jf-openhuninn-2.1.woff2",
               "fonts/OFL-openhuninn.txt"];

self.addEventListener("install", (e) => {
  // Cache each asset on its own: one missing file must not sink
  // the whole precache (addAll is all-or-nothing), but failures
  // are logged so they are visible in DevTools.
  e.waitUntil(
    caches.open(CACHE).then((cache) => Promise.all(
      SHELL.map((url) => cache.add(url).catch((err) => {
        console.warn("CardMark precache failed:", url, err);
      }))))
      .then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  // v3.7.2 QA: only ever delete our own cardmark-* caches;
  // other apps on the same origin keep theirs.
  e.waitUntil(caches.keys().then((keys) => Promise.all(
    keys.filter((k) => k.startsWith("cardmark-") && k !== CACHE)
      .map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener("fetch", (e) => {
  if (e.request.method !== "GET") return;
  const url = new URL(e.request.url);
  // Only same-origin GETs belong in the shell cache; cross-origin
  // requests (and error responses) are never stored — v3.5.8
  // cached 404s/opaque responses and served index.html for
  // failed font/image fetches, which broke them silently.
  if (url.origin !== self.location.origin) return;
  e.respondWith(
    caches.match(e.request, { ignoreSearch: true })
      .then((hit) => hit || fetch(e.request).then((res) => {
        if (res.ok && res.type === "basic") {
          const copy = res.clone();
          caches.open(CACHE).then((c) => c.put(e.request, copy));
        }
        return res;
      }).catch(() => {
        // Offline fallback is for page navigations only; assets
        // fail honestly instead of receiving HTML bytes.
        if (e.request.mode === "navigate") {
          return caches.match("index.html");
        }
        return Response.error();
      })));
});
