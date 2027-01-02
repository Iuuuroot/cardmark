// CardMark service worker — full offline shell (v3.7.2).
// SHELL must list every static asset the app needs offline
// (HTML/CSS/JS, manifest, icons, rounded font + its licence).
// tests/test_v360.py + tests/test_mobile.mjs cross-check this
// list against mobile/ on disk and OFFLINE_SHELL in app.js, so
// a new asset can never silently miss the precache.
const CACHE = "cardmark-v3.10.689";
const SHELL = ["./", "index.html", "style.css", "app.js",
               "manifest.json", "icon-180.png", "icon-192.png", "icon-512.png",
               "icon-maskable-512.png",
               "icon.svg", "fonts/jf-openhuninn-2.1.woff2",
               "fonts/OFL-openhuninn.txt"];
// The shell trio the app cannot boot without.  Icons, the
// manifest and the font degrade gracefully; these do not.
const CORE = ["index.html", "style.css", "app.js"];
// v3.10.647: bundled OCR engine assets (ocr/) are heavy
// and lazy-loaded; they live in their own cache, filled
// on first use, never precached (instant open) and never
// deleted by a shell update.
const OCR_CACHE = "cardmark-ocr-v1";
// v3.10.546: only OLDER cardmark caches may lend an asset
// or be cleaned up.  A newer cache is an update still
// downloading: borrowing from it pairs new code with this
// shell, and deleting it on activate destroys that
// update's precache mid-install.
function cacheVersion(name) {
  const m = /^cardmark-v(\d+)\.(\d+)\.(\d+)$/
    .exec(name || "");
  return m ? [Number(m[1]), Number(m[2]), Number(m[3])]
           : null;
}
function cacheCmp(name) {
  const v = cacheVersion(name), cur = cacheVersion(CACHE);
  if (!v || !cur) return null;
  for (let i = 0; i < 3; i++) {
    if (v[i] !== cur[i]) return v[i] < cur[i] ? -1 : 1;
  }
  return 0;
}
function olderCaches(keys) {
  return keys.filter((k) => cacheCmp(k) === -1)
    .sort((a, b) => {
      const va = cacheVersion(a), vb = cacheVersion(b);
      for (let i = 0; i < 3; i++) {
        if (va[i] !== vb[i]) return vb[i] - va[i];
      }
      return 0;
    });
}
// Newest older cache first; never another app's cache on
// this origin (the old global caches.match fill could
// borrow a same-named icon/font from one).
function matchOlder(request, ignoreSearch) {
  return caches.keys().then((keys) =>
    olderCaches(keys).reduce((chain, key) =>
      chain.then((found) => found || caches.open(key)
        .then((cache) => cache.match(request,
          { ignoreSearch: ignoreSearch !== false }))),
      Promise.resolve(null)));
}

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
          return matchOlder(url).then((hit) => hit
            ? cache.put(url, hit).then(() => null,
                                       () => url)
            : url).catch(() => url);
        }))))
      .then((failed) => {
        const missing = failed.filter(Boolean);
        // v3.10.560: do not skipWaiting here.  A first
        // install activates on its own; an update used to
        // take over at once and delete the old cache while
        // the open page still ran the old shell, so the
        // next thing it fetched came from the new version
        // mixed into the old page.  It waits now until
        // Update now asks it to take over (SKIP_WAITING
        // below) or every tab closes.
        if (!missing.length) return null;
        throw new Error("CardMark precache incomplete, " +
          "keeping previous worker: " + missing.join(", "));
      }));
});

