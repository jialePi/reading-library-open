"use strict";
/*
 * A deliberately small, offline Python teaching language. Source is data.
 * The parser builds closures over the operations below. There is no JS code
 * generation, generic property access, module loader, IO or callback provided
 * by the learner. All names live in Maps. One disposable worker per attempt.
 */
const cases = [
  "0", "1,\t2", "\u300003\t,2\u00a0,3", "0, 0", "10, 0, 25", " 02, 7,7,1 ", "999999999,000000001",
  "", "  ", ",1", "1,", "1,,2", "1, ,2", "2,5,bad", "1 2", "1\t2", "1,\t,2", "-1",
  "+3", "1.5", "1_0", "２", "0000000000", "1000000000"
];

// Match str.strip, including U+001C–1F, and excluding U+FEFF.
const spaces = /[\p{White_Space}\u001c-\u001f]/u;
// Numeric_Type=Digit (Unicode 15). JS exposes Decimal_Number but not
// Numeric_Type. Circled and superscript digits pass isdigit, not int.
const digits = /^[\p{Nd}\u00b2\u00b3\u00b9\u1369-\u1371\u19da\u2070\u2074-\u2079\u2080-\u2089\u2460-\u2468\u2474-\u247c\u2488-\u2490\u24ea\u24f5-\u24fd\u24ff\u2776-\u277e\u2780-\u2788\u278a-\u2792\u{10a40}-\u{10a43}\u{10e60}-\u{10e68}\u{11052}-\u{1105a}\u{1f100}-\u{1f10a}]+$/u;
function decimalDigit(c) {
  if (c <= "9") return c;
  // Unicode decimal sets are consecutive 0..9 runs. Several runs may
  // be adjacent, for example the five mathematical styles.
  const point = c.codePointAt(0);
  let first = point;
  while (/\p{Nd}/u.test(String.fromCodePoint(first - 1))) first--;
  return String((point - first) % 10);
}
function stripped(s, chars, mode = "both") {
  // Test whole code points: two emoji can share a UTF-16 surrogate.
  const trim = chars == null ? null : new Set(chars);
  const blank = c => trim ? trim.has(c) : spaces.test(c);
  const points = trim ? [...s] : s;
  let a = 0, b = points.length;
  if (mode !== "right") while (a < b && blank(points[a])) a++;
  if (mode !== "left") while (b > a && blank(points[b - 1])) b--;
  return trim ? points.slice(a,b).join("") : s.slice(a,b);
}

function expected(raw, task) {
  const items = raw.split(",").map(t => stripped(t));
  if (!items.every(t => /^[0-9]{1,9}$/.test(t))) return "ValueError";
  const ns = items.map(Number), peak = Math.max(...ns);
  return task === "summarize" ? "(" + [ns.length, ns.reduce((a,b) => a+b), peak].join(", ") + ")"
                              : String(ns.indexOf(peak) + 1);
}

class Failure extends Error {
  constructor(reason, name, message, line) {
    super(message);
    Object.assign(this, {reason, name, line});
  }
}
// A Python exception value is distinct from the worker's control failures.
// Keep constructor identity so aliases work even when a built-in is shadowed.
const exceptionNames = new WeakMap();
const exceptionParents = new Map([
  ["Exception", null], ["ValueError", "Exception"], ["AssertionError", "Exception"], ["StopIteration", "Exception"],
  ["AttributeError", "Exception"], ["TypeError", "Exception"], ["NameError", "Exception"],
  ["UnboundLocalError", "NameError"], ["LookupError", "Exception"], ["IndexError", "LookupError"], ["KeyError", "LookupError"],
  ["ArithmeticError", "Exception"], ["ZeroDivisionError", "ArithmeticError"], ["OverflowError", "ArithmeticError"], ["RuntimeError", "Exception"]
]);
class PyException {
  constructor(name, args) {
    reserve(1 + args.length);
    this.name = name;
    this.args = args;
  }
}
function matchesException(type, handler) {
  let match = false;
  // Python validates the entire tuple, including entries after a match.
  for (const item of handler instanceof Tuple ? handler : [handler]) {
    tick();
    const expected = exceptionNames.get(item);
    if (!expected) runtime("TypeError", "except 后需要异常类型，例如 ValueError。请检查同名变量。");
    for (let t = type; t; t = exceptionParents.get(t)) {
      if (t === expected) match = true;
    }
  }
  return match;
}
let line, steps, space, output, handling, playback;
function fail(reason, name, message) { throw new Failure(reason, name, message, line); }
function syntax(s) { fail("syntax", "SyntaxError", s); }
function unsupported(s) { fail("unsupported", "Unsupported", s); }
function runtime(name, s) { fail("runtime", name, s); }
function isStopIteration(e) {
  return e instanceof Failure && e.reason === "runtime" && e.name === "StopIteration";
}
function tick() {
  if (--steps < 0) fail("timeout", "Timeout", "执行步数超限。检查循环条件和每轮的更新。");
}
function reserve(n, size = n) {
  space -= n;
  if (space < 0 || !Number.isSafeInteger(n) || size > 32768)
    fail("limit", "MemoryLimit", "数据量超过本练习的限制。检查字符串和列表的增长。");
}

const word = /^[\p{L}_][\p{L}\p{N}_]*$/u;
const floatToken = /^(?:\d+\.\d*|\.\d+)(?:[eE][+-]?\d+)?$|^\d+[eE][+-]?\d+$/;
const token = /\s+|#[^\n]*|f?"(?:[^"\\]|\\.)*"|f?'(?:[^'\\]|\\.)*'|[\p{L}_][\p{L}\p{N}_]*|(?:\d+\.\d*|\.\d+)(?:[eE][+-]?\d+)?|\d+[eE][+-]?\d+|\d+|->|==|!=|<=|>=|\/\/=|\*\*=|[-+*/%|^&]=|\/\/|\*\*|[-+*/%=.,()\[\]{}:<>|^&]/uy;
const blocked = new Set(["class", "async", "await", "with", "yield", "global",
  "nonlocal", "del", "lambda", "exec", "eval", "compile", "open", "__import__", "globals", "locals", "input"]);
const reserved = new Set(["def", "for", "while", "if", "elif", "else", "in", "not", "and", "or", "is", "as", "finally",
  "import", "from", "True", "False", "None", "continue", "break", "return", "try", "except", "raise", "assert", "pass"]);

