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