// v3.10.590: runtime files (deck images, data) live in
// the versioned cache beside the shell, and activate
// deleted every older cache whole — so each update threw
// away every offline file with the old shell.  Copy the
// runtime entries forward first (newest cache and newest
// entry first, the 64 cap and the no-store rule kept, a
// newer cache never touched); a source whose copy fails
// is kept, so its files still answer offline.
function runtimeKey(key) {
  try {
    const rel = shellRel(new URL(key.url || key));
    return rel !== null && !SHELL.includes(rel);
  } catch (err) { return false; }
}
function migrateRuntime(cache) {
  const failed = new Set();
  if (typeof cache.keys !== "function") {
    // v3.10.604: cannot migrate = keep the sources
    // (null below), never delete them unmigrated.
    return Promise.resolve(null);
  }
  return caches.keys().then((keys) => {
    const sources = olderCaches(keys);
    if (!sources.length) return failed;
    return cache.keys().then((currentKeys) => {
      const seen = new Set();
      let existing = 0;
      for (const key of currentKeys) {
        if (runtimeKey(key)) {
          existing++;
          seen.add(key.url);
        }
      }
      let room = Math.max(0, RUNTIME_MAX - existing);
      const candidates = [];
      const collect = sources.reduce((chain, name) =>
        chain.then(() => caches.open(name)
          .then((src) => (typeof src.keys === "function"
            ? src.keys().then((srcKeys) => {
                for (const key of [...srcKeys].reverse()) {
                  if (runtimeKey(key) &&
                      !seen.has(key.url)) {
                    seen.add(key.url);
                    candidates.push({ name, src, key });
                  }
                }
              })
            : null))
          .catch(() => failed.add(name))),
        Promise.resolve());
      // Pick what fits in priority order (checking the
      // stored response is still storable), then copy
      // oldest-first so the cap trims the oldest later.
      const selected = [];
      const pick = collect.then(() =>
        candidates.reduce((chain, cand) =>
          chain.then(() => {
            if (room <= 0) return null;
            return cand.src.match(cand.key).then((hit) => {
              if (!hit) return;
              if (hit.status &&
                  (hit.status < 200 || hit.status >= 300 ||
                   hit.status === 206)) return;
              if (!storable(hit)) return;
              selected.push(cand);
              room--;
            }).catch(() => failed.add(cand.name));
          }), Promise.resolve()));
      return pick.then(() =>
        selected.reverse().reduce((chain, cand) =>
          chain.then(() => cand.src.match(cand.key)
            .then((hit) => {
              if (!hit) return null;
              const copy = typeof hit.clone === "function"
                ? hit.clone() : hit;
              return cache.put(cand.key, copy);
            })
            .catch(() => failed.add(cand.name))),
          Promise.resolve()))
        .then(() => trimRuntime(cache))
        .then(() => failed);
    });
  // v3.10.604: a wholesale migration failure (listing
  // caches/keys rejects) used to resolve with an empty
  // failed set, so activate deleted every older cache
  // and its unmigrated runtime files anyway.  Null
  // means keep them all; per-source copy failures
  // above still name just their source.
  }).catch(() => null);
}