function tokenize(source, fieldLine) {
  const rows = [], opens = [];
  for (const [i, raw] of source.replace(/\r\n?/g, "\n").split("\n").entries()) {
    line = fieldLine ?? i + 1;
    if (!fieldLine && /^\s*(?:#|$)/.test(raw)) continue;
    const pad = raw.match(/^[ \t]*/)[0];
    if (pad.includes("\t")) syntax("请把缩进里的制表符换成空格。");
    if (!opens.length) rows.push({tokens: [], line, indent: pad.length});
    for (let at = pad.length; at < raw.length;) {
      token.lastIndex = at;
      const t = token.exec(raw)?.[0];
      if (!t) syntax("无法识别「" + raw[at] + "」。检查英文引号、括号和符号。");
      at = token.lastIndex;
      if (fieldLine && t.startsWith("#")) syntax("单行 f 字符串的表达式内不能使用注释。");
      if (/^[\s#]/.test(t)) continue;
      if (blocked.has(t) || (t.startsWith("__") && t !== "__name__"))
        unsupported("练习区不支持 " + t + "。请用函数参数 raw 读取输入。");
      if (t === "(" || t === "[" || t === "{") opens.push({t,line});
      if ((t === ")" && opens.pop()?.t !== "(") || (t === "]" && opens.pop()?.t !== "[") ||
          (t === "}" && opens.pop()?.t !== "{")) syntax("括号不配对。");
      rows.at(-1).tokens.push(t);
    }
  }
  if (opens.length) { line = opens[0].line; syntax("还缺一个右括号。"); }
  return rows;
}

class Tuple extends Array {}
class PyDeque {
  constructor(maxlen = null) {
    this.items = [];
    this.maxlen = maxlen;
    this.version = 0;
  }
  push(value) {
    this.version++;
    if (this.maxlen === 0) return;
    if (this.maxlen != null && this.items.length === this.maxlen) this.items.shift();
    else reserve(1, this.items.length + 1);
    this.items.push(value);
  }
  unshift(value) {
    this.version++;
    if (this.maxlen === 0) return;
    if (this.maxlen != null && this.items.length === this.maxlen) this.items.pop();
    else reserve(1, this.items.length + 1);
    this.items.unshift(value);
  }
  *[Symbol.iterator]() {
    const startVersion = this.version;
    for (let i = 0; i < this.items.length; i++) {
      if (this.version !== startVersion)
        runtime("RuntimeError", "遍历双端队列时不能增删元素。");
      yield this.items[i];
    }
  }
}
class PyFloat {
  constructor(value) { this.value = value; }
}
const isNum = x => typeof x === "number" || typeof x === "boolean" || x instanceof PyFloat;
const asFloat = x => x instanceof PyFloat ? x.value : Number(x);
function formatFloat(v) {
  if (Number.isNaN(v)) return "nan";
  if (v === Infinity) return "inf";
  if (v === -Infinity) return "-inf";
  if (v === 0) return Object.is(v, -0) ? "-0.0" : "0.0";
  const sign = v < 0 ? "-" : "";
  const raw = String(Math.abs(v));
  const [mantissa, expPart] = raw.split(/[eE]/);
  let exp = expPart ? Number(expPart) : 0;
  let digits = mantissa.replace(".", "");
  const dot = mantissa.indexOf(".");
  if (dot >= 0) exp -= mantissa.length - dot - 1;
  digits = digits.replace(/^0+/, "");
  const sciExp = exp + digits.length - 1;
  if (sciExp >= 16 || sciExp < -4) {
    const trimmed = digits.replace(/0+$/, "");
    const body = trimmed.length > 1 ? trimmed[0] + "." + trimmed.slice(1) : trimmed;
    const eSign = sciExp < 0 ? "-" : "+";
    return sign + body + "e" + eSign + String(Math.abs(sciExp)).padStart(2, "0");
  }
  if (exp >= 0) return sign + digits + "0".repeat(exp) + ".0";
  const cut = digits.length + exp;
  if (cut > 0) return sign + digits.slice(0, cut) + "." + digits.slice(cut);
  return sign + "0." + "0".repeat(-cut) + digits;
}
function parseFloatStr(text) {
  const s = stripped(text);
  if (!s) runtime("ValueError", "这段文本不能转成浮点数。");
  const special = s.match(/^([+-]?)(?:(inf(?:inity)?)|(nan))$/i);
  if (special) {
    if (special[3]) return new PyFloat(NaN);
    return new PyFloat(special[1] === "-" ? -Infinity : Infinity);
  }
  // Reject invalid underscores matching Python float(): no leading/trailing _,
  // no __, and no _ adjacent to '.', 'e', 'E', '+', '-'.
  if (s.includes("_") && (/(?:^_|_$|__|_\.|_\s|\._|[eE]_|_[eE]|[+-]_|_[+-])/.test(s)))
    runtime("ValueError", "这段文本不能转成浮点数。");
  const clean = s.replaceAll("_", "");
  if (!/^[+-]?(?:(?:\d+\.\d*|\.\d+)(?:[eE][+-]?\d+)?|\d+(?:[eE][+-]?\d+)?)$/.test(clean))
    runtime("ValueError", "这段文本不能转成浮点数。");
  return new PyFloat(Number(clean));
}
const floatBuf = new ArrayBuffer(8);
const floatView = new DataView(floatBuf);
function roundFloatExact(v, ndigits) {
  if (!Number.isFinite(v) || v === 0) return new PyFloat(v);
  if (ndigits >= 325) return new PyFloat(v);
  if (ndigits <= -309) return new PyFloat(v < 0 ? -0.0 : 0.0);
  floatView.setFloat64(0, v, false);
  const bits = floatView.getBigUint64(0, false);
  const sign = (bits >> 63n) === 1n;
  const expBits = Number((bits >> 52n) & 0x7ffn);
  const frac = bits & ((1n << 52n) - 1n);
  const m = expBits === 0 ? frac : (1n << 52n) | frac;
  const e = expBits === 0 ? -1074 : expBits - 1075;
  if (ndigits >= 0 && e >= 0) return new PyFloat(v);
  let num, den;
  if (ndigits >= 0) {
    num = m * (10n ** BigInt(ndigits));
    den = 1n << BigInt(-e);
  } else {
    num = m;
    den = 10n ** BigInt(-ndigits);
    if (e >= 0) num <<= BigInt(e);
    else den <<= BigInt(-e);
  }
  let q = num / den;
  const twoR = (num % den) * 2n;
  if (twoR > den || (twoR === den && (q & 1n) === 1n)) q += 1n;
  if (q === 0n) return new PyFloat(sign ? -0.0 : 0.0);
  const prefix = sign ? "-" : "";
  if (ndigits === 0) return new PyFloat(Number(prefix + q.toString()));
  if (ndigits > 0) {
    const digits = q.toString().padStart(ndigits + 1, "0");
    return new PyFloat(Number(prefix + digits.slice(0, -ndigits) + "." + digits.slice(-ndigits)));
  }
  return new PyFloat(Number(prefix + q.toString() + "e" + (-ndigits)));
}
function roundIntNdigits(n, ndigits) {
  if (ndigits >= 0) return integer(n);
  const p = -ndigits;
  if (p > 20) return 0;
  const neg = n < 0;
  const num = BigInt(Math.abs(n));
  const den = 10n ** BigInt(p);
  let q = num / den;
  const twoR = (num % den) * 2n;
  if (twoR > den || (twoR === den && (q & 1n) === 1n)) q += 1n;
  return integer(Number(neg ? -q * den : q * den));
}
const objectIds = new WeakMap();
let nextObjectId = 1;
function pyKey(v) {
  if (v === null) return "N";
  if (typeof v === "boolean" || typeof v === "number") return "I:" + Number(v);
  if (v instanceof PyFloat) {
    if (Number.isNaN(v.value)) {
      let id = objectIds.get(v);
      if (!id) { id = nextObjectId++; objectIds.set(v, id); }
      return "O:" + id;
    }
    if (Number.isSafeInteger(v.value)) return "I:" + Number(v.value);
    return "F:" + v.value;
  }
  if (typeof v === "string") return "S:" + v;
  if (v instanceof PyRange)
    return "R:" + v.length + ":" + (v.length ? v.start : 0) + ":" + (v.length > 1 ? v.step : 0);
  if (v instanceof Tuple)
    return "T:" + JSON.stringify(Array.from(v, item => pyKey(item)));
  if (typeof v === "function" || v instanceof PyException || v instanceof LessonNode) {
    let id = objectIds.get(v);
    if (!id) { id = nextObjectId++; objectIds.set(v, id); }
    return "O:" + id;
  }
  runtime("TypeError", "列表、字典、集合和 deque 不能作为字典键或集合元素。");
}
class PyDict {
  constructor() {
    this.entries = new Map();
    this.version = 0;
  }
  set(k, v) {
    const hk = pyKey(k);
    const cur = this.entries.get(hk);
    if (cur) cur.value = v;
    else {
      reserve(2, this.entries.size + 1);
      this.entries.set(hk, {key: k, value: v});
      this.version++;
    }
  }
  has(k) { return this.entries.has(pyKey(k)); }
  get(k, fallback = null) {
    const cur = this.entries.get(pyKey(k));
    return cur ? cur.value : fallback;
  }
  delete(k) {
    const hk = pyKey(k);
    if (!this.entries.has(hk)) return false;
    this.entries.delete(hk);
    this.version++;
    return true;
  }
  *[Symbol.iterator]() {
    const startVersion = this.version;
    for (const entry of this.entries.values()) {
      if (this.version !== startVersion)
        runtime("RuntimeError", "遍历字典时不能增删键。");
      yield entry.key;
    }
    if (this.version !== startVersion)
      runtime("RuntimeError", "遍历字典时不能增删键。");
  }
}
class PyDictView {
  constructor(dict, kind) {
    this.dict = dict;
    this.kind = kind;
  }
  *[Symbol.iterator]() {
    const startVersion = this.dict.version;
    for (const entry of this.dict.entries.values()) {
      if (this.dict.version !== startVersion)
        runtime("RuntimeError", "遍历字典视图时不能增删键。");
      if (this.kind === "keys") yield entry.key;
      else if (this.kind === "values") yield entry.value;
      else yield Tuple.of(entry.key, entry.value);
    }
    if (this.dict.version !== startVersion)
      runtime("RuntimeError", "遍历字典视图时不能增删键。");
  }
}
class PySet {
  constructor() {
    this.entries = new Map();
    this.version = 0;
  }
  add(v) {
    const hk = pyKey(v);
    if (!this.entries.has(hk)) {
      reserve(1, this.entries.size + 1);
      this.entries.set(hk, v);
      this.version++;
    }
  }
  has(v) { return this.entries.has(pyKey(v)); }
  delete(v) {
    const hk = pyKey(v);
    if (!this.entries.has(hk)) return false;
    this.entries.delete(hk);
    this.version++;
    return true;
  }
  *[Symbol.iterator]() {
    const startVersion = this.version;
    for (const value of this.entries.values()) {
      if (this.version !== startVersion)
        runtime("RuntimeError", "遍历集合时不能增删元素。");
      yield value;
    }
    if (this.version !== startVersion)
      runtime("RuntimeError", "遍历集合时不能增删元素。");
  }
}
const isSetLike = x => x instanceof PySet || (x instanceof PyDictView && x.kind !== "values");
const truth = x => Array.isArray(x) || x instanceof PyRange ? x.length > 0 :
  x instanceof PyDeque ? x.items.length > 0 :
  x instanceof PyDict || x instanceof PySet ? x.entries.size > 0 :
  x instanceof PyDictView ? x.dict.entries.size > 0 :
  x instanceof PyFloat ? x.value !== 0 : Boolean(x);
function integer(n) {
  // Arithmetic (including sum of predicates) accepts Python booleans.
  // Keep the final exercise return-type checks strict.
  if (typeof n === "boolean") return Number(n);
  if (Number.isSafeInteger(n)) return n;
  if (typeof n === "number") fail("limit", "IntegerLimit", "本练习只支持绝对值不超过 2⁵³−1 的整数。");
  runtime("TypeError", "这里需要整数。");
}
// A range can be traversed repeatedly but cannot be modified like a list.
// Keep the exercise's size limit even though we no longer allocate an array.
class PyRange {
  constructor(start, stop, step) {
    if (!step) runtime("ValueError", "range 的步长不能为 0。");
    Object.assign(this, {start, stop, step});
    // The distance between two supported integers can exceed 2^53 - 1.
    const distance = (BigInt(stop) - BigInt(start)) * BigInt(Math.sign(step));
    this.length = distance > 0n ? Number((distance - 1n) / BigInt(Math.abs(step)) + 1n) : 0;
    reserve(this.length);
  }
  at(i) {
    return this.valueAt(i < 0 ? this.length + i : i);
  }
  valueAt(offset) {
    return integer(Number(BigInt(this.start) + BigInt(offset) * BigInt(this.step)));
  }
  *[Symbol.iterator]() {
    for (let i = 0; i < this.length; i++) yield this.at(i);
  }
  toString() {
    return "range(" + this.start + ", " + this.stop + (this.step === 1 ? "" : ", " + this.step) + ")";
  }
}
// These iterators are internal data, not user-visible JS objects. Leaving a
// loop early must keep the remaining items available to the next consumer.
class PyIterator {
  constructor(source, project) {
    reserve(1);
    this.source = source[Symbol.iterator]();
    this.project = project;
  }
  [Symbol.iterator]() { return this; }
  next() {
    tick();
    const item = this.source.next();
    if (!item.done && this.project) {
      try { item.value = this.project(item.value); }
      catch (e) {
        // A map callback may itself exhaust an iterator. End this traversal
        // without closing the source: a later next() can still advance it.
        if (isStopIteration(e)) return {done:true, error:e};
        throw e;
      }
    }
    return item;
  }
}
class PyGenerator extends PyIterator {
  constructor(source) {
    super(source);
    this.definition = line;
  }
  next() {
    if (this.running) runtime("ValueError", "生成器不能在运行中再次读取自己。");
    this.running = true;
    const caller = line;
    line = this.definition;
    try { return super.next(); }
    catch (e) {
      // Unlike normal exhaustion, StopIteration escaping a generator's
      // body becomes RuntimeError (PEP 479), even with next(g, default).
      if (isStopIteration(e)) runtime("RuntimeError", "生成器表达式内部的迭代器已用完。请检查 next 的默认值。");
      throw e;
    }
    finally { this.running = false; line = caller; }
  }
}
function iterable(x) {
  return x instanceof PyIterator || x instanceof PyDeque || x instanceof PyDict ||
    x instanceof PyDictView || x instanceof PySet ? x : seq(x);
}
function parallelRows(values, strict = false) {
  // Acquire iterators now, but consume each row from left to right only on
  // demand. Keep partial consumption on exhaustion or callback failure.
  const inputs = values.map(value => iterable(value)[Symbol.iterator]());
  return {
    [Symbol.iterator]() { return this; },
    next() {
      if (!inputs.length) return {done:true};
      const row = new Tuple();
      for (const input of inputs) {
        tick();
        const item = input.next();
        if (item.done) {
          // If the first input ends, strict zip probes later inputs only
          // until it finds an excess item. A subsequent next() may retry.
          if (strict && (row.length || inputs.some((other,i) => i > 0 && !other.next().done)))
            runtime("ValueError", "zip 的输入长度不同。请检查并排读取的各组数据。");
          return {done:true};
        }
        append(row,item.value);
      }
      return {done:false,value:row};
    }
  };
}
function seq(x) {
  if (x instanceof PyIterator)
    runtime("TypeError", "迭代器不能直接取长度或按下标读取。需要重复使用时，请先用 list(...) 保存。");
  if (Array.isArray(x) || x instanceof PyRange) return x;
  if (typeof x === "string") { reserve(x.length); return [...x]; }
  runtime("TypeError", "这里需要文本、列表、元组或 range。");
}
function position(items, key) {
  const index = integer(key);
  if (index >= items.length || index < -items.length) runtime("IndexError","下标越界。列表从 0 开始。");
  return index < 0 ? items.length + index : index;
}
function readItem(value, key) {
  if (value instanceof PyDeque) return value.items[position(value.items, key)];
  if (value instanceof PyDict) {
    const entry = value.entries.get(pyKey(key));
    if (!entry) runtime("KeyError", show(key, true));
    return entry.value;
  }
  if (value instanceof PySet || value instanceof PyDictView)
    runtime("TypeError", "集合和字典视图不支持下标访问。");
  const items = seq(value);
  return items.at(position(items,key));
}
function writeItem({items,key,nodeField}, value) {
  if (nodeField) {
    if (!(items instanceof LessonNode) || items.tree || nodeField !== "next")
      runtime("AttributeError", "只能修改链表节点的 next。");
    if (value !== null && (!(value instanceof LessonNode) || value.tree))
      runtime("TypeError", "next 必须指向链表节点或 None。");
    items.next = value;
    return;
  }
  // Never write a JS property named by user code. Only replace an existing
  // list or deque element at a checked integer position, or set a dict key.
  if (items instanceof PyDict) {
    items.set(key, value);
    return;
  }
  if (items instanceof PyDeque) {
    items.items[position(items.items, key)] = value;
    return;
  }
  if (!Array.isArray(items) || items instanceof Tuple)
    runtime("TypeError", "只能按下标修改列表、deque 或字典。");
  items[position(items,key)] = value;
}
function sliced(value, start, stop, stride) {
  if (value instanceof PyDeque || value instanceof PyDict || value instanceof PySet || value instanceof PyDictView)
    runtime("TypeError", "这种容器不支持切片。");
  const items = seq(value);
  const step = stride == null ? 1 : integer(stride);
  if (!step) runtime("ValueError", "切片的步长不能为 0。");
  // With a negative stride, the default stop is before element zero.
  // In contrast, an explicit -1 denotes the last element.
  const low = step < 0 ? -1 : 0, high = items.length + low;
  function bound(n, fallback) {
    if (n == null) return fallback;
    n = integer(n);
    return n < 0 ? Math.max(low, items.length + n) : Math.min(high, n);
  }
  const first = bound(start, step < 0 ? high : low);
  const end = bound(stop, step < 0 ? low : high);
  if (items instanceof PyRange)
    return new PyRange(items.valueAt(first), items.valueAt(end), integer(items.step * step));
  const result = items instanceof Tuple ? new Tuple() : [];
  for (let i = first; step > 0 ? i < end : i > end; i += step) append(result,items[i]);
  return typeof value === "string" ? result.join("") : result;
}
function append(target, item) {
  reserve(1, target.length + 1);
  target.push(item);
}
function collect(x, limit = Infinity) {
  if (Array.isArray(x) || typeof x === "string") return seq(x);
  const values = [];
  for (const item of iterable(x)) {
    append(values,item);
    if (values.length === limit) break;
  }
  return values;
}
function quoted(text) {
  // Container displays and !r use Python string literals, not JSON strings.
  const quote = text.includes("'") && !text.includes('"') ? '"' : "'";
  const value = text.replace(/['"\\\p{C}\p{Z}]/gu, c => {
    if (c === quote || c === "\\") return "\\" + c;
    if (c === "'" || c === '"' || c === " ") return c;
    if (c === "\t") return "\\t";
    if (c === "\n") return "\\n";
    if (c === "\r") return "\\r";
    const point = c.codePointAt(0);
    const digits = point.toString(16);
    if (point <= 255) return "\\x" + digits.padStart(2, "0");
    if (point <= 65535) return "\\u" + digits.padStart(4, "0");
    return "\\U" + digits.padStart(8, "0");
  });
  return quote + value + quote;
}
function show(x, repr = false, active = new Set()) {
  tick();
  if (x instanceof LessonNode) return x.label();
  if (x === null) return "None";
  if (typeof x === "boolean") return x ? "True" : "False";
  if (x instanceof PyFloat) return formatFloat(x.value);
  if (typeof x === "string") {
    reserve(x.length);
    return repr ? quoted(x) : x;
  }
  if (x instanceof PyException) {
    if (!repr && !x.args.length) return "";
    if (!repr && x.args.length === 1) return show(x.args[0], x.name === "KeyError", active);
    const text = (repr ? x.name : "") + "(" + x.args.map(v => show(v, true, active)).join(", ") + ")";
    reserve(text.length);
    return text;
  }
  if (exceptionNames.has(x)) return "<class '" + exceptionNames.get(x) + "'>";
  if (Array.isArray(x)) {
    reserve(x.length);
    if (active.has(x)) return x instanceof Tuple ? "(...)" : "[...]";
    active.add(x);
    const parts = Array.from(x, v => show(v, true, active));
    active.delete(x);
    const text = parts.join(", ");
    reserve(text.length);
    return x instanceof Tuple ? "(" + text + (x.length === 1 ? "," : "") + ")" : "[" + text + "]";
  }
  if (x instanceof PyDeque) {
    reserve(x.items.length);
    if (active.has(x)) return "[...]";
    active.add(x);
    const parts = Array.from(x.items, v => show(v, true, active));
    active.delete(x);
    const text = parts.join(", ");
    reserve(text.length);
    return "deque([" + text + "]" + (x.maxlen == null ? "" : ", maxlen=" + x.maxlen) + ")";
  }
  if (x instanceof PyDict) {
    reserve(x.entries.size);
    if (active.has(x)) return "{...}";
    active.add(x);
    const parts = Array.from(x.entries.values(), e => show(e.key, true, active) + ": " + show(e.value, true, active));
    active.delete(x);
    const text = parts.join(", ");
    reserve(text.length);
    return "{" + text + "}";
  }
  if (x instanceof PySet) {
    reserve(x.entries.size);
    if (!x.entries.size) return "set()";
    if (active.has(x)) return "set(...)";
    active.add(x);
    const parts = Array.from(x.entries.values(), v => show(v, true, active));
    active.delete(x);
    const text = parts.join(", ");
    reserve(text.length);
    return "{" + text + "}";
  }
  if (x instanceof PyDictView) {
    reserve(x.dict.entries.size);
    if (active.has(x.dict)) return "dict_" + x.kind + "([...])";
    active.add(x.dict);
    const parts = Array.from(x.dict.entries.values(), e => {
      if (x.kind === "keys") return show(e.key, true, active);
      if (x.kind === "values") return show(e.value, true, active);
      return "(" + show(e.key, true, active) + ", " + show(e.value, true, active) + ")";
    });
    active.delete(x.dict);
    const text = parts.join(", ");
    reserve(text.length);
    return "dict_" + x.kind + "([" + text + "])";
  }
  if (x instanceof PyIterator) unsupported("要查看迭代器的内容，请打印 list(...)。");
  if (typeof x === "function") return "<function>";
  const text = String(x);
  reserve(text.length);
  return text;
}
function arity(args, min, max = min) {
  if (args.length < min || args.length > max) runtime("TypeError", "请检查调用时的参数个数。");
}
// Bind after evaluating all arguments, using the function that actually ran
// (which may be an alias). A null slot denotes a positional-only parameter.
function bindKeywords(args, keywords, params = []) {
  if (!keywords) return;
  const size = args.length + keywords.size;
  for (const [name,value] of keywords) {
    tick();
    const i = params.indexOf(name);
    if (i < 0) runtime("TypeError", "没有名为 " + name + " 的关键字参数。");
    if (Object.hasOwn(args,i)) runtime("TypeError", "参数 " + name + " 被重复赋值。");
    args[i] = value;
  }
  if (args.length !== size) runtime("TypeError", "缺少参数，请检查函数定义。");
}
function sameSequence(a, b) {
  if (a instanceof PyDeque && b instanceof PyDeque) return true;
  return Array.isArray(a) && Array.isArray(b) && (a instanceof Tuple) === (b instanceof Tuple);
}
// Only the first unequal pair needs to support ordering. Tracking active
// pairs allows both sequences to share a sublist, even a cyclic one.
function compareSequences(a, b, ordered, parent) {
  if (a === b) return !ordered;
  const xs = a instanceof PyDeque ? a.items : a, ys = b instanceof PyDeque ? b.items : b;
  if (!ordered && xs.length !== ys.length) return false;
  for (let frame = parent; frame; frame = frame.parent) {
    tick();
    if (frame.a === a && frame.b === b)
      fail("limit", "RecursionLimit", "比较遇到循环引用。请检查列表是否间接包含自身。");
  }
  const frame = {a, b, parent};
  for (let i = 0; i < Math.min(xs.length,ys.length); i++) {
    if (!equal(xs[i],ys[i],frame)) return ordered && before(xs[i],ys[i],frame);
  }
  return ordered ? xs.length < ys.length : true;
}
function equalDicts(a, b, parent) {
  if (a === b) return true;
  if (a.entries.size !== b.entries.size) return false;
  for (let frame = parent; frame; frame = frame.parent) {
    tick();
    if (frame.a === a && frame.b === b)
      fail("limit", "RecursionLimit", "比较遇到循环引用。请检查容器是否间接包含自身。");
  }
  const frame = {a, b, parent};
  for (const [hk, entry] of a.entries) {
    tick();
    const other = b.entries.get(hk);
    if (!other || !equal(entry.value, other.value, frame)) return false;
  }
  return true;
}
function setLikeSize(x) {
  return x instanceof PySet ? x.entries.size : x.dict.entries.size;
}
function setLikeHas(x, item) {
  if (x instanceof PySet) return x.has(item);
  if (x.kind === "keys") return x.dict.has(item);
  if (!(item instanceof Tuple) || item.length !== 2) return false;
  const entry = x.dict.entries.get(pyKey(item[0]));
  return Boolean(entry && equal(item[1], entry.value));
}
function isSubset(a, b) {
  if (isSetLike(a) && isSetLike(b) && setLikeSize(a) > setLikeSize(b)) return false;
  for (const item of iterable(a)) {
    tick();
    if (!setLikeHas(b, item)) return false;
  }
  return true;
}
function setCombine(op, a, b) {
  const out = new PySet();
  if (op === "|") {
    for (const item of iterable(a)) { tick(); out.add(item); }
    for (const item of iterable(b)) { tick(); out.add(item); }
  } else if (op === "&") {
    const right = b instanceof PySet ? b : (() => { const s = new PySet(); for (const x of iterable(b)) { tick(); s.add(x); } return s; })();
    for (const item of iterable(a)) { tick(); if (right.has(item)) out.add(item); }
  } else if (op === "-") {
    const right = b instanceof PySet ? b : (() => { const s = new PySet(); for (const x of iterable(b)) { tick(); s.add(x); } return s; })();
    for (const item of iterable(a)) { tick(); if (!right.has(item)) out.add(item); }
  } else {
    const left = new PySet(), right = new PySet();
    for (const item of iterable(a)) { tick(); left.add(item); }
    for (const item of iterable(b)) { tick(); right.add(item); }
    for (const item of left) { tick(); if (!right.has(item)) out.add(item); }
    for (const item of right) { tick(); if (!left.has(item)) out.add(item); }
  }
  return out;
}
function updateDict(target, args, keywords) {
  arity(args, 0, 1);
  if (args.length) {
    const src = args[0];
    if (src instanceof PyDict) {
      const items = src === target ? Array.from(src.entries.values()) : src.entries.values();
      for (const entry of items) { tick(); target.set(entry.key, entry.value); }
    } else {
      for (const item of iterable(src)) {
        tick();
        const pair = collect(item, 3);
        if (pair.length !== 2) runtime("ValueError", "字典需要长度为 2 的键值对序列。");
        target.set(pair[0], pair[1]);
      }
    }
  }
  if (keywords) for (const [k, v] of keywords) { tick(); target.set(k, v); }
}
function equal(a, b, parent) {
  tick();
  if (a instanceof PyFloat && b instanceof PyFloat) return a.value === b.value;
  if (a === b) return true;
  if (a instanceof PyRange && b instanceof PyRange)
    return a.length === b.length && (!a.length || (a.start === b.start && (a.length === 1 || a.step === b.step)));
  if (a instanceof PyDict && b instanceof PyDict) return equalDicts(a, b, parent);
  if (a instanceof PyDictView && b instanceof PyDictView && a.kind === "items" && b.kind === "items")
    return equalDicts(a.dict, b.dict, parent);
  if (isSetLike(a) && isSetLike(b)) {
    if (setLikeSize(a) !== setLikeSize(b)) return false;
    if (b instanceof PyDictView && b.kind === "items") return isSubset(b, a);
    return isSubset(a, b);
  }
  if (sameSequence(a,b)) return compareSequences(a,b,false,parent);
  if (isNum(a) && isNum(b)) return asFloat(a) === asFloat(b);
  return a === b;
}
function before(a, b, parent) {
  tick();
  if (sameSequence(a,b)) return compareSequences(a,b,true,parent);
  if (typeof a === "string" && typeof b === "string") {
    // Python compares Unicode code points. JS < compares UTF-16 units.
    for (let i = 0; i < Math.min(a.length,b.length);) {
      tick();
      const x = a.codePointAt(i), y = b.codePointAt(i);
      if (x !== y) return x < y;
      i += x > 0xffff ? 2 : 1;
    }
    return a.length < b.length;
  }
  if (isNum(a) && isNum(b)) return asFloat(a) < asFloat(b);
  runtime("TypeError", "这两个值不能比较大小。列表与元组不能混合排序，首对不同的元素也要能比较。");
}
function compare(op, a, b) {
  if (op === "==") return equal(a,b);
  if (op === "!=") return !equal(a,b);
  if (op === "is" || op === "is not") {
    // Numbers and strings are stored by value. CPython can also reuse
    // immutable tuples. Don't guess their identity from value equality.
    if ((typeof a === typeof b && ["number","string"].includes(typeof a)) ||
        (a instanceof PyFloat && b instanceof PyFloat) ||
        (a instanceof Tuple && b instanceof Tuple))
      unsupported("比较整数、浮点数、文本或元组的值请用 == 或 !=。要检查它们的对象身份，请用本机 Python。");
    return op === "is" ? a === b : a !== b;
  }
  if (op === "in" || op === "not in") {
    if (typeof b === "string" && typeof a !== "string") runtime("TypeError", "文本只能查找文本。");
    if (typeof b === "string") return b.includes(a) === (op === "in");
    if (b instanceof PyDict || b instanceof PySet) return b.has(a) === (op === "in");
    if (b instanceof PyDictView && b.kind !== "values") return setLikeHas(b, a) === (op === "in");
    for (const item of iterable(b)) if (equal(a,item)) return op === "in";
    return op === "not in";
  }
  if (isSetLike(a) && isSetLike(b)) {
    if (op === "<=") return isSubset(a, b);
    if (op === "<") return setLikeSize(a) < setLikeSize(b) && isSubset(a, b);
    if (op === ">=") return isSubset(b, a);
    return setLikeSize(a) > setLikeSize(b) && isSubset(b, a);
  }
  if (isNum(a) && isNum(b)) {
    const x = asFloat(a), y = asFloat(b);
    if (op === "<") return x < y;
    if (op === "<=") return x <= y;
    if (op === ">") return x > y;
    return x >= y;
  }
  if (op === "<") return before(a,b);
  if (op === ">") return before(b,a);
  return op === "<=" ? !before(b,a) : !before(a,b);
}
function powInt(base, exp) {
  let result = 1, b = base, e = BigInt(exp);
  while (e > 0n) {
    tick();
    if (e & 1n) result = integer(result * b);
    e >>= 1n;
    if (e > 0n) b = integer(b * b);
  }
  return result;
}
function arithmetic(op, a, b) {
  if (op === "+" && typeof a === "string" && typeof b === "string") {
    reserve(a.length + b.length);
    return a + b;
  }
  if (op === "+" && Array.isArray(a) && Array.isArray(b) &&
      (a instanceof Tuple) === (b instanceof Tuple)) {
    reserve(a.length + b.length);
    return a.concat(b);
  }
  if (op === "+" && a instanceof PyDeque && b instanceof PyDeque) {
    const out = new PyDeque(a.maxlen);
    for (const item of a.items) out.push(item);
    for (const item of b.items) out.push(item);
    return out;
  }
  if (op === "*" && a instanceof PyDeque) {
    const times = Math.max(0, integer(b));
    const out = new PyDeque(a.maxlen);
    if (times && a.items.length && a.maxlen !== 0) {
      const copies = a.maxlen != null ? Math.min(times, Math.ceil(a.maxlen / a.items.length)) : times;
      for (let i = 0; i < copies; i++) {
        tick();
        for (const item of a.items) out.push(item);
      }
    }
    return out;
  }
  if (op === "*" && b instanceof PyDeque) return arithmetic("*", b, a);
  if (op === "*" && (typeof a === "string" || Array.isArray(a))) {
    const times = Math.max(0, integer(b));
    reserve(times * a.length);
    if (typeof a === "string") return a.repeat(times);
    if (!a.length) return a.slice();
    const out = a.slice(0,0);
    for (let i = 0; i < times; i++) out.push(...a);
    return out;
  }
  if (op === "*" && (typeof b === "string" || Array.isArray(b))) return arithmetic("*", b, a);
  if (op === "|" && a instanceof PyDict && b instanceof PyDict) {
    const out = new PyDict();
    updateDict(out, [a]);
    updateDict(out, [b]);
    return out;
  }
  if (["|", "&", "-", "^"].includes(op) &&
      ((a instanceof PySet && b instanceof PySet) ||
       (a instanceof PyDictView && a.kind !== "values") ||
       (b instanceof PyDictView && b.kind !== "values"))) {
    return setCombine(op, a, b);
  }
  if (op === "/" && isNum(a) && isNum(b)) {
    const x = asFloat(a), y = asFloat(b);
    if (y === 0) runtime("ZeroDivisionError", "除数不能是 0。");
    return new PyFloat(x / y);
  }
  if (op === "**" && isNum(a) && isNum(b)) {
    if (a instanceof PyFloat || b instanceof PyFloat || asFloat(b) < 0) {
      const x = asFloat(a), y = asFloat(b);
      if (x === 0 && y < 0) runtime("ZeroDivisionError", "0 不能取负指数。");
      if (x < 0 && Number.isFinite(y) && !Number.isInteger(y)) unsupported("练习区不支持复数运算。");
      const r = Math.pow(x, y);
      if (!Number.isFinite(r) && Number.isFinite(x) && Number.isFinite(y))
        runtime("OverflowError", "浮点数结果溢出。");
      return new PyFloat(r);
    }
    return powInt(integer(a), integer(b));
  }
  if (isNum(a) && isNum(b) && (a instanceof PyFloat || b instanceof PyFloat) &&
      ["+", "-", "*", "//", "%"].includes(op)) {
    const x = asFloat(a), y = asFloat(b);
    if (op === "+") return new PyFloat(x + y);
    if (op === "-") return new PyFloat(x - y);
    if (op === "*") return new PyFloat(x * y);
    if (y === 0) runtime("ZeroDivisionError", "除数不能是 0。");
    if (Number.isNaN(x) || Number.isNaN(y)) return new PyFloat(NaN);
    if (op === "//") {
      const q = Math.floor(x / y);
      return new PyFloat(q === 0 && (x < 0) !== (y < 0) ? -0 : q);
    }
    let r = x % y;
    if (r !== 0 && (r < 0) !== (y < 0)) r += y;
    if (r === 0 && y < 0) r = -0;
    return new PyFloat(r);
  }
  const bothBool = typeof a === "boolean" && typeof b === "boolean";
  a = integer(a); b = integer(b);
  if (op === "+") return integer(a + b);
  if (op === "-") return integer(a - b);
  if (op === "*") return integer(a * b);
  if (op === "|") return bothBool ? Boolean(a | b) : integer(Number(BigInt(a) | BigInt(b)));
  if (op === "&") return bothBool ? Boolean(a & b) : integer(Number(BigInt(a) & BigInt(b)));
  if (op === "^") return bothBool ? Boolean(a ^ b) : integer(Number(BigInt(a) ^ BigInt(b)));
  if (b === 0) runtime("ZeroDivisionError", "除数不能是 0。");
  if (op === "//") return integer(Math.floor(a / b));
  if (op === "%") {
    // Reconstructing the remainder from b * floor(a / b) can round the
    // product outside the safe integer range. Python follows the divisor's sign.
    const r = a % b;
    if (r === 0) return 0;
    return (r < 0) === (b < 0) ? r : r + b;
  }
  unsupported("练习区只支持整数和浮点数运算。");
}
function augmented(op, left, right) {
  if (left instanceof PyRange)
    runtime("TypeError", "range 不支持这种运算。需要修改内容时，请先用 list(...) 保存。");
  if (left instanceof PyDict && op === "|") {
    updateDict(left, [right]);
    return left;
  }
  if (left instanceof PySet && ["|", "&", "-", "^"].includes(op)) {
    if (!(right instanceof PySet)) runtime("TypeError", "集合复合运算右侧需要另一个集合。");
    const next = setCombine(op, left, right);
    const changed = next.entries.size !== left.entries.size ||
      Array.from(left.entries.keys()).some(hk => !next.entries.has(hk));
    left.entries = next.entries;
    if (changed) left.version++;
    return left;
  }
  if (left instanceof PyDeque && (op === "+" || op === "*")) {
    if (op === "+") {
      if (right === left) {
        const copy = left.items.slice();
        for (const item of copy) left.push(item);
      } else {
        for (const item of iterable(right)) left.push(item);
      }
      return left;
    }
    const times = Math.max(0, integer(right));
    if (!times || left.maxlen === 0 || !left.items.length) {
      if (left.items.length) { left.items.length = 0; left.version++; }
      return left;
    }
    const copy = left.items.slice();
    const copies = left.maxlen != null ? Math.min(times, Math.ceil(left.maxlen / copy.length)) : times;
    left.items.length = 0;
    for (let i = 0; i < copies; i++) {
      tick();
      for (const item of copy) left.push(item);
    }
    return left;
  }
  if (!Array.isArray(left) || left instanceof Tuple || op === "-" || op === "/" || op === "//" || op === "%" ||
      op === "**" || op === "|" || op === "&" || op === "^")
    return arithmetic(op,left,right);
  // For list += itself, repeat the original items once, never iterate a
  // growing destination. Ordinary + and * still allocate a separate list.
  if (op === "+" && left !== right) {
    for (const item of iterable(right)) append(left,item);
  } else {
    const repeated = arithmetic("*",left,op === "+" ? 2 : right);
    left.length = 0;
    for (const item of repeated) left.push(item);
  }
  return left;
}
function pythonSort(items, keywords, mutate) {
  const rev = truth(keywords?.get("reverse"));
  const keyFn = keywords?.get("key");
  const copy = items.slice();
  reserve(copy.length);
  if (mutate) items.length = 0;
  let ordered;
  try {
    const entries = copy.map(value => {
      tick();
      return {value, rank: keyFn == null ? value : invoke(keyFn, [value])};
    });
    if (rev) entries.reverse();
    const buf = new Array(entries.length);
    function mergeSort(lo, hi) {
      if (hi - lo <= 1) return;
      const mid = (lo + hi) >> 1;
      mergeSort(lo, mid);
      mergeSort(mid, hi);
      let i = lo, j = mid, k = lo;
      while (i < mid && j < hi) {
        tick();
        if (before(entries[j].rank, entries[i].rank)) buf[k++] = entries[j++];
        else buf[k++] = entries[i++];
      }
      while (i < mid) buf[k++] = entries[i++];
      while (j < hi) buf[k++] = entries[j++];
      for (let t = lo; t < hi; t++) entries[t] = buf[t];
    }
    mergeSort(0, entries.length);
    if (rev) entries.reverse();
    ordered = entries.map(entry => entry.value);
  } catch (e) {
    if (mutate) {
      items.length = 0;
      items.push(...copy);
    }
    throw e;
  }
  if (mutate) {
    const mutated = items.length > 0;
    items.length = 0;
    items.push(...ordered);
    if (mutated) runtime("ValueError", "排序过程中修改了列表。");
    return null;
  }
  return ordered;
}
function builtin(name, args, keywords) {
  if (keywords) {
    if (name === "enumerate") bindKeywords(args,keywords,["iterable","start"]);
    else if (name === "sum") bindKeywords(args,keywords,[null,"start"]);
    else if (name === "int") bindKeywords(args,keywords,[null,"base"]);
    else if (name === "str") bindKeywords(args,keywords,["object"]);
    else if (name === "round") bindKeywords(args,keywords,["number","ndigits"]);
    else if (name === "dict") { /* Arbitrary keyword arguments become dict keys. */ }
    else {
      const options = name === "print" ? ["sep","end","file","flush"] :
                      name === "zip" ? ["strict"] :
                      name === "sorted" ? ["key","reverse"] :
                      name === "max" || name === "min" ? ["key","default"] : [];
      for (const key of keywords.keys()) {
        if (!options.includes(key)) runtime("TypeError", name + " 不接受关键字参数 " + key + "。");
      }
    }
  }
  const [x,y] = args;
  if (name === "bool") {
    arity(args,0,1);
    return args.length ? truth(x) : false;
  }
  if (name === "print") {
    const sep = keywords?.get("sep") ?? " ", end = keywords?.get("end") ?? "\n";
    if (keywords?.get("file") != null) unsupported("练习区只支持打印到输出栏。");
    if (typeof sep !== "string" || typeof end !== "string") runtime("TypeError", "sep 和 end 需要文本或 None。");
    for (const [i, arg] of args.entries()) {
      output += (i ? sep : "") + show(arg);
      if (output.length > 4096) fail("output", "OutputLimit", "打印超过 4096 个字符。减少循环里的 print。");
    }
    output += end;
    if (output.length > 4096) fail("output", "OutputLimit", "打印超过 4096 个字符。减少循环里的 print。");
    return null;
  }
  if (name === "range") {
    arity(args,1,3);
    const [start,stop,step = 1] = (args.length === 1 ? [0,x] : args).map(integer);
    return new PyRange(start,stop,step);
  }
  if (name === "iter") {
    arity(args,1,2);
    if (args.length === 2) {
      if (typeof x !== "function") runtime("TypeError", "两个参数的 iter 需要先给出函数。");
      unsupported("带停止值的 iter 请用本机 Python 复查。");
    }
    return x instanceof PyIterator ? x : new PyIterator(iterable(x));
  }
  if (name === "next") {
    arity(args,1,2);
    if (!(x instanceof PyIterator)) runtime("TypeError", "next 需要迭代器。处理列表时，可以先用 iter 创建迭代器。");
    const item = x.next();
    if (!item.done) return item.value;
    if (args.length === 2) return y;
    if (item.error) throw item.error;
    runtime("StopIteration", "迭代器里没有下一项了。可以给 next 提供默认值。");
  }
  if (name === "enumerate") {
    arity(args,1,2);
    let index = y === undefined ? 0 : integer(y);
    return new PyIterator(iterable(x), value => {
      reserve(2);
      return Tuple.of(integer(index++),value);
    });
  }
  if (name === "zip") return new PyIterator(parallelRows(args,truth(keywords?.get("strict"))));
  if (name === "map") {
    arity(args,2,Infinity);
    if (args.length === 2) return new PyIterator(iterable(y), value => invoke(x,[value]));
    return new PyIterator(parallelRows(args.slice(1)), row => invoke(x,row));
  }
  if (name === "max" || name === "min") {
    arity(args, 1, Infinity);
    const key = keywords?.get("key");
    if (args.length > 1 && keywords?.has("default")) runtime("TypeError", "default 只能配合单个可迭代对象使用。");
    const items = args.length === 1 ? iterable(x) : args;
    let best, bestKey;
    for (const value of items) {
      tick();
      const rank = key == null ? value : invoke(key,[value]);
      if (best === undefined || (name === "max" ? before(bestKey,rank) : before(rank,bestKey))) {
        best = value;
        bestKey = rank;
      }
    }
    if (best === undefined && keywords?.has("default")) return keywords.get("default");
    if (best === undefined) runtime("ValueError", "空序列没有最大值或最小值。");
    return best;
  }
  if (name === "dict") {
    const out = new PyDict();
    updateDict(out, args, keywords);
    return out;
  }
  if (name === "set") {
    arity(args, 0, 1);
    const out = new PySet();
    if (args.length) for (const item of iterable(x)) { tick(); out.add(item); }
    return out;
  }
  if (name === "list" || name === "tuple") {
    arity(args,0,1);
    const values = name === "tuple" ? new Tuple() : [];
    if (args.length) for (const item of iterable(x)) append(values,item);
    return values;
  }
  if (name === "sum") {
    arity(args,1,2);
    const items = iterable(x);
    // An empty iterable returns the start object itself, even None or a
    // mutable list. Only a string start is rejected before the first item.
    let total = args.length === 2 ? y : 0;
    if (typeof total === "string") runtime("TypeError", "sum 的初值不能是文本。拼接文本请用 join。");
    for (const item of items) { tick(); total = arithmetic("+",total,item); }
    return total;
  }
  if (name === "filter") {
    arity(args, 2);
    const src = iterable(y)[Symbol.iterator]();
    return new PyIterator({
      [Symbol.iterator]() { return this; },
      next() {
        while (true) {
          tick();
          const item = src.next();
          if (item.done) return item;
          let keep;
          if (x === null) keep = truth(item.value);
          else {
            try { keep = truth(invoke(x, [item.value])); }
            catch (e) {
              if (isStopIteration(e)) return {done: true, error: e};
              throw e;
            }
          }
          if (keep) return {done: false, value: item.value};
        }
      }
    });
  }
  if (name === "sorted") {
    arity(args, 1);
    const items = collect(x).slice();
    return pythonSort(items, keywords, false);
  }
  if (name === "reversed") {
    arity(args, 1);
    if (x instanceof PyRange) {
      function* gen() {
        for (let i = x.length - 1; i >= 0; i--) yield x.valueAt(i);
      }
      return new PyIterator(gen());
    }
    if (typeof x === "string") {
      const chars = seq(x);
      function* gen() {
        for (let i = chars.length - 1; i >= 0; i--) yield chars[i];
      }
      return new PyIterator(gen());
    }
    if (x instanceof PyDict || x instanceof PyDictView) {
      const dict = x instanceof PyDict ? x : x.dict;
      const kind = x instanceof PyDict ? "keys" : x.kind;
      const startVersion = dict.version;
      const snapshot = Array.from(dict.entries.values());
      reserve(snapshot.length);
      function* gen() {
        for (let i = snapshot.length - 1; i >= 0; i--) {
          if (dict.version !== startVersion)
            runtime("RuntimeError", "遍历字典时不能增删键。");
          const entry = snapshot[i];
          if (kind === "keys") yield entry.key;
          else if (kind === "values") yield entry.value;
          else yield Tuple.of(entry.key, entry.value);
        }
        if (dict.version !== startVersion)
          runtime("RuntimeError", "遍历字典时不能增删键。");
      }
      return new PyIterator(gen());
    }
    if (x instanceof PyDeque) {
      const startVersion = x.version;
      function* gen() {
        for (let i = x.items.length - 1; i >= 0; i--) {
          if (x.version !== startVersion)
            runtime("RuntimeError", "遍历双端队列时不能增删元素。");
          yield x.items[i];
        }
      }
      return new PyIterator(gen());
    }
    if (Array.isArray(x)) {
      function* gen() {
        for (let i = x.length - 1; i >= 0; i--) {
          if (i >= x.length) return;
          yield x[i];
        }
      }
      return new PyIterator(gen());
    }
    runtime("TypeError", "reversed 需要文本、列表、元组、deque、字典或 range。");
  }
  if (name === "float") {
    arity(args, 0, 1);
    if (!args.length) return new PyFloat(0.0);
    if (x instanceof PyFloat) return x;
    if (typeof x === "number" || typeof x === "boolean") return new PyFloat(Number(x));
    if (typeof x === "string") { reserve(x.length); return parseFloatStr(x); }
    runtime("TypeError", "float() 需要数字或文本。");
  }
  if (name === "round") {
    arity(args, 1, 2);
    if (!isNum(x)) runtime("TypeError", "round() 需要整数或浮点数。");
    if (args.length < 2 || y === null) {
      if (!(x instanceof PyFloat)) return integer(x);
      const v = x.value;
      if (Number.isNaN(v)) runtime("ValueError", "不能对 NaN 取整。");
      if (!Number.isFinite(v)) runtime("OverflowError", "不能对无穷大取整。");
      const fl = Math.floor(v), diff = v - fl;
      let r = fl;
      if (diff > 0.5 || (diff === 0.5 && (Math.abs(fl) % 2 === 1))) r = fl + 1;
      return integer(r === 0 ? 0 : r);
    }
    const ndigits = integer(y);
    if (x instanceof PyFloat) return roundFloatExact(x.value, ndigits);
    return roundIntNdigits(integer(x), ndigits);
  }
  if (name === "int" && !args.length) return 0;
  if (name === "str" && !args.length) return "";
  arity(args, 1, name === "int" ? 2 : 1);
  if (name === "int") {
    if (args.length === 2) {
      const base = integer(y);
      if (base && (base < 2 || base > 36)) runtime("ValueError", "进制需要是 0 或 2 到 36 的整数。");
      if (typeof x !== "string") runtime("TypeError", "指定进制时要提供文本。");
      if (base !== 10) unsupported("练习区使用十进制。其他进制请用本机 Python 复查。");
    }
    if (x instanceof PyFloat) {
      if (Number.isNaN(x.value)) runtime("ValueError", "不能把 NaN 转成整数。");
      if (!Number.isFinite(x.value)) runtime("OverflowError", "不能把无穷大转成整数。");
      const truncated = Math.trunc(x.value);
      return integer(truncated === 0 ? 0 : truncated);
    }
    if (typeof x !== "string") return integer(x);
    reserve(x.length);
    // CPython's int parser rejects the four ASCII separators that strip
    // would otherwise remove. The exercise still requires ASCII fields.
    const s = stripped(x);
    if (/[\x1c-\x1f]/.test(x) || !/^[+-]?\p{Nd}(?:_?\p{Nd})*$/u.test(s))
      runtime("ValueError", "这段文本不能转成整数。");
    return integer(Number(s.replaceAll("_", "").replace(/\p{Nd}/gu,decimalDigit)));
  }
  if (name === "str") return show(x);
  if (name === "repr") return show(x, true);
  if (name === "abs") return x instanceof PyFloat ? new PyFloat(Math.abs(x.value)) : Math.abs(integer(x));
  if (name === "len") {
    if (x instanceof PyDeque) return x.items.length;
    if (x instanceof PyDict || x instanceof PySet) return x.entries.size;
    if (x instanceof PyDictView) return x.dict.entries.size;
    return seq(x).length;
  }
  if (name === "all" || name === "any") {
    const wanted = name === "any";
    for (const item of iterable(x)) {
      tick();
      if (truth(item) === wanted) return wanted;
    }
    return !wanted;
  }
  unsupported("暂不支持这个函数。");
}

function searchBounds(length, start = 0, stop = length) {
  const bound = n => n < 0 ? Math.max(length + n, 0) : n;
  // A start past the end cannot match even the empty string.
  return [bound(integer(start)), Math.min(length, bound(integer(stop)))];
}
function searchText(target, name, args) {
  arity(args, 1, 3);
  const [text, start, stop] = args;
  if (typeof text !== "string") runtime("TypeError", "文本只能查找文本。");
  const chars = seq(target), needle = seq(text);
  // Unlike list.index and tuple.index, str accepts None for either bound.
  let [i, end] = searchBounds(chars.length, start ?? 0, stop ?? chars.length);
  let count = 0;
  while (i + needle.length <= end) {
    tick();
    let n = 0;
    while (n < needle.length && chars[i+n] === needle[n]) { tick(); n++; }
    if (n === needle.length) {
      if (name === "index") return i;
      count++;
      i += n || 1; // Non-overlapping matches, including the gaps around characters.
    } else i++;
  }
  if (name === "count") return count;
  runtime("ValueError", "找不到这段文本。");
}

function splitText(target, separator, maxsplit = -1) {
  const limit = integer(maxsplit);
  if (separator === "") runtime("ValueError", "分隔符不能为空。");
  const fields = [];
  let start = 0;
  if (separator == null) {
    // Whitespace mode skips leading runs even with maxsplit=0. Once the
    // limit is reached the remainder keeps its internal and trailing spaces.
    while (start < target.length) {
      while (start < target.length && spaces.test(target[start])) start++;
      if (start === target.length) break;
      if (fields.length === limit) {
        fields.push(target.slice(start));
        break;
      }
      let end = start + 1;
      while (end < target.length && !spaces.test(target[end])) end++;
      fields.push(target.slice(start, end));
      start = end;
    }
  } else {
    while (limit < 0 || fields.length < limit) {
      const end = target.indexOf(separator, start);
      if (end < 0) break;
      fields.push(target.slice(start, end));
      start = end + separator.length;
    }
    fields.push(target.slice(start));
  }
  return fields;
}

function dequeConstructor(args, keywords) {
  if (keywords) {
    if (!args.length && keywords.has("maxlen") && !keywords.has("iterable")) args.push(undefined);
    bindKeywords(args, keywords, ["iterable", "maxlen"]);
  }
  arity(args, 0, 2);
  let maxlen = null;
  if (args.length >= 2 && args[1] !== null && args[1] !== undefined) {
    maxlen = integer(args[1]);
    if (maxlen < 0) runtime("ValueError", "maxlen 不能是负数。");
  }
  const d = new PyDeque(maxlen);
  if (args.length >= 1 && args[0] !== undefined) {
    for (const item of iterable(args[0])) d.push(item);
  }
  return d;
}

const textMethods = new Set(["strip", "lstrip", "rstrip", "split", "splitlines", "join",
  "isdigit", "isascii", "isdecimal", "removesuffix", "removeprefix", "startswith", "endswith", "replace", "lower"]);
const listMethods = new Set(["append", "copy", "clear", "reverse", "extend", "pop", "insert", "sort"]);
const dequeOnlyMethods = new Set(["appendleft", "popleft", "extendleft", "rotate"]);
const dequeMethods = new Set(["append", "appendleft", "pop", "popleft", "extend", "extendleft", "clear", "copy", "count", "index", "reverse", "rotate"]);
function dequeMethod(target, name, args) {
  const [arg] = args;
  if (name === "append" || name === "appendleft") {
    arity(args, 1);
    if (name === "append") target.push(arg);
    else target.unshift(arg);
    return null;
  }
  if (name === "pop" || name === "popleft") {
    arity(args, 0);
    if (!target.items.length) runtime("IndexError", "空 deque 不能 " + name + "。");
    target.version++;
    return name === "pop" ? target.items.pop() : target.items.shift();
  }
  if (name === "extend" || name === "extendleft") {
    arity(args, 1);
    const values = arg === target ? target.items.slice() : iterable(arg);
    for (const item of values) {
      if (name === "extend") target.push(item);
      else target.unshift(item);
    }
    return null;
  }
  if (name === "clear") {
    arity(args, 0);
    target.items.length = 0;
    target.version++;
    return null;
  }
  if (name === "copy") {
    arity(args, 0);
    reserve(target.items.length);
    const out = new PyDeque(target.maxlen);
    out.items = target.items.slice();
    return out;
  }
  if (name === "reverse") {
    arity(args, 0);
    reserve(target.items.length);
    target.items.reverse();
    return null;
  }
  if (name === "rotate") {
    arity(args, 0, 1);
    const n = args.length ? integer(arg) : 1;
    const len = target.items.length;
    if (len > 1) {
      const k = ((n % len) + len) % len;
      if (k) {
        reserve(len);
        const tail = target.items.splice(len - k, k);
        target.items.unshift(...tail);
        target.version++;
      }
    }
    return null;
  }
  if (name === "index" || name === "count") {
    arity(args, 1, name === "index" ? 3 : 1);
    const [start, end] = searchBounds(target.items.length, args[1], args[2]);
    const startVersion = target.version;
    let count = 0;
    for (let index = start; index < end; index++) {
      if (target.version !== startVersion) runtime("RuntimeError", "查找双端队列时不能增删元素。");
      if (equal(target.items[index], arg)) {
        if (name === "index") return index;
        count++;
      }
    }
    if (name === "count") return count;
    runtime("ValueError", "找不到这一项。");
  }
}
const dictMethods = new Set(["get", "keys", "values", "items", "pop", "setdefault", "update", "copy", "clear"]);
const setMethods = new Set(["add", "discard", "remove", "pop", "copy", "clear", "update", "union", "intersection", "difference", "issubset", "issuperset"]);
function dictMethod(target, name, args, keywords) {
  const [arg] = args;
  if (name === "get") {
    arity(args, 1, 2);
    return target.get(arg, args.length === 2 ? args[1] : null);
  }
  if (name === "keys" || name === "values" || name === "items") {
    arity(args, 0);
    return new PyDictView(target, name);
  }
  if (name === "pop") {
    arity(args, 1, 2);
    const hk = pyKey(arg);
    const entry = target.entries.get(hk);
    if (!entry) {
      if (args.length === 2) return args[1];
      runtime("KeyError", show(arg, true));
    }
    target.entries.delete(hk);
    target.version++;
    return entry.value;
  }
  if (name === "setdefault") {
    arity(args, 1, 2);
    const hk = pyKey(arg);
    const entry = target.entries.get(hk);
    if (entry) return entry.value;
    const fallback = args.length === 2 ? args[1] : null;
    target.set(arg, fallback);
    return fallback;
  }
  if (name === "update") {
    updateDict(target, args, keywords);
    return null;
  }
  if (name === "copy") {
    arity(args, 0);
    const out = new PyDict();
    updateDict(out, [target]);
    return out;
  }
  if (name === "clear") {
    arity(args, 0);
    if (target.entries.size) { target.entries.clear(); target.version++; }
    return null;
  }
}
function setMethod(target, name, args) {
  const [arg] = args;
  if (name === "add") { arity(args, 1); target.add(arg); return null; }
  if (name === "discard") { arity(args, 1); target.delete(arg); return null; }
  if (name === "remove") {
    arity(args, 1);
    if (!target.delete(arg)) runtime("KeyError", show(arg, true));
    return null;
  }
  if (name === "pop") {
    arity(args, 0);
    if (!target.entries.size) runtime("KeyError", "'pop from an empty set'");
    const first = target.entries.entries().next().value;
    target.entries.delete(first[0]);
    target.version++;
    return first[1];
  }
  if (name === "copy") {
    arity(args, 0);
    const out = new PySet();
    for (const value of target.entries.values()) { tick(); out.add(value); }
    return out;
  }
  if (name === "clear") {
    arity(args, 0);
    if (target.entries.size) { target.entries.clear(); target.version++; }
    return null;
  }
  if (name === "update") {
    for (const src of args) {
      const items = src === target ? Array.from(src.entries.values()) : iterable(src);
      for (const item of items) { tick(); target.add(item); }
    }
    return null;
  }
  if (name === "union") {
    let out = new PySet();
    for (const v of target.entries.values()) { tick(); out.add(v); }
    for (const src of args) for (const item of iterable(src)) { tick(); out.add(item); }
    return out;
  }
  if (name === "intersection") {
    let out = new PySet();
    for (const v of target.entries.values()) { tick(); out.add(v); }
    for (const src of args) out = setCombine("&", out, src);
    return out;
  }
  if (name === "difference") {
    let out = new PySet();
    for (const v of target.entries.values()) { tick(); out.add(v); }
    for (const src of args) out = setCombine("-", out, src);
    return out;
  }
  if (name === "issubset") {
    arity(args, 1);
    const other = arg instanceof PySet ? arg : (() => { const s = new PySet(); for (const x of iterable(arg)) { tick(); s.add(x); } return s; })();
    return isSubset(target, other);
  }
  if (name === "issuperset") {
    arity(args, 1);
    return isSubset(arg, target);
  }
}
function method(target, name, getArgs) {
  // Python looks up the method before evaluating arguments. Otherwise
  // raw.append(int("")) could incorrectly earn credit for raising ValueError.
  if (target instanceof PyDict) {
    if (!dictMethods.has(name)) {
      if (textMethods.has(name) || listMethods.has(name) || dequeOnlyMethods.has(name) || setMethods.has(name) || name === "index" || name === "count")
        runtime("AttributeError", "dict 没有 " + name + " 方法。");
      unsupported("不支持方法 " + name + "，请检查类型或改用本机 Python。");
    }
  } else if (target instanceof PySet) {
    if (!setMethods.has(name)) {
      if (textMethods.has(name) || listMethods.has(name) || dequeOnlyMethods.has(name) || dictMethods.has(name) || name === "index" || name === "count")
        runtime("AttributeError", "set 没有 " + name + " 方法。");
      unsupported("不支持方法 " + name + "，请检查类型或改用本机 Python。");
    }
  } else if (target instanceof PyDeque) {
    if (!dequeMethods.has(name)) {
      if (textMethods.has(name) || listMethods.has(name) || dictMethods.has(name) || setMethods.has(name))
        runtime("AttributeError", "deque 没有 " + name + " 方法。");
      unsupported("不支持方法 " + name + "，请检查类型或改用本机 Python。");
    }
  } else if (dequeOnlyMethods.has(name)) {
    runtime("AttributeError", "这个值没有 " + name + " 方法。需要两端操作时，请先用 deque。");
  } else if (dictMethods.has(name) && !listMethods.has(name)) {
    runtime("AttributeError", "这个值没有 " + name + " 方法。请检查是否为字典。");
  } else if (setMethods.has(name) && !listMethods.has(name)) {
    runtime("AttributeError", "这个值没有 " + name + " 方法。请检查是否为集合。");
  } else if (listMethods.has(name)) {
    if (!Array.isArray(target) || target instanceof Tuple)
      runtime("AttributeError", "这个值没有 " + name + " 方法。需要修改元素时，请先用列表保存。");
  } else if (name === "index" || name === "count") {
    if (typeof target !== "string" && !Array.isArray(target) && !(target instanceof PyRange))
      runtime("AttributeError", "这个值没有 " + name + " 方法。请先检查是否为序列。");
  } else if (textMethods.has(name)) {
    if (typeof target !== "string")
      runtime("AttributeError", "这个值没有 " + name + " 方法。请检查是否为文本。");
  } else {
    unsupported("不支持方法 " + name + "，请检查类型或改用本机 Python。");
  }
  const {args, keywords} = getArgs();
  if (keywords && name === "split") {
    if (!args.length && !keywords.has("sep")) args.push(null);
    bindKeywords(args,keywords,["sep","maxsplit"]);
  } else if (keywords && typeof target === "string" && name === "splitlines") {
    bindKeywords(args, keywords, ["keepends"]);
  } else if (keywords && name === "sort") {
    for (const key of keywords.keys()) {
      if (key !== "key" && key !== "reverse") runtime("TypeError", "sort 不接受关键字参数 " + key + "。");
    }
  } else if (target instanceof PyDict && name === "update") {
    /* Arbitrary keyword arguments become dict keys. */
  } else bindKeywords(args,keywords);
  if (target instanceof PyDict) return dictMethod(target, name, args, keywords);
  if (target instanceof PySet) return setMethod(target, name, args);
  if (target instanceof PyDeque) return dequeMethod(target, name, args);
  const [arg] = args;
  if (typeof target === "string") {
    if (name === "index" || name === "count") return searchText(target, name, args);
    if (name === "strip" || name === "lstrip" || name === "rstrip" || name === "split") {
      arity(args, 0, name === "split" ? 2 : 1);
      if (arg != null && typeof arg !== "string") runtime("TypeError", "参数需要是文本。");
      reserve(1 + target.length * 2);
      if (name !== "split") {
        if (arg) reserve(arg.length);
        return stripped(target, arg, name === "lstrip" ? "left" : name === "rstrip" ? "right" : "both");
      }
      return splitText(target, arg, args[1]);
    }
    if (name === "removesuffix" || name === "removeprefix") {
      arity(args, 1);
      if (typeof arg !== "string") runtime("TypeError", "参数需要是文本。");
      reserve(target.length);
      if (name === "removesuffix") return arg.length && target.endsWith(arg) ? target.slice(0, -arg.length) : target;
      return arg.length && target.startsWith(arg) ? target.slice(arg.length) : target;
    }
    if (name === "startswith" || name === "endswith") {
      arity(args, 1, 3);
      const prefixes = arg instanceof Tuple ? arg : [arg];
      for (const p of prefixes) if (typeof p !== "string") runtime("TypeError", "参数需要是文本或文本元组。");
      const chars = seq(target);
      const [start, end] = searchBounds(chars.length, args[1] ?? 0, args[2] ?? chars.length);
      const slice = chars.slice(start, end).join("");
      return prefixes.some(p => name === "startswith" ? slice.startsWith(p) : slice.endsWith(p));
    }
    if (name === "splitlines") {
      arity(args, 0, 1);
      const keepends = args.length ? truth(arg) : false;
      const lines = [];
      if (!target.length) return lines;
      reserve(target.length);
      const sep = /\r\n|[\n\r\v\f\x1c-\x1e\x85\u2028\u2029]/g;
      let start = 0, match;
      while ((match = sep.exec(target)) !== null) {
        tick();
        const cut = keepends ? match.index + match[0].length : match.index;
        append(lines, target.slice(start, cut));
        start = match.index + match[0].length;
      }
      if (start < target.length) append(lines, target.slice(start));
      return lines;
    }
    if (name === "replace") {
      arity(args, 2, 3);
      const [oldStr, newStr] = args;
      if (typeof oldStr !== "string" || typeof newStr !== "string") runtime("TypeError", "replace 需要两个文本参数。");
      const limit = args.length === 3 ? integer(args[2]) : -1;
      if (limit === 0) return target;
      if (!oldStr.length) {
        const chars = seq(target);
        const total = limit < 0 ? chars.length + 1 : Math.min(limit, chars.length + 1);
        reserve(target.length + total * newStr.length);
        const out = [];
        let inserted = 0;
        for (let i = 0; i < chars.length; i++) {
          tick();
          if (inserted < total) { out.push(newStr); inserted++; }
          out.push(chars[i]);
        }
        if (inserted < total) out.push(newStr);
        return out.join("");
      }
      const maxHits = limit < 0 ? Infinity : limit;
      const out = [];
      let start = 0, hits = 0, outLen = 0;
      while (hits < maxHits) {
        tick();
        const idx = target.indexOf(oldStr, start);
        if (idx < 0) break;
        const chunk = target.slice(start, idx);
        outLen += chunk.length + newStr.length;
        if (outLen > 32768) fail("limit", "MemoryLimit", "数据量超过本练习的限制。检查字符串和列表的增长。");
        out.push(chunk, newStr);
        start = idx + oldStr.length;
        hits++;
      }
      const tail = target.slice(start);
      outLen += tail.length;
      reserve(outLen);
      out.push(tail);
      return out.join("");
    }
    if (name === "lower") {
      arity(args, 0);
      reserve(target.length);
      return target.toLowerCase();
    }
    if (name === "isascii" || name === "isdecimal" || name === "isdigit") {
      arity(args,0);
      if (name === "isascii") return /^[\x00-\x7F]*$/.test(target);
      return name === "isdecimal" ? /^\p{Nd}+$/u.test(target) : digits.test(target);
    }
    if (name === "join") {
      arity(args, 1);
      const parts = collect(arg);
      let size = 0;
      for (const part of parts) {
        if (typeof part !== "string") runtime("TypeError", "join 的每个元素都要是文本。");
        size += part.length + target.length;
      }
      reserve(size);
      return parts.join(target);
    }
  }
  if (name === "append") {
    arity(args,1);
    append(target,arg);
    return null;
  }
  if (name === "copy") {
    arity(args, 0);
    reserve(target.length);
    return target.slice();
  }
  if (name === "clear") {
    arity(args, 0);
    target.length = 0;
    return null;
  }
  if (name === "reverse") {
    arity(args, 0);
    reserve(target.length);
    target.reverse();
    return null;
  }
  if (name === "extend") {
    arity(args, 1);
    if (arg === target) {
      const copy = target.slice();
      for (const item of copy) append(target, item);
    } else {
      for (const item of iterable(arg)) append(target, item);
    }
    return null;
  }
  if (name === "pop") {
    arity(args, 0, 1);
    const rawIdx = args.length ? integer(arg) : -1;
    if (!target.length) runtime("IndexError", "空列表不能 pop。");
    const idx = args.length ? position(target, rawIdx) : target.length - 1;
    steps -= target.length - idx;
    tick();
    return target.splice(idx, 1)[0];
  }
  if (name === "insert") {
    arity(args, 2);
    let idx = integer(arg);
    idx = idx < 0 ? Math.max(0, target.length + idx) : Math.min(target.length, idx);
    reserve(1, target.length + 1);
    steps -= target.length - idx;
    tick();
    target.splice(idx, 0, args[1]);
    return null;
  }
  if (name === "sort") {
    arity(args, 0);
    return pythonSort(target, keywords, true);
  }
  if (name === "index" || name === "count") {
    arity(args, 1, name === "index" && Array.isArray(target) ? 3 : 1);
    const items = seq(target);
    const [start, end] = searchBounds(items.length, args[1], args[2]);
    let count = 0;
    for (let index = start; index < end; index++) {
      if (equal(items.at(index), arg)) {
        if (name === "index") return index;
        count++;
      }
    }
    if (name === "count") return count;
    runtime("ValueError", "找不到这一项。");
  }
  unsupported("不支持方法 " + name + "，请检查类型或改用本机 Python。");
}
function itertoolsProduct(args, keywords) {
  if (keywords) {
    for (const key of keywords.keys()) {
      if (key !== "repeat") runtime("TypeError", "product 不接受关键字参数 " + key + "。");
    }
  }
  const repeat = keywords?.has("repeat") ? integer(keywords.get("repeat")) : 1;
  if (repeat < 0) runtime("ValueError", "repeat 不能是负数。");
  const pools = args.map(src => {
    const arr = [];
    for (const item of iterable(src)) append(arr, item);
    return arr;
  });
  const allPools = [];
  for (let r = 0; r < repeat; r++) {
    for (const p of pools) {
      tick();
      allPools.push(p);
    }
  }
  reserve(allPools.length);
  function* gen() {
    if (!allPools.length) {
      yield new Tuple();
      return;
    }
    if (allPools.some(p => !p.length)) return;
    const indices = new Array(allPools.length).fill(0);
    while (true) {
      tick();
      reserve(allPools.length);
      yield Tuple.from(indices, (idx, p) => allPools[p][idx]);
      let p = allPools.length - 1;
      while (p >= 0) {
        indices[p]++;
        if (indices[p] < allPools[p].length) break;
        indices[p] = 0;
        p--;
      }
      if (p < 0) return;
    }
  }
  return new PyIterator(gen());
}
// The reference solution uses function.__name__ in a diagnostic. Record
// Python names here without exposing any properties of the host function.
const functionNames = new WeakMap();
functionNames.set(dequeConstructor, "deque");
functionNames.set(itertoolsProduct, "product");
function define(scope, name, fn) {
  functionNames.set(fn,name);
  scope.set(name,fn);
}
function invoke(fn, args, keywords) {
  tick();
  if (typeof fn !== "function") runtime("TypeError", "只能调用函数。");
  return fn(args,keywords);
}
function bind(scope, target, value) {
  if (typeof target === "string") { scope.set(target, value); return; }
  if (typeof target === "function") { writeItem(target(scope),value); return; }
  tick();
  // Consume at most one excess item at this level. A nested unpack can
  // fail after earlier siblings have already been bound.
  const items = collect(value, target.length + 1);
  if (items.length !== target.length) runtime("ValueError", "变量数与要拆开的值数量不同。");
  // a[1], a[0] = a must read both values before writing the first item.
  reserve(items.length);
  const snapshot = items.slice();
  target.forEach((child,i) => bind(scope,child,snapshot[i]));
}
function childScope(parent) {
  const scope = new Map();
  scope.parent = parent;
  return scope;
}
function lookup(scope, name) {
  let free = false;
  for (let frame = scope; frame; frame = frame.parent) {
    if (frame.has(name)) return frame.get(name);
    // Assignment anywhere in a function makes this name local, even if
    // that branch has not run. A generator sees it as an enclosing name.
    if (frame.locals?.has(name))
      runtime(free ? "NameError" : "UnboundLocalError", "局部变量 " + name + " 在使用前还没有赋值。请检查赋值顺序和分支。");
    if (frame.generator || frame.function) free = true;
  }
  runtime("NameError", "还没有定义 " + name + "。");
}

const escapes = new Map([["n","\n"], ["r","\r"], ["t","\t"], ["\\","\\"], ['"','"'], ["'","'"]]);
function decodeText(text) {
  return text.replace(/\\(u[a-fA-F0-9]{4}|x[a-fA-F0-9]{2}|.)/gu, (_,c) => {
    if (c.length > 1) return String.fromCharCode(parseInt(c.slice(1),16));
    if (escapes.has(c)) return escapes.get(c);
    unsupported("不支持此转义字符。");
  });
}
function stringValue(token) {
  if (!token.startsWith("f")) {
    const literal = decodeText(token.slice(1,-1));
    return () => literal;
  }
  // Locate fields before decoding literal escapes. Both {{ and \x7b are
  // literal braces. Every field uses the same restricted expression parser.
  const text = token.slice(2,-1), parts = [];
  let offset = 0;
  for (const match of text.matchAll(/\{\{|\}\}|\{([^{}]*)\}|[{}]/g)) {
    if (match.index > offset) parts.push(decodeText(text.slice(offset,match.index)));
    offset = match.index + match[0].length;
    if (match[1] === undefined) {
      if (match[0].length === 1) syntax("请检查 f 字符串的花括号。要原样打印，请写 {{ 或 }}。");
      parts.push(match[0][0]);
      continue;
    }
    const field = match[1], conversion = field.match(/!([rs])$/);
    const source = (conversion ? field.slice(0,-2) : field).trim();
    if (!source) syntax("f 字符串的花括号内需要表达式。");
    const row = new Row(tokenize(source,line)[0].tokens);
    const expression = row.values([":", "="]);
    if (row.next() === ":" || row.next() === "=")
      unsupported("复杂格式请用本机 Python 运行。");
    row.end();
    parts.push(scope => show(expression(scope),conversion?.[1] === "r"));
  }
  if (offset < text.length) parts.push(decodeText(text.slice(offset)));
  return scope => {
    reserve(text.length + parts.length);
    const result = parts.map(part => typeof part === "string" ? part : part(scope)).join("");
    reserve(result.length);
    return result;
  };
}

const comparisons = new Set(["==","!=","<",">","<=",">=","in","not","is"]);
class Row {
  constructor(tokens) { this.tokens = tokens; this.i = 0; }
  next() { return this.tokens[this.i]; }
  done() { return this.i >= this.tokens.length; }
  take(t) {
    if (this.next() !== t) return false;
    this.i++;
    return true;
  }
  need(t) { if (!this.take(t)) syntax("这里需要 " + t + "。"); }
  end() { if (!this.done()) syntax("请检查「" + this.next() + "」前后的写法。"); }
  name() {
    const n = this.next();
    if (!n || !word.test(n) || reserved.has(n)) syntax("请填写有效的变量名或函数名。");
    this.i++;
    return n;
  }
  target(locals) {
    // Updating a container never declares its name local. Look beyond a
    // grouped receiver such as (a)[0] before registering unpacking names.
    let end = this.i + 1;
    if (this.next() === "(" || this.next() === "[") {
      let depth = 1;
      while (end < this.tokens.length && depth) {
        const token = this.tokens[end++];
        if (token === "(" || token === "[") depth++;
        if (token === ")" || token === "]") depth--;
      }
    }
    if (["[","(","."].includes(this.tokens[end])) return this.postfix(true);
    if (this.next() === "(" || this.next() === "[") {
      const bracket = this.tokens[this.i++] === "[", close = bracket ? "]" : ")";
      if (this.take(close)) return [];
      const inner = this.targets(locals,bracket);
      this.need(close);
      return inner;
    }
    if (this.take("*")) unsupported("带星号的解包请用本机 Python 复查。");
    const name = this.name();
    locals?.add(name);
    return name;
  }
  targets(locals, bracket = false) {
    // (x) binds one value. (x,), x, and [x] unpack a one-item sequence.
    const first = this.target(locals);
    if (!bracket && this.next() !== ",") return first;
    const list = [first];
    while (this.take(",")) {
      if ([")","]","=","in"].includes(this.next())) break;
      list.push(this.target(locals));
    }
    return list;
  }
  // Parse into closed operations, never JS text. Only invoke() and method()
  // above can call functions. There are no implicit JS object lookups.
  atom() {
    const t = this.next();
    if (!t) syntax("缺少一个值。");
    if (this.take("(")) return this.group(")");
    if (this.take("[")) return this.group("]");
    if (this.take("{")) return this.braces();
    if (this.take("True")) return () => true;
    if (this.take("False")) return () => false;
    if (this.take("None")) return () => null;
    if (/^f?["']/.test(t)) { this.i++; return stringValue(t); }
    if (floatToken.test(t)) {
      this.i++;
      const f = new PyFloat(Number(t));
      return () => f;
    }
    if (/^\d/.test(t)) {
      this.i++;
      if (/^0.*[1-9]/.test(t)) syntax("非零整数不能以 0 开头。文本需要加引号。");
      const n = integer(Number(t));
      return () => n;
    }
    const n = this.name();
    return scope => lookup(scope,n);
  }
  braces() {
    if (this.take("}")) return () => new PyDict();
    const restDict = items => {
      while (this.take(",")) {
        if (this.next() === "}") break;
        if (this.take("**")) {
          items.push({spread: this.expr()});
        } else {
          const k = this.expr();
          this.need(":");
          const v = this.expr();
          items.push({k, v});
        }
      }
      this.need("}");
      return scope => {
        const d = new PyDict();
        for (const item of items) {
          if (item.spread) {
            const src = item.spread(scope);
            if (!(src instanceof PyDict)) runtime("TypeError", "字典解包 ** 后需要字典。");
            for (const entry of src.entries.values()) { tick(); d.set(entry.key, entry.value); }
          } else d.set(item.k(scope), item.v(scope));
        }
        return d;
      };
    };
    if (this.take("**")) {
      return restDict([{spread: this.expr()}]);
    }
    const first = this.expr();
    if (this.take(":")) {
      const firstVal = this.expr();
      if (this.take("for")) {
        const comp = this.comprehension([first, firstVal], false, "dict");
        this.need("}");
        return comp;
      }
      return restDict([{k: first, v: firstVal}]);
    }
    if (this.take("for")) {
      const comp = this.comprehension(first, false, "set");
      this.need("}");
      return comp;
    }
    const exprs = [first];
    while (this.take(",")) {
      if (this.next() === "}") break;
      exprs.push(this.expr());
    }
    this.need("}");
    return scope => {
      const s = new PySet();
      for (const fn of exprs) s.add(fn(scope));
      return s;
    };
  }
  comprehension(element, lazy, kind = lazy ? "gen" : "list") {
    const names = new Set(), clauses = [];
    do {
      const target = this.targets(names);
      this.need("in");
      const source = this.or(), guards = [];
      while (this.take("if")) guards.push(this.or());
      clauses.push({target,source,guards});
    } while (this.take("for"));
    return scope => {
      // Only the leftmost iterable is evaluated in the enclosing scope.
      // All targets are local, even when a later loop has not run yet.
      const outer = iterable(clauses[0].source(scope));
      reserve(names.size);
      const local = childScope(scope);
      local.locals = names;
      local.generator = lazy;
      function* generate(level,items) {
        const {target,guards} = clauses[level], next = clauses[level+1];
        candidates: for (const item of items) {
          tick();
          bind(local,target,item);
          for (const test of guards) {
            tick();
            if (!truth(test(local))) continue candidates;
          }
          if (next) yield* generate(level+1,iterable(next.source(local)));
          else if (kind === "dict") {
            const k = element[0](local), v = element[1](local);
            yield [k, v];
          } else yield element(local);
        }
      }
      const values = generate(0,outer);
      if (kind === "gen") return new PyGenerator(values);
      if (kind === "dict") {
        const result = new PyDict();
        for (const [k, v] of values) result.set(k, v);
        return result;
      }
      if (kind === "set") {
        const result = new PySet();
        for (const item of values) result.add(item);
        return result;
      }
      const result = [];
      for (const item of values) append(result,item);
      return result;
    };
  }
  group(close, argumentsList = false) {
    const exprs = [];
    const names = new Set();
    let comma = false;
    while (!this.take(close)) {
      if (argumentsList && this.tokens[this.i + 1] === "=") {
        const name = this.name();
        this.need("=");
        if (names.has(name)) syntax("关键字参数 " + name + " 重复。");
        names.add(name);
      } else if (names.size) syntax("位置参数要写在关键字参数前面。");
      let expr = this.expr();
      if (this.take("for")) {
        if (exprs.length || names.size) syntax("推导式应单独写在括号中。");
        expr = this.comprehension(expr, close === ")");
        this.need(close);
        return argumentsList ? scope => ({args:[expr(scope)]}) : expr;
      }
      exprs.push(expr);
      if (this.take(close)) break;
      this.need(",");
      comma = true;
    }
    if (!argumentsList && close === ")" && exprs.length === 1 && !comma) return exprs[0];
    return scope => {
      reserve(exprs.length);
      const values = exprs.map(fn => fn(scope));
      if (!argumentsList) return close === ")" ? Tuple.from(values) : values;
      if (!names.size) return {args:values};
      const keywords = new Map();
      let i = values.length - names.size;
      for (const name of names) keywords.set(name,values[i++]);
      values.length -= names.size;
      return {args:values, keywords};
    };
  }
  postfix(assignment = false) {
    let expr = this.atom();
    while (true) {
      const prev = expr;
      if (this.take(".")) {
        const n = this.name();
        if (n === "__name__") {
          expr = scope => {
            const name = functionNames.get(prev(scope));
            if (!name) runtime("AttributeError", "只有函数提供 __name__。");
            return name;
          };
          continue;
        }
        if (["next","left","right","value"].includes(n) && this.next() !== "(") {
          if (assignment && !["[","(","."].includes(this.next()))
            return scope => ({items:prev(scope), nodeField:n});
          expr = scope => lessonField(prev(scope),n);
          continue;
        }
        if (!this.take("(")) unsupported("此处只允许访问本课的节点字段或调用受支持的方法。");
        const args = this.group(")",true);
        expr = scope => method(prev(scope),n,() => args(scope));
      } else if (this.take("(")) {
        const call = this.group(")",true);
        expr = scope => {
          const at = line;
          const fn = prev(scope), {args,keywords} = call(scope);
          const result = invoke(fn,args,keywords);
          // Keep the callee's line only on failure. Once it returns, the
          // surrounding expression and its diagnostics belong to the caller.
          line = at;
          return result;
        };
      } else if (this.take("[")) {
        const start = this.next() === ":" ? null : this.expr();
        const slice = this.take(":");
        const end = slice && ![":","]"].includes(this.next()) ? this.expr() : null;
        const step = slice && this.take(":") && this.next() !== "]" ? this.expr() : null;
        this.need("]");
        if (assignment && !["[","(","."].includes(this.next())) {
          if (slice) unsupported("切片赋值请用本机 Python 复查。");
          return scope => ({items:prev(scope), key:start(scope)});
        }
        expr = scope => {
          // Evaluate subscript expressions left to right before checking types.
          const v = prev(scope), first = start?.(scope);
          if (slice) return sliced(v,first,end?.(scope),step?.(scope));
          return readItem(v,first);
        };
      } else {
        if (assignment) syntax("检查等号左侧的变量名或列表下标。");
        return expr;
      }
    }
  }
  power() {
    const left = this.postfix();
    if (!this.take("**")) return left;
    const right = this.unary();
    return scope => arithmetic("**", left(scope), right(scope));
  }
  unary() {
    if (!["-","+"].includes(this.next())) return this.power();
    const sign = this.tokens[this.i++] === "-" ? -1 : 1, child = this.unary();
    return scope => {
      const v = child(scope);
      if (v instanceof PyFloat) return new PyFloat(sign * v.value);
      return integer(v) * sign;
    };
  }
  binary(next, ops) {
    let expr = next.call(this);
    while (ops.includes(this.next())) {
      const left = expr, op = this.tokens[this.i++], right = next.call(this);
      expr = scope => arithmetic(op,left(scope),right(scope));
    }
    return expr;
  }
  term() { return this.binary(this.unary, ["*", "//", "%", "/"]); }
  sum() { return this.binary(this.term, ["+","-"]); }
  bitAnd() { return this.binary(this.sum, ["&"]); }
  bitXor() { return this.binary(this.bitAnd, ["^"]); }
  bitOr() { return this.binary(this.bitXor, ["|"]); }
  comparison() {
    const first = this.bitOr(), chain = [];
    while (comparisons.has(this.next())) {
      let op = this.tokens[this.i++];
      if (op === "not") { this.need("in"); op = "not in"; }
      if (op === "is" && this.take("not")) op = "is not";
      chain.push([op,this.bitOr()]);
    }
    if (!chain.length) return first;
    return scope => {
      let a = first(scope);
      for (const [op,fn] of chain) {
        const b = fn(scope);
        if (!compare(op,a,b)) return false;
        a = b;
      }
      return true;
    };
  }
  negated() {
    if (!this.take("not")) return this.comparison();
    const arg = this.negated();
    return scope => !truth(arg(scope));
  }
  and() {
    const terms = [this.negated()];
    while (this.take("and")) terms.push(this.negated());
    return scope => {
      let x;
      for (const term of terms) { x = term(scope); if (!truth(x)) break; }
      return x;
    };
  }
  or() {
    const terms = [this.and()];
    while (this.take("or")) terms.push(this.and());
    return scope => {
      let x;
      for (const term of terms) { x = term(scope); if (truth(x)) break; }
      return x;
    };
  }
  expr() {
    const a = this.or();
    if (!this.take("if")) return a;
    const condition = this.or();
    this.need("else");
    const b = this.expr();
    return scope => truth(condition(scope)) ? a(scope) : b(scope);
  }
  values(stop = []) {
    const first = this.expr();
    if (!this.take(",")) return first;
    const exprs = [first];
    while (!this.done() && !stop.includes(this.next())) {
      exprs.push(this.expr());
      if (!this.take(",")) break;
    }
    return scope => {
      reserve(exprs.length);
      return Tuple.from(exprs, fn => fn(scope));
    };
  }
  simple(locals, inLoop) {
    if (this.take("import")) unsupported("练习区不支持导入模块。请用本机 Python 复查。");
    if (this.take("from")) {
      if (this.take("collections") && this.take("import") && this.take("deque")) {
        const alias = this.take("as") ? this.name() : "deque";
        if (!this.done()) unsupported("练习区仅支持 from collections import deque 和 from itertools import product，其他导入请用本机 Python 复查。");
        locals?.add(alias);
        return scope => { scope.set(alias, dequeConstructor); };
      }
      if (this.take("itertools") && this.take("import") && this.take("product")) {
        const alias = this.take("as") ? this.name() : "product";
        if (!this.done()) unsupported("练习区仅支持 from collections import deque 和 from itertools import product，其他导入请用本机 Python 复查。");
        locals?.add(alias);
        return scope => { scope.set(alias, itertoolsProduct); };
      }
      unsupported("练习区仅支持 from collections import deque 和 from itertools import product，其他导入请用本机 Python 复查。");
    }
    if (this.take("return")) {
      if (!locals) syntax("return 要写在函数里。");
      const expr = this.done() ? () => null : this.values();
      return scope => ({type:"return", value:expr(scope)});
    }
    if (this.take("pass")) return () => {};
    if (["continue","break"].includes(this.next())) {
      const type = this.tokens[this.i++];
      if (!inLoop) syntax(type + " 要写在循环里。");
      return () => ({type});
    }
    if (this.take("raise")) {
      if (this.done()) return () => {
        if (!handling) runtime("RuntimeError", "单独写 raise 需要正在处理的异常。");
        throw handling;
      };
      const expr = this.expr();
      return scope => {
        const location = line;
        let error = expr(scope);
        line = location;
        if (exceptionNames.has(error)) error = invoke(error,[]);
        if (!(error instanceof PyException)) runtime("TypeError","raise 后需要异常类型或异常对象，例如 ValueError。");
        runtime(error.name, show(error) || error.name);
      };
    }
    if (this.take("assert")) {
      const test = this.expr(), msg = this.take(",") ? this.expr() : () => "断言失败。";
      return scope => { if (!truth(test(scope))) runtime("AssertionError",show(msg(scope))); };
    }
    // An '=' inside a call belongs to a keyword argument, not an assignment.
    let depth = 0, assignments = 0;
    for (const t of this.tokens.slice(this.i)) {
      if (t === "(" || t === "[" || t === "{") depth++;
      if (t === ")" || t === "]" || t === "}") depth--;
      if (!depth && ["=","+=","-=","*=","/=","//=","%=","**=","|=","&=","^="].includes(t)) assignments++;
    }
    if (assignments) {
      const target = this.targets(locals), annotated = this.take(":");
      if (annotated) {
        if (assignments > 1 || Array.isArray(target)) syntax("类型标注一次只能写在一个目标上。");
        this.expr();
      }
      if (this.take("=")) {
        const targets = [target];
        while (targets.length < assignments) {
          targets.push(this.targets(locals));
          this.need("=");
        }
        const expr = this.values();
        return scope => {
          const x = expr(scope);
          for (const t of targets) bind(scope,t,x);
        };
      }
      if (annotated || Array.isArray(target) || !["+=","-=","*=","/=","//=","%=","**=","|=","&=","^="].includes(this.next()))
        syntax("检查等号左侧的变量名。");
      const op = this.tokens[this.i++].slice(0, -1), expr = this.expr();
      if (typeof target === "function") return scope => {
        // Resolve the receiver and key once, before the RHS. A negative
        // index may designate a different slot if the RHS grows the list.
        const ref = target(scope);
        const current = ref.nodeField ? lessonField(ref.items,ref.nodeField) : readItem(ref.items,ref.key);
        writeItem(ref,augmented(op,current,expr(scope)));
      };
      return scope => { scope.set(target,augmented(op,lookup(scope,target),expr(scope))); };
    }
    const expr = this.expr();
    return scope => { expr(scope); };
  }
}

// Never pass a learner-controlled property name to the host object.
class LessonNode {
  constructor(id, value, tree = false) {
    this.id = id;
    this.value = value;
    this.tree = tree;
    if (tree) this.left = this.right = null;
    else this.next = null;
  }
  label() {
    const tag = n => n ? "#" + n.id : "None";
    const edges = this.tree ? "left=" + tag(this.left) + ", right=" + tag(this.right) : "next=" + tag(this.next);
    return tag(this) + "(" + this.value + ", " + edges + ")";
  }
}
function lessonField(node, name) {
  if (node instanceof LessonNode) {
    if (name === "value") return node.value;
    if (node.tree && name === "left") return node.left;
    if (node.tree && name === "right") return node.right;
    if (!node.tree && name === "next") return node.next;
  }
  runtime("AttributeError", node === null ? "None 没有 " + name + " 字段。先检查节点是否为空。" : "这个对象没有 " + name + " 字段。");
}

// Observing a frame must not consume an iterator, recurse into a cycle or
// spend the learner's instruction / memory budget (show() does all the accounting).
function previewLocal(x, depth = 0) {
  if (x === null) return "None";
  if (typeof x === "boolean") return x ? "True" : "False";
  if (typeof x === "number") return String(x);
  if (typeof x === "string") return JSON.stringify(x.length > 64 ? x.slice(0,64) + "…" : x);
  if (x instanceof PyFloat) return formatFloat(x.value);
  if (x instanceof LessonNode) return x.label();
  if (x instanceof PyDeque) return "deque(" + previewLocal(x.items,depth) + ")";
  if (Array.isArray(x)) {
    if (depth > 1) return "…";
    const parts = [];
    const count = Math.min(depth ? 4 : 16, x.length);
    for (let i = 0; i < count; i++) parts.push(previewLocal(x[i],depth + 1));
    if (count < x.length) parts.push("…");
    if (x instanceof Tuple) return "(" + parts.join(", ") + (x.length === 1 ? "," : "") + ")";
    return "[" + parts.join(", ") + "]";
  }
  if (x instanceof PyDict || x instanceof PySet)
    return (x instanceof PyDict ? "dict" : "set") + " (" + x.entries.size + ")";
  if (x instanceof PyIterator) return "<iterator>";
  if (typeof x === "function") return "<function>";
  return "…";
}
class Playback {
  constructor() {
    this.frames = [];
    this.count = 0;
  }
  record(scope) {
    if (!scope.function) return;
    const vars = Object.create(null);
    let count = 0;
    for (const [name,value] of scope) {
      if (++count > 10) break;
      // A long-running loop should not repeatedly expand nested rows.
      const text = previewLocal(value,this.count < 512 ? 0 : 1);
      vars[name.slice(0,64)] = text.length > 96 ? text.slice(0,95) + "…" : text;
    }
    // Keep initialization and the most recent steps leading to an error.
    const i = this.count++;
    this.frames[i < 32 ? i : 32 + (i - 32) % 160] = {line, vars};
  }
  result() {
    const i = 32 + (this.count - 32) % 160, frames = this.frames;
    return this.count <= 192 ? {trace:frames, traceTruncated:false} :
      {trace:frames.slice(0,32).concat(frames.slice(i), frames.slice(32,i)), traceTruncated:true};
  }
}

// Statements return a control token only for return / break / continue.
function compileRows(rows) {
  let pos = 0;
  function block(indent, locals, inLoop) {
    const actions = [];
    while (pos < rows.length && rows[pos].indent >= indent) {
      if (rows[pos].indent > indent) { line = rows[pos].line; syntax("这里多了一层缩进。"); }
      const source = rows[pos++], row = new Row(source.tokens);
      line = source.line;
      const follows = t => rows[pos]?.indent === indent && rows[pos].tokens[0] === t;
      function suite(bindings = locals, loop = inLoop) {
        row.need(":");
        if (!row.done()) {
          const at = line;
          const run = row.simple(bindings,loop);
          row.end();
          return scope => {
            if (bindings !== locals || line !== at) {
              line = at;
              playback?.record(scope);
            }
            return run(scope);
          };
        }
        if (!rows[pos] || rows[pos].indent <= indent) syntax("冒号后另起一行，并向右缩进四个空格。");
        return block(rows[pos].indent,bindings,loop);
      }
      function nextSuite() {
        const next = rows[pos++];
        line = next.line;
        row.tokens = next.tokens;
        row.i = 1;
      }
      function elseSuite() {
        if (!follows("else")) return;
        nextSuite();
        return suite();
      }
      let run;
      if (row.take("def")) {
        const name = row.name(), params = [], defaultExprs = [];
        locals?.add(name);
        row.need("(");
        while (!row.take(")")) {
          const n = row.name();
          if (params.includes(n)) syntax("参数名重复。");
          params.push(n);
          if (row.take(":")) row.expr();
          if (row.take("=")) defaultExprs.push(row.expr());
          else if (defaultExprs.length) syntax("没有默认值的参数要写在带默认值参数前面。");
          if (row.take(")")) break;
          row.need(",");
        }
        if (row.take("->")) row.expr();
        // Every suite of this function contributes to one lexical scope.
        // A comprehension's iteration variables live in their own scope.
        const bindings = new Set(params);
        const body = suite(bindings,false);
        const firstDefault = params.length - defaultExprs.length;
        run = enclosing => {
          const defaults = defaultExprs.map(fn => fn(enclosing));
          define(enclosing, name, (args, keywords) => {
            const values = args.slice();
            if (values.length > params.length) runtime("TypeError", "传入的参数过多，请检查函数定义。");
            if (keywords) {
              for (const [k, v] of keywords) {
                tick();
                const idx = params.indexOf(k);
                if (idx < 0) runtime("TypeError", "没有名为 " + k + " 的关键字参数。");
                if (Object.hasOwn(values, idx)) runtime("TypeError", "参数 " + k + " 被重复赋值。");
                values[idx] = v;
              }
            }
            for (let i = 0; i < params.length; i++) {
              if (!Object.hasOwn(values, i)) {
                if (i < firstDefault) runtime("TypeError", "缺少参数 " + params[i] + "，请检查函数定义。");
                values[i] = defaults[i - firstDefault];
              }
            }
            reserve(Math.max(16, params.length + 1));
            const env = childScope(enclosing);
            env.locals = bindings;
            env.function = true;
            params.forEach((n, i) => env.set(n, values[i]));
            const result = body(env);
            return result?.value ?? null;
          });
        };
      } else if (row.take("if")) {
        const branches = [];
        while (true) {
          branches.push([line,row.expr(),suite()]);
          if (!follows("elif")) break;
          nextSuite();
        }
        const otherwise = elseSuite();
        run = scope => {
          for (const [at,test,body] of branches) {
            if (at !== source.line) {
              line = at;
              playback?.record(scope);
            }
            if (truth(test(scope))) return body(scope);
          }
          return otherwise?.(scope);
        };
      } else if (row.take("try")) {
        const body = suite(), handlers = [];
        while (follows("except")) {
          nextSuite();
          const at = line;
          const type = row.next() === ":" ? null : row.expr();
          if (row.next() === "as") unsupported("暂不支持 except … as，请下载后用本机 Python 复查。");
          handlers.push({at, type, caught:suite()});
          if (!type && follows("except")) syntax("没有指定类型的 except 要放在最后。");
        }
        const otherwise = handlers.length ? elseSuite() : null;
        if (follows("finally")) unsupported("暂不支持 finally，请下载后用本机 Python 复查。");
        if (!handlers.length) syntax("try 后需要 except ValueError。");
        run = scope => {
          let control;
          try { control = body(scope); }
          catch (e) {
            // Never swallow a resource limit, syntax or unsupported-feature failure.
            if (!(e instanceof Failure) || e.reason !== "runtime") throw e;
            const previous = handling;
            handling = e;
            try {
              for (const {at, type, caught} of handlers) {
                line = at;
                if (!type || matchesException(e.name, type(scope))) return caught(scope);
              }
              throw e;
            } finally { handling = previous; }
          }
          // The handlers above do not protect the else suite.
          return control || otherwise?.(scope);
        };
      } else if (row.next() === "while" || row.next() === "for") {
        const target = row.take("for") ? row.targets(locals) : null;
        row.need(target ? "in" : "while");
        const test = target ? row.values([":"]) : row.expr(), body = suite(locals,true), otherwise = elseSuite();
        run = scope => {
          const iterator = target ? iterable(test(scope))[Symbol.iterator]() : null;
          let first = true;
          while (true) {
            line = source.line;
            tick();
            if (!first) playback?.record(scope);
            first = false;
            if (iterator) {
              const item = iterator.next();
              if (item.done) break;
              bind(scope,target,item.value);
            } else if (!truth(test(scope))) break;
            const token = body(scope);
            if (token?.type === "return") return token;
            if (token?.type === "break") return;
          }
          return otherwise?.(scope);
        };
      } else {
        run = row.simple(locals,inLoop);
        row.end();
      }
      actions.push([source.line,run]);
    }
    return scope => {
      for (const [n,run] of actions) {
        line = n;
        tick();
        playback?.record(scope);
        const token = run(scope);
        if (token) return token;
      }
    };
  }
  return block(0,null,false);
}

const week24Tasks = new Set(["snapshot", "counts", "brute_nonempty", "max_nonempty", "equal_range", "batch",
  "parse_minutes", "parse_peaks", "brute_routes", "shortest_routes", "summarize_activity"]);
const taskSignatures = {
  summarize: "summarize(raw)",
  first_peak: "first_peak(raw)",
  snapshot: "snapshot(rows)",
  counts: "counts(n)",
  brute_nonempty: "brute_nonempty(values)",
  max_nonempty: "max_nonempty(values)",
  equal_range: "equal_range(a, x)",
  batch: "batch(initial, arrivals, capacity, quota)",
  parse_minutes: "parse_minutes(text)",
  parse_peaks: "parse_peaks(text)",
  brute_routes: "brute_routes(graph)",
  shortest_routes: "shortest_routes(graph)",
  summarize_activity: "summarize_activity(text)"
};
const taskExamples = {
  snapshot: "[[1], [2, 3]] 或 [[4]] * 2",
  counts: "5",
  brute_nonempty: "[2, -5, 4, 3]",
  max_nonempty: "[-3, -1, -2]",
  equal_range: "[1, 2, 2, 2, 5], 2",
  batch: '["A", "B"], ["C", "D"], 2, 1',
  parse_minutes: "'subject\\tminutes\\nMath\\t20\\n'",
  parse_peaks: "'subject\\tminutes\\nMath\\t20\\nMath\\t5\\n'",
  brute_routes: "[[1, 2], [3], [3], []]",
  shortest_routes: "[[2, 1], [4], [3, 4], [4], []]",
  summarize_activity: "'reader\\tday\\tdone\\n01\\t1\\t0\\n'"
};
const isStrictInt = v => typeof v === "number" && Number.isSafeInteger(v);
const isIntList = v => Array.isArray(v) && !(v instanceof Tuple) && v.every(isStrictInt);
const isStrList = v => Array.isArray(v) && !(v instanceof Tuple) && v.every(x => typeof x === "string");
function isForwardDag(g) {
  if (!Array.isArray(g) || g instanceof Tuple || !g.length) return false;
  const n = g.length;
  for (let u = 0; u < n; u++) {
    const row = g[u];
    if (!isIntList(row)) return false;
    const seen = new Set();
    for (const v of row) {
      if (v <= u || v >= n || seen.has(v)) return false;
      seen.add(v);
    }
  }
  return true;
}
function makePyDict(pairs) {
  const d = new PyDict();
  for (const [k, v] of pairs) d.entries.set(pyKey(k), {key: k, value: v});
  return d;
}
function strictMatches(actual, expected, field) {
  if (field === "mean" && expected !== null) {
    return (typeof actual === "number" || actual instanceof PyFloat) &&
      asFloat(actual) === asFloat(expected);
  }
  if (typeof actual === "boolean" || typeof expected === "boolean") return actual === expected;
  if (expected === null) return actual === null;
  if (expected instanceof PyFloat) return actual instanceof PyFloat && actual.value === expected.value;
  if (typeof expected === "number" || typeof expected === "string")
    return typeof actual === typeof expected && actual === expected;
  if (expected instanceof PyDict) {
    if (!(actual instanceof PyDict) || actual.entries.size !== expected.entries.size) return false;
    for (const [hk, entry] of expected.entries) {
      const other = actual.entries.get(hk);
      if (!other || !strictMatches(other.value, entry.value, entry.key)) return false;
    }
    return true;
  }
  if (expected instanceof Tuple)
    return actual instanceof Tuple && actual.length === expected.length &&
      expected.every((v, i) => strictMatches(actual[i], v));
  if (Array.isArray(expected))
    return Array.isArray(actual) && !(actual instanceof Tuple) && actual.length === expected.length &&
      expected.every((v, i) => strictMatches(actual[i], v));
  return actual === expected;
}
function cloneValue(v) {
  if (v instanceof Tuple) return Tuple.from(v, cloneValue);
  if (Array.isArray(v)) return v.map(cloneValue);
  return v;
}
function maxNonemptySum(values) {
  if (!values.length) return "ValueError";
  let ending = values[0], best = values[0];
  for (let i = 1; i < values.length; i++) {
    const v = values[i];
    ending = Math.max(v, ending + v);
    best = Math.max(best, ending);
  }
  return best;
}
function bisectLeft(a, x) {
  let lo = 0, hi = a.length;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (a[mid] < x) lo = mid + 1;
    else hi = mid;
  }
  return lo;
}
function bisectRight(a, x) {
  let lo = 0, hi = a.length;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (a[mid] <= x) lo = mid + 1;
    else hi = mid;
  }
  return lo;
}
function expectedG1(text, peaks) {
  if (!text.length) return {error: "ValueError", line: 1};
  const lines = text.replace(/\r\n/g, "\n").split("\n");
  if (text.endsWith("\n")) lines.pop();
  if (lines[0] !== "subject\tminutes") return {error: "ValueError", line: 1};
  if (lines.length === 1) return {error: "ValueError", line: 2};
  let count = 0, total = 0;
  const groups = new Map();
  for (let i = 1; i < lines.length; i++) {
    const lineNo = i + 1;
    const raw = lines[i];
    if (raw.includes("\r")) return {error: "ValueError", line: lineNo};
    const fields = raw.split("\t");
    if (fields.length !== 2) return {error: "ValueError", line: lineNo};
    const name = stripped(fields[0]), token = stripped(fields[1]);
    if (!name || !/^[0-9]{1,9}$/.test(token)) return {error: "ValueError", line: lineNo};
    const minutes = Number(token);
    count++;
    total += minutes;
    const prev = groups.get(name) ?? 0;
    groups.set(name, peaks ? Math.max(prev, minutes) : prev + minutes);
  }
  return Tuple.of(count, total, makePyDict([...groups.entries()]));
}
function expectedG3(graph) {
  const n = graph.length;
  const dist = new Array(n).fill(n);
  const ways = new Array(n).fill(0);
  dist[0] = 0;
  ways[0] = 1;
  for (let u = 0; u < n; u++) {
    if (dist[u] === n) continue;
    for (const v of graph[u]) {
      const cand = dist[u] + 1;
      if (cand < dist[v]) {
        dist[v] = cand;
        ways[v] = ways[u];
      } else if (cand === dist[v]) {
        ways[v] += ways[u];
      }
    }
  }
  return dist[n - 1] === n ? Tuple.of(-1, 0) : Tuple.of(dist[n - 1], ways[n - 1]);
}
function expectedM26(text) {
  const normalized = text.replaceAll("\r\n", "\n");
  if (normalized.includes("\r")) return "ValueError";
  const body = normalized.endsWith("\n") ? normalized.slice(0, -1) : normalized;
  const lines = body.split("\n");
  if (lines[0] !== "reader\tday\tdone" || lines.length === 1) return "ValueError";
  const records = new Map();
  const readers = new Set();
  const rowPat = /^([0-9]{1,3})\t([123])\t(0|[1-9][0-9]?|\?)$/;
  for (let i = 1; i < lines.length; i++) {
    const m = rowPat.exec(lines[i]);
    if (!m) return "ValueError";
    const reader = m[1], day = Number(m[2]), value = m[3] === "?" ? null : Number(m[3]);
    const key = reader + "\t" + day;
    if (records.has(key) && records.get(key) !== value) return "ValueError";
    records.set(key, value);
    readers.add(reader);
  }
  const statsDict = values => {
    const known = values.filter(v => v !== null);
    const total = known.reduce((a, b) => a + b, 0);
    return makePyDict([
      ["seen", values.length],
      ["known", known.length],
      ["total", total],
      ["mean", known.length ? new PyFloat(total / known.length) : null]
    ]);
  };
  const sortedReaders = [...readers].sort();
  const rows = [], grid = [];
  for (const reader of sortedReaders) {
    const present = [], rowVals = [];
    for (const day of [1, 2, 3]) {
      const key = reader + "\t" + day;
      if (records.has(key)) {
        present.push(records.get(key));
        rowVals.push(records.get(key));
      } else rowVals.push(null);
    }
    const s = statsDict(present);
    rows.push(makePyDict([["reader", reader], ...[...s.entries.values()].map(e => [e.key, e.value])]));
    grid.push(rowVals);
  }
  const goals = [[2, 10, 8], [5, 12, 6]];
  const passed = goals.map(g => grid.map(row => row.map((v, i) => v === null ? null : (v >= g[i] ? 1 : 0))));
  return makePyDict([
    ["rows", rows],
    ["overall", statsDict([...records.values()])],
    ["passed", passed]
  ]);
}
function expectedPractice(task, args) {
  if (task === "snapshot") return cloneValue(args[0]);
  if (task === "counts") {
    const n = args[0];
    let capacity = 1, moved = 0;
    while (capacity < n) {
      moved += capacity;
      capacity *= 2;
    }
    return Tuple.of(n, n * n, moved);
  }
  if (task === "brute_nonempty" || task === "max_nonempty") return maxNonemptySum(args[0]);
  if (task === "equal_range") return Tuple.of(bisectLeft(args[0], args[1]), bisectRight(args[0], args[1]));
  if (task === "batch") {
    const [initial, arrivals, capacity, quota] = args;
    if (capacity < 1 || quota < 0 || initial.length > capacity) return "ValueError";
    const free = capacity - Math.max(0, initial.length - quota);
    return Tuple.of(initial.concat(arrivals.slice(0, free)), arrivals.slice(free));
  }
  if (task === "parse_minutes" || task === "parse_peaks") return expectedG1(args[0], task === "parse_peaks");
  if (task === "brute_routes" || task === "shortest_routes") return expectedG3(args[0]);
  if (task === "summarize_activity") return expectedM26(args[0]);
}
function formatArgs(task, args, label) {
  if (label !== undefined) return label;
  return args.map(a => show(a, true)).join(", ");
}
function parseArgs(task, raw) {
  const prevLine = line;
  const inputError = msg => { throw new Failure("syntax", "InputError", msg, 0); };
  line = 0;
  try {
    if (!raw.trim()) inputError("请输入测试参数。例如 " + taskExamples[task] + "。");
    let value;
    try {
      const rows = tokenize(raw);
      if (rows.length !== 1 || rows[0].indent !== 0) throw Error("multiline");
      const row = new Row(rows[0].tokens);
      const expr = row.values();
      row.end();
      value = expr(new Map());
    } catch {
      inputError("测试输入格式不对。例如 " + taskExamples[task] + "。");
    }
    const single = task !== "equal_range" && task !== "batch";
    let args;
    if (single) {
      if (value instanceof Tuple) inputError(task + " 只需输入 1 个参数。例如 " + taskExamples[task] + "。");
      args = [value];
    } else {
      args = value instanceof Tuple ? [...value] : [value];
      const needCount = task === "equal_range" ? 2 : 4;
      if (args.length !== needCount)
        inputError(task + " 需要 " + needCount + " 个参数。例如 " + taskExamples[task] + "。");
    }
    if (task === "snapshot") {
      if (!Array.isArray(args[0]) || args[0] instanceof Tuple || !args[0].every(isIntList))
        inputError("snapshot 需要整数列表组成的列表。例如 " + taskExamples.snapshot + "。");
    } else if (task === "counts") {
      if (!isStrictInt(args[0]) || args[0] < 0 || args[0] > 1000000)
        inputError("counts 需要 0 到 1000000 的整数。例如 5。");
    } else if (task === "brute_nonempty" || task === "max_nonempty") {
      if (!isIntList(args[0]))
        inputError(task + " 需要整数列表。例如 " + taskExamples[task] + "。");
    } else if (task === "equal_range") {
      const [a, x] = args;
      if (!isIntList(a) || !a.every((v, i) => !i || a[i - 1] <= v) || !isStrictInt(x))
        inputError("equal_range 需要非降序整数列表和整数目标。例如 " + taskExamples.equal_range + "。");
    } else if (task === "batch") {
      const [initial, arrivals, capacity, quota] = args;
      if (!isStrList(initial) || !isStrList(arrivals) || !isStrictInt(capacity) || !isStrictInt(quota))
        inputError("batch 需要两个字符串列表和两个整数。例如 " + taskExamples.batch + "。");
    } else if (task === "parse_minutes" || task === "parse_peaks" || task === "summarize_activity") {
      if (typeof args[0] !== "string")
        inputError(task + " 需要带引号的表格文本。例如 " + taskExamples[task] + "。");
    } else if (task === "brute_routes" || task === "shortest_routes") {
      if (!isForwardDag(args[0]))
        inputError(task + " 需要编号严格递增的邻接表。例如 " + taskExamples[task] + "。");
    }
    return {args, label: raw.trim()};
  } finally {
    line = prevLine;
  }
}
function suiteCases(task) {
  if (task === "snapshot") {
    const emptyShared = [], fourShared = [4];
    return [
      {args: [[]]},
      {args: [[[]]]},
      {args: [[[1], [2, 3]]]},
      {args: [[emptyShared, emptyShared, emptyShared]], label: "[[]] * 3"},
      {args: [[fourShared, fourShared]], label: "[[4]] * 2"},
      {args: [[[0], [0]]]}
    ];
  }
  if (task === "counts") return [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 16, 17, 33].map(n => ({args: [n]}));
  if (task === "brute_nonempty" || task === "max_nonempty") {
    const list = [{args: [[]]}];
    const pool = [-3, 0, 2];
    function gen(size, pick) {
      if (pick.length === size) { list.push({args: [pick.slice()]}); return; }
      for (const v of pool) { pick.push(v); gen(size, pick); pick.pop(); }
    }
    for (let size = 1; size <= 5; size++) gen(size, []);
    list.push({args: [[-3, -1, -2]]}, {args: [[2, -5, 4, 3]]});
    return list;
  }
  if (task === "equal_range") {
    const list = [];
    const pool = [-1, 0, 2];
    const targets = [-2, -1, 0, 1, 2, 3];
    function gen(size, start, pick) {
      if (pick.length === size) {
        for (const x of targets) list.push({args: [pick.slice(), x]});
        return;
      }
      for (let i = start; i < pool.length; i++) {
        pick.push(pool[i]);
        gen(size, i, pick);
        pick.pop();
      }
    }
    for (let size = 0; size <= 5; size++) gen(size, 0, []);
    return list;
  }
  if (task === "parse_minutes" || task === "parse_peaks") {
    const header = "subject\tminutes\n";
    const sample = header + "Z\t05\nA\t0\n Z \t 3 \nz\t1";
    const list = [
      {args: [sample]},
      {args: ["subject\tminutes\r\n数学\t0\r\n"]},
      ...["subject\tminutes\nMath\t20\nMath\t5\n", "subject\tminutes\r\nMath\t20\r\nMath\t5\r\n",
          header + "Math\t20\nMath\t5", "subject\tminutes\rMath\t20\rMath\t5",
          header + "Math\t20\nMath\t5\r", header + "Math\t20\rMath\t5\n"].map(text => ({args:[text]})),
      {args: [header + "A\t999999999\nA\t1\n"]},
      {args: [""]},
      {args: ["name\tminutes\nA\t7"]},
      {args: [header]},
    ];
    for (const bad of ["", "A", "A\t3\t", " \t5", "A\t", "A\t-1", "A\t1.0",
                       "A\t1_0", "A\t+3", "A\t９", "A\t0000000000"]) {
      list.push({args: [header + "B\t7\n" + bad + "\n"]});
    }
    if (task === "parse_peaks") {
      list.push({args: [header + "A\t1\nA\t2\nA\t2"]});
      list.push({args: [header + "A\t1\nA\t2\nB\t-1"]});
    }
    return list;
  }
  if (task === "brute_routes" || task === "shortest_routes") {
    const list = [{args: [[[]]]}];
    for (let n = 2; n <= 5; n++) {
      const edges = [];
      for (let u = 0; u < n; u++) for (let v = u + 1; v < n; v++) edges.push([u, v]);
      const total = 1 << edges.length;
      for (let mask = 0; mask < total; mask++) {
        const g = Array.from({length: n}, () => []);
        for (let bit = 0; bit < edges.length; bit++) {
          if (mask & (1 << bit)) g[edges[bit][0]].push(edges[bit][1]);
        }
        list.push({args: [g]});
      }
    }
    list.push({args: [[[2, 1], [3], [3], [5, 4], [6], [6], []]]});
    return list;
  }
  if (task === "summarize_activity") {
    const header = "reader\tday\tdone\n";
    const sample = header + "01\t1\t0\n1\t1\t4\n01\t2\t12\n1\t2\t?\n01\t3\t6\n01\t2\t12\n1\t3\t12\n02\t1\t?\n";
    const lines = sample.slice(0, -1).split("\n");
    const reversed = [lines[0], ...lines.slice(1).reverse()].join("\r\n");
    const list = [
      {args: [sample]},
      {args: [reversed]},
      {args: [header + "002\t3\t?\n002\t3\t?"]},
      {args: [header + "0\t3\t0\n0\t1\t5\n0\t2\t99\n"]},
      {args: [""]},
      {args: [header]},
      {args: [sample.replace("reader", "id")]},
      {args: [sample.replace("\n", "\r")]},
    ];
    for (const tail of ["01\t2\t0", "1\t2\t0", "01\t2", "", "7\t1\t100",
                        "7\t1\t-1", "7\t1\t2 ", "7\t1\t01", "7\t4\t1", "７\t1\t2"]) {
      list.push({args: [sample + tail + "\n"]});
    }
    return list;
  }
  const list = [];
  const initials = [[], ["A"], ["A", "B"], ["B", "A", "B"]];
  const arrivalsList = [[], ["D"], ["C", "D", "C", "E"]];
  for (const capacity of [1, 2, 3]) {
    for (const quota of [0, 1, 2, 3, 4]) {
      for (const initial of initials) {
        for (const arrivals of arrivalsList) {
          list.push({args: [initial.slice(), arrivals.slice(), capacity, quota]});
        }
      }
    }
  }
  for (const [capacity, quota] of [[0, 1], [-1, 0], [2, -1]]) {
    list.push({args: [[], [], capacity, quota]});
  }
  return list;
}

// The worker CSP disallows imports. Parse exactly the small inputs accepted
// by algorithm-models.js, and check them independently of its visual traces.
const lessonSignatures = new Map([
  ["window","shortest(a, target)"], ["window_extra","shortest_span(a, target)"],
  ["list","reverse(head)"], ["list_extra","reverse_prefix(head, k)"],
  ["tree","depth(node)"], ["tree_extra","min_depth(node)"],
  ["graph","shortest_path(adj, start, goal)"], ["graph_extra","route_count(adj, start, goal)"],
  ["dp","min_coins(coins, amount)"], ["dp_extra","coin_plan(coins, amount)"]
]);

function lessonInputError(message) {
  throw new Failure("syntax", "InputError", message, 0);
}
function lessonInt(text, low, high) {
  const n = Number(text);
  if (!/^-?[0-9]+$/.test(text) || n < low || n > high)
    lessonInputError("请填写 " + low + " 到 " + high + " 之间的整数。");
  return n || 0;
}
function lessonItems(raw, max) {
  if (raw.startsWith("[") && raw.endsWith("]")) raw = raw.slice(1,-1).trim();
  if (!raw) return [];
  const items = raw.split(/[,，]/).map(x => x.trim());
  if (items.length > max || items.includes("")) lessonInputError("最多 " + max + " 项，逗号之间不能留空。");
  return items;
}

function lessonTree(text, extra) {
  const items = lessonItems(text,31);
  let index = 0, id = 0, min = Infinity, max = 0;
  const queue = [];
  function take(level) {
    if (index === items.length) return null;
    const token = items[index++];
    if (/^(null|none|#|空)$/i.test(token)) return null;
    if (level > 4) lessonInputError("二叉树最多 4 层。");
    const node = new LessonNode(id++,lessonInt(token,-99,99),true);
    queue.push({node,level});
    return node;
  }
  const root = take(1);
  for (const {node,level} of queue) {
    node.left = take(level + 1);
    node.right = take(level + 1);
    if (!node.left && !node.right) {
      min = Math.min(min,level);
      max = Math.max(max,level);
    }
  }
  if (index < items.length) lessonInputError("层序输入中出现没有父节点的项。");
  return {args:[root], expected:root && extra ? min : max};
}

function lessonGraph([count, raw, from, to], extra) {
  const size = lessonInt(count,1,8), start = lessonInt(from,0,size - 1), goal = lessonInt(to,0,size - 1);
  const adj = Array.from({length:size}, () => []);
  for (const edge of lessonItems(raw,28)) {
    const match = edge.match(/^(\d+)\s*-\s*(\d+)$/);
    if (!match) lessonInputError("请按 0-1,1-2 的格式填写无向边。");
    const a = lessonInt(match[1],0,size - 1), b = lessonInt(match[2],0,size - 1);
    if (a === b || adj[a].includes(b)) lessonInputError("不能含自环或重复的无向边。");
    adj[a].push(b);
    adj[b].push(a);
  }
  for (const row of adj) row.sort((a,b) => a - b);
  const ways = Array(size).fill(0), paths = Array(size).fill(null), queue = [start];
  ways[start] = 1;
  paths[start] = [start];
  for (const u of queue) {
    for (const v of adj[u]) {
      if (!paths[v]) {
        paths[v] = paths[u].concat(v);
        queue.push(v);
      }
      if (paths[v].length === paths[u].length + 1) ways[v] += ways[u];
    }
  }
  const path = paths[goal] || [];
  return {args:[adj,start,goal], expected:extra ? Tuple.of(path.length - 1, ways[goal]) : path};
}

function prepareLesson(task, input) {
  const [kind,extra] = task.split("_");
  const size = kind === "graph" ? 4 : kind === "tree" || task === "list" ? 1 : 2;
  if (!Array.isArray(input) || input.length !== size) lessonInputError("请按题目填写全部输入框。");
  for (const field of input) {
    if (typeof field !== "string" || field.length > 512) lessonInputError("每项输入最多 512 字符。");
  }
  const fields = input.map(x => x.trim()), [first,second] = fields;
  if (kind === "tree") return lessonTree(first,extra);
  if (kind === "graph") return lessonGraph(fields,extra);
  if (kind === "list") {
    const nodes = lessonItems(first,8).map((v,i) => new LessonNode(i,lessonInt(v,-99,99)));
    for (let i = 1; i < nodes.length; i++) nodes[i - 1].next = nodes[i];
    const k = extra ? lessonInt(second,0,9999) : nodes.length, head = nodes[0] ?? null;
    const order = nodes.slice(0,k).reverse().concat(nodes.slice(k));
    return {args:extra ? [head,k] : [head], order, expected:order.map(node => node.value)};
  }
  if (kind === "window") {
    const a = lessonItems(first,12).map(v => lessonInt(v,1,99)), target = lessonInt(second,1,9999);
    // Try lengths then left endpoints. This independently checks both tie
    // breaking and repeated contraction of the learner's sliding window.
    for (let n = 1; n <= a.length; n++) {
      for (let i = 0; i + n <= a.length; i++) {
        if (a.slice(i,i+n).reduce((sum,x) => sum+x,0) >= target)
          return {args:[a,target], expected:extra ? Tuple.of(i,i+n) : n};
      }
    }
    return {args:[a,target], expected:extra ? null : 0};
  }
  const coins = lessonItems(first,5).map(v => lessonInt(v,1,99)), amount = lessonInt(second,0,15);
  if (new Set(coins).size !== coins.length) lessonInputError("面值不能重复。");
  // Breadth first search over totals supplies one shortest plan.
  const queue = [0], plans = Array(amount + 1).fill(null);
  plans[0] = [];
  for (const total of queue) {
    for (const coin of coins) {
      const next = total + coin;
      if (next <= amount && !plans[next]) {
        plans[next] = plans[total].concat(coin);
        queue.push(next);
      }
    }
  }
  const plan = plans[amount];
  return {args:[coins,amount], expected:extra ? plan : plan?.length ?? -1};
}

function checkLessonResult({args,expected,order}, before, task, result) {
  if (order) {
    if (result !== null && !(result instanceof LessonNode))
      return {actual:show(result,true), message:"请返回原链表的新头节点，空链返回 None。"};
    const seen = new Set();
    for (let node = result; node; node = node.next) {
      if (seen.has(node)) return {actual:"环 → #" + node.id, message:"链表出现环。检查尾节点和 next 指向。"};
      seen.add(node);
      tick();
    }
    const actualNodes = Array.from(seen);
    const actual = show(actualNodes.map(n => n.value),true);
    if (seen.size !== order.length || actualNodes.some((n,i) => n !== order[i])) {
      const ids = nodes => nodes.map(node => "#" + node.id).join(" → ") || "None";
      return {actual, message:"按原节点编号应为 " + ids(order) + "，实际为 " + ids(actualNodes) + "。请核对 next 指向，注意区分值相同的节点。"};
    }
    return {actual};
  }
  const actual = show(result,true);
  if (!strictMatches(args,before)) return {actual,message:"请保留原输入，不要改写传入的列表。"};
  if (task === "dp_extra" && expected !== null) {
    const [coins,amount] = before;
    if (!Array.isArray(result) || result instanceof Tuple || result.length !== expected.length ||
        !result.every(coin => coins.includes(coin)) || result.reduce((sum,c) => sum+c,0) !== amount)
      return {actual,message:"核对可用面值、总金额和最少枚数。任意最优方案都可以。"};
  } else if (!strictMatches(result,expected)) {
    return {actual,message:"返回值与预期不同。请核对数值、类型和边界条件。"};
  }
  return {actual};
}


function lessonCases(task) {
  const [kind,extra] = task.split("_");
  if (kind === "window") {
    const values = ["2,3,1,2,4,3","2,5,2,5","1,1,7","[]","3","6,6,6","2,2,1","99,1,10",
      "1,2,3,4,5,6,7,8,9,10,11,12","9,6,3,1","1,8,2"];
    return values.flatMap(a => ["7","1","2","6","8","15","78","9999"].map(t => [a,t]));
  }
  if (kind === "list") {
    const values = ["1,2,3,4,5", "7,7,9", "[]", "0", "1,2", "4,4,2,4", "7,7", "-99,0,99",
      "1,-2,3,4,-5,6,7,-8"];
    return values.flatMap(a => extra ? ["2","0","1","3","4","8","9999"].map(k => [a,k]) : [[a]]);
  }
  if (kind === "tree") return [
    "3,9,20,null,null,15,7","[]","0","null","1,2","1,null,2","1,1,1","2,3,4,null,5",
    "1,null,2,null,3,null,4","-99,0,null,4,null,99","0,1,2,#,3,4,#,5,6",
    "0,1,2,3,4,5,6,7,8,9,10,11,12,13,14","1,2,3,#,#,#,4,#,5"
  ].map(a => [a]);
  if (kind === "graph") {
    const edges = "0-1,0-2,1-3,2-3,2-4,4-5";
    const list = [["6",edges,"0","5"], ["6",edges + ",3-5","0","5"], ["1","","0","0"],
      ["8","7-5,7-6,5-3,5-4,6-4,6-3,3-1,4-1,0-1","7","0"]];
    // Exhaust all labeled simple undirected graphs on four vertices.
    for (let mask = 0; mask < 64; mask++) {
      const pairs = ["0-2","1-0","3-2","1-3","2-1","0-3"].filter((_,i) => mask & (1 << i));
      list.push(["4",pairs.join(","),"0","3"]);
    }
    return list;
  }
  return ["1,3,4","2,3,4","[]","1","2","4,2","5,2","99","3,7,2,1,4","6,9,4"]
    .flatMap(coins => ["6","0","1","2","3","7","11","15"].map(amount => [coins,amount]));
}


function evaluateAttempt({code,input,task,mode,trace}) {
  const isWeek1 = task === "summarize" || task === "first_peak";
  const isWeek24 = week24Tasks.has(task);
  const lesson = lessonSignatures.get(task);
  const tests = mode === "test" ? (lesson ? lessonCases(task) : isWeek24 ? suiteCases(task) : cases) :
    (isWeek24 ? null : [input]);
  let total = tests ? tests.length : 1;
  let passedCount = 0, current = lesson ? tests[0] : input, required = "", running = false;
  let actual = "", reason = "ok", message = "";
  playback = null;
  steps = 100000;
  space = 524288;
  output = "";
  line = 0;
  handling = null;
  try {
    if (typeof code !== "string" || code.length > 12000 || (!lesson && (typeof input !== "string" || input.length > 512)))
      fail("limit","LengthLimit","代码最多 12000 字符，输入最多 512 字符。");
    if (!lesson && !isWeek1 && !isWeek24 && task !== "print") unsupported("请选择支持的练习任务。");
    const single = lesson && mode !== "test" ? prepareLesson(task,input) : null;
    const program = compileRows(tokenize(code));
    const globals = new Map([["__name__","practice"]]);
    for (const name of ["len","abs","sum","max","min","int","float","round","str","repr","list","tuple","map","all","any",
                       "print","range","enumerate","iter","next","zip","bool","sorted","reversed","filter","dict","set"]) {
      define(globals,name, (args,keywords) => builtin(name,args,keywords));
    }
    for (const name of exceptionParents.keys()) {
      const constructor = (args,keywords) => {
        bindKeywords(args,keywords);
        return new PyException(name,args);
      };
      exceptionNames.set(constructor,name);
      define(globals,name,constructor);
    }
    program(globals);
    if (task === "print") return {passed:true,reason:"ok",line:0,message:"",stdout:output};
    const fn = globals.get(lesson ? lesson.split("(")[0] : task);
    if (typeof fn !== "function")
      fail("missing","NameError","请定义函数 " + (lesson || taskSignatures[task]) + "。");
    if (lesson) {
      let suiteSteps = 1200000;
      for (const raw of tests) {
        current = raw;
        const item = single || prepareLesson(task,raw);
        const before = cloneValue(item.args);
        const budget = Math.min(100000,suiteSteps);
        steps = budget;
        space = 524288;
        required = show(item.expected,true);
        running = true;
        if (trace === true) playback = new Playback();
        const result = invoke(fn,item.args);
        const check = checkLessonResult(item,before,task,result);
        actual = check.actual.slice(0,4096);
        if (check.message) {
          reason = "wrong";
          message = check.message;
          break;
        }
        suiteSteps -= budget - steps;
        passedCount++;
      }
    } else if (isWeek1) {
      for (const raw of tests) {
        current = raw;
        required = expected(raw,task);
        running = true;
        let result;
        if (trace === true) playback = new Playback();
        try {
          result = invoke(fn,[raw]);
        } catch (e) {
          if (!(e instanceof Failure) || e.reason !== "runtime" || e.name !== "ValueError") throw e;
          actual = "ValueError";
          if (required !== actual) {
            reason = "wrong";
            message = "这个输入有效，程序却拒绝了它。";
            break;
          }
          passedCount++;
          continue;
        }
        actual = show(result,true);
        const matchesType = task === "summarize" ?
          result instanceof Tuple && result.length === 3 && result.every(Number.isSafeInteger) :
          Number.isSafeInteger(result);
        if (!matchesType || actual !== required) {
          reason = "wrong";
          message = required === "ValueError" ? "这一行含非法字段，不能返回统计结果。" :
            "返回值与预期不同。先写下每一步应该得到的值。";
          break;
        }
        passedCount++;
      }
    } else {
      const runList = mode === "test" ? tests : [parseArgs(task, input)];
      total = runList.length;
      const isGraphSuite = task === "brute_routes" || task === "shortest_routes";
      let suiteSteps = mode === "test" ? (isGraphSuite ? 1200000 : 800000) : 100000;
      for (const item of runList) {
        const callArgs = item.args;
        const before = cloneValue(callArgs);
        const originalRowRefs = task === "snapshot" ? callArgs[0].slice() : null;
        current = formatArgs(task, before, item.label);
        const expectedVal = expectedPractice(task, before);
        const wantError = expectedVal === "ValueError" || (expectedVal && typeof expectedVal === "object" && expectedVal.error === "ValueError");
        const wantLine = expectedVal && typeof expectedVal === "object" && expectedVal.line;
        required = expectedVal === "ValueError" ? "ValueError" :
          wantLine ? "ValueError (line " + wantLine + ")" : show(expectedVal, true);
        running = true;
        const caseBudget = Math.min(suiteSteps, 100000);
        steps = caseBudget;
        space = 524288;
        let result, raisedValueError = false, caughtMessage = "";
        if (trace === true) playback = new Playback();
        try {
          result = invoke(fn, callArgs);
        } catch (e) {
          if (!(e instanceof Failure) || e.reason !== "runtime" || e.name !== "ValueError") throw e;
          raisedValueError = true;
          caughtMessage = e.message;
          actual = "ValueError";
        }
        suiteSteps -= caseBudget - steps;
        if (suiteSteps < 0) fail("timeout", "Timeout", "执行步数超限。检查循环条件和每轮的更新。");
        const mutated = !strictMatches(callArgs, before) ||
          (originalRowRefs !== null && callArgs[0].some((r, i) => r !== originalRowRefs[i]));
        if (mutated) {
          reason = "wrong";
          message = originalRowRefs !== null && !strictMatches(callArgs, before)
            ? "函数修改了传入的数据，请保留原输入。"
            : originalRowRefs !== null && callArgs[0].some((r, i) => r !== originalRowRefs[i])
              ? "snapshot 替换了原列表中的行，请保留原输入。"
              : "函数修改了传入的数据，请保留原输入。";
          break;
        }
        if (raisedValueError) {
          if (!wantError) {
            reason = "wrong";
            message = "这个输入有效，程序却拒绝了它。";
            break;
          }
          if (wantLine && !new RegExp("\\bline\\s+" + wantLine + "\\b").test(caughtMessage)) {
            actual = "ValueError(" + JSON.stringify(caughtMessage) + ")";
            reason = "wrong";
            message = "抛出了 ValueError，但提示信息缺少准确行号 line " + wantLine + "。";
            break;
          }
          passedCount++;
          continue;
        }
        actual = show(result, true);
        if (wantError || !strictMatches(result, expectedVal)) {
          reason = "wrong";
          message = wantLine ? "这组数据不合法，应抛出 ValueError 并标明 line " + wantLine + "。" :
            wantError ? "这组参数不合法，应抛出 ValueError。" :
            "返回值与预期不同。请同时核对数值与类型。";
          break;
        }
        if (task === "snapshot") {
          const seen = new Set([callArgs[0], ...callArgs[0]]);
          let aliased = false;
          for (const part of [result, ...result]) {
            if (seen.has(part)) { aliased = true; break; }
            seen.add(part);
          }
          if (aliased) {
            reason = "wrong";
            message = "snapshot 的结果仍共享列表。请检查外层和每一行，确保每一行都新建副本。";
            break;
          }
        }
        passedCount++;
      }
    }
  } catch (e) {
    if (e instanceof Failure) {
      ({reason,message,name:actual,line} = e);
    } else {
      reason = "limit";
      message = "嵌套或递归太深。试着把问题拆成几个小函数。";
      actual = "RecursionLimit";
    }
  }
  return {input:current, expected:required, actual, reason, message:message.slice(0,256),
          passed:reason === "ok", line:reason === "ok" ? 0 : line, running,
          passedCount, total, stdout:output.slice(0,4096),
          ...(trace === true ? (playback || new Playback()).result() : {})};
}

self.onmessage = event => self.postMessage(evaluateAttempt(event.data));
