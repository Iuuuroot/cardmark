// CardMark service worker — full offline shell (v3.7.2).
// SHELL must list every static asset the app needs offline
// (HTML/CSS/JS, manifest, icons, rounded font + its licence).
// tests/test_v360.py + tests/test_mobile.mjs cross-check this
// list against mobile/ on disk and OFFLINE_SHELL in app.js, so
// a new asset can never silently miss the precache.
const CACHE = "cardmark-v3.10.512";
const SHELL = ["./", "index.html", "style.css", "app.js",
               "manifest.json", "icon-180.png", "icon-192.png", "icon-512.png",
               "icon-maskable-512.png",
               "icon.svg", "fonts/jf-openhuninn-2.1.woff2",
               "fonts/OFL-openhuninn.txt"];
// The shell trio the app cannot boot without.  Icons, the
// manifest and the font degrade gracefully; these do not.
const CORE = ["index.html", "style.css", "app.js"];

self.addEventListener("install", (e) => {
  // v3.10.21: the precache is atomic.  Each asset is
  // fetched bypassing the HTTP cache (v3.9.1); a failed
  // non-core asset is filled from the previous cache.
  // v3.10.25: if anything is still missing after that fill,
  // install throws so the new worker becomes redundant and
  // the old worker keeps serving its complete shell —
  // merely withholding skipWaiting let a partial shell
  // activate once every tab closed.
  e.waitUntil(
    caches.open(CACHE).then((cache) => Promise.all(
      SHELL.map((url) => cache.add(
        typeof Request === "function"
          ? new Request(url, { cache: "reload" }) : url).then(
        () => null,
        (err) => {
          console.warn("CardMark precache failed:", url, err);
          if (CORE.includes(url)) return url;
          // v3.10.497: a failed fill (quota) for a
          // non-core asset must not reject the whole
          // install — it counts as missing, like the
          // fetch failure that led here.
          return caches.match(url).then((hit) => hit
            ? cache.put(url, hit).then(() => null,
                                       () => url)
            : url).catch(() => url);
        }))))
      .then((failed) => {
        const missing = failed.filter(Boolean);
        if (!missing.length) return self.skipWaiting();
        throw new Error("CardMark precache incomplete, " +
          "keeping previous worker: " + missing.join(", "));
      }));
});

self.addEventListener("activate", (e) => {
  // Only delete our own cardmark-* caches, and only once
  // this cache provably holds the WHOLE shell — a worker
  // that activates with a partial precache (tabs closed
  // while it waited) must not destroy the previous
  // complete shell.
  e.waitUntil(
    caches.open(CACHE)
      .then((cache) => Promise.all(
        SHELL.map((url) => cache.match(url))))
      .then((hits) => {
        if (hits.some((hit) => !hit)) return null;
        return caches.keys().then((keys) => Promise.all(
          keys.filter((k) => k.startsWith("cardmark-") &&
                              k !== CACHE)
            .map((k) => caches.delete(k))));
      })
      .then(() => self.clients.claim()));
});

// v3.10.497: scope-relative shell test.  Requests outside
// this app's folder (another app on the same origin) are
// not ours to intercept, cache, or answer with our
// index.html offline.
const SCOPE_PATH = (() => {
  try {
    return new URL(self.registration.scope).pathname;
  } catch (err) {
    return (self.location.pathname || "/sw.js")
      .replace(/[^/]*$/, "");
  }
})();
function shellRel(url) {
  if (!url.pathname.startsWith(SCOPE_PATH)) return null;
  const rel = url.pathname.slice(SCOPE_PATH.length);
  return rel === "" ? "./" : rel;
}
// Current cache first; if an entry was evicted after a
// complete install, fall back to a previous cardmark cache
// (activate deliberately keeps it then) instead of failing
// offline while a complete shell sits unused.
function matchShell(request) {
  return caches.open(CACHE)
    .then((cache) => cache.match(request,
                                 { ignoreSearch: true }))
    .then((hit) => hit || caches.keys().then((keys) =>
      keys.filter((k) => k.startsWith("cardmark-") &&
                         k !== CACHE).reverse()
        .reduce((chain, key) => chain.then((found) =>
          found || caches.open(key).then((cache) =>
            cache.match(request, { ignoreSearch: true }))),
          Promise.resolve(null))));
}

self.addEventListener("fetch", (e) => {
  if (e.request.method !== "GET") return;
  const url = new URL(e.request.url);
  // Only same-origin GETs under this app's scope belong
  // here; cross-origin requests (and error responses) are
  // never stored — v3.5.8 cached 404s/opaque responses and
  // served index.html for failed font/image fetches, which
  // broke them silently.
  if (url.origin !== self.location.origin) return;
  const rel = shellRel(url);
  if (rel === null) return;
  const isShell = SHELL.includes(rel);
  // v3.10.21: serve from this version's cache only — a
  // global caches.match could pair this version's app.js
  // with the previous version's style.css.  v3.10.497:
  // the previous cache is only a fallback for an entry
  // this cache is missing (evicted), never preferred.
  e.respondWith(
    matchShell(e.request)
      .then((hit) => hit || fetch(e.request).then((res) => {
        // v3.10.497: a shell asset fetched fresh may be a
        // newer deploy than this worker; storing it in
        // this version's cache would pair it with the old
        // shell on the next load.  Serve it, don't keep
        // it — the update check installs the new worker
        // with its own complete shell.  Non-shell assets
        // (deck images) still runtime-cache for offline.
        // A failed put (206 partial, Vary: *, quota) must
        // not surface as an unhandled rejection either.
        if (!isShell && res.ok && res.type === "basic") {
          const copy = res.clone();
          caches.open(CACHE)
            .then((c) => c.put(e.request, copy))
            .catch(() => {});
        }
        return res;
      }).catch(() => {
        // Offline fallback is for page navigations only; assets
        // fail honestly instead of receiving HTML bytes.
        if (e.request.mode === "navigate") {
          return matchShell("index.html");
        }
        return Response.error();
      })));
});
