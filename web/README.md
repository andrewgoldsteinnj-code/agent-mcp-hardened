# Browser pin check

A static page that runs the repo's tool pin check on three sample tools. Change a description or a schema and watch the check stop. Plain HTML, CSS and JavaScript. No server, no build step, no network calls, no storage, no third-party scripts. The page's own Content-Security-Policy enforces that.

| File | What it is |
|---|---|
| index.html, style.css, app.js | The page |
| pin.js | A JavaScript copy of `hash_tool` in `mcphard/manifest.py` and `check_pins` in `mcphard/pin.py` |
| scenarios.js | The "try one change" buttons, and what each one should print |
| data.js | The three sample tools and the lockfile, written by `python scripts/make_web_data.py` |
| parity-check.js | Run by `tests/test_web_parity.py` with node. Not used by the page |

## View it
`python3 -m http.server -d web 8080` and open http://127.0.0.1:8080/. The hash comes from the browser's built-in SHA-256, which needs https or localhost, so the page says so and stops if it is missing. Opening the file straight from disk was not tried.

## What is tested
`tests/test_web_parity.py` hashes more than 1,500 edited tools twice, in Python and in `pin.js`, and fails on any difference. The Python side reads each tool through the MCP library first, as the real client does. The edits include quotes, control characters, emoji, lone surrogates, keys that sort differently by code point than by UTF-16 unit, and limits at the edge of a JavaScript number. It does the same for `check_pins` on 50 or so combinations of listed tools and lockfiles, with tool names such as `constructor` and `__proto__`. It also runs every button, checks that the sample tools match the running server's tool list and the lockfile, and checks that the page refuses more than 40 inputs it cannot copy exactly. Other tests fail if `data.js` is out of date, or if the page loads anything from outside, uses `innerHTML`, `eval`, `fetch` or storage, or holds an inline script. The parity test needs node 18 or later and is skipped without it.

## What the page refuses
The Python reads a tool through the MCP library before it hashes it. The library drops a field it does not know and a field set to null, turns the text "true" and the number 1 into `true`, keeps `1.0` apart from `1`, and keeps whole numbers of any size. A JavaScript copy cannot do the last two, and copying the rest would mean copying the library. So the page handles the fields name, title, description, inputSchema, outputSchema, annotations and `_meta`, with whole numbers up to 9007199254740991, and refuses anything else with a message. `test_the_page_refuses_what_python_would_quietly_change` keeps that list honest.

## Known limits
- It is a copy of two Python functions. It is not the Python check, and it talks to no MCP server.
- The sample tools are the demo server's three tools over fictional notes. A changed hash shows that something changed, not whether the change is harmful.
- Tried in desktop Chromium (headless) at 1280 and 390 pixels wide. Not tried in Safari or Firefox, on a real phone, or with a screen reader.
- The Python pin check hashes a tool the way the library reads it, so a made-up extra field on a tool entry does not change the hash (DECISIONS D21).

Built with Claude Code.
