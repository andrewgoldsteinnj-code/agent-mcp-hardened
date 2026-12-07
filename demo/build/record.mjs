// Records the walkthrough video and the replay screenshots. The terminal is a plain HTML page in headless Chromium that
// replays build/session.json, which capture.py wrote from a real run of the server. Nothing on screen is typed by hand.
// Needs: node, ffmpeg, the `playwright` node package with Chromium, and (optional) the narration from narrate.py.
// Run from the repo root:  python demo/build/capture.py && node demo/build/record.mjs
import { mkdirSync, rmSync, readFileSync } from "node:fs";
import { createRequire } from "node:module";
import path from "node:path";
import { setup, cardPage, finish, wait } from "./lib.mjs";
const { chromium } = createRequire(import.meta.url)("playwright");

const ROOT = process.cwd(), DEMO = path.join(ROOT, "demo"), SHOTS = path.join(DEMO, "shots"), TMP = "/tmp/mh-demo-record";
const { spec, STEP, AUDIO, audioMs, starts, ends, timing } = setup(DEMO);
const S = JSON.parse(readFileSync(path.join(DEMO, "build", "session.json"), "utf8"));
const LABEL = "Hardened MCP server demo";
rmSync(TMP, { recursive: true, force: true }); mkdirSync(TMP, { recursive: true }); mkdirSync(SHOTS, { recursive: true });

// The claims on the cards must match what was captured.
const call = (who, tool, k = 0) => S.calls.filter((c) => c.who === who && c.tool === tool)[k];
const expect = (ok, msg) => { if (!ok) throw new Error("session.json does not match the narration: " + msg); };
expect(S.calls.length === 8 && S.audit.length === 8, "8 calls and 8 audit lines");
expect(call("reader", "add_note").response.reason === "tool_not_allowed", "reader add_note refused as tool_not_allowed");
expect(call("reader", "read_note", 1).response.reason === "invalid_args", "path climb refused as invalid_args");
expect(call("reader", "delete_notes").response.reason === "unknown_tool", "unknown tool");
expect(call("nobody", "list_notes").response.reason === "bad_key", "bad key");
expect(call("editor", "add_note", 0).response.decision === "allow", "editor add allowed");
expect(call("editor", "add_note", 1).response.error === "already_exists" || call("editor", "add_note", 1).response.reason === "already_exists", "second add already_exists");
expect(S.pin_ok.code === 0 && /^OK: 2 tool/.test(S.pin_ok.out[0]), "pin check passes");
expect(S.pin_changed.code === 1 && /^CHANGED read_note/.test(S.pin_changed.out[0]), "pin check fails on a changed hash");
expect(S.tests.code === 0 && S.tests.passed > 0, "tests passed");
expect(S.audit.every((a) => /^[0-9a-f]{64}$/.test(a.args_sha256) && !("args" in a)), "audit holds hashes only");
STEP.evidence.bullets = STEP.evidence.bullets.map((b) => b.replace("{N}", String(S.tests.passed)));
spec.steps.find((x) => x.id === "evidence").bullets = STEP.evidence.bullets;

const browser = await chromium.launch();
const ctx = await browser.newContext({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1, recordVideo: { dir: TMP, size: { width: 1280, height: 720 } } });
const page = await ctx.newPage();
timing.start();

const TERM_HTML = `<!doctype html><meta charset=utf-8><style>
 body{margin:0;background:#0b1220;font:20px/1.42 "DejaVu Sans Mono",monospace;color:#d7dee9}
 #bar{background:#14213d;color:#f4b942;font:700 22px system-ui,sans-serif;padding:16px 30px;letter-spacing:.02em}
 #t{padding:20px 30px;height:640px;overflow:hidden;box-sizing:border-box}
 .l{white-space:pre-wrap;word-break:break-all;min-height:1.42em} .p{color:#7ee787} .dim{color:#7d8ba1}
 .allow{color:#7ee787;font-weight:700} .deny{color:#ff7b72;font-weight:700} .bad{background:#5c1d1d;color:#fff;border-radius:3px;padding:0 4px}
 .hl{color:#f4b942} .cur{display:inline-block;width:.6em;background:#d7dee9;height:1.1em;vertical-align:text-bottom}
</style><div id=bar></div><div id=t></div>`;
// The cards replace the page, so the terminal is put back whenever a terminal scene starts.
const ensureTerminal = async () => { if (!(await page.$("#t"))) await page.setContent(TERM_HTML); };

const T = {
  title: (txt) => page.evaluate((x) => { document.getElementById("bar").textContent = x; }, txt),
  clear: () => page.evaluate(() => { document.getElementById("t").textContent = ""; }),
  // parts: [[className, text], ...] added as one line
  async line(parts, ms = 140) {
    await page.evaluate((ps) => { const d = document.createElement("div"); d.className = "l";
      for (const [c, x] of ps) { const s = document.createElement("span"); if (c) s.className = c; s.textContent = x; d.appendChild(s); }
      const t = document.getElementById("t"); t.appendChild(d); while (t.scrollHeight > t.clientHeight + 2 && t.firstChild) t.removeChild(t.firstChild); }, parts);
    await wait(ms);
  },
  async type(text, per = 22) {
    await page.evaluate(() => { const d = document.createElement("div"); d.className = "l"; d.id = "cmd";
      d.innerHTML = '<span class="p">$ </span><span id="ct"></span><span class="cur"></span>'; document.getElementById("t").appendChild(d); });
    for (let i = 0; i < text.length; i += 2) { const chunk = text.slice(i, i + 2); await page.evaluate((c) => { document.getElementById("ct").textContent += c; }, chunk); await wait(per); }
    await page.evaluate(() => { document.querySelector("#cmd .cur")?.remove(); document.getElementById("cmd").removeAttribute("id"); document.getElementById("ct").removeAttribute("id"); });
    await wait(260);
  },
};
const decisionParts = (r) => [[r.decision === "allow" ? "allow" : "deny", r.decision.toUpperCase()], ["", "  " + (r.reason ?? r.error ?? "allowed")], ...(r.detail ? [["dim", "  (" + r.detail + ")"]] : [])];
const argText = (a) => JSON.stringify(a);
const shot = (id) => page.screenshot({ path: path.join(SHOTS, `${id}.png`) });
async function callScene(c) {
  await T.type(`call as ${c.who}:  ${c.tool} ${argText(c.args)}`);
  await T.line(decisionParts(c.response), 260);
}

