"use strict";

// The fragment is local to the browser. Only built-in identifiers may enter it.
const localPlaces = (() => {
  const prefix = "#study?";
  let registered;
  function pages() {
    if (!registered) {
      registered = courseRequest("/offline-pack").then(r => {
        if (!r.ok) throw Error("课程目录暂不可用");
        return r.json();
      }).then(pack => new Set(Object.keys(pack.docs).filter(path =>
        !path.startsWith("answers/") && !path.includes("\\") && !path.startsWith("/") &&
        !path.split("/").includes("..") && path.endsWith(".md"))))
        .catch(error => { registered = null; throw error; });
    }
    return registered;
  }

  function feedback(text, url) {
    document.getElementById("place-feedback")?.remove();
    const panel = node("div", "place-feedback");
    panel.id = "place-feedback";
    panel.setAttribute("role", "status");
    panel.append(node("span", "", text), action("关闭", () => panel.remove()));
    if (url) {
      const input = node("input");
      input.readOnly = true;
      input.value = url;
      input.setAttribute("aria-label", "手动复制本机定位链接");
      panel.append(input);
    }
    document.body.append(panel);
    if (url) {
      panel.querySelector("input").select();
    } else {
      setTimeout(() => panel.remove(), 6500);
    }
  }

  async function copy(params, note = "") {
    const url = new URL("./", location.href).href + prefix + new URLSearchParams(params);
    const context = (window.publishedReader ? "仅包含课程位置。" : "仅适用于同一地址的本机阅读器。") + note;
    try {
      await navigator.clipboard.writeText(url);
      feedback("已复制。" + context);
    } catch {
      feedback("剪贴板不可用，请手动复制。" + context, url);
    }
  }

  async function lesson(path, heading) {
    try {
      if (!(await pages()).has(path)) return feedback("这篇内容没有可复制的课程位置。");
      if (heading && !heading.matches("h2")) return feedback("请在讲义目录里选择普通小节。");
      return copy(heading ? {doc:path, section:heading.id} : {doc:path});
    } catch {
      feedback("暂时无法核对课程包，请稍后再试。");
    }
  }

  function trace(model, sample, cursor) {
    const preset = model.presets.find(p =>
      p.values.length === sample.length && p.values.every((x,i) => x === sample[i]));
    if (!preset) return copy({trace:model.id}, "自定义输入不会复制，链接仅打开推演入口。");
    return copy({trace:model.id, preset:preset.label, step:String(cursor + 1)});
  }

  async function restore() {
    const fragment = location.hash;
    const args = new URLSearchParams(fragment.slice(prefix.length));
    const matches = (...keys) => args.size === keys.length && keys.every(key => args.has(key));
    const activate = state => history.replaceState({...state, place:true}, "");
    const invalid = text => {
      activate({doc:"README.md"});
      loadDoc("README.md", false, "", false);
      feedback(text);
    };
    if (matches("map")) {
      const id = args.get("map");
      if (!Object.hasOwn(treeData.requires,id)) return invalid("课程节点已失效，请重新选择。");
      activate({tab:"map", selection:"atlas-" + id});
      switchTab("map", false, "atlas-" + id);
      return;
    }
    if (matches("trace") || matches("trace","preset","step")) {
      const model = globalThis.algorithmModels.find(m => m.id === args.get("trace"));
      if (!model) return invalid("这个推演不在当前课程包中。");
      const preset = model.presets.find(p => p.label === args.get("preset"));
      const step = Number(args.get("step"));
      const valid = preset && Number.isSafeInteger(step) && step > 0 &&
        step <= model.run(preset.values).steps.length;
      if (!valid && args.has("step")) feedback("预设已改名或步数越界，已回到推演入口。");
      activate({tab:"algorithms", selection:model.id});
      algorithmStudio.locate(model.id, valid ? preset : model.presets[0], valid ? step - 1 : 0);
      switchTab("algorithms", false, model.id);
      document.querySelector(".alg-seek")?.focus();
      return;
    }
    if (matches("doc") || matches("doc","section")) {
      const path = args.get("doc"), section = args.get("section");
      const token = requestId;
      let catalog;
      try { catalog = await pages(); }
      catch { if (token === requestId) invalid("无法校验讲义位置，请重新打开课程。"); return; }
      if (location.hash !== fragment || token !== requestId) return;
      if (!catalog.has(path)) return invalid("讲义已移除或不在当前课程包中。");
      activate({doc:path, fragment:""});
      await loadDoc(path, false, "", false);
      if (currentPath !== path || currentTab !== "kb" || location.hash !== fragment) return;
      const prose = document.getElementById("prose");
      if (!prose) return;
      const heading = [...prose.querySelectorAll("h2[id]")].find(h =>
        section && h.id === section && !h.closest("details"));
      if (section && !heading) feedback("小节已改名或移除，已打开讲义开头。");
      const target = heading || prose.querySelector("h1") || prose;
      if (heading) {
        currentFragment = section;
        activate({doc:path, fragment:section});
        target.scrollIntoView({block:"start"});
      }
      target.tabIndex = -1;
      target.focus({preventScroll:true});
      return;
    }
    invalid("定位链接无效，请从课程地图重新选择。");
  }
  return {lesson, trace, restore, map: id => copy({map:id}),
    active: () => location.hash.startsWith(prefix) && (!history.state || history.state.place)};
})();
