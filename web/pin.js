"use strict";
// A JavaScript copy of two Python functions in this repo: hash_tool in mcphard/manifest.py
// and check_pins in mcphard/pin.py (DECISIONS D21). tests/test_web_parity.py runs the Python
// and this file on the same tools and fails on any difference.
//
// It handles the tool fields name, title, description, inputSchema, outputSchema, annotations
// and _meta, and whole numbers only. The Python reads each tool through the MCP library first,
// and the library drops fields it does not know, turns "true" into true and keeps 1.0 apart
// from 1. This copy refuses those inputs with a message instead of guessing what Python would do.
(function (root, make) {
  const api = make();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.PIN = api;
}(typeof globalThis === "object" ? globalThis : this, function () {
  class ReadError extends Error {}

  const TOP_FIELDS = ["name", "title", "description", "inputSchema", "outputSchema", "annotations", "_meta"];
  const HINTS = ["readOnlyHint", "destructiveHint", "idempotentHint", "openWorldHint"];
  const has = (object, key) => Object.prototype.hasOwnProperty.call(object, key);
  const isObject = (value) => value !== null && typeof value === "object" && !Array.isArray(value);

  // Python sorts keys by code point. JavaScript sorts by UTF-16 unit, which puts an emoji
  // before U+E000. Compare code points so both sides order keys the same way.
  function compareCodePoints(a, b) {
    const x = Array.from(a);
    const y = Array.from(b);
    const n = Math.min(x.length, y.length);
    for (let i = 0; i < n; i++) {
      const d = x[i].codePointAt(0) - y[i].codePointAt(0);
      if (d !== 0) return d;
    }
    return x.length - y.length;
  }

  const ESCAPES = { '"': '\\"', "\\": "\\\\", "\b": "\\b", "\f": "\\f", "\n": "\\n", "\r": "\\r", "\t": "\\t" };

  // Python's json.dumps with ensure_ascii=True: everything outside space..tilde becomes \uXXXX
  // in lower-case hex, one escape per UTF-16 unit, so an emoji is a surrogate pair.
  function quote(text) {
    let out = '"';
    for (let i = 0; i < text.length; i++) {
      const ch = text[i];
      const code = text.charCodeAt(i);
      if (has(ESCAPES, ch)) out += ESCAPES[ch];
      else if (code >= 0x20 && code <= 0x7e) out += ch;
      else out += "\\u" + code.toString(16).padStart(4, "0");
    }
    return out + '"';
  }

  // json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":"))
  function canonical(value) {
    if (value === null) return "null";
    if (typeof value === "boolean") return value ? "true" : "false";
    if (typeof value === "string") return quote(value);
    if (typeof value === "number") {
      if (!Number.isSafeInteger(value)) throw new ReadError("this page handles whole numbers up to 9007199254740991 only");
      return String(value);
    }
    if (Array.isArray(value)) return "[" + value.map(canonical).join(",") + "]";
    if (isObject(value)) {
      const keys = Object.keys(value).sort(compareCodePoints);
      return "{" + keys.map((key) => quote(key) + ":" + canonical(value[key])).join(",") + "}";
    }
    throw new ReadError("this value cannot be hashed");
  }

  // Python keeps 1.0 and 1 apart and keeps any size of whole number. JSON.parse does neither,
  // so look at the numbers as they were typed and refuse the ones it would change.
  function checkNumbers(text) {
    let inString = false;
    for (let i = 0; i < text.length; i++) {
      const ch = text[i];
      if (inString) {
        if (ch === "\\") i++;
        else if (ch === '"') inString = false;
      } else if (ch === '"') {
        inString = true;
      } else if (ch === "-" || (ch >= "0" && ch <= "9")) {
        let end = i;
        while (end < text.length && /[0-9eE.+-]/.test(text[end])) end++;
        const token = text.slice(i, end);
        if (/[.eE]/.test(token)) throw new ReadError("the number " + token + " has a decimal point or an exponent, and this page handles whole numbers only");
        if (!Number.isSafeInteger(Number(token))) throw new ReadError("the number " + token + " is too large for this page");
        i = end - 1;
      }
    }
  }

  function checkShape(tool) {
    if (!isObject(tool)) throw new ReadError("a tool has to be a JSON object");
    for (const key of Object.keys(tool)) {
      if (!TOP_FIELDS.includes(key)) throw new ReadError('this page does not handle the field "' + key + '"');
      if (tool[key] === null) throw new ReadError('"' + key + '" is null: leave the field out instead');
    }
    if (typeof tool.name !== "string") throw new ReadError('"name" has to be text');
    if (!isObject(tool.inputSchema)) throw new ReadError('"inputSchema" has to be an object');
    for (const key of ["title", "description"]) {
      if (has(tool, key) && typeof tool[key] !== "string") throw new ReadError('"' + key + '" has to be text');
    }
    for (const key of ["outputSchema", "_meta"]) {
      if (has(tool, key) && !isObject(tool[key])) throw new ReadError('"' + key + '" has to be an object');
    }
    if (has(tool, "annotations")) {
      const hints = tool.annotations;
      if (!isObject(hints)) throw new ReadError('"annotations" has to be an object');
      for (const key of Object.keys(hints)) {
        if (key !== "title" && !HINTS.includes(key)) throw new ReadError('this page does not handle the annotation "' + key + '"');
        if (hints[key] === null) throw new ReadError('the annotation "' + key + '" is null: leave it out instead');
        if (key === "title" ? typeof hints[key] !== "string" : typeof hints[key] !== "boolean") {
          throw new ReadError('the annotation "' + key + '" has to be ' + (key === "title" ? "text" : "true or false"));
        }
      }
    }
    return tool;
  }

  // Text from the page's box to a tool object, or a ReadError that says what is wrong.
  function readTool(text) {
    let value;
    try {
      value = JSON.parse(text);
    } catch (err) {
      throw new ReadError("this is not valid JSON (" + err.message + ")");
    }
    checkNumbers(text);
    return checkShape(value);
  }

  async function hashTool(tool, subtle) {
    const bytes = new TextEncoder().encode(canonical(tool));
    const digest = await subtle.digest("SHA-256", bytes);
    return Array.from(new Uint8Array(digest), (b) => b.toString(16).padStart(2, "0")).join("");
  }

  const isPinned = (name, pinned) => has(pinned, name);

  // The same two messages as mcphard/pin.py check_pins, in the same order.
  async function checkPins(listed, pinned, subtle) {
    const problems = [];
    for (const tool of listed) {
      if (!isPinned(tool.name, pinned)) {
        problems.push(tool.name + ": not in the lockfile (a tool you never reviewed)");
      } else if ((await hashTool(tool, subtle)) !== pinned[tool.name]) {
        problems.push(tool.name + ": description or schema changed since the lockfile was made");
      }
    }
    return problems;
  }

  return { ReadError, readTool, canonical, hashTool, isPinned, checkPins };
}));
