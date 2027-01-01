"use strict";
// The reader and both hosted runners exercise the same implementation, with synthetic users.
const {readFileSync, writeFileSync} = require("node:fs");
const {webcrypto} = require("node:crypto");
const assert = require("node:assert/strict");
if (!globalThis.crypto) globalThis.crypto = webcrypto;
const {
  prepare, keys, switchProfile,
  deriveRelayAuth, canonicalDigest, idempotencyKeyFor, validateRelayUrl,
  createDirectoryTransport, createRelayTransport, createAutoSyncController,
} = require("../../web/progress.js");
const account = {user: "课堂样例", password: "public-test-password-only"};
const bookmark = {path: "课程地图.md", title: "课程地图 · 例题 A", fragment: "编程第一步"};
const review = {state: "helped", day: "2026-01-12", due: "2026-01-13", help: "2026-01-12", stage: 0};
const drills = state => ({version: 1, items: {"M01.k2": {state, day: "2026-01-12"}}});

class Store extends Map {
  getItem(key) { return this.get(key) ?? null; }
  setItem(key, value) { this.set(key, value); }
  removeItem(key) { this.delete(key); }
  raw(kind) { return JSON.parse(this.getItem(keys[kind])); }
  put(kind, value) { this.setItem(keys[kind], JSON.stringify(value)); }
}
function device() {
  const store = new Store();
  store.put("bookmark", bookmark);
  store.put("retry", ["M01-1", "M30-2"]);
  store.put("drill", drills("retry"));
  store.put("review", {version: 1, items: {"W1.peak": review}});
  store.put("draft", {version: 1, items: {W1: {code: "my private practice", input: "5,0"}}});
  return store;
}
function noSecrets(text) {
  for (const s of [account.password, account.user, bookmark.title, "M01-1", "my private practice"]) {
    assert(!text.includes(s));
  }
}
async function receive(text) {
  const other = new Store();
  const options = {files: [text]};
  const imported = await prepare(other, account, options);
  assert.equal(imported.additions, 5);
  assert.equal(other.size, 0); // preview cannot mutate
  await imported.apply(false);
  const reference = device();
  for (const k of ["bookmark", "retry", "drill", "review"]) assert.deepEqual(other.raw(k), reference.raw(k));
  assert.equal(other.raw("draft"), null);
  return other;
}

// Stand-in for the browser file API. Directory handles are never retained.
class Directory extends Map {
  async removeEntry(name) { assert(this.delete(name)); }
  async getFileHandle(name, {create = false} = {}) {
    if (!create) return this.get(name);
    assert(!this.has(name)); // Device writes may never replace an existing snapshot.
    const directory = this;
    const file = {
      kind: "file", data: "",
      async isSameEntry(other) { return other === file; },
      async getFile() { return {size: file.data.length, text: async () => file.data}; },
      async createWritable() {
        if (directory.fail === "open") throw Error("cannot open");
        let buffer;
        return {
          async write(data) {
            if (directory.fail === "write") throw Error("cannot write");
            buffer = data;
          },
          async close() {
            noSecrets(buffer);
            file.data = buffer;
            if (directory.fail === "close") throw Error("cannot close");
          },
          async abort() { directory.aborted = true; },
        };
      },
    };
    this.set(name, file);
    return file;
  }
}

