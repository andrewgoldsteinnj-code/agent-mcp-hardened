# Progress

## 2026-12-05/06: v0.1 (portfolio-ideas issue 15)
- New private repo, chosen by Andrew (D1).
- Hardened MCP server: `mcphard/` with key auth (D3), TOML policy (D4), argument checks and path containment (D5), untrusted output labels (D6), rate limit (D7), audit log (D8), tool lockfile (D9). Demo: `python -m mcphard.demo`.
- Three skills in `skills/`: MCP server security review, agent threat model writer, AI incident tabletop facilitator.
- Secure template and CI copied from the Identity Lab (D10 to D12).
- Tests: 136 pass on Python 3.12.
- Mutation check: each of these changes, made on purpose, failed at least one test: skip the allowlist (4 failed), skip the rate limit (2), allow extra fields (2), skip the control-character check (5), skip path containment (1), allow overwrite (2), log raw arguments (1), let the audit log fail open (1), list every tool to every caller (2), drop the 413 check (1), follow symlinks on read (1, after adding a test for an in-folder symlink).

## 2026-12-07: local check
- Added `scripts/check.sh` (copied from appsec-pipeline PR #3) and `.appsec-check.env`: tests, gitleaks, OSV-Scanner and Semgrep run on the developer machine with the same pins and gates as CI. CI is unchanged. Ran it here: all stages PASS (Semgrep through a sandbox-only docker wrapper for the egress proxy CA, not in the repo).

## 2026-12-07: key expiry (D16)
- `expires` per client in the policy; the gate denies an expired key as `key_expired` (audited with the client name) and `tools/list` shows it nothing. 4 new tests (140 pass).
- Not done: Dockerfile, per-skill pages (still in NEXT.md).

## 2026-12-07: client-side pin check (D17)
- `mcphard/pin.py` and `python -m mcphard.pin`: refuses a server whose tools changed or that lists an unreviewed tool. 7 new tests against the live test server (147 pass). The wire hashes matched the lockfile first time.

## 2026-12-07: recorded demo (D18)
- Added `demo/`: a video of about 2 minutes 25 seconds (synthetic voice, closed captions, a second copy with captions burned in) and a click-through page. It shows the planted injection note, the refused write, three other refusals, the editor write and the refused overwrite, the audit lines, and the pin check passing and then failing. 147 tests passed during the recording run.

## 2026-12-11: repair lockfiles after Dependabot merges
- `requirements-lock.txt`: httpcore2 2.18.0 to 2.18.1, because httpx2 2.18.1 requires it. The lock could not be installed before.
- `requirements-sast-lock.txt`: put otlp-proto-common (1.45.3), instrumentation-threading and util-http (0.66b3) back to a set that resolves. Both locks now install in a clean Python 3.12 venv and `pip check` is clean.
- Not fixed here: OSV reports 6 known issues in the CI-only SAST lock (mcp 1.29.0 and wcmatch 8.5.2, pulled in by Semgrep). That lock is not part of the shipped server.

## 2026-12-16: portfolio wording cleanup
- Reworded the local checks paragraph in the README.

## 2026-12-16: skill zips
- `scripts/package_skills.py` writes one zip per skill (only `SKILL.md` inside, fixed timestamps so the bytes repeat). Refuses a skill folder with extra files (D13). 2 new tests (149 pass). Not uploaded to Claude anywhere; Andrew uploads.
- Not done: AWS hosting, Dockerfile. Both change the bind and host rules, so they need a design decision first.

## 2026-12-29: Dependabot config
- `.github/dependabot.yml`: skip `opentelemetry-*` updates (Semgrep and mcp own those pins) and group `httpx2` with `httpcore2`. Reasons and limits: D19.
- Checked with `pip install --dry-run` on Python 3.12: PRs #21, #23, #24 and #25 each fail with the same message as in CI, both locks as committed install, and httpx2 and httpcore2 install only together.
- Not done: a group for `mcp` and `mcp-types`, and moving the SAST lock out of Dependabot's folder (NEXT.md). The four open PRs are left open.

## 2026-12-29: Semgrep lock moved to sast/ (D20)
- `requirements-sast.txt` and `requirements-sast-lock.txt` are now `sast/requirements.txt` and `sast/requirements-lock.txt`. `ci.yml` and `tests/test_repo_hygiene.py` use the new paths, and a new test checks the layout.
- `.github/dependabot.yml`: the root entry no longer sees the SAST lock. A second entry for `/sast` allows only `semgrep`. The D19 `ignore` rule is gone, and `mcp` with `mcp-types` is a group.
- D19 said the OSV gate scans both locks. It scans only the runtime lock. Corrected in D19 and D20.

## 2026-12-29: mcp and mcp-types 2.4.0
- `requirements.txt` and `requirements-lock.txt` move `mcp` and `mcp-types` from 2.3.0 to 2.4.0. This is the root half of Dependabot PR #33. The other half, `sast/requirements-lock.txt`, is left alone because Semgrep pins `mcp==1.29.0` (D12, D20), so #33 itself can never pass the `sast` job.
- A clean venv installs the lock and 150 tests pass. No change to the server, tools or `tools.lock.json`.

## 2026-12-29: browser pin check (D21)
- `web/`: a static page that runs the pin check on the three sample tools. `pin.js` is a JavaScript copy of `hash_tool` and `check_pins`, `scenarios.js` has the six "try one change" buttons, and `scripts/make_web_data.py` writes `data.js`.
- `tests/test_web_parity.py`: hashes more than 1,500 edited tools in Python and JavaScript, compares `check_pins` on about 50 combinations, runs every button, checks that `data.js` is current and matches a running server's tool list, and checks the page for network calls, storage and `innerHTML`. It needs node and is skipped without it.
- Checked by hand: seven deliberate breakages of `pin.js` each made the parity test fail. Clicked through the page in headless Chromium at 1280 and 390 pixels wide: all six buttons, a one-word edit, other key order and spacing, broken JSON, a decimal, an unlisted tool, hostile text in a description and a tool named `constructor`. No console messages and no request outside the page's folder.
- Found: the Python check does not hash a field the MCP library drops (README known limits, D21). `pin.py` is not changed.
- Not done: Safari, Firefox, a phone, a screen reader. Hosting on the portfolio site is a separate change in that repo.
