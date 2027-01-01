"use strict";

// Only a public module code and a problem number go to the loopback server.
const variants = (() => {
  const dialog = document.getElementById("variant");
  const find = id => document.getElementById("variant-" + id);
  const seed = find("seed"), status = find("status"), feedback = find("feedback");
  const form = find("form"), response = form.querySelector("input");
  let current, exercise, request = 0;

  async function get(number) {
    const id = ++request;
    exercise = null;
    find("question").hidden = true;
    dialog.scrollTop = 0;
    if (!/^[1-9][0-9]{0,3}$/.test(number)) {
      status.textContent = "请输入 1 到 9999 的整数，去掉前导零。";
      seed.focus();
      return;
    }
    seed.value = number;
    if (window.publishedReader) {
      status.textContent = "按题号生成变式需要本机版。关闭后仍可完成本页原题。";
      return;
    }
    status.textContent = "正在准备变式…";
    try {
      const params = new URLSearchParams({module: current, seed: number});
      const res = await courseRequest("/api/variant?" + params);
      const data = await res.json();
      if (id !== request || !dialog.open) return;
      if (data.error) throw new Error(data.error);
      const title = treeData.drills[current]["k" + data.group].title;
      status.textContent = current + " 第 " + data.group + " 组 · " + title + " · 变式 " + number;
      find("prompt").textContent = data.prompt;
      find("hint").textContent = data.hint;
      find("answer").textContent = "参考值　" + data.answer;
      find("solution").textContent = data.explanation;
      feedback.textContent = "";
      response.value = "";
      for (const fold of dialog.querySelectorAll("details")) fold.open = false;
      exercise = data;
      find("question").hidden = false;
    } catch {
      if (id === request) status.textContent = "变式加载失败。请检查本地阅读器，再按题号重试。";
    }
  }

  function open(code) {
    current = code;
    if (!dialog.open) dialog.showModal();
    get(String(1 + Math.floor(Math.random() * 9999)));
  }

  find("picker").onsubmit = event => {
    event.preventDefault();
    get(seed.value.trim());
  };
  find("next").onclick = () => {
    const n = seed.value.trim();
    get(/^[1-9][0-9]{0,3}$/.test(n) ? String(1 + Number(n) % 9999) : n);
  };
  form.onsubmit = event => {
    event.preventDefault();
    if (!exercise) return;
    const value = response.value.trim();
    feedback.textContent = !value ? "先填入你的结果。"
      : value === exercise.answer ? "与参考值一致。试着解释最容易弄错的一步，再核对推导。"
      : "与参考写法不同。先检查格式与单位，或只看第一条提示。";
  };
  response.oninput = () => { feedback.textContent = ""; };
  find("lesson").onclick = () => {
    if (!exercise) return;
    dialog.close();
    drills.open(current, "k" + exercise.group);
  };
  dialog.addEventListener("close", () => {
    request++;
    response.value = "";
    exercise = null;
  });
  return {open};
})();
