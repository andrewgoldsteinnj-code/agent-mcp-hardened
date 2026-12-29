"use strict";
// Usage: node web/parity-check.js golden.json
// golden.json is written by tests/test_web_parity.py from the real Python hash_tool and check_pins.
// Prints one line per mismatch and exits 1 if there is any. Not used by the page.
const fs = require("fs");
const path = require("path");
const { webcrypto } = require("crypto");

require(path.join(__dirname, "data.js"));
const PIN = require(path.join(__dirname, "pin.js"));
const SCENARIOS = require(path.join(__dirname, "scenarios.js"));

const subtle = webcrypto.subtle;
const DATA = globalThis.PIN_DATA;
const golden = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const bad = [];
let checks = 0;

function say(label, message) {
  bad.push(label + ": " + message);
}

(async () => {
  for (const c of golden.accepted) {
    checks++;
    try {
      const hash = await PIN.hashTool(PIN.readTool(c.text), subtle);
      if (hash !== c.hash) say(c.label, "js hash " + hash + " python " + c.hash);
    } catch (err) {
      say(c.label, "js refused a tool python accepts: " + err.message);
    }
  }

  for (const c of golden.refused) {
    checks++;
    try {
      PIN.readTool(c.text);
      say(c.label, "js accepted text it should refuse");
    } catch (err) {
      if (!(err instanceof PIN.ReadError)) say(c.label, "threw " + err.name + " instead of ReadError: " + err.message);
    }
  }

  for (const c of golden.pins) {
    checks++;
    try {
      const listed = c.listed.map((tool) => PIN.readTool(JSON.stringify(tool)));
      const got = await PIN.checkPins(listed, c.pinned, subtle);
      if (JSON.stringify(got) !== JSON.stringify(c.problems)) say(c.label, "js " + JSON.stringify(got) + " python " + JSON.stringify(c.problems));
    } catch (err) {
      say(c.label, "threw " + err.message);
    }
  }

  // The sample tools are what the lockfile pins, and each button does what its note says.
  checks++;
  const baseline = await PIN.checkPins(DATA.tools.map((t) => PIN.readTool(JSON.stringify(t, null, 2))), DATA.lockfile, subtle);
  if (baseline.length) say("sample tools", "do not match the lockfile: " + JSON.stringify(baseline));
  for (const scenario of SCENARIOS) {
    checks++;
    try {
      const result = scenario.apply(JSON.parse(JSON.stringify(DATA.tools)));
      const listed = result.tools.filter((t) => !result.unlisted.includes(t.name)).map((t) => PIN.readTool(JSON.stringify(t, null, 2)));
      const got = await PIN.checkPins(listed, DATA.lockfile, subtle);
      if (JSON.stringify(got) !== JSON.stringify(scenario.expect)) say("button " + scenario.id, "prints " + JSON.stringify(got) + " but expects " + JSON.stringify(scenario.expect));
    } catch (err) {
      say("button " + scenario.id, "threw " + err.message);
    }
  }

  if (bad.length) {
    console.log(bad.slice(0, 20).join("\n"));
    console.log(bad.length + " of " + checks + " checks differ");
    process.exit(1);
  }
  console.log(checks + " checks match");
})();