self.addEventListener("activate", (e) => {
  // Only delete our own cardmark-* caches, and only once
  // this cache provably holds the WHOLE shell — a worker
  // that activates with a partial precache (tabs closed
  // while it waited) must not destroy the previous
  // complete shell.
  e.waitUntil(
    caches.open(CACHE)
      .then((cache) => Promise.all(
        // v3.10.604: "./" is the same document as
        // index.html, and a root navigation falls back
        // to index.html offline — that one duplicate
        // entry being evicted must not keep every older
        // cache (and its unmigrated runtime files)
        // forever beside a whole shell.
        SHELL.filter((url) => url !== "./")
          .map((url) => cache.match(url)))
        .then((hits) => ({ cache, hits })))
      .then(({ cache, hits }) => {
        if (hits.some((hit) => !hit)) return null;
        return migrateRuntime(cache).then((failed) =>
          caches.keys().then((keys) => Promise.all(
            keys.filter((k) => k.startsWith("cardmark-") &&
                                k !== CACHE && k !== OCR_CACHE &&
                                cacheCmp(k) !== 1 &&
                                failed !== null &&
                                !failed.has(k))
              .map((k) => caches.delete(k)))));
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
    .then((hit) => hit || matchOlder(request));
}
// v3.10.560: non-shell files (deck images, data) match
// the exact URL — ignoreSearch served cat.jpg?v=1 for
// ?v=2 — current cache first, then an older one offline.
function matchRuntime(request) {
  return caches.open(CACHE)
    .then((cache) => cache.match(request,
                                 { ignoreSearch: false }))
    .then((hit) => hit || matchOlder(request, false));
}
// A cached redirect handed to a navigation can fail the
// load outright; serve its body as a plain 200 instead.
function serveCached(hit, request) {
  if (hit && request.mode === "navigate" &&
      hit.redirected &&
      typeof Response === "function") {
    try {
      return new Response(hit.body,
        { status: 200, statusText: "OK",
          headers: hit.headers });
    } catch (err) { /* fall through to the hit */ }
  }
  return hit;
}
// Runtime entries are capped so deck images cannot grow
// the cache until the browser evicts the shell itself.
const RUNTIME_MAX = 64;
function trimRuntime(cache) {
  if (typeof cache.keys !== "function" ||
      typeof cache.delete !== "function") return null;
  return cache.keys().then((keys) => {
    const runtime = keys.filter(runtimeKey);
    return Promise.all(runtime
      .slice(0, Math.max(0, runtime.length - RUNTIME_MAX))
      .map((key) => cache.delete(key)));
  }).catch(() => {});
}

// v3.10.575: a response the server marked no-store or
// private (or Vary: *) must not land in the runtime
// cache — it would outlive the session that was allowed
// to see it and be served offline later.
function storable(res) {
  if (!res.headers ||
      typeof res.headers.get !== "function") return true;
  // v3.10.604: a response that sets a cookie is a
  // personal answer, like the no-store/private ones
  // below — it must not outlive the session in the
  // runtime cache and be served offline later.
  if (res.headers.get("set-cookie")) return false;
  const cc = (res.headers.get("cache-control") || "")
    .toLowerCase();
  if (/(^|,)\s*(no-store|private)\b/.test(cc)) return false;
  // v3.10.590: Vary may list * among other fields
  // ("Accept, *"); the Cache API forbids storing either
  // spelling, and the exact-"*" check let the list in.
  const vary = (res.headers.get("vary") || "")
    .split(",").map((part) => part.trim());
  return !vary.includes("*");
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
  if (rel.startsWith("ocr/")) {
    e.respondWith(caches.open(OCR_CACHE).then((cache) =>
      cache.match(e.request).then((hit) => hit ||
        fetch(e.request).then((res) => {
          if (res.ok) cache.put(e.request, res.clone())
            .catch(() => {});
          return res;
        }))));
    return;
  }
  // v3.10.21: serve from this version's cache only — a
  // global caches.match could pair this version's app.js
  // with the previous version's style.css.  v3.10.497:
  // the previous cache is only a fallback for an entry
  // this cache is missing (evicted), never preferred.
  // v3.10.560: only the shell is cache-first.  Every
  // other same-origin file used to be cache-first with
  // the query ignored, so a changed deck image or data
  // file served its first copy forever; those go
  // network-first now and fall back to the exact cached
  // URL offline.  A reload / no-cache request bypasses
  // the shell cache too (a hard reload was answered
  // from cache), without storing the fresh copy into
  // this version (v3.10.497).  Range requests keep
  // their range on the network and are never stored.
  const bypass = e.request.cache === "reload" ||
    e.request.cache === "no-cache" ||
    e.request.cache === "no-store";
  const ranged = !!(e.request.headers &&
    typeof e.request.headers.get === "function" &&
    e.request.headers.get("range"));
  const cachedFallback = () => (isShell
      ? matchShell(e.request)
      : matchRuntime(e.request))
    .then((hit) => {
      if (hit) return serveCached(hit, e.request);
      if (e.request.mode === "navigate") {
        return matchShell("index.html").then((index) =>
          index ? serveCached(index, e.request) : null);
      }
      return null;
    });
  const offline = () => cachedFallback()
    .then((hit) => hit || Response.error());
  // v3.10.575: a server error is not an answer when a
  // complete shell (or the exact runtime file) is already
  // cached — a 500 during a deploy used to replace the
  // app with the error page, and an evicted shell asset
  // 404ed although the previous cache held it.  A plain
  // 404 for a non-shell file still reads as gone.
  const errorFallback = (res) => {
    if (res.ok) return res;
    // v3.10.590: a transient answer (timeout, too early,
    // rate-limited) is not the file being gone either —
    // a 429 used to replace the cached copy with the
    // error.  A plain 404 still reads as gone.
    if (!isShell && e.request.mode !== "navigate" &&
        res.status < 500 &&
        ![408, 425, 429].includes(res.status)) return res;
    return cachedFallback()
      .then((hit) => hit || res)
      .catch(() => res);
  };
  if (isShell && !bypass && !ranged) {
    e.respondWith(matchShell(e.request)
      .then((hit) => hit
        ? serveCached(hit, e.request)
        : fetch(e.request).then(errorFallback))
      .catch(offline));
    return;
  }
  e.respondWith(
    fetch(e.request).then((res) => {
      // v3.10.604: an authorized answer is personal
      // even when the server forgets no-store/private.
      const authorized = !!(e.request.headers &&
        typeof e.request.headers.get === "function" &&
        e.request.headers.get("authorization"));
      if (!isShell && !ranged && !authorized &&
          res.ok && res.status !== 206 &&
          res.type === "basic" && storable(res)) {
        const copy = res.clone();
        caches.open(CACHE)
          .then((c) => c.put(e.request, copy)
            .then(() => trimRuntime(c)))
          .catch(() => {});
      }
      return errorFallback(res);
    }).catch(offline));
});

// v3.10.546: "Update now" asks a waiting worker to take
// over before the page reloads; reloading alone left it
// waiting and the same notice came back.
self.addEventListener("message", (e) => {
  if (e.data && e.data.type === "SKIP_WAITING") {
    self.skipWaiting();
  }
});