async function sharedDevice() {
  const shared = device();
  const stats = {"2026-01-12": {first: {"W1": "solo"}, hints: 0, minutes: 17}};
  shared.put("insights", stats);
  shared.put("split", {draft:["private answer"]});
  shared.put("goal", {target:"M10", via:""});
  const copy = await prepare(shared, account);
  assert(!copy.groups.some(group => group[0].kind === "insights"));
  const other = {user: "同设备另一人", password: "another-safe-test-only"};
  await switchProfile(shared, account, true);
  assert.equal(shared.size, 1);
  noSecrets(JSON.stringify([...shared]));
  await assert.rejects(switchProfile(shared, other, false), /无法解锁/);
  await assert.rejects(prepare(shared, account), /已退出/);
  shared.put("retry", ["M09-2"]);
  await assert.rejects(switchProfile(shared, account, false), /不会覆盖/);
  await switchProfile(shared, other, true);
  await switchProfile(shared, account, false);
  assert.deepEqual(shared.raw("bookmark"), bookmark);
  assert.deepEqual(shared.raw("split"), {draft:["private answer"]});
  assert.equal(shared.raw("goal").target, "M10");
  assert.deepEqual(shared.raw("retry"), ["M01-1", "M30-2"]);
  assert.deepEqual(shared.raw("draft"), device().raw("draft"));
  assert.deepEqual(shared.raw("insights"), stats);
  await assert.rejects(switchProfile(shared, other, true), /已退出|无法解锁/);
  await switchProfile(shared, account, true);
  await switchProfile(shared, other, false);
  assert.deepEqual(shared.raw("retry"), ["M09-2"]);
  assert.equal(shared.raw("draft"), null);
  assert.equal(shared.raw("bookmark"), null);
  assert.equal(shared.raw("insights"), null);
}

async function sharedDirectory() {
  const directory = new Directory();
  directory.set("unrelated.json", {kind: "file", getFile() { throw Error("unrelated file"); }});
  const mac = device(), win = new Store();
  await (await prepare(mac, account, {directory})).apply();
  assert.equal(directory.size, 2);
  const sync = await prepare(win, account, {directory});
  assert.equal(sync.sources, 1);
  await sync.apply();
  assert.deepEqual(win.raw("bookmark"), bookmark);
  assert.equal(directory.size, 3);
  win.put("drill", drills("solo"));
  mac.put("drill", drills("helped"));
  await (await prepare(win, account, {directory})).apply();
  const next = await prepare(mac, account, {directory});
  assert.equal(next.sources, 1);
  const statuses = next.conflicts[0].map(r => r.value.state);
  assert(statuses.includes("solo") && statuses.includes("helped"));
  await next.apply();
  assert.equal(directory.size, 5);

  // create:true leaves an empty file before a stream is even open. An interrupted
  // save must not hide the previous revision from a different device.
  const original = [...directory];
  const local = [...mac];
  for (const failure of ["open", "write", "close"]) {
    directory.fail = failure;
    const interrupted = await prepare(mac, account, {directory});
    await assert.rejects(interrupted.apply(), new RegExp("cannot " + failure));
    assert.deepEqual([...mac], local);
    const observer = await prepare(new Store(), account, {directory});
    assert.equal(observer.sources, 2);
    if (failure === "write") assert(directory.aborted);
    // Never delete a nonempty file, even if close reported an error.
    if (failure === "close") {
      assert.equal(directory.size, original.length + 1);
      directory.fail = null;
      await interrupted.apply();
      assert.equal(directory.size, original.length + 2);
    } else assert.deepEqual([...directory], original);
  }
}

