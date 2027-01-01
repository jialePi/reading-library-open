"use strict";
(() => {
  const info = document.getElementById("offline-info");
  const panel = document.getElementById("offline-panel");
  const status = document.getElementById("offline-status");
  const version = document.createElement("p");
  status.after(version);
  const install = document.getElementById("app-install");
  const update = document.getElementById("app-check");
  let offer;
  function show(state, label, message) {
    info.dataset.state = state;
    update.textContent = state === "waiting" ? "立即更新" : state === "stale" ? "刷新此页" : "检查更新";
    info.lastElementChild.textContent = label;
    status.textContent = message;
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
    "当前版本的课程、题库和编程练习已保存在这台设备上。应用更新不会删除已保存的记录。");
  const waiting = () => show("waiting", "新版已就绪",
    "请先保存或下载临时草稿。立即更新只刷新当前页面，其他窗口可稍后刷新。");
  const failed = () => show("error", "检查离线状态",
    "离线资料尚未下载完整，请连接阅读器后重试。可先在终端运行 python3 reader.py --prepare-offline，再重启阅读器。");
  async function setup() {
    try {
      const reg = await navigator.serviceWorker.register("/sw.js", {updateViaCache:"none"});
      let controller = navigator.serviceWorker.controller;
      let stale = false;
      let applying = false;
      function refresh() {
        if (applying) return;
        if (stale) show("stale", "新版已启用", "其他窗口已更新。请保存或下载草稿后刷新此页。");
        else if (reg.waiting) waiting();
        else if (reg.active) ready();
      }
      navigator.serviceWorker.addEventListener("message", event => {
        if (event.source === reg.active && typeof event.data?.release === "string")
          version.textContent = "当前课程版本 " + event.data.release.slice(0, 12);
      });
      navigator.serviceWorker.ready.then(current => current.active?.postMessage("course-release"));
      function observe() {
        const worker = reg.installing;
        if (!worker) return;
        worker.addEventListener("statechange", () => {
          if (worker.state === "installed" && navigator.serviceWorker.controller && !stale) waiting();
          else if (worker.state === "activated") refresh();
          else if (worker.state === "redundant" && !reg.active) failed();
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
        update.disabled = true;
        try {
          await reg.update();
          if (reg.installing) status.textContent = "正在下载新版，完成后可立即更新。";
          else if (reg.waiting) waiting();
          else status.textContent = "已是当前版本。";
        } catch { status.textContent = "暂时联系不上阅读器，原有离线资料仍可使用。"; }
        finally { update.disabled = false; }
      };
    } catch {
      failed();
      update.onclick = setup;
    }
  }
  setup();
})();
