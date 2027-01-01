"use strict";

// Shared by the local offline worker and the installable static reader.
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

function courseResponse(url, data) {
  const args = url.searchParams;
  const {docs, plan, routes, choices, sections} = data;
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

// Stage verified public assets in the page, outside the service worker's install deadline.
// The worker checks the same version again before claiming any clients.
async function prepareCourse(base, release, assets, report = () => {}) {
  const paths = Object.keys(assets);
  if (!/^[a-z0-9-]+$/.test(release) || !paths.includes("./")) throw Error("Invalid course version");
  const cache = await caches.open("reading-library-app:" + base.pathname + ":" + release);
  let count = 0;
  const tasks = paths.values();
  async function valid(response, expected) {
    if (!response?.ok) return false;
    const hash = await crypto.subtle.digest("SHA-256", await response.arrayBuffer());
    return Array.from(new Uint8Array(hash), b => b.toString(16).padStart(2, "0")).join("") === expected;
  }
  async function download() {
    for (const path of tasks) {
      const url = new URL(path, base);
      if (!url.href.startsWith(base.href) || url.search || url.hash || !/^\.\/[\w@./-]*$/.test(path))
        throw Error("Invalid course path");
      if (!await valid(await cache.match(url), assets[path])) {
        // Reuse normal HTTP cache hits, but refetch a stale file directly from the site.
        const options = {mode:"same-origin", redirect:"error"};
        let response = await fetch(url, options);
        if (!await valid(response.clone(), assets[path])) {
          response = await fetch(url, {...options, cache:"reload", headers:{"X-Reader-Refresh":"1"}});
          if (!await valid(response.clone(), assets[path])) throw Error("Course content mismatch");
        }
        await cache.put(url, response);
      }
      report(++count, paths.length);
    }
  }
  const results = await Promise.allSettled(Array.from({length:4}, download));
  const failed = results.find(result => result.status === "rejected");
  if (failed) throw failed.reason;
}