async function test() {
  const [mode, file] = process.argv.slice(2);
  if (mode === "--import") {
    await receive(readFileSync(file, "utf8"));
    console.log("PASS import", process.platform, process.version);
    return;
  }
  const source = device();
  const {encrypted} = await (await prepare(source, account)).apply();
  noSecrets(encrypted);
  if (mode === "--export") {
    writeFileSync(file, encrypted, {flag: "wx"});
    console.log("PASS export", process.platform, process.version);
    return;
  }
  assert.equal(mode, undefined);
  const failed = new Store();
  const upgrade = await prepare(failed, account, {files:[encrypted], drafts:true});
  failed.setItem = function(key, value) {
    if (key === keys.vault) throw Error("quota");
    this.set(key, value);
  };
  await assert.rejects(upgrade.apply(false), /存储不足/);
  assert.equal(failed.size, 0);
  delete failed.setItem;
  await upgrade.apply(false);
  assert.deepEqual(failed.raw("bookmark"), source.raw("bookmark"));
  const dest = await receive(encrypted);
  // Both students' browsers contain only the keys they explicitly chose to save.
  const empty = new Store();
  for (const bad of [{...account, user: "另一人"}, {...account, password: "another-password"}]) {
    await assert.rejects(prepare(empty, bad, {files: [encrypted]}), /无法解锁/);
    await assert.rejects(prepare(dest, bad), /本机档案/);
    assert.equal(empty.size, 0);
  }
  const broken = JSON.parse(encrypted);
  broken.data = (broken.data[0] === "A" ? "B" : "A") + broken.data.slice(1);
  await assert.rejects(prepare(empty, account, {files: [JSON.stringify(broken)]}), /无法解锁/);
  assert.equal(empty.size, 0);
  // Same-day conflicting edits, distinct added retries, extra answer consent on source only.
  source.put("drill", drills("helped"));
  dest.put("drill", drills("solo"));
  dest.put("bookmark", {...bookmark, title: "Windows 另一个书签"});
  dest.put("retry", ["M02-3"]);
  const next = await (await prepare(source, account, {drafts: true})).apply();
  noSecrets(next.encrypted);
  const plan = await prepare(dest, account, {files: [next.encrypted]});
  assert.equal(plan.skipped, 1);
  assert.deepEqual(plan.conflicts.map(group => group.length), [2, 2]);
  assert.deepEqual(plan.conflicts[1].map(row => row.value.state), ["solo", "helped"]);
  const merged = await plan.apply();
  assert.equal(dest.raw("draft"), null);
  assert.deepEqual(dest.raw("retry"), ["M02-3", "M01-1", "M30-2"]);
  const again = await prepare(dest, account, {files: [merged.encrypted]});
  assert.equal(again.additions, 0);
  assert.equal(again.conflicts.length, 2);
  again.conflicts[1].reverse();
  await again.apply(false);
  assert.deepEqual(dest.raw("drill"), drills("helped"));
  const saved = await prepare(dest, account);
  assert.deepEqual(saved.conflicts[1].map(row => row.value.state), ["helped", "solo"]);
  const old = await prepare(empty, account, {files: [JSON.stringify(drills("retry"))]});
  await old.apply(false);
  assert.deepEqual(empty.raw("drill"), drills("retry"));
  const snapshot = [...empty];
  const bad = drills("helped");
  bad.items["M01.k2"].day = "2026-02-31";
  await assert.rejects(prepare(empty, account, {files: [JSON.stringify(bad)]}), /无法识别/);
  assert.deepEqual([...empty], snapshot);
  const racing = await prepare(empty, account, {files: [next.encrypted], drafts: true});
  empty.put("retry", ["M05-1"]);
  await assert.rejects(racing.apply(false), /本机记录有变化/);
  assert.deepEqual(empty.raw("retry"), ["M05-1"]);
  const opted = await prepare(empty, account, {files: [next.encrypted], drafts: true});
  await opted.apply(false);
  assert.deepEqual(empty.raw("draft"), source.raw("draft"));
  await sharedDevice();
  await sharedDirectory();
  const multiSrc = new Store();
  multiSrc.put("draft", {version: 1, items: {W2: {code: "def snapshot(rows): return [r.copy() for r in rows]", input: "[[4]] * 2"}}});
  multiSrc.put("review", {version: 1, items: {"W4.batch": {state: "solo", day: "2026-01-12", due: "2026-01-13", help: "", stage: 1}}});
  const multiEnc = await (await prepare(multiSrc, account, {drafts: true})).apply();
  const multiDst = new Store();
  await (await prepare(multiDst, account, {files: [multiEnc.encrypted], drafts: true})).apply(false);
  assert.deepEqual(multiDst.raw("draft"), multiSrc.raw("draft"));
  assert.deepEqual(multiDst.raw("review"), multiSrc.raw("review"));
  const extSrc = new Store();
  extSrc.put("draft", {version: 1, items: {G3: {code: "def brute_routes(graph): return 0, 0", input: "[[]]"}}});
  extSrc.put("review", {version: 1, items: {"M26": {state: "solo", day: "2026-01-12", due: "2026-01-13", help: "", stage: 1}}});
  const extEnc = await (await prepare(extSrc, account, {drafts: true})).apply();
  const extDst = new Store();
  await (await prepare(extDst, account, {files: [extEnc.encrypted], drafts: true})).apply(false);
  assert.deepEqual(extDst.raw("draft"), extSrc.raw("draft"));
  assert.deepEqual(extDst.raw("review"), extSrc.raw("review"));
  const sbxSrc = new Store();
  sbxSrc.put("draft", {version: 1, items: {P1C: {code: "int main(void){return 2;}", input: "'BOOK K1 2\\n'"}}});
  sbxSrc.put("review", {version: 1, items: {"P3.rs": {state: "solo", day: "2026-01-12", due: "2026-01-13", help: "", stage: 1}}});
  const sbxEnc = await (await prepare(sbxSrc, account, {drafts: true})).apply();
  const sbxDst = new Store();
  await (await prepare(sbxDst, account, {files: [sbxEnc.encrypted], drafts: true})).apply(false);
  assert.deepEqual(sbxDst.raw("draft"), sbxSrc.raw("draft"));
  assert.deepEqual(sbxDst.raw("review"), sbxSrc.raw("review"));
  await autoSyncSuite();
  console.log("PASS encrypted progress, isolation, legacy JSON, offline edits, conflicts, drafts, auto-sync and stale preview", process.platform);
}

