"use strict";

// Only these constant resources cross the network. Query text, lesson choices
// and exercise inputs stay on this device even before a worker controls the page.
window.publishedReader = (() => {
  const resources = new Map();
  function read(name) {
    if (!resources.has(name)) {
      const load = fetch("./data/" + name + ".json").then(response => {
        if (!response.ok) throw Error("课程资源暂不可用");
        return response.json();
      }).catch(error => {
        resources.delete(name);
        throw error;
      });
      resources.set(name, load);
    }
    return resources.get(name);
  }

  function search(args, {docs, sections, projects}, plan) {
    const term = (args.get("q") || "").trim().toLowerCase();
    const scope = args.get("scope");
    const hits = scope === "notes" ? courseSearch(term, docs, plan, sections) : [];
    const seen = new Set(hits.map(item => item.path));
    const folders = {books_short:"books/", cases:"知识体系补全/实例课/",
      workshops:"知识体系补全/工程实战/", topics:"topics/", answers:"answers/"};
    for (const [path, text] of Object.entries(docs)) {
      if (!term || hits.length >= 60) break;
      if (seen.has(path)) continue;
      if (scope === "notes") {
        if (path.startsWith("answers/") || /(?:参考解|答案|题解|解析)(?:\/|\.md$)/.test(path)) continue;
      } else if (scope === "projects") {
        if (!projects.includes(path)) continue;
      } else if (!folders[scope] || !path.startsWith(folders[scope])) continue;
      if (!path.toLowerCase().includes(term) && !text.toLowerCase().includes(term)) continue;
      hits.push({path, title:text.match(/^#\s+(.+)$/m)?.[1] || path, owner:path, fragment:""});
    }
    return Response.json({offline:true, supported:true, indexed:true, hits});
  }

  async function request(path, options = {}) {
    const url = new URL(path, location.origin);
    const args = url.searchParams;
    switch (url.pathname) {
      case "/api/tree": return Response.json(await read("tree"));
      case "/api/quiz": return Response.json(await read("quiz"));
      case "/api/catalog": return Response.json(await read("catalog"));
      case "/api/plan": return courseResponse(url, await read("routes"));
      case "/api/doc": return courseResponse(url, await read("library"));
      case "/api/search": return search(args, await read("library"), (await read("routes")).plan);
      case "/offline-pack": {
        const paths = Object.keys((await read("library")).docs);
        return Response.json({docs:Object.fromEntries(paths.map(key => [key, true]))});
      }
      case "/api/example": {
        const {links, files} = await read("samples");
        const source = args.get("source"), key = args.get("path");
        if (!options.signal?.aborted && Object.hasOwn(links, source) && links[source].includes(key))
          return Response.json({path:key, text:files[key]});
        break;
      }
    }
    return Response.json({error:"此功能需要本机版。"}, {status:404});
  }
  return {request};
})();
