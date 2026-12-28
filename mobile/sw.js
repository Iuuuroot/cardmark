// CardMark service worker — full offline shell (v3.7.2).
// SHELL must list every static asset the app needs offline
// (HTML/CSS/JS, manifest, icons, rounded font + its licence).
// tests/test_v360.py + tests/test_mobile.mjs cross-check this
// list against mobile/ on disk and OFFLINE_SHELL in app.js, so
// a new asset can never silently miss the precache.
const CACHE = "cardmark-v3.10.20";
const SHELL = ["./", "index.html", "style.css", "app.js",
               "manifest.json", "icon-180.png", "icon-192.png", "icon-512.png",
               "icon-maskable-512.png",
               "icon.svg", "fonts/jf-openhuninn-2.1.woff2",
               "fonts/OFL-openhuninn.txt"];
// The shell trio the app cannot boot without.  Icons, the
// manifest and the font degrade gracefully; these do not.
const CORE = ["index.html", "style.css", "app.js"];

self.addEventListener("install", (e) => {
  // Cache each asset on its own: one missing file must not sink
  // the whole precache (addAll is all-or-nothing), but failures
  // are logged so they are visible in DevTools.  If a CORE
  // asset failed, do not skipWaiting: the old worker keeps
  // serving its complete shell instead of this partial one
  // taking over (and its activate deleting the old cache).
  // The partial cache stays, so runtime fetches can fill the
  // gaps and a later update can complete the shell.
  e.waitUntil(
    caches.open(CACHE).then((cache) => Promise.all(
      // v3.9.1: bypass the HTTP cache so a stale shell file
      // can never be precached as the new version.
      SHELL.map((url) => cache.add(
        typeof Request === "function"
          ? new Request(url, { cache: "reload" }) : url).then(
        () => null,
        (err) => {
          console.warn("CardMark precache failed:", url, err);
          return url;
        }))))
      .then((failed) => {
        const coreFailed = failed.filter(
          (url) => url && CORE.includes(url));
        if (!coreFailed.length) return self.skipWaiting();
        console.warn("CardMark core precache incomplete, " +
                     "keeping previous worker:", coreFailed);
        return null;
      }));
});

self.addEventListener("activate", (e) => {
  // v3.7.2 QA: only ever delete our own cardmark-* caches;
  // other apps on the same origin keep theirs.  And only
  // delete them once this cache provably holds the whole
  // core shell — a worker that activates with a partial
  // precache (tabs closed while it waited) must not destroy
  // the previous complete shell; caches.match() searches
  // every cache, so keeping the old one keeps offline working
  // until a later version completes its precache.
  e.waitUntil(
    caches.open(CACHE)
      .then((cache) => Promise.all(
        CORE.map((url) => cache.match(url))))
      .then((hits) => {
        if (hits.some((hit) => !hit)) return null;
        return caches.keys().then((keys) => Promise.all(
          keys.filter((k) => k.startsWith("cardmark-") &&
                              k !== CACHE)
            .map((k) => caches.delete(k))));
      })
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