async function autoSyncSuite() {
  // 1. Domain-separated relay auth derivation & zero secret leak.
  const auth1 = await deriveRelayAuth(account);
  const auth1Trim = await deriveRelayAuth({user: "  " + account.user + "  ", password: account.password});
  const auth2 = await deriveRelayAuth({user: "另一位学习者", password: account.password});
  assert.deepEqual(auth1, auth1Trim);
  assert.match(auth1.channelId, /^[0-9a-f]{64}$/);
  assert.match(auth1.authToken, /^[0-9a-f]{64}$/);
  assert.notEqual(auth1.channelId, auth1.authToken);
  assert.notEqual(auth1.channelId, auth2.channelId);
  assert.notEqual(auth1.authToken, auth2.authToken);
  noSecrets(JSON.stringify(auth1));

  // 2. Relay URL policy.
  assert.equal(validateRelayUrl("https://relay.example.com/rl/"), "https://relay.example.com/rl");
  assert.equal(validateRelayUrl("http://127.0.0.1:8767"), "http://127.0.0.1:8767");
  assert.equal(validateRelayUrl("http://localhost:8767/"), "http://localhost:8767");
  assert.equal(validateRelayUrl("http://192.168.1.5:8767"), "http://192.168.1.5:8767");
  assert.equal(validateRelayUrl("http://10.0.0.2:8767"), "http://10.0.0.2:8767");
  assert.equal(validateRelayUrl("http://172.16.0.1:8767"), "http://172.16.0.1:8767");
  assert.equal(validateRelayUrl("http://macbook.local:8767"), "http://macbook.local:8767");
  for (const bad of [
    "http://example.com:8767",
    "http://172.32.0.1:8767",
    "http://u:p@127.0.0.1:8767",
    "https://relay.example.com/?token=1",
    "https://relay.example.com/#frag",
    "ftp://127.0.0.1:8767",
  ]) {
    assert.throws(() => validateRelayUrl(bad), Error, bad);
  }

  // 3. Directory auto-sync: convergence, dedup, offline merge, conflict pause/resume, stop.
  const directory = new Directory();
  const mac = device();
  const win = new Store();
  const macMerged = [];
  const winMerged = [];
  const macCtrl = createAutoSyncController({
    store: mac, credentials: account, transport: createDirectoryTransport(directory),
    drafts: true, intervalMs: 0, debounceMs: 0, onMerged: c => macMerged.push(...c),
  });
  const winCtrl = createAutoSyncController({
    store: win, credentials: account, transport: createDirectoryTransport(directory),
    drafts: true, intervalMs: 0, debounceMs: 0, onMerged: c => winMerged.push(...c),
  });
  macCtrl.start();
  winCtrl.start();
  assert.equal((await macCtrl.syncNow()).action, "pushed");
  assert.equal(directory.size, 1);
  // Repeated syncs produce zero duplicate files.
  assert.equal((await macCtrl.syncNow()).action, "noop");
  assert.equal((await macCtrl.syncNow({force: true})).action, "noop");
  assert.equal(directory.size, 1);
  // Win pulls cleanly.
  assert.equal((await winCtrl.syncNow()).action, "pushed");
  assert.deepEqual(win.raw("bookmark"), bookmark);
  assert.deepEqual(win.raw("draft"), mac.raw("draft"));
  assert(winMerged.includes(keys.bookmark));
  assert.equal(directory.size, 2);

  // Offline non-conflicting edits on both sides auto-merge cleanly.
  mac.put("retry", ["M01-1", "M30-2", "M02-1"]);
  win.put("review", {...win.raw("review"), items: {...win.raw("review").items, "W2": review}});
  assert.equal((await macCtrl.syncNow()).action, "pushed");
  assert.equal((await winCtrl.syncNow()).action, "pushed");
  assert.deepEqual(win.raw("retry"), ["M01-1", "M30-2", "M02-1"]);
  assert.ok(win.raw("review").items.W2);
  assert.equal((await macCtrl.syncNow()).action, "pushed");
  assert.ok(mac.raw("review").items.W2);

  // Sequential single-device edits propagate cleanly with zero false conflicts.
  const movedBookmark = {...bookmark, title: "课程地图 · 已移动到 B", fragment: "第二步"};
  mac.put("bookmark", movedBookmark);
  assert.equal((await macCtrl.syncNow()).action, "pushed");
  assert.equal((await winCtrl.syncNow()).action, "pushed");
  assert.deepEqual(win.raw("bookmark"), movedBookmark);
  for (const state of ["solo", "helped", "solo"]) {
    mac.put("drill", drills(state));
    assert.equal((await macCtrl.syncNow()).action, "pushed");
  }
  assert.equal((await winCtrl.syncNow()).action, "pushed");
  assert.deepEqual(win.raw("drill"), drills("solo"));
  assert.equal(winCtrl.getStatus().state, "idle");
  const winAfterSeq = await prepare(win, account, {drafts: true});
  assert.equal(winAfterSeq.conflicts.length, 0);
  // Restore original bookmark title for later checks.
  mac.put("bookmark", bookmark);
  assert.equal((await macCtrl.syncNow()).action, "pushed");
  assert.equal((await winCtrl.syncNow()).action, "pushed");

  // True concurrent conflict pauses auto-sync and preserves both versions.
  mac.put("drill", drills("retry"));
  win.put("drill", drills("helped"));
  assert.equal((await macCtrl.syncNow()).action, "pushed");
  const conflictRes = await winCtrl.syncNow();
  assert.equal(conflictRes.action, "conflict");
  assert.equal(winCtrl.getStatus().state, "paused_conflict");
  assert.equal(winCtrl.getStatus().pendingConflicts, 1);
  // Local record untouched while paused.
  assert.deepEqual(win.raw("drill"), drills("helped"));
  // Background syncNow() stays paused.
  assert.equal((await winCtrl.syncNow()).action, "paused_conflict");
  const pendingPlan = winCtrl.getPendingPlan();
  assert.equal(pendingPlan.newConflicts.length, 1);
  const retryIdx = pendingPlan.newConflicts[0].findIndex(r => r.value.state === "retry");
  assert(retryIdx >= 0);
  pendingPlan.newConflicts[0].unshift(...pendingPlan.newConflicts[0].splice(retryIdx, 1));
  await winCtrl.resolveAndResume(pendingPlan);
  assert.equal(winCtrl.getStatus().state, "idle");
  assert.deepEqual(win.raw("drill"), drills("retry"));
  // Peer mac adopts the retained alternative cleanly without falsely re-pausing, then both settle to noop.
  await macCtrl.syncNow({force: true});
  assert.equal(macCtrl.getStatus().state, "idle");
  assert.deepEqual(mac.raw("drill"), drills("retry"));
  assert.equal((await winCtrl.syncNow({force: true})).action, "noop");
  assert.equal((await macCtrl.syncNow({force: true})).action, "noop");
  const winVersions = await prepare(win, account, {drafts: true});
  assert.equal(winVersions.conflicts.length, 1);
  assert.deepEqual(winVersions.conflicts[0].map(r => r.value.state), ["retry", "helped"]);

  // Write failure leaves controller recoverable and creates no duplicate file.
  const sizeBeforeFail = directory.size;
  mac.put("retry", ["M01-1", "M30-2", "M02-1", "M08-1"]);
  directory.fail = "open";
  assert.equal((await macCtrl.syncNow()).action, "error");
  assert.equal(directory.size, sizeBeforeFail);
  directory.fail = null;
  assert.equal((await macCtrl.syncNow()).action, "pushed");
  assert.equal(directory.size, sizeBeforeFail + 1);

  // Stop prevents further writes and hides secrets from getStatus().
  const sizeAfterStop = directory.size;
  macCtrl.stop();
  winCtrl.stop();
  assert.equal(macCtrl.getStatus().running, false);
  const statusText = JSON.stringify(macCtrl.getStatus());
  for (const secret of [account.password, auth1.authToken, auth1.channelId, bookmark.title, "M01-1", "my private practice"]) {
    assert(!statusText.includes(secret), secret);
  }
  mac.put("retry", ["M99-1"]);
  assert.equal((await macCtrl.syncNow({force: true})).action, "stopped");
  assert.equal(directory.size, sizeAfterStop);

  // 4. Mock relay post-write network drop -> exact retry deduplication.
  const relayStore = new Map();
  let dropNextResponse = true;
  let lastSeenIdem = "";
  let lastSeenFile = "";
  const mockFetch = async (url, opts = {}) => {
    if (url.endsWith("/api/v1/health")) {
      return {ok: true, status: 200, json: async () => ({ok: true, format: "reading-library/progress/v2"})};
    }
    if (opts.method === "GET") {
      const list = [...relayStore.values()];
      return {
        ok: true, status: 200, headers: {get: () => '"mock-etag"'},
        json: async () => ({exists: list.length > 0, etag: "mock-etag", peers: list.map(v => ({payload: v.body}))}),
      };
    }
    if (opts.method === "PUT") {
      const idem = opts.headers["X-Idempotency-Key"];
      const file = decodeURIComponent(url.split("/").pop());
      noSecrets(opts.body);
      const dup = [...relayStore.values()].some(v => v.idem === idem || v.file === file);
      if (dropNextResponse) {
        dropNextResponse = false;
        lastSeenIdem = idem;
        lastSeenFile = file;
        relayStore.set(file, {file, idem, body: opts.body});
        throw new TypeError("Failed to fetch");
      }
      assert.equal(idem, lastSeenIdem);
      assert.equal(file, lastSeenFile);
      if (!dup) relayStore.set(file, {file, idem, body: opts.body});
      return {
        ok: true, status: dup ? 200 : 201,
        json: async () => ({status: dup ? "duplicate" : "created", deduplicated: dup, filename: file, revision_count: relayStore.size}),
      };
    }
    throw Error("unexpected request");
  };
  const relayDev = device();
  const relayCtrl = createAutoSyncController({
    store: relayDev,
    credentials: account,
    transport: createRelayTransport({
      baseUrl: "http://127.0.0.1:8767", channelId: auth1.channelId, authToken: auth1.authToken, fetchImpl: mockFetch,
    }),
    drafts: true, authToken: auth1.authToken, intervalMs: 0, debounceMs: 0,
  });
  relayCtrl.start();
  const dropped = await relayCtrl.syncNow();
  assert.equal(dropped.action, "error");
  assert.equal(relayCtrl.getStatus().state, "offline");
  assert.equal(relayStore.size, 1);
  const retried = await relayCtrl.syncNow();
  assert.equal(retried.action, "deduplicated");
  assert.equal(relayStore.size, 1);
  assert.equal(relayCtrl.getStatus().stats.dedupSkips >= 1, true);
  relayCtrl.stop();

  // 5. Digest stability and full wipe + backup restore.
  const digestA = await canonicalDigest((await prepare(win, account, {drafts: true})).groups);
  const backup = await (await prepare(win, account, {drafts: true})).apply(true);
  win.clear();
  assert.equal(win.size, 0);
  await (await prepare(win, account, {files: [backup.encrypted], drafts: true})).apply(false);
  const restored = await prepare(win, account, {drafts: true});
  assert.equal(await canonicalDigest(restored.groups), digestA);
  assert.equal(restored.conflicts.length, 1);
  assert.equal(await idempotencyKeyFor(auth1.authToken, digestA) !== "", true);
}

test().catch(error => { console.error(error); process.exitCode = 1; });
