"use strict";
(() => {
  const hosted = Boolean(window.publishedReader);
  const home = new URL("./", location.href);
  const info = document.getElementById("offline-info");
  const panel = document.getElementById("offline-panel");
  const status = document.getElementById("offline-status");
  const version = document.createElement("p");
  const install = document.getElementById("app-install");
  const update = document.getElementById("app-check");
  let offer;
  const pending = document.createElement("p");
  pending.id = "offline-pending";
  pending.hidden = true;
  status.after(version, pending);
  function showRelease(release) {
    pending.hidden = !release;
    pending.textContent = release ? "阅读器提供的版本 " + release.slice(0, 12) : "";
  }
  function reconnect(reason) {
    const local = !hosted && location.protocol === "http:" && ["localhost", "127.0.0.1"].includes(location.hostname);
    if (hosted) {
      show("error", reason, "请联网后重试。已下载的课程和浏览器记录会保留。");
      return;
    }
    show("error", reason, location.origin + "。");
    if (local) {
      const command = document.createElement("code");
      command.textContent = "python reader.py --port " + (location.port || "80");
      status.append("请确认端口可用，在项目目录运行 ", command, " 并保持终端开启。");
    } else status.append("请恢复此地址的阅读器服务。");
    status.append("回到此页点「检查更新」，无需清除站点数据。");
  }
  function show(state, label, message) {
    info.dataset.state = state;
    update.textContent = state === "waiting" ? "立即更新" : state === "stale" ? "刷新此页" : "检查更新";
    status.textContent = label + " · " + message;
  }
  info.onclick = () => { showSidebar(false); panel.showModal(); };
  window.addEventListener("beforeinstallprompt", event => {
    event.preventDefault();
    offer = event;
    install.hidden = false;
  });
  install.onclick = async () => {
    if (!offer) return;
    await offer.prompt();
    offer = null;
    install.hidden = true;
  };
  if (!("serviceWorker" in navigator) || !isSecureContext) {
    show("unavailable", "离线与安装", "浏览器暂不支持离线安装。请在本机地址 localhost、127.0.0.1 或 HTTPS 下打开。");
    update.hidden = true;
    return;
  }
  const ready = () => show("ready", navigator.onLine ? "可离线学习" : "正在离线学习",
    "课程、题库与编程练习已下载。");
  const failed = () => show("error", "检查离线状态",
    "离线资料不完整，请连接阅读器后重试。");
  async function prepare(data) {
    if (data?.reader !== "reading-library" || !data.assets) throw Error("Missing course manifest");
    show("checking", "正在准备离线包", "请保持页面打开。");
    await prepareCourse(home, data.release, data.assets, (done, total) => {
      status.textContent = "已校验 " + done + " / " + total + " 个文件。课程正文较大，请保持页面打开。";
    });
  }
  async function setup() {
    try {
      if (hosted && !navigator.serviceWorker.controller) {
        update.disabled = true;
        try {
          const response = await fetch("./release.json", {cache:"no-store", redirect:"error"});
          if (!response.ok) throw Error("Version unavailable");
          await prepare(await response.json());
        } catch {
          show("error", "离线下载未完成", "请联网后继续下载，已校验的文件会保留。");
          update.textContent = "继续下载";
          update.onclick = setup;
          return;
        } finally {
          update.disabled = false;
        }
      }
      const reg = await navigator.serviceWorker.register("./sw.js", {updateViaCache:"none"});
      let controller = navigator.serviceWorker.controller;
      let stale = false;
      let applying = false;
      let activeRelease;
      function waiting() {
        show("waiting", "新版已就绪", "请先保存或下载临时草稿。立即更新只刷新当前页面，其他窗口可稍后刷新。");
        reg.waiting?.postMessage("course-release");
      }
      function refresh() {
        if (applying) return;
        if (stale) show("stale", "新版已启用", "其他窗口已更新。请保存或下载草稿后刷新此页。");
        else if (reg.waiting) waiting();
        else if (reg.active) ready();
      }
      navigator.serviceWorker.addEventListener("message", event => {
        const release = event.data?.release;
        if (stale || typeof release !== "string") return;
        if (event.source === reg.active) {
          activeRelease = release;
          version.textContent = "当前课程版本 " + release.slice(0, 12) + "（本页离线包）";
        } else if (event.source === reg.waiting) showRelease(release);
      });
      navigator.serviceWorker.ready.then(current => current.active?.postMessage("course-release"));
      function observe() {
        const worker = reg.installing;
        if (!worker) return;
        worker.addEventListener("statechange", () => {
          if (worker.state === "installed" && navigator.serviceWorker.controller && !stale) waiting();
          else if (worker.state === "activated") refresh();
          else if (worker.state === "redundant" && !stale && !reg.waiting) {
            if (!reg.active) failed();
            else show("error", "新版下载未完成", "原有离线资料仍可用。请保持阅读器运行，再点「检查更新」。");
          }
        });
      }
      reg.addEventListener("updatefound", observe);
      window.addEventListener("online", refresh);
      window.addEventListener("offline", refresh);
      navigator.serviceWorker.addEventListener("controllerchange", () => {
        const next = navigator.serviceWorker.controller;
        if (controller && next !== controller) stale = true;
        controller = next;
        refresh();
      });
      observe();
      refresh();
      update.onclick = async () => {
        const worker = reg.waiting;
        if (stale || worker) {
          if (!window.confirm("将刷新当前页面，未保存的作答会丢失。已保存的记录会保留。确定继续？")) return;
          if (stale || worker.state === "activated") return location.reload();
          applying = true;
          update.disabled = true;
          status.textContent = "正在启用新版…";
          // Wait for cache cleanup and clients.claim(), not just controllerchange.
          function finish() {
            worker.removeEventListener("statechange", changed);
            clearTimeout(timer);
            if (worker.state === "activated") return location.reload();
            applying = false;
            update.disabled = false;
            refresh();
            status.textContent = "更新未完成。请保存草稿后重试，或关闭所有阅读器窗口再打开。";
          }
          function changed() {
            if (worker.state === "activated" || worker.state === "redundant") finish();
          }
          const timer = setTimeout(finish, 15000);
          worker.addEventListener("statechange", changed);
          try { worker.postMessage("activate-update"); }
          catch { finish(); }
          return;
        }
        if (reg.installing) {
          status.textContent = "正在下载离线包，请稍候。";
          return;
        }
        update.disabled = true;
        showRelease(null);
        show("checking", "正在检查更新", "正在连接 " + home.href + "…");
        const abort = new AbortController();
        const timer = setTimeout(() => abort.abort(), 20000);
        let connected = false;
        try {
          // A cached page and navigator.onLine say nothing about the local process.
          const response = await fetch(hosted ? "./release.json" : "/api/reader-status", {
            cache: "no-store", redirect: "error", signal: abort.signal
          });
          const data = response.ok ? await response.json().catch(() => null) : null;
          if (stale || reg.waiting) return refresh();
          if (data?.reader !== "reading-library" || typeof data.release !== "string" || !data.release)
            return reconnect("未识别到阅读器");
          connected = true;
          if (data.release === activeRelease && !reg.installing) {
            show("ready", "已连接", "本页离线包与阅读器版本一致。");
            return;
          }
          showRelease(data.release);
          status.textContent = "已连接，正在检查新版离线包…";
          if (hosted && !reg.installing) await prepare(data);
          if (!reg.installing && !reg.waiting) await reg.update();
          if (stale || reg.waiting) refresh();
          else if (reg.installing) status.textContent = "正在下载新版，完成后可立即更新。";
          else show("error", "尚未完成更新", "请保持阅读器运行，再点「检查更新」。");
        } catch {
          if (stale || reg.waiting) refresh();
          else if (hosted && connected) show("error", "新版下载未完成", "已保留当前版本。请联网后再检查更新。");
          else if (connected) show("error", "无法获取新版离线包", "请确认阅读器仍在运行，再点「检查更新」。");
          else reconnect("联系不上阅读器");
        } finally {
          clearTimeout(timer);
          update.disabled = false;
        }
      };
    } catch {
      reconnect("无法启动离线功能");
      update.onclick = setup;
    }
  }
  setup();
})();
