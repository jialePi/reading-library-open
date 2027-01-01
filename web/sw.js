"use strict";
// RELEASE and CORE are supplied by the local, versioned reader.
const prefix = "reading-library-course-";
const name = prefix + RELEASE;
const core = new Set(CORE.map(path => new URL(path, self.location).href));
let pack;

self.addEventListener("install", event => {
  // The installer only publishes a complete set. Never replace a live student's page.
  event.waitUntil((async () => {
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
// This runs only after the local server fails to answer. Never cache a query.
function courseSearch(q, docs, plan, index) {
  const term = q.trim().toLowerCase();
  if (!term || !Array.isArray(index)) return [];
  const hits = [], seen = new Set();
  function add(rank, path, title, owner, fragment = "") {
    const key = JSON.stringify([path, fragment]);
    if (!Object.hasOwn(docs, path) || path.startsWith("answers/") || seen.has(key)) return;
    seen.add(key);
    hits.push({rank, path, title, owner, fragment});
  }
  for (const row of plan.rows) {
    const [path, anchor] = row.page.split("#");
    if (row.id.toLowerCase() === term || row.title.toLowerCase().includes(term)) {
      add(0, path, row.id + " · " + row.title, "课程", anchor);
    }
  }
  for (const [path, title, sections] of index) {
    const name = title.toLowerCase();
    if (name.includes(term)) add(name.startsWith(term) ? 1 : 2, path, title, path);
    for (const [text, anchor] of sections) {
      if (text.toLowerCase().includes(term)) add(text.toLowerCase() === term ? 1 : 3, path, text, title + " · " + path, anchor);
    }
  }
  return hits.sort((a,b) => a.rank - b.rank).slice(0, 60);
}

async function fallback(url) {
  const args = url.searchParams;
  if (!pack) pack = (await stored("/offline-pack")).json();
  const {docs, plan, routes, choices, sections} = await pack;
  if (url.pathname === "/api/search") {
    const supported = args.get("scope") === "notes";
    const hits = supported ? courseSearch(args.get("q") || "", docs, plan, sections) : [];
    return Response.json({offline:true, indexed:Array.isArray(sections), supported, hits});
  }
  if (url.pathname === "/api/doc") {
    const path = args.get("path");
    if (Object.hasOwn(docs,path)) return Response.json({path, markdown:docs[path]});
  }
  if (url.pathname === "/api/plan") {
    const goal = args.get("target") || "G1";
    if (goal === "all") return Response.json(plan);
    const via = args.get("via");
    const key = via ? goal + "/" + via : goal;
    if (Object.hasOwn(routes, key)) {
      const rows = routes[key].map(id => plan.rows.find(row => row.id === id));
      return Response.json({...plan, rows, next: rows[0], headings: {}, choices:choices[goal] || []});
    }
  }
  return Response.json({offline:true, error:"本项需要连接本机阅读器。", hits:[]}, {status:503});
}

self.addEventListener("fetch", event => {
  const req = event.request, url = new URL(req.url);
  if (req.method !== "GET") return;
  // Fragments choose a lesson within a cached HTML page, e.g. four-weeks#w1.
  url.hash = "";
  if (core.has(url.href)) {
    event.respondWith(stored(req).then(saved => saved || fetch(req)));
    return;
  }
  if (url.origin !== self.location.origin) return;
  // Only a live reader can confirm which release it serves.
  if (url.pathname === "/api/reader-status") return;
  if (url.pathname.startsWith("/api/")) {
    // Do not persist searches, source indexes, private grades or dynamic URLs.
    event.respondWith(fetch(req).catch(() => fallback(url)));
  } else if (req.mode === "navigate" && url.pathname === "/") {
    event.respondWith(stored("/").then(saved => saved || fetch(req)));
  }
});

self.addEventListener("message", event => {
  if (event.data === "activate-update") event.waitUntil(self.skipWaiting());
  if (event.data === "course-release") event.source?.postMessage({release: RELEASE});
});
