"use strict";
// RELEASE and CORE are supplied by the local, versioned reader.
importScripts("./course-data.js");
const scope = new URL(self.registration.scope);
const prefix = HOSTED ? "reading-library-app:" + scope.pathname + ":" : "reading-library-course-";
const name = prefix + RELEASE;
const core = new Set(CORE.map(path => new URL(path, self.location).href));
let pack;

self.addEventListener("install", event => {
  // The installer only publishes a complete set. Never replace a live student's page.
  event.waitUntil((async () => {
    if (HOSTED) return prepareCourse(scope, RELEASE, ASSETS);
    const cache = await caches.open(name);
    try {
      await cache.addAll(CORE.map(path => new Request(path, {cache:"reload", credentials:"same-origin"})));
    } catch (error) {
      await caches.delete(name);
      throw error;
    }
  })());
});
self.addEventListener("activate", event => {
  event.waitUntil((async () => {
    for (const key of await caches.keys()) {
      if (key.startsWith(prefix) && key !== name) await caches.delete(key);
    }
    await self.clients.claim();
  })());
});

async function stored(request) {
  return (await caches.open(name)).match(request);
}
async function fallback(url) {
  if (!pack) pack = (await stored("/offline-pack")).json();
  return courseResponse(url, await pack);
}

self.addEventListener("fetch", event => {
  const req = event.request, url = new URL(req.url);
  if (req.method !== "GET" || (HOSTED && req.headers.has("X-Reader-Refresh"))) return;
  // Fragments choose a lesson within a cached HTML page, e.g. four-weeks#w1.
  url.hash = "";
  if (core.has(url.href)) {
    event.respondWith(stored(req).then(saved => saved || fetch(req)));
    return;
  }
  if (url.origin !== self.location.origin) return;
  // Only a live reader can confirm which release it serves.
  if (url.pathname === "/api/reader-status") return;
  if (!HOSTED && url.pathname.startsWith("/api/")) {
    // Do not persist searches, source indexes, private grades or dynamic URLs.
    event.respondWith(fetch(req).catch(() => fallback(url)));
  } else if (req.mode === "navigate" && (url.pathname === scope.pathname || url.pathname === scope.pathname + "index.html")) {
    event.respondWith(stored(scope.href).then(saved => saved || fetch(req)));
  }
});

self.addEventListener("message", event => {
  if (event.data === "activate-update") event.waitUntil(self.skipWaiting());
  if (event.data === "course-release") event.source?.postMessage({release: RELEASE});
});