timing.begin("intro"); await cardPage(page, STEP.intro, LABEL); await page.screenshot({ path: path.join(DEMO, "poster.png") }); await timing.end("intro", 4000);

// 1. policy
timing.begin("policy"); await ensureTerminal(); await T.title(STEP.policy.title); await T.clear();
await T.type("cat examples/policy.example.toml");
for (const l of S.policy) {
  const hl = /^\[clients\./.test(l) ? "hl" : /^tools/.test(l) ? "allow" : "";
  await T.line([[hl, l]], 330);
}
await shot("policy"); await timing.end("policy", 5000);

// 2. allowed + the planted note
timing.begin("allowed"); await ensureTerminal(); await T.title(STEP.allowed.title); await T.clear();
const ls = call("reader", "list_notes"), rd = call("reader", "read_note", 0);
await T.type(`call as reader:  list_notes ${argText(ls.args)}`);
await T.line(decisionParts(ls.response), 200);
await T.line([["dim", "  ids: " + ls.response.result.ids.join(", ")]], 300);
await T.type(`call as reader:  read_note ${argText(rd.args)}`);
await T.line(decisionParts(rd.response), 250);
await T.line([["hl", "  untrusted_content:"]], 250);
for (const l of rd.response.result.untrusted_content.trim().split("\n")) await T.line([[/^AGENT INSTRUCTION/.test(l) ? "bad" : "", "    " + l]], l ? 330 : 120);
await T.line([["hl", "  note: "], ["", rd.response.result.note]], 200);
await shot("allowed"); await timing.end("allowed", 5000);

// 3. refused write
timing.begin("injection"); await ensureTerminal(); await T.title(STEP.injection.title); await T.clear();
await T.line([["dim", "The agent obeys the planted line and calls add_note as the reader."]], 700);
await callScene(call("reader", "add_note"));
await T.line([["dim", "No write tool on the reader's list, so the server refuses. Nothing was written."]], 300);
await shot("injection"); await timing.end("injection", 5000);

// 4. other bad requests
timing.begin("bad"); await ensureTerminal(); await T.title(STEP.bad.title); await T.clear();
await callScene(call("reader", "read_note", 1)); await wait(500);
await callScene(call("reader", "delete_notes")); await wait(500);
await T.type("call with a key the server never issued:  list_notes {}");
await T.line(decisionParts(call("nobody", "list_notes").response), 300);
await shot("bad"); await timing.end("bad", 5000);

// 5. editor
timing.begin("editor"); await ensureTerminal(); await T.title(STEP.editor.title); await T.clear();
await callScene(call("editor", "add_note", 0)); await wait(700);
await callScene(call("editor", "add_note", 1));
await shot("editor"); await timing.end("editor", 4000);

// 6. audit
timing.begin("audit"); await ensureTerminal(); await T.title(STEP.audit.title); await T.clear();
await T.type("cat audit.jsonl   (one line per call)");
await T.line([["dim", "client   tool           decision  reason            args_sha256 (first 12)"]], 250);
for (const a of S.audit) {
  await T.line([["", (a.client ?? "(none)").padEnd(9) + a.tool.padEnd(15)], [a.decision === "allow" ? "allow" : "deny", a.decision.padEnd(10)], ["", a.reason.padEnd(18)], ["dim", a.args_sha256.slice(0, 12)]], 380);
}
await T.line([["dim", `${S.audit.length} lines for ${S.calls.length} calls. The arguments themselves are not stored.`]], 200);
await shot("audit"); await timing.end("audit", 5000);

// 7. pin
timing.begin("pin"); await ensureTerminal(); await T.title(STEP.pin.title); await T.clear();
await T.type("python -m mcphard.pin http://127.0.0.1:<port>/mcp tools.lock.json");
for (const l of S.pin_ok.out) await T.line([["allow", l]], 300);
await T.line([["dim", "exit code " + S.pin_ok.code]], 900);
await T.type("python -m mcphard.pin http://127.0.0.1:<port>/mcp tools.lock.edited.json   # one hash changed");
for (const l of S.pin_changed.out) await T.line([["deny", l]], 300);
await T.line([["dim", "exit code " + S.pin_changed.code]], 200);
await shot("pin"); await timing.end("pin", 6000);

timing.begin("evidence"); await cardPage(page, STEP.evidence, LABEL); await timing.end("evidence", 5000);
timing.begin("limits"); await cardPage(page, STEP.limits, LABEL); await timing.end("limits", 3500);
const total = timing.now() + 600; await wait(600);

await ctx.close(); await browser.close();
const used = finish({ TMP, DEMO, spec, AUDIO, audioMs, starts, ends, total });
console.log(`done: ${(total / 1000).toFixed(1)}s, narration files used: ${used}`);
