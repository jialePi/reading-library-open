"use strict";

// A single record schema for the reader's opt-in stores. No server endpoints, cookies,
// browsing history, terminal log or free-form evidence enter the exchange.
(() => {
  const keys = {
    bookmark: "reading-library/section/v1", retry: "reading-library/retry/v1",
    drill: "reading-library.drills.v1", review: "reading-library.review.v1",
    draft: "reading-library.lab.v1", vault: "reading-library.progress.v2",
    insights: "reading-library.insights.v1",
    split: "reading-library.split.v1", goal: "reading-library.goal.v1",
  };
  const labels = {bookmark: "书签", retry: "错题", drill: "精练自评", review: "复习与复测", draft: "编程草稿"};
  const states = {retry: "需要重做", helped: "借助提示", solo: "独立完成", missed: "复测失手"};
  const types = Object.keys(labels);
  const maxBytes = 2 * 1024 * 1024;
  const encoder = new TextEncoder();
  const validDate = day => typeof day === "string" && /^\d{4}-\d\d-\d\d$/.test(day) &&
    Number.isFinite(Date.parse(day)) && new Date(day).toISOString().slice(0, 10) === day;
  const drillID = /^M(?:0[1-9]|[12]\d|30)\.k[1-4]$/;
  const quizID = /^M(?:0[1-9]|[12]\d|30)-[1-3]$/;
  const labID = /^(?:W1(?:\.peak)?|W2(?:\.counts)?|W3(?:\.max)?|W4(?:\.batch)?|G1(?:\.peaks)?|G3(?:\.fast)?|M26(?:\.pd)?|P1\.c|P3\.(?:cpp|rs))$/;
  function requireValue(ok, message = "无法识别进度格式。请检查文件版本、题号与日期。") {
    if (!ok) throw new Error(message);
  }
  function parse(text) {
    requireValue(typeof text === "string" && encoder.encode(text).length <= maxBytes, "进度文件须小于 2 MB。");
    try { return JSON.parse(text); }
    catch { throw new Error("无法读取 JSON 文件，请选择完整的进度副本。"); }
  }

  function clean(kind, id, value) {
    requireValue(typeof id === "string" && types.includes(kind) && value);
    if (kind === "bookmark") {
      requireValue(id === "section" && typeof value.path === "string" && value.path.length <= 640 &&
        /^[^/\\:?#\x00-\x1f][^\\:?#\x00-\x1f]*\.md$/.test(value.path) &&
        value.path.split("/").every(part => part && part !== "." && part !== "..") &&
        typeof value.title === "string" && value.title.length <= 1024 &&
        typeof value.fragment === "string" && value.fragment.length <= 1024);
      return {path: value.path, title: value.title, fragment: value.fragment};
    }
    if (kind === "retry") {
      requireValue(quizID.test(id) && value === true);
      return true;
    }
    if (kind === "draft") {
      requireValue(/^(?:W[1-4]|G[13]|M26|DATA|P1C|P3CPP|P3RS)$/.test(id) && typeof value.code === "string" && value.code.length <= 12000 &&
        typeof value.input === "string" && value.input.length <= 512);
      return {code: value.code, input: value.input};
    }
    const {state, day, help, due, stage} = value;
    requireValue(typeof state === "string" && Object.hasOwn(states, state) && validDate(day));
    if (kind === "drill") {
      requireValue(drillID.test(id) && state !== "missed");
      return {state, day};
    }
    requireValue((drillID.test(id) || quizID.test(id) || labID.test(id)) &&
      (help === "" || validDate(help)) && (stage === 4 ? due === "" : validDate(due)) &&
      Number.isInteger(stage) && stage >= 0 && stage <= 4);
    const record = {state, day, help, due, stage};
    if (value.cause !== undefined && reviewMistakes.valid(id, value.cause)) record.cause = value.cause;
    return record;
  }

  function legacy(data, kind) {
    if (!kind) {
      if (Array.isArray(data)) kind = "retry";
      else if (data?.path) kind = "bookmark";
      else kind = Object.values(data?.items || {}).some(v => v?.stage !== undefined) ? "review" : "drill";
    }
    if (kind === "bookmark") return [{kind, id: "section", value: clean(kind, "section", data)}];
    if (kind === "retry") {
      requireValue(Array.isArray(data));
      return [...new Set(data)].map(id => ({kind, id, value: clean(kind, id, true)}));
    }
    requireValue(data?.version === 1 && data.items && typeof data.items === "object" && !Array.isArray(data.items));
    return Object.entries(data.items).map(([id, v]) => ({kind, id, value: clean(kind, id, v)}));
  }

  // First value for a key is active. Other distinct values are preserved verbatim
  // and may be selected later. A device clock can never decide which answer to lose.
  function group(records) {
    const groups = new Map();
    for (const {kind, id, value} of records) {
      const record = {kind, id, value: clean(kind, id, value)};
      const key = kind + ":" + id;
      if (!groups.has(key)) groups.set(key, new Map());
      groups.get(key).set(JSON.stringify(record.value), record);
    }
    return [...groups.values()].map(v => [...v.values()]);
  }

  const header = "reading-library/progress/v2";
  function encode(buffer) {
    const bytes = new Uint8Array(buffer);
    let raw = "";
    for (let i = 0; i < bytes.length; i += 8192)
      raw += String.fromCharCode(...bytes.subarray(i, i + 8192));
    return btoa(raw);
  }
  const decode = data => Uint8Array.from(atob(data), c => c.charCodeAt(0));
  async function keyFor({user, password}, salt) {
    const source = await crypto.subtle.importKey("raw", encoder.encode(JSON.stringify([user, password])),
      "PBKDF2", false, ["deriveKey"]);
    return crypto.subtle.deriveKey({name: "PBKDF2", salt, iterations: 600000, hash: "SHA-256"}, source,
      {name: "AES-GCM", length: 256}, false, ["encrypt", "decrypt"]);
  }
  const params = iv => ({name: "AES-GCM", iv, additionalData: encoder.encode(header)});
  async function seal(credentials, content) {
    const salt = crypto.getRandomValues(new Uint8Array(16));
    const iv = crypto.getRandomValues(new Uint8Array(12));
    const bytes = encoder.encode(JSON.stringify(content));
    const ciphertext = await crypto.subtle.encrypt(params(iv), await keyFor(credentials, salt), bytes);
    const json = JSON.stringify({format: header, salt: encode(salt), iv: encode(iv), data: encode(ciphertext)});
    requireValue(json.length <= maxBytes, "合并结果过大，请保留来源文件，分批处理。");
    return json;
  }
  async function unseal(credentials, file, scope) {
    try {
      const salt = decode(file.salt), iv = decode(file.iv);
      requireValue(file.format === header && iv.length === 12 && salt.length === 16);
      const key = await keyFor(credentials, salt);
      const plain = await crypto.subtle.decrypt(params(iv), key, decode(file.data));
      const body = parse(new TextDecoder().decode(plain));
      requireValue(body.scope === scope && Array.isArray(body.records) && /^[a-f0-9-]{36}$/.test(body.device));
      return body;
    } catch {
      throw new Error("无法解锁" + (scope === "local" ? "本机档案" : "同步副本") + "。请核对档案名、口令和文件完整性。");
    }
  }

  // Only read the explicitly chosen directory. Each device writes its own revision.
  // Unique names also survive two disconnected clients writing before a drive sync.
  const revision = /^rl-([0-9a-f-]{36})-(\d{13})-[0-9a-f-]{36}\.rlp\.json$/;
  async function snapshots(directory, own) {
    const latest = new Map();
    for await (const [name, handle] of directory.entries()) {
      const match = revision.exec(name);
      if (!match || handle.kind !== "file" || match[1] === own) continue;
      const previous = latest.get(match[1]);
      if (!previous || previous.time < match[2]) latest.set(match[1], {time: match[2], handle});
    }
    requireValue(latest.size <= 16, "这里有太多设备，请单独选择要合入的文件。");
    const files = [];
    for (const {handle} of latest.values()) {
      const file = await handle.getFile();
      requireValue(file.size <= maxBytes, "同步文件过大。");
      files.push(await file.text());
    }
    return files;
  }

  async function writeSnapshot(directory, filename, encrypted) {
    const file = await directory.getFileHandle(filename, {create: true});
    let writer;
    try {
      writer = await file.createWritable();
      await writer.write(encrypted);
      await writer.close();
    } catch (error) {
      try { await writer?.abort(); } catch { /* Already closed or errored. */ }
      // create:true publishes an empty entry even before createWritable succeeds.
      // It would mask this device's last good revision on the other computers.
      try {
        const current = await directory.getFileHandle(filename);
        if (await file.isSameEntry(current) && (await current.getFile()).size === 0) {
          await directory.removeEntry(filename);
        }
      } catch {
        throw new Error("同步写入失败。请检查目录中的空文件，或手选上次的完整副本。");
      }
      throw error;
    }
  }

  function localRecords(store, drafts) {
    const saved = {};
    const records = [];
    for (const kind of types) {
      if (!drafts && kind === "draft") continue;
      saved[kind] = store.getItem(keys[kind]);
      if (saved[kind] !== null) records.push(...legacy(parse(saved[kind]), kind));
    }
    saved.vault = store.getItem(keys.vault);
    return {saved, records};
  }

  // Before handing a shared browser to someone else, remove the active legacy
  // keys. Only authenticated, encrypted snapshots remain. Never import over
  // an active account, even if the user knows both passwords.
  const lockerKey = "reading-library.locked.v2";
  function lockers(raw) {
    const list = raw === null ? [] : JSON.parse(raw);
    requireValue(Array.isArray(list) && list.length <= 8 &&
      list.every(item => typeof item === "string" && item.length <= maxBytes), "本机档案列表损坏。");
    return list;
  }
  async function findLocker(list, credentials) {
    for (const item of list) {
      try { return {item, body: await unseal(credentials, parse(item), "locked")}; }
      catch { /* Another user. Reveal no name or score. */ }
    }
    return null;
  }
  function checkCredentials(credentials) {
    requireValue(globalThis.crypto?.subtle, "加密需要本机地址或 HTTPS 和支持 Web Crypto 的浏览器。");
    requireValue(credentials.user.trim() && credentials.user.length <= 48 && credentials.password.length >= 10,
      "请填写档案名，并使用至少 10 个字符的口令。");
  }
  function checkUnchanged(store, saved, before) {
    requireValue(store.getItem(lockerKey) === before && Object.entries(saved).every(([kind, value]) =>
      store.getItem(keys[kind]) === value), "本机记录有变化，请重新预览，避免覆盖刚保存的内容。");
  }
  async function switchProfile(store, credentials, leaving) {
    checkCredentials(credentials);
    const {saved} = localRecords(store, true);
    // Private daily totals travel with a locked local profile, never with exports.
    saved.insights = store.getItem(keys.insights);
    saved.split = store.getItem(keys.split);
    saved.goal = store.getItem(keys.goal);
    const before = store.getItem(lockerKey);
    const list = lockers(before);
    if (leaving) {
      requireValue(Object.values(saved).some(v => v !== null), "这个浏览器还没有已保存的记录。");
      requireValue(list.length < 8, "请先解锁已有档案并备份，或换用独立的浏览器个人资料。");
      requireValue(!await findLocker(list, credentials), "此档案已退出，请使用不同的档案名和口令。");
      if (saved.vault) await unseal(credentials, parse(saved.vault), "local");
      const initial = {...saved};
      const device = crypto.randomUUID();
      if (!saved.vault) saved.vault = await seal(credentials, {scope: "local", device, records: []});
      const box = await seal(credentials, {scope: "locked", device, records: [], saved});
      checkUnchanged(store, initial, before);
      // Allocate the encrypted copy first. A quota exception cannot lose the originals.
      store.setItem(lockerKey, JSON.stringify([...list, box]));
      for (const key of Object.values(keys)) store.removeItem(key);
      return;
    }
    requireValue(Object.values(saved).every(v => v === null), "请先加密退出当前档案，不会覆盖本机记录。");
    const match = await findLocker(list, credentials);
    requireValue(match, "无法解锁本机档案。请核对档案名和口令。");
    checkUnchanged(store, saved, before);
    try {
      for (const [kind, key] of Object.entries(keys)) {
        const text = match.body.saved[kind];
        if (typeof text === "string") store.setItem(key, text);
      }
      const rest = list.filter(item => item !== match.item);
      if (rest.length) store.setItem(lockerKey, JSON.stringify(rest));
      else store.removeItem(lockerKey);
    } catch {
      for (const key of Object.values(keys)) store.removeItem(key);
      throw new Error("本机存储空间不足，原档案仍在。");
    }
  }

  const uuidRe = /^[0-9a-f-]{36}$/;

  function cleanCausal(raw) {
    const clock = {};
    const dots = {};
    if (!raw || typeof raw !== "object" || Array.isArray(raw)) return {clock, dots};
    if (raw.clock && typeof raw.clock === "object" && !Array.isArray(raw.clock)) {
      for (const [dev, seq] of Object.entries(raw.clock)) {
        if (uuidRe.test(dev) && Number.isSafeInteger(seq) && seq >= 0) clock[dev] = seq;
      }
    }
    if (raw.dots && typeof raw.dots === "object" && !Array.isArray(raw.dots)) {
      for (const [key, list] of Object.entries(raw.dots)) {
        if (!Array.isArray(list)) continue;
        const cleaned = [];
        for (const dot of list) {
          if (dot && typeof dot === "object" && uuidRe.test(dot.d) &&
              Number.isSafeInteger(dot.s) && dot.s >= 0 && typeof dot.v === "string") {
            cleaned.push({d: dot.d, s: dot.s, v: dot.v});
          }
        }
        if (cleaned.length) dots[key] = cleaned;
      }
    }
    return {clock, dots};
  }

  function serializeCausal(causal) {
    const sortedClock = Object.keys(causal.clock).sort().map(k => [k, causal.clock[k]]);
    const sortedDots = Object.keys(causal.dots).sort().map(k => [
      k,
      causal.dots[k].map(x => [x.d, x.s, x.v]).sort((a, b) =>
        a[0] !== b[0] ? (a[0] < b[0] ? -1 : 1) : a[1] !== b[1] ? a[1] - b[1] : (a[2] < b[2] ? -1 : a[2] > b[2] ? 1 : 0)
      ),
    ]);
    return JSON.stringify([sortedClock, sortedDots]);
  }

  function advanceLocalCausal(baseCausal, ownDevice, activeRecords) {
    const clock = {...baseCausal.clock};
    const dots = {};
    for (const [k, list] of Object.entries(baseCausal.dots)) dots[k] = list.map(x => ({...x}));
    for (const {kind, id, value} of activeRecords) {
      const key = kind + ":" + id;
      const valStr = JSON.stringify(value);
      const cur = dots[key] || [];
      if (cur.length === 1 && cur[0].v === valStr) continue;
      const nextSeq = (clock[ownDevice] || 0) + 1;
      clock[ownDevice] = nextSeq;
      dots[key] = [{d: ownDevice, s: nextSeq, v: valStr}];
    }
    return {clock, dots};
  }

  function mergeCausal(localCausal, peerCausals) {
    const allSources = [localCausal, ...peerCausals.map(p => p.causal)];
    const mergedClock = {};
    const allKeys = new Set();
    for (const src of allSources) {
      for (const [d, s] of Object.entries(src.clock)) {
        mergedClock[d] = Math.max(mergedClock[d] || 0, s);
      }
      for (const k of Object.keys(src.dots)) allKeys.add(k);
    }
    const mergedDots = {};
    for (const key of allKeys) {
      const kept = new Map();
      for (let i = 0; i < allSources.length; i++) {
        for (const dot of (allSources[i].dots[key] || [])) {
          let obsolete = false;
          if (dot.s > 0) {
            for (let j = 0; j < allSources.length; j++) {
              if (j === i) continue;
              const other = allSources[j];
              if ((other.clock[dot.d] || 0) >= dot.s &&
                  !(other.dots[key] || []).some(od => od.d === dot.d && od.s === dot.s)) {
                obsolete = true;
                break;
              }
            }
          }
          if (!obsolete) kept.set(dot.d + ":" + dot.s + ":" + dot.v, {d: dot.d, s: dot.s, v: dot.v});
        }
      }
      if (kept.size) {
        mergedDots[key] = [...kept.values()].sort((a, b) =>
          a.d !== b.d ? (a.d < b.d ? -1 : 1) : a.s !== b.s ? a.s - b.s : (a.v < b.v ? -1 : a.v > b.v ? 1 : 0)
        );
      }
    }
    return {clock: mergedClock, dots: mergedDots};
  }

  function altMapFrom(rows) {
    const map = new Map();
    for (const row of rows) {
      const k = row.kind + ":" + row.id;
      if (!map.has(k)) map.set(k, new Set());
      map.get(k).add(JSON.stringify(row.value));
    }
    return map;
  }

  function serializeAltMap(map) {
    return JSON.stringify([...map.entries()].sort((a, b) => a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0)
      .map(([k, set]) => [k, [...set].sort()]));
  }

  async function prepare(store, credentials, {files = [], drafts = false, directory, requireEncrypted = false, causalMode = false} = {}) {
    checkCredentials(credentials);
    const before = store.getItem(lockerKey);
    const {saved, records} = localRecords(store, drafts);
    if (!saved.vault && before) {
      requireValue(!await findLocker(lockers(before), credentials), "此档案已退出，请先解锁本机档案。");
    }
    const vault = saved.vault ? await unseal(credentials, parse(saved.vault), "local")
      : {device: crypto.randomUUID(), records: []};
    const baseCausal = cleanCausal(vault.causal);
    const localCausal = advanceLocalCausal(baseCausal, vault.device, records);
    const include = record => drafts || record.kind !== "draft";
    const separate = vault.records.filter(item => !include(item));
    // A bookmark cleared by its own screen must not be resurrected by a hidden copy.
    const activeIds = new Set(records.map(item => item.kind + ":" + item.id));
    const retained = vault.records.filter(item => include(item) && activeIds.has(item.kind + ":" + item.id));
    const localAlts = altMapFrom(retained);
    const localActiveMap = new Map(records.map(item => [item.kind + ":" + item.id, JSON.stringify(item.value)]));
    const existing = group([...records, ...retained]);
    const existingMap = new Map(existing.map(g => [
      g[0].kind + ":" + g[0].id,
      new Set(g.map(row => JSON.stringify(row.value))),
    ]));
    const inputs = directory ? await snapshots(directory, vault.device) : files;
    let skipped = 0;
    const incoming = [];
    const peerCausals = [];
    const peerAlts = new Map();
    for (const text of inputs) {
      const file = parse(text);
      const isEncrypted = Boolean(file?.format || directory || requireEncrypted);
      const body = isEncrypted ? await unseal(credentials, file, "transfer") : null;
      const entries = body ? body.records : legacy(file);
      const seenInPeer = new Set();
      const filteredPeer = [];
      for (const entry of entries) {
        if (include(entry)) {
          incoming.push(entry);
          filteredPeer.push(entry);
          const ek = entry.kind + ":" + entry.id;
          if (seenInPeer.has(ek)) {
            if (!peerAlts.has(ek)) peerAlts.set(ek, new Set());
            peerAlts.get(ek).add(JSON.stringify(entry.value));
          } else {
            seenInPeer.add(ek);
          }
        } else {
          skipped++;
        }
      }
      if (body) {
        if (body.causal && typeof body.causal === "object") {
          const pc = cleanCausal(body.causal);
          if (!drafts) {
            for (const dk of Object.keys(pc.dots)) {
              if (dk.startsWith("draft:")) delete pc.dots[dk];
            }
          }
          peerCausals.push({device: body.device, causal: pc});
        } else if (causalMode) {
          const fallbackDots = {};
          const peerSeen = new Set();
          for (const entry of filteredPeer) {
            const ek = entry.kind + ":" + entry.id;
            if (peerSeen.has(ek)) continue;
            peerSeen.add(ek);
            fallbackDots[ek] = [{d: body.device, s: 0, v: JSON.stringify(entry.value)}];
          }
          peerCausals.push({device: body.device, causal: {clock: {}, dots: fallbackDots}});
        }
      }
    }
    const mergedCausal = mergeCausal(localCausal, peerCausals);
    const rawGroups = group([...existing.flat(), ...incoming]);
    let groups;
    let conflicts;
    let newConflicts;
    let localDirty = false;
    if (!causalMode) {
      groups = rawGroups;
      conflicts = groups.filter(g => g.length > 1);
      newConflicts = conflicts.filter(g => {
        const prev = existingMap.get(g[0].kind + ":" + g[0].id);
        return g.some(row => !prev || !prev.has(JSON.stringify(row.value)));
      });
    } else {
      groups = [];
      newConflicts = [];
      for (const g of rawGroups) {
        const key = g[0].kind + ":" + g[0].id;
        const surv = mergedCausal.dots[key] || [];
        const frontier = [...new Set(surv.map(dot => dot.v))];
        const byVal = new Map(g.map(row => [JSON.stringify(row.value), row]));
        const retainedSet = new Set([
          ...(localAlts.get(key) || []),
          ...(peerAlts.get(key) || []),
        ]);
        if (frontier.length === 1 && byVal.has(frontier[0])) {
          const winVal = frontier[0];
          const ordered = [byVal.get(winVal)];
          for (const [valStr, row] of byVal.entries()) {
            if (valStr !== winVal && retainedSet.has(valStr)) ordered.push(row);
          }
          groups.push(ordered);
        } else if (frontier.length > 1) {
          const localVal = localActiveMap.get(key);
          const ordered = [];
          const added = new Set();
          if (localVal && frontier.includes(localVal) && byVal.has(localVal)) {
            ordered.push(byVal.get(localVal));
            added.add(localVal);
          }
          for (const fv of frontier) {
            if (!added.has(fv) && byVal.has(fv)) {
              ordered.push(byVal.get(fv));
              added.add(fv);
            }
          }
          for (const [valStr, row] of byVal.entries()) {
            if (!added.has(valStr) && retainedSet.has(valStr)) {
              ordered.push(row);
              added.add(valStr);
            }
          }
          groups.push(ordered);
          newConflicts.push(ordered);
        } else {
          groups.push(g);
        }
      }
      conflicts = groups.filter(g => g.length > 1);
      const activeChanged = groups.length !== localActiveMap.size ||
        groups.some(g => localActiveMap.get(g[0].kind + ":" + g[0].id) !== JSON.stringify(g[0].value));
      const newAlts = altMapFrom(groups.flatMap(g => g.slice(1)));
      const altsChanged = serializeAltMap(newAlts) !== serializeAltMap(localAlts);
      const causalChanged = serializeCausal(mergedCausal) !== serializeCausal(baseCausal);
      localDirty = (groups.length - existing.length > 0) || !saved.vault || activeChanged || altsChanged || causalChanged;
    }
    const additions = groups.length - existing.length;
    const unchanged = () => checkUnchanged(store, saved, before);
    const finalizeCausal = () => advanceLocalCausal(mergedCausal, vault.device, groups.map(g => g[0]));

    async function apply(transfer = true) {
      const updates = {};
      const active = groups.map(g => g[0]);
      const finalCausal = advanceLocalCausal(mergedCausal, vault.device, active);
      for (const kind of types) {
        const rows = active.filter(row => row.kind === kind);
        if (!rows.length) continue;
        const items = Object.fromEntries(rows.map(row => [row.id, row.value]));
        updates[kind] = JSON.stringify(kind === "retry" ? Object.keys(items) :
          kind === "bookmark" ? rows[0].value : {version: 1, items});
      }
      const alternatives = [...separate, ...groups.flatMap(g => g.slice(1))];
      const encrypted = transfer ? await seal(credentials,
        {scope: "transfer", device: vault.device, records: groups.flat(), causal: finalCausal}) : null;
      updates.vault = await seal(credentials, {
        scope: "local", device: vault.device, records: alternatives, causal: finalCausal,
      });
      unchanged();
      const filename = "rl-" + vault.device + "-" + Date.now() + "-" + crypto.randomUUID() + ".rlp.json";
      if (directory && transfer) {
        await writeSnapshot(directory, filename, encrypted);
        unchanged();
      }
      const written = [];
      try {
        for (const [kind, value] of Object.entries(updates)) {
          if (saved[kind] === value) continue;
          store.setItem(keys[kind], value);
          written.push(kind);
        }
      } catch {
        for (const kind of written.reverse()) {
          if (saved[kind] === null) store.removeItem(keys[kind]);
          else store.setItem(keys[kind], saved[kind]);
        }
        throw new Error("浏览器存储不足，未能保存。请保留原文件。");
      }
      return {encrypted, filename, changed: written.map(kind => keys[kind]), causal: finalCausal};
    }
    return {
      apply, groups, conflicts, newConflicts, additions, skipped,
      sources: inputs.length, device: vault.device, localDirty,
      getCausal: () => mergedCausal, finalizeCausal,
    };
  }

  const relaySalt = "reading-library/sync-channel/v2";
  const toHex = buffer => Array.from(new Uint8Array(buffer), b => b.toString(16).padStart(2, "0")).join("");

  async function deriveRelayAuth(credentials) {
    checkCredentials(credentials);
    const normalized = {user: credentials.user.trim(), password: credentials.password};
    const source = await crypto.subtle.importKey(
      "raw",
      encoder.encode(JSON.stringify([normalized.user, normalized.password])),
      "PBKDF2",
      false,
      ["deriveBits"]
    );
    const bits = await crypto.subtle.deriveBits(
      {name: "PBKDF2", salt: encoder.encode(relaySalt), iterations: 600000, hash: "SHA-256"},
      source,
      512
    );
    const bytes = new Uint8Array(bits);
    return {channelId: toHex(bytes.subarray(0, 32)), authToken: toHex(bytes.subarray(32, 64))};
  }

  async function canonicalDigest(groups) {
    const normalized = groups
      .map(rows => {
        const key = rows[0].kind + ":" + rows[0].id;
        const active = JSON.stringify(rows[0].value);
        const rest = rows.slice(1).map(r => JSON.stringify(r.value)).sort();
        return [key, active, rest];
      })
      .sort((a, b) => a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0);
    return toHex(await crypto.subtle.digest("SHA-256", encoder.encode(JSON.stringify(normalized))));
  }

  async function idempotencyKeyFor(authToken, digest) {
    const key = await crypto.subtle.importKey(
      "raw",
      encoder.encode(authToken),
      {name: "HMAC", hash: "SHA-256"},
      false,
      ["sign"]
    );
    return toHex(await crypto.subtle.sign("HMAC", key, encoder.encode("rl-dedup:" + digest)));
  }

  function isLocalOrPrivateHost(hostname) {
    const host = hostname.toLowerCase();
    if (host === "127.0.0.1" || host === "localhost" || host === "::1" || host === "[::1]" || host.endsWith(".local")) {
      return true;
    }
    const m = /^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$/.exec(host);
    if (!m) return false;
    const nums = m.slice(1).map(Number);
    if (nums.some(n => n > 255)) return false;
    return nums[0] === 10 || (nums[0] === 192 && nums[1] === 168) ||
      (nums[0] === 172 && nums[1] >= 16 && nums[1] <= 31);
  }

  function validateRelayUrl(raw) {
    let url;
    try { url = new URL(String(raw || "").trim()); }
    catch { throw new Error("请输入合法的加密中继地址，例如 http://127.0.0.1:8767。"); }
    requireValue(!url.username && !url.password && !url.search && !url.hash,
      "中继地址不能包含账号、口令、查询参数或片段。");
    requireValue(url.protocol === "https:" || url.protocol === "http:",
      "中继地址必须使用 HTTPS 或本机/局域网 HTTP。");
    if (url.protocol === "http:") {
      requireValue(isLocalOrPrivateHost(url.hostname),
        "远端中继请使用 HTTPS 地址（仅本机或局域网允许 HTTP）。");
    }
    const path = url.pathname.replace(/\/+$/, "");
    return url.origin + path;
  }

  function createDirectoryTransport(directory) {
    return {
      kind: "directory",
      label: "同步文件夹",
      async pull(ownDevice, lastEtag = "") {
        const latest = new Map();
        for await (const [name, handle] of directory.entries()) {
          const match = revision.exec(name);
          if (!match || handle.kind !== "file" || match[1] === ownDevice) continue;
          const previous = latest.get(match[1]);
          if (!previous || previous.time < match[2]) latest.set(match[1], {name, time: match[2], handle});
        }
        requireValue(latest.size <= 16, "这里有太多设备，请单独选择要合入的文件。");
        const ordered = [...latest.entries()].sort((a, b) => a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0);
        const files = [];
        const sig = [];
        for (const [dev, info] of ordered) {
          const file = await info.handle.getFile();
          requireValue(file.size <= maxBytes, "同步文件过大。");
          sig.push(dev + ":" + info.name + ":" + file.size);
          files.push({file, dev});
        }
        const etag = sig.join("|");
        if (lastEtag && etag === lastEtag) return {notModified: true, files: [], etag};
        const texts = [];
        for (const {file} of files) texts.push(await file.text());
        return {notModified: false, files: texts, etag};
      },
      async push({filename, encrypted}) {
        await writeSnapshot(directory, filename, encrypted);
        return {deduplicated: false, filename};
      },
    };
  }

  function createRelayTransport({baseUrl, channelId, authToken, fetchImpl = globalThis.fetch}) {
    const cleanBase = validateRelayUrl(baseUrl);
    requireValue(typeof fetchImpl === "function", "当前环境不支持 fetch 请求。");
    return {
      kind: "relay",
      label: "加密中继",
      async health() {
        const res = await fetchImpl(cleanBase + "/api/v1/health", {method: "GET", cache: "no-store"});
        if (!res.ok) throw new Error("无法连接加密中继（HTTP " + res.status + "）。");
        const data = await res.json();
        requireValue(data?.ok && data.format === header, "加密中继版本不兼容。");
        return data;
      },
      async pull(ownDevice, etag = "") {
        const query = ownDevice ? "?exclude=" + encodeURIComponent(ownDevice) : "";
        const headers = {"X-Sync-Token": authToken};
        if (etag) headers["If-None-Match"] = etag;
        const res = await fetchImpl(cleanBase + "/api/v1/channels/" + channelId + "/peers" + query, {
          method: "GET",
          headers,
          cache: "no-store",
        });
        if (res.status === 304) return {notModified: true, files: [], etag};
        if (res.status === 403) throw new Error("中继拒绝访问，请核对档案名、口令或中继权限。");
        if (!res.ok) throw new Error("拉取同步副本失败（HTTP " + res.status + "）。");
        const data = await res.json();
        requireValue(data && Array.isArray(data.peers), "中继返回格式不正确。");
        const nextEtag = data.etag || (res.headers?.get("ETag") || "").replace(/^W\//, "").replace(/^"|"$/g, "");
        return {notModified: false, files: data.peers.map(p => p.payload), etag: nextEtag};
      },
      async push({filename, encrypted, idempotencyKey = ""}) {
        const headers = {"Content-Type": "application/json", "X-Sync-Token": authToken};
        if (idempotencyKey) headers["X-Idempotency-Key"] = idempotencyKey;
        const res = await fetchImpl(
          cleanBase + "/api/v1/channels/" + channelId + "/revisions/" + encodeURIComponent(filename),
          {method: "PUT", headers, body: encrypted, cache: "no-store"}
        );
        if (res.status === 403) throw new Error("中继拒绝写入，请核对档案名与口令。");
        if (res.status === 413) throw new Error("同步副本超过 2 MiB 上限。");
        if (res.status === 409) {
          let detail = "中继发生版本或设备数量冲突。";
          try { detail = (await res.json())?.error || detail; } catch {}
          throw new Error(detail);
        }
        if (!res.ok) throw new Error("上传同步副本失败（HTTP " + res.status + "）。");
        return await res.json();
      },
    };
  }

  function isNetworkFailure(error) {
    if (globalThis.navigator?.onLine === false) return true;
    return error?.name === "TypeError" || /failed to fetch|network|offline|fetch failed/i.test(String(error?.message || ""));
  }

  function createAutoSyncController({
    store, credentials, transport, drafts = false, authToken = "",
    intervalMs = 15000, debounceMs = 1200, onUpdate, onMerged, timers = globalThis,
  }) {
    checkCredentials(credentials);
    let memCreds = {user: credentials.user.trim(), password: credentials.password};
    let memTransport = transport;
    let memAuthToken = authToken;
    const mode = transport.kind;
    const userLabel = memCreds.user;
    let running = false;
    let state = "off";
    let inFlight = null;
    let intervalId = null;
    let debounceId = null;
    let lastEtag = "";
    let lastLocalKeySnap = "";
    let lastUploadedDigest = "";
    let cachedVaultRaw = null;
    let cachedDevice = "";
    let pendingUpload = null;
    let pendingPlan = null;
    let lastSyncAt = 0;
    let lastMessage = "";
    const stats = {pulls: 0, pushes: 0, dedupSkips: 0, merges: 0};

    function getStatus() {
      return {
        running, state, mode, drafts, user: userLabel,
        lastSyncAt, lastMessage,
        pendingConflicts: pendingPlan ? pendingPlan.newConflicts.length : 0,
        stats: {...stats},
      };
    }

    function emit() {
      onUpdate?.(getStatus());
    }

    function clearPollTimer() {
      if (intervalId !== null) { timers.clearInterval(intervalId); intervalId = null; }
    }

    function clearDebounceTimer() {
      if (debounceId !== null) { timers.clearTimeout(debounceId); debounceId = null; }
    }

    function schedulePoll() {
      clearPollTimer();
      if (running && state !== "paused_conflict" && intervalMs > 0) {
        intervalId = timers.setInterval(() => { syncNow(); }, intervalMs);
      }
    }

    function localKeySnap() {
      const parts = [String(store.getItem(lockerKey) ?? ""), String(store.getItem(keys.vault) ?? "")];
      for (const kind of types) {
        if (!drafts && kind === "draft") continue;
        parts.push(kind + "=" + String(store.getItem(keys[kind]) ?? ""));
      }
      return parts.join("\n");
    }

    async function knownDevice() {
      const raw = store.getItem(keys.vault);
      if (!raw) { cachedVaultRaw = null; cachedDevice = ""; return ""; }
      if (raw === cachedVaultRaw && cachedDevice) return cachedDevice;
      const unlocked = await unseal(memCreds, parse(raw), "local");
      cachedVaultRaw = raw;
      cachedDevice = unlocked.device;
      return cachedDevice;
    }

    async function pushPackage(pkg) {
      pendingUpload = pkg;
      const pushed = await memTransport.push(pkg);
      pendingUpload = null;
      lastUploadedDigest = pkg.digest;
      if (pushed?.deduplicated) {
        stats.dedupSkips++;
        return "deduplicated";
      }
      stats.pushes++;
      return "pushed";
    }

    async function doSync(force) {
      if (!running || !memCreds || !memTransport) return {action: "stopped"};
      if (state === "paused_conflict" && !force) return {action: "paused_conflict"};
      state = "syncing";
      emit();
      try {
        const snapBefore = localKeySnap();
        const device = await knownDevice();
        const pulled = await memTransport.pull(device, force ? "" : lastEtag);
        stats.pulls++;
        if (pulled.notModified && snapBefore === lastLocalKeySnap && !pendingUpload) {
          stats.dedupSkips++;
          state = "idle";
          lastSyncAt = Date.now();
          lastMessage = "已是最新（未产生重复上传）。";
          emit();
          return {action: "noop"};
        }
        const plan = await prepare(store, memCreds, {
          files: pulled.files,
          drafts,
          requireEncrypted: true,
          causalMode: true,
        });
        if (!running) return {action: "stopped"};
        if (plan.groups.length === 0) {
          lastEtag = pulled.etag;
          lastLocalKeySnap = localKeySnap();
          state = "idle";
          lastSyncAt = Date.now();
          lastMessage = "尚无已保存的进度记录。";
          emit();
          return {action: "empty"};
        }
        if (plan.newConflicts.length > 0) {
          pendingPlan = plan;
          state = "paused_conflict";
          clearPollTimer();
          clearDebounceTimer();
          lastMessage = "发现 " + plan.newConflicts.length + " 项不同版本，已暂停自动同步并保留全部版本，请在「进度与备份」选择版本。";
          emit();
          return {action: "conflict", conflicts: plan.newConflicts.length};
        }
        pendingPlan = null;
        const mergedDigest = await canonicalDigest(plan.groups);
        let finalCausal = null;
        if (plan.localDirty || !store.getItem(keys.vault)) {
          const applied = await plan.apply(false);
          finalCausal = applied.causal;
          if (applied.changed.length) {
            stats.merges++;
            onMerged?.(applied.changed);
          }
        }
        const needsPush = (mergedDigest !== lastUploadedDigest) || Boolean(pendingUpload);
        if (!needsPush) {
          stats.dedupSkips++;
          lastEtag = pulled.etag;
          lastLocalKeySnap = localKeySnap();
          state = "idle";
          lastSyncAt = Date.now();
          lastMessage = "已检查，无新增变更（已去重）。";
          emit();
          return {action: "noop"};
        }
        let pkg;
        if (pendingUpload && pendingUpload.digest === mergedDigest) {
          pkg = pendingUpload;
        } else {
          const encrypted = await seal(memCreds, {
            scope: "transfer",
            device: plan.device,
            records: plan.groups.flat(),
            causal: finalCausal || plan.finalizeCausal(),
          });
          const filename = "rl-" + plan.device + "-" + Date.now() + "-" + crypto.randomUUID() + ".rlp.json";
          const idempotencyKey = memAuthToken ? await idempotencyKeyFor(memAuthToken, mergedDigest) : "";
          pkg = {filename, encrypted, idempotencyKey, digest: mergedDigest};
        }
        const outcome = await pushPackage(pkg);
        lastEtag = pulled.etag;
        lastLocalKeySnap = localKeySnap();
        state = "idle";
        lastSyncAt = Date.now();
        lastMessage = outcome === "deduplicated"
          ? "已去重，无需重复保存副本。"
          : "已完成同步（" + plan.groups.length + " 项）。";
        emit();
        return {action: outcome};
      } catch (error) {
        if (!running) return {action: "stopped"};
        if (isNetworkFailure(error)) {
          state = "offline";
          lastMessage = "当前离线或无法连接中继，本机记录已保留，恢复联网后将自动续传。";
        } else {
          state = "error";
          lastMessage = error?.message || "自动同步出错。";
        }
        emit();
        return {action: "error", error};
      }
    }

    function syncNow({force = false} = {}) {
      clearDebounceTimer();
      if (!running) return Promise.resolve({action: "stopped"});
      if (state === "paused_conflict" && !force) return Promise.resolve({action: "paused_conflict"});
      if (inFlight) return inFlight;
      inFlight = doSync(force).finally(() => { inFlight = null; });
      return inFlight;
    }

    async function resolveAndResume(plan) {
      if (!running || !memCreds || !memTransport) throw new Error("自动同步未开启。");
      const target = plan || pendingPlan;
      requireValue(target, "目前没有待处理的冲突。");
      const mergedDigest = await canonicalDigest(target.groups);
      const result = await target.apply(false);
      if (result.changed.length) {
        stats.merges++;
        onMerged?.(result.changed);
      }
      const encrypted = await seal(memCreds, {
        scope: "transfer",
        device: target.device,
        records: target.groups.flat(),
        causal: result.causal,
      });
      const idempotencyKey = memAuthToken ? await idempotencyKeyFor(memAuthToken, mergedDigest) : "";
      const pkg = {filename: result.filename, encrypted, idempotencyKey, digest: mergedDigest};
      pendingPlan = null;
      try {
        await pushPackage(pkg);
        lastLocalKeySnap = localKeySnap();
        state = "idle";
        lastSyncAt = Date.now();
        lastMessage = "已保存选中版本并恢复自动同步。";
        schedulePoll();
        emit();
        return result;
      } catch (error) {
        if (isNetworkFailure(error)) {
          state = "offline";
          lastMessage = "已保存本机选择，联网后将自动补传。";
        } else {
          state = "error";
          lastMessage = error?.message || "推送解决结果失败。";
        }
        schedulePoll();
        emit();
        throw error;
      }
    }

    function markLocalChange() {
      if (!running || state === "paused_conflict") return;
      clearDebounceTimer();
      debounceId = timers.setTimeout(() => { debounceId = null; syncNow(); }, debounceMs);
    }

    function start() {
      if (running) return;
      running = true;
      state = "idle";
      lastMessage = "自动同步已开启，正在核对进度…";
      schedulePoll();
      emit();
    }

    function stop(message = "自动同步已停止。") {
      clearPollTimer();
      clearDebounceTimer();
      running = false;
      state = "off";
      lastMessage = message;
      memCreds = null;
      memTransport = null;
      memAuthToken = "";
      pendingUpload = null;
      pendingPlan = null;
      cachedVaultRaw = null;
      cachedDevice = "";
      emit();
    }

    async function waitIdle() {
      if (inFlight) {
        try { await inFlight; } catch {}
      }
    }

    return {
      start, stop, syncNow, markLocalChange, resolveAndResume, waitIdle,
      getStatus,
      getPendingPlan: () => pendingPlan,
    };
  }

  if (typeof module !== "undefined" && module.exports) {
    module.exports = {
      keys, prepare, switchProfile,
      deriveRelayAuth, canonicalDigest, idempotencyKeyFor, validateRelayUrl,
      createDirectoryTransport, createRelayTransport, createAutoSyncController,
    };
    return;
  }
  function describe({kind, value}) {
    if (kind === "bookmark") return value.title;
    if (kind === "draft") return (value.code || "空白草稿") + "\n输入　" + value.input;
    return value.day + " · " + states[value.state] +
      (kind === "review" ? " · 第 " + value.stage + " 步" +
        (value.due ? " · 复测 " + value.due : "") + (value.help ? " · 求助 " + value.help : "") : "");
  }

  function download(result) {
    const anchor = document.createElement("a");
    anchor.download = result.filename;
    anchor.href = URL.createObjectURL(new Blob([result.encrypted], {type: "application/json"}));
    anchor.click();
    setTimeout(() => URL.revokeObjectURL(anchor.href), 1000);
  }

  function chooseVersions(container, plan) {
    plan.conflicts.forEach((rows, i) => {
      const field = document.createElement("fieldset");
      const legend = document.createElement("legend");
      legend.textContent = labels[rows[0].kind] + (rows[0].kind === "bookmark" ? "" : " · " + rows[0].id);
      field.append(legend);
      rows.slice().forEach((row, index) => {
        const label = document.createElement("label");
        const radio = document.createElement("input");
        radio.type = "radio";
        radio.name = "progress-conflict-" + i;
        radio.checked = index === 0;
        radio.onchange = () => rows.unshift(...rows.splice(rows.indexOf(row), 1));
        const text = document.createElement(row.kind === "draft" ? "pre" : "span");
        text.textContent = (index ? "备选 " + index : "当前") + "　" + describe(row);
        label.append(radio, text);
        field.append(label);
      });
      container.append(field);
    });
  }

  let activeSync = null;
  let uiUpdate = null;
  let suppressStorageChange = false;

  function getSyncStatus() {
    return activeSync ? activeSync.getStatus() : {
      running: false, state: "off", mode: "", drafts: false, user: "",
      lastSyncAt: 0, lastMessage: "", pendingConflicts: 0,
      stats: {pulls: 0, pushes: 0, dedupSkips: 0, merges: 0},
    };
  }

  function updateNavBadge(status) {
    const btn = document.querySelector('button[data-nav="progress"]');
    if (!btn) return;
    if (status.running && status.state && status.state !== "off") {
      btn.dataset.syncState = status.state;
    } else {
      delete btn.dataset.syncState;
    }
  }

  function dispatchMerged(changed) {
    suppressStorageChange = true;
    try {
      for (const key of changed) {
        window.dispatchEvent(new StorageEvent("storage", {key, newValue: localStorage.getItem(key)}));
      }
      window.dispatchEvent(new CustomEvent("progress-merged", {detail: {changed}}));
    } finally {
      suppressStorageChange = false;
    }
  }

  async function stopActiveSync(message) {
    if (!activeSync) return;
    const prev = activeSync;
    activeSync = null;
    prev.stop(message);
    updateNavBadge(getSyncStatus());
    await prev.waitIdle();
  }

  function open() {
    const content = document.getElementById("content");
    content.className = "dashboard";
    document.title = "进度与备份 · LearnAtlas · 知途";
    const hasDirPicker = typeof window.showDirectoryPicker === "function";
    content.innerHTML = `
      <section class="progress-hub" aria-labelledby="progress-title">
        <h1 id="progress-title">进度与备份</h1>
        <p>${window.publishedReader ? "进度保存在当前浏览器。档案名只用于加密备份，无需注册。换设备时先下载加密副本，再到新设备打开文件并确认导入。" : "换设备时，用同一档案名和口令打开加密副本。"}</p>
        <div class="progress-summary" aria-label="这个浏览器里已保存的记录"></div>
        <div class="surface progress-panel">
          <h2>我的学习档案</h2>
          <p id="progress-binding"></p>
          <div class="progress-fields">
            <label>档案名<input id="progress-name" autocomplete="off" maxlength="48" placeholder="两台设备填写同一个名字"></label>
            <label>档案口令<input id="progress-password" autocomplete="off" type="password" maxlength="256" placeholder="至少 10 个字符，遗失无法找回"></label>
          </div>
          <label class="progress-opt"><input id="progress-code" type="checkbox">本次也包含已保存的编程代码与输入</label>
          <div class="progress-actions">
            <button class="primary" id="progress-export">下载加密副本</button>
            <button id="progress-import">打开进度文件</button>
            <input type="file" hidden id="progress-file" accept=".json,application/json" multiple>
            <button id="progress-versions">查看保留版本</button>
          </div>
          <div class="progress-actions">
            <button id="progress-lock">加密并退出档案</button>
            <button id="progress-unlock">解锁本机档案</button>
          </div>
          <p id="progress-shared">退出前请下载临时草稿。退出会加密本机记录并刷新阅读器。</p>
          <hr>
          <h2>手动同步</h2>
          <p id="progress-support">两台设备选择同一专用文件夹，预览后确认写入。</p>
          <button id="progress-directory">选择同步文件夹</button>
          <hr>
          <section ${window.publishedReader ? "hidden" : ""}>
          <h2>自动同步</h2>
          <p>仅本次会话有效。遇到冲突会暂停并保留各版本。</p>
          <div class="progress-sync-modes" role="radiogroup" aria-label="自动同步方式">
            <label><input type="radio" name="progress-auto-mode" id="progress-auto-mode-dir" value="directory" ${hasDirPicker ? "checked" : "disabled"}>同步文件夹（Mac / Windows）</label>
            <label><input type="radio" name="progress-auto-mode" id="progress-auto-mode-relay" value="relay" ${hasDirPicker ? "" : "checked"}>加密中继（电脑与手机）</label>
          </div>
          <div id="progress-relay-wrap" ${hasDirPicker ? "hidden" : ""}>
            <label>加密中继地址<input id="progress-relay-url" type="url" autocomplete="off" spellcheck="false" value="http://127.0.0.1:8767" placeholder="http://127.0.0.1:8767 或 https://你的中继地址"></label>
            <p class="progress-hint">中继仅保存 AES-GCM 密文，看不到档案名、口令和学习记录。可在本机运行 <code>python3 sync_relay.py --serve</code>。</p>
          </div>
          <div id="progress-auto-status" class="progress-auto-status" role="status"></div>
          <div class="progress-actions">
            <button class="primary" id="progress-auto-start">开启自动同步</button>
            <button id="progress-auto-sync-now" hidden>立即同步</button>
            <button class="primary" id="progress-auto-resolve" hidden>查看并处理冲突</button>
            <button id="progress-auto-stop" hidden>停止自动同步</button>
          </div>
          </section>
          <p id="progress-notice" role="status" tabindex="-1"></p>
          <div id="progress-preview" hidden>
            <p id="progress-preview-note"></p>
            <div id="progress-conflicts"></div>
            <div class="progress-actions">
              <button class="primary" id="progress-apply"></button>
              <button id="progress-both">合入并下载同步副本</button>
              <button id="progress-cancel">取消</button>
            </div>
          </div>
        </div>
        <button class="text-link" id="progress-guide">如何在 Mac 和 Windows 间接续学习 →</button>
        <details>
          <summary>备份范围与本机档案</summary>
          <p>只备份主动保存的记录，不含音频、正式成绩和试学证据。口令仅留在内存中。</p>
          <p>共用电脑时请分别使用独立的浏览器个人资料。口令保护退出后的进度、交换文件与备选版本。使用中的记录在本机可读。清除绑定会移除本机所有备选版本，保留当前书签及练习等记录。</p>
          <button id="progress-reset">清除绑定及备选版本</button>
        </details>
      </section>`;
    const root = content.querySelector(".progress-hub");
    const el = name => root.querySelector("#progress-" + name);
    const summary = root.querySelector(".progress-summary");
    const report = (text, failed = false) => {
      el("notice").textContent = text;
      el("notice").classList.toggle("problem", failed);
    };
    const selectedAutoMode = () => el("auto-mode-relay").checked ? "relay" : "directory";
    function syncRelayWrap() {
      el("relay-wrap").hidden = selectedAutoMode() !== "relay";
    }
    function applyAutoDisabled(status) {
      el("auto-mode-dir").disabled = !hasDirPicker || status.running;
      el("auto-mode-relay").disabled = status.running;
      el("relay-url").disabled = status.running;
    }
    function renderAutoStatus(status) {
      if (!root.isConnected) return;
      const box = el("auto-status");
      box.classList.remove("is-active", "is-conflict", "is-offline");
      if (status.running) {
        if (status.state === "paused_conflict") box.classList.add("is-conflict");
        else if (status.state === "offline" || status.state === "error") box.classList.add("is-offline");
        else box.classList.add("is-active");
        const modeLabel = status.mode === "relay" ? "加密中继" : "同步文件夹";
        const stamp = status.lastSyncAt ? " · " + new Date(status.lastSyncAt).toLocaleTimeString() : "";
        box.textContent = modeLabel + "自动同步（" + status.user + "）：" + (status.lastMessage || "运行中") + stamp;
      } else {
        box.textContent = status.lastMessage || "";
      }
      el("auto-start").hidden = status.running;
      el("auto-stop").hidden = !status.running;
      el("auto-sync-now").hidden = !status.running || status.state === "paused_conflict";
      el("auto-resolve").hidden = !status.running || status.state !== "paused_conflict";
      if (status.running) {
        el("auto-mode-relay").checked = status.mode === "relay";
        el("auto-mode-dir").checked = status.mode === "directory";
      }
      syncRelayWrap();
      applyAutoDisabled(status);
    }
    uiUpdate = renderAutoStatus;

    let displayedVault;
    function refresh() {
      const {records, saved} = localRecords(localStorage, true);
      summary.replaceChildren();
      for (const kind of types) {
        const item = document.createElement("div"), count = document.createElement("strong");
        const size = records.filter(row => row.kind === kind).length;
        if (kind === "bookmark") {
          count.id = "bookmark-state";
          count.textContent = size ? "已保存" : "未设置";
        } else count.textContent = size;
        item.append(count, labels[kind]);
        summary.append(item);
      }
      el("binding").textContent = saved.vault ?
        "这个浏览器已绑定档案。请使用之前的档案名和口令。" :
        "首次下载或合入时绑定本机。";
      el("unlock").hidden = !localStorage.getItem(lockerKey);
      el("lock").hidden = Object.values(saved).every(value => value === null) && [keys.insights, keys.split, keys.goal].every(k => localStorage.getItem(k) === null);
      el("versions").hidden = !saved.vault;
      el("reset").hidden = !saved.vault;
      displayedVault = saved.vault;
      renderAutoStatus(getSyncStatus());
    }
    function reset() {
      el("preview").hidden = true;
      el("conflicts").replaceChildren();
      el("apply").onclick = el("both").onclick = null;
      el("password").value = "";
    }
    let busy = false;
    async function run(operation) {
      if (busy) return;
      busy = true;
      root.setAttribute("aria-busy", "true");
      root.querySelectorAll("button,input").forEach(control => control.disabled = true);
      try {
        await operation();
      } catch (e) {
        reset();
        report(e.name === "AbortError" ? "已取消。" : e.message, true);
      } finally {
        root.querySelectorAll("button,input").forEach(control => control.disabled = false);
        applyAutoDisabled(getSyncStatus());
        root.removeAttribute("aria-busy");
        busy = false;
      }
    }
    async function save(plan, mode, extra = false) {
      report("正在保存…");
      const result = await plan.apply(extra || mode === "export" || mode === "directory");
      dispatchMerged(result.changed);
      if (result.encrypted && mode !== "directory") download(result);
      reset();
      el("code").checked = false;
      refresh();
      const message = mode === "directory" ? "已写入新副本，请等同步盘完成传输。" :
        result.encrypted ? "已生成加密副本。请在下载目录确认文件。" : "已合入此浏览器。";
      report(message + " 当前 " + plan.groups.length + " 项，保留多版本 " + plan.conflicts.length + " 项。");
    }
    async function preview(mode, selected = []) {
      const credentials = {user: el("name").value.trim(), password: el("password").value};
      reset();
      const directory = mode === "directory"
        ? await window.showDirectoryPicker({id: "learning-progress", mode: "readwrite"}) : null;
      report("正在核对进度…");
      const files = [];
      requireValue(selected.length <= 16, "每次最多选择 16 份副本。");
      for (const file of selected) {
        requireValue(file.size <= maxBytes, "请逐份选择小于 2 MB 的 JSON 文件。");
        files.push(await file.text());
      }
      const plan = await prepare(localStorage, credentials, {files, drafts: el("code").checked, directory});
      if (!root.isConnected) return;
      requireValue(plan.groups.length, "还没有可交换的记录。先保存书签或勾选保留练习记录。");
      if (mode === "export") return save(plan, mode);
      if (mode === "versions" && !plan.conflicts.length) return report("目前没有需要选择的备选版本。");
      const info = "已读取 " + plan.sources + " 份文件。新增 " + plan.additions + " 项，" +
        plan.conflicts.length + " 项有不同版本。" + (plan.skipped ? " 已跳过未勾选的代码草稿。" : "");
      report(info);
      el("preview-note").textContent = "确认后，记录会保存在此浏览器并恢复对应的保存开关。不同版本都保留，可选一份继续练习。";
      chooseVersions(el("conflicts"), plan);
      el("apply").textContent = mode === "directory" ? "合入并写入同步文件夹" :
        mode === "versions" ? "使用选中版本" : "确认合入此设备";
      el("apply").onclick = () => run(() => save(plan, mode));
      el("both").hidden = mode !== "import";
      el("both").onclick = () => run(() => save(plan, mode, true));
      el("preview").hidden = false;
      el("notice").focus();
    }
    el("auto-mode-dir").onchange = syncRelayWrap;
    el("auto-mode-relay").onchange = syncRelayWrap;
    el("auto-start").onclick = () => run(async () => {
      const credentials = {user: el("name").value.trim(), password: el("password").value};
      const drafts = el("code").checked;
      const mode = selectedAutoMode();
      checkCredentials(credentials);
      el("password").value = "";
      let transport;
      let authToken = "";
      if (mode === "directory") {
        requireValue(hasDirPicker, "当前浏览器不支持选择同步文件夹，请改用加密中继服务。");
        const directory = await window.showDirectoryPicker({id: "learning-progress", mode: "readwrite"});
        transport = createDirectoryTransport(directory);
      } else {
        const baseUrl = validateRelayUrl(el("relay-url").value);
        report("正在连接加密中继并派生频道密钥…");
        const derived = await deriveRelayAuth(credentials);
        authToken = derived.authToken;
        transport = createRelayTransport({baseUrl, channelId: derived.channelId, authToken});
        await transport.health();
      }
      await stopActiveSync("");
      const controller = createAutoSyncController({
        store: localStorage,
        credentials,
        transport,
        drafts,
        authToken,
        onUpdate: status => {
          updateNavBadge(status);
          uiUpdate?.(status);
        },
        onMerged: changed => {
          dispatchMerged(changed);
          if (root.isConnected) refresh();
        },
      });
      activeSync = controller;
      controller.start();
      await controller.syncNow({force: true});
      const status = controller.getStatus();
      updateNavBadge(status);
      renderAutoStatus(status);
      report(status.lastMessage || "自动同步已开启。", status.state === "error");
    });
    el("auto-sync-now").onclick = () => run(async () => {
      if (!activeSync) return;
      await activeSync.syncNow({force: true});
      const status = activeSync.getStatus();
      renderAutoStatus(status);
      report(status.lastMessage, status.state === "error");
    });
    el("auto-resolve").onclick = () => {
      const plan = activeSync?.getPendingPlan();
      if (!plan) return;
      reset();
      chooseVersions(el("conflicts"), plan);
      el("preview-note").textContent = "自动同步已暂停。请选择接下来要留在当前设备的版本，其余版本仍会加密保留。确认后将恢复自动同步。";
      el("apply").textContent = "确认版本并继续自动同步";
      el("apply").onclick = () => run(async () => {
        if (!activeSync) return;
        await activeSync.resolveAndResume(plan);
        reset();
        refresh();
        report("已保存选中版本并恢复自动同步。");
      });
      el("both").hidden = true;
      el("preview").hidden = false;
      el("notice").focus();
    };
    el("auto-stop").onclick = () => run(async () => {
      await stopActiveSync("自动同步已停止，本机记录保留不变。");
      reset();
      refresh();
      report("自动同步已停止，本机记录保留不变。");
    });
    for (const name of ["code", "name", "password"]) el(name).oninput = () => {
      if (!el("preview").hidden) {
        const password = el("password").value;
        reset();
        el("password").value = password;
        report("选项已改变，请重新打开文件。");
      }
    };
    if (!hasDirPicker) {
      el("directory").hidden = true;
      el("support").textContent = window.publishedReader ? "请用上方的加密副本传递进度。" :
        "当前浏览器请用同步盘传递加密副本，或在下方开启加密中继自动同步。";
    }
    for (const id of ["lock", "unlock"]) el(id).onclick = () => run(async () => {
      const leaving = id === "lock";
      if (leaving && !window.confirm("请先下载未保存的草稿并关闭其他学习页。已保存的记录和代码将用此口令加密收起，退出后需要同一组档案名和口令才能恢复。继续吗？")) return;
      const credentials = {user: el("name").value.trim(), password: el("password").value};
      await stopActiveSync("已切换档案，自动同步已停止。");
      reset();
      report("正在切换档案…");
      await switchProfile(localStorage, credentials, leaving);
      window.location.reload();
    });
    el("directory").onclick = () => run(() => preview("directory"));
    el("versions").onclick = () => run(() => preview("versions"));
    el("export").onclick = () => run(() => preview("export"));
    el("import").onclick = () => el("file").click();
    el("file").onchange = event => {
      const selected = [...event.target.files];
      event.target.value = "";
      if (selected.length) run(() => preview("import", selected));
    };
    el("cancel").onclick = () => { reset(); report("已取消，记录未变。"); };
    el("guide").onclick = () => loadDoc("知识体系补全/进度同步.md");
    el("reset").onclick = () => run(async () => {
      function changed() {
        if (displayedVault && localStorage.getItem(keys.vault) === displayedVault) return false;
        reset();
        refresh();
        report("本机绑定或备选版本已变化，未清除。请核对最新版本后再操作。", true);
        return true;
      }
      if (changed() || !window.confirm("清除本机档案绑定和备选版本？请先下载副本。已选用的记录和下载文件不会被删除。")) return;
      // Another tab can save new versions while the confirmation is open.
      if (changed()) return;
      await stopActiveSync("已清除档案绑定，自动同步已停止。");
      localStorage.removeItem(keys.vault);
      reset();
      refresh();
      report("本机绑定与备选版本已清除。");
    });
    try { refresh(); }
    catch { report("本机记录不可读，请检查浏览器存储设置和已保存的记录。", true); }
  }
  function updateBookmarkState(key) {
    if (key !== null && key !== keys.bookmark) return;
    const state = document.getElementById("bookmark-state");
    if (!state) return;
    try {
      const raw = localStorage.getItem(keys.bookmark);
      const records = raw === null ? [] : legacy(parse(raw), "bookmark");
      state.textContent = records.length ? "已保存" : "未设置";
    }
    catch { state.textContent = "不可用"; }
  }
  window.addEventListener("progress-local-change", event => {
    activeSync?.markLocalChange();
    updateBookmarkState(event.detail?.key);
  });
  window.addEventListener("storage", event => {
    updateBookmarkState(event.key);
    if (event.key === lockerKey) {
      activeSync?.stop();
      window.location.reload();
      return;
    }
    if (!suppressStorageChange && Object.values(keys).includes(event.key)) {
      activeSync?.markLocalChange();
    }
  });
  window.addEventListener("online", () => activeSync?.syncNow());
  window.addEventListener("focus", () => activeSync?.syncNow());
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) activeSync?.syncNow();
  });
  window.learningProgress = {open, getSyncStatus};
})();
