"use strict";
// The page: shows the sample tools as editable JSON and runs the pin check on them. Every piece
// of text goes in with textContent. Nothing is fetched, stored or run from a string.
(function () {
  const DATA = globalThis.PIN_DATA;
  const PIN = globalThis.PIN;
  const SCENARIOS = globalThis.PIN_SCENARIOS;
  const subtle = globalThis.crypto && globalThis.crypto.subtle;

  const $ = (id) => document.getElementById(id);
  const toolsBox = $("tools");
  const resultBox = $("result");
  const noteBox = $("scenario-note");
  const STATES = {
    ok: ["Matches the lockfile", "ok"],
    changed: ["Changed since the lockfile", "bad"],
    unknown: ["Not in the lockfile", "bad"],
    error: ["Cannot read this tool", "bad"],
    unlisted: ["Not listed by the server", "muted"],
  };

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  const cards = [];
  let generation = 0;

  function addCard(tool, listed) {
    const n = cards.length + 1;
    const box = el("div", "card");
    const head = el("h3");
    const title = el("span", "tool-name", tool.name);
    const badge = el("span", "badge");
    head.append(title, badge);

    const listLabel = el("label", "inline");
    const listBox = el("input");
    listBox.type = "checkbox";
    listBox.checked = listed;
    listLabel.append(listBox, document.createTextNode(" The server lists this tool to this key"));

    const areaLabel = el("label", "", "The tool as the server sends it (JSON, you can edit it)");
    areaLabel.htmlFor = "tool-" + n;
    const area = el("textarea");
    area.id = "tool-" + n;
    area.spellcheck = false;
    area.value = JSON.stringify(tool, null, 2);
    area.rows = Math.min(32, area.value.split("\n").length + 1);

    const message = el("p", "err");
    const pinned = el("p", "hash-line");
    const now = el("p", "hash-line");
    box.append(head, listLabel, areaLabel, area, message, pinned, now);
    toolsBox.append(box);
    cards.push({ n, box, title, badge, listBox, area, message, pinned, now });
  }

  function setLine(node, label, value) {
    node.textContent = "";
    node.append(el("span", "key", label), el("code", "", value));
  }

  async function refresh() {
    const mine = ++generation;
    if (!subtle) {
      resultBox.textContent = "This browser does not offer SHA-256 on this page (it needs https or localhost), so the check cannot run.";
      return;
    }
    const rows = [];
    for (const card of cards) {
      const row = { card, listed: card.listBox.checked, tool: null, hash: null, error: null, state: null };
      try {
        row.tool = PIN.readTool(card.area.value);
        row.hash = await PIN.hashTool(row.tool, subtle);
      } catch (err) {
        if (!(err instanceof PIN.ReadError)) throw err;
        row.error = err.message;
      }
      rows.push(row);
    }
    const listedTools = rows.filter((r) => r.listed && r.tool).map((r) => r.tool);
    const problems = await PIN.checkPins(listedTools, DATA.lockfile, subtle);
    for (const row of rows) {
      if (!row.listed) {
        row.state = "unlisted";
      } else if (row.error) {
        row.state = "error";
      } else {
        // The same function that builds the result below, one tool at a time.
        const own = await PIN.checkPins([row.tool], DATA.lockfile, subtle);
        if (own.length === 0) row.state = "ok";
        else row.state = PIN.isPinned(row.tool.name, DATA.lockfile) ? "changed" : "unknown";
      }
    }
    if (mine !== generation) return;

    for (const row of rows) {
      const [text, kind] = STATES[row.state];
      const card = row.card;
      card.title.textContent = row.tool ? row.tool.name : "Tool " + card.n;
      card.badge.textContent = text;
      card.badge.className = "badge " + kind;
      card.box.dataset.state = row.state;
      card.message.textContent = row.error ? row.error.charAt(0).toUpperCase() + row.error.slice(1) + "." : "";
      let pinnedHash = "-";
      if (row.tool) {
        pinnedHash = PIN.isPinned(row.tool.name, DATA.lockfile) ? DATA.lockfile[row.tool.name] : "none: this name is not in the lockfile";
      }
      setLine(card.pinned, "Pinned", pinnedHash);
      setLine(card.now, "Now", row.hash || "-");
    }

    const unreadable = rows.filter((r) => r.listed && r.error);
    let lines;
    let exit;
    if (unreadable.length) {
      lines = unreadable.map((r) => "FAIL: could not read tool " + r.card.n + ": " + r.error);
      exit = 2;
    } else if (problems.length) {
      lines = problems.map((p) => "CHANGED " + p);
      exit = 1;
    } else {
      lines = ["OK: " + listedTools.length + " tool(s) match the lockfile."];
      exit = 0;
    }
    resultBox.textContent = lines.join("\n") + "\nexit code " + exit;
    resultBox.dataset.exit = String(exit);
  }

  function load(tools, unlisted, note) {
    toolsBox.textContent = "";
    cards.length = 0;
    for (const tool of tools) addCard(tool, !unlisted.includes(tool.name));
    noteBox.textContent = note;
    return refresh();
  }

  const fresh = () => JSON.parse(JSON.stringify(DATA.tools));

  function buildLockfile() {
    const list = $("lock");
    for (const name of Object.keys(DATA.lockfile)) {
      const item = el("li");
      item.append(el("strong", "", name), document.createTextNode(" "), el("code", "", DATA.lockfile[name]));
      list.append(item);
    }
  }

  function buildButtons() {
    const box = $("buttons");
    for (const scenario of SCENARIOS) {
      const button = el("button", "", scenario.label);
      button.type = "button";
      button.id = "s-" + scenario.id;
      button.addEventListener("click", () => {
        const result = scenario.apply(fresh());
        load(result.tools, result.unlisted, scenario.note);
      });
      box.append(button);
    }
    const reset = el("button", "", "Reset the sample");
    reset.type = "button";
    reset.id = "s-reset";
    reset.addEventListener("click", () => load(fresh(), [], "Back to the three sample tools, as the lockfile has them."));
    box.append(reset);
  }

  toolsBox.addEventListener("input", () => {
    noteBox.textContent = "You edited the JSON yourself.";
    refresh();
  });
  toolsBox.addEventListener("change", (event) => {
    if (event.target.type === "checkbox") {
      noteBox.textContent = "You changed which tools the server lists.";
      refresh();
    }
  });

  buildLockfile();
  buildButtons();
  load(fresh(), [], "These are the three sample tools exactly as the lockfile has them.");
}());
