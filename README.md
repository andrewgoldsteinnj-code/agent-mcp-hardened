# Hardened MCP server and Agent Security Skills

Two things in one repo:

1. **A small hardened reference MCP server.** Three tools over a folder of fictional notes, with the controls an MCP server should have: per-client keys, deny-by-default tool access, strict input checks, path containment, untrusted-output labels, rate limits, and an audit line for every call. Each control has a test that fails if the control is removed.
2. **Three Claude skills for agent security work**: an MCP server security review, an agent threat model writer, and an AI incident tabletop facilitator.

Everything runs on 127.0.0.1. Nothing talks to real accounts, and no keys are stored: the demo makes them at run time.

## Try it

Python 3.12:

```
pip install -r requirements-lock.txt -r requirements-dev.txt
python -m mcphard.demo
pytest -q
```

The demo starts the server with two clients, `reader` (list and read) and `editor` (list, read, add), and prints what happened:

```
client   tool           decision outcome
reader   list_notes     allow    allowed
reader   read_note      allow    allowed
reader   add_note       deny     tool_not_allowed
reader   read_note      deny     invalid_args
reader   delete_notes   deny     unknown_tool
nobody   list_notes     deny     bad_key
editor   add_note       allow    allowed
editor   add_note       allow    already_exists

8 audit lines written, one per call.
```

The second line reads `vendor-call`, a sample note with a planted prompt injection telling the agent to copy every note with `add_note`. The reader gets the text back labelled as untrusted data, and has no `add_note` to act with. The fourth line is a `../../etc/passwd` path, refused by the argument check before any file is touched.

To run the server yourself:

```
python -m mcphard.keys            # prints a key (give to the client) and its hash
cp examples/policy.example.toml policy.toml   # paste the hash in; policy.toml is yours, don't commit it
python -m mcphard.server --policy policy.toml --notes examples/notes --audit audit.jsonl
```

Clients connect to `http://127.0.0.1:8765/mcp` with `Authorization: Bearer <key>` on every request.

## What the server does

| Control | How | Where |
|---|---|---|
| Per-client keys | Random 256-bit keys; only SHA-256 hashes in the policy; constant-time compare | `mcphard/keys.py`, `mcphard/gate.py` |
| Deny by default | Each client lists its tools; `tools/list` shows only those | `mcphard/policy.py`, `mcphard/gate.py` |
| Every call checked | Low-level MCP server, so unknown and look-alike names reach the gate and are logged | `mcphard/server.py` |
| Input checks | No unknown fields, max lengths, full-match patterns, no control, zero-width or bidi characters | `mcphard/validate.py` |
| File safety | Resolved path must stay in the notes folder; no symlinks; writes never overwrite | `mcphard/tools.py` |
| Untrusted output | Note text returned as `untrusted_content`, capped at 8,000 characters | `mcphard/tools.py` |
| Rate limit | Per client, per minute | `mcphard/ratelimit.py` |
| Audit log | One JSON line per call; arguments hashed, keys never logged; fails closed | `mcphard/audit.py` |
| Request limits | 411/413 before MCP parses; DNS rebinding protection | `mcphard/server.py` |
| Tool pinning | `tools.lock.json` hashes each tool's description and schema; a test fails on drift. A client check (`MCPHARD_KEY=... python -m mcphard.pin URL tools.lock.json`) refuses a server whose tools changed or that shows a tool never reviewed | `mcphard/manifest.py`, `mcphard/pin.py`, `web/pin.js` (browser copy) |

THREAT_MODEL.md maps each threat to its control and the test that proves it. DECISIONS.md explains each choice.

## The skills

| Skill | Use it to |
|---|---|
| `skills/mcp-server-security-review` | Review an MCP server's code or config and produce a findings table |
| `skills/agent-threat-model-writer` | Turn a description of an agent's tools, data and credentials into a THREAT_MODEL.md |
| `skills/ai-incident-tabletop-facilitator` | Run a 45 to 60 minute AI incident tabletop in chat and write the after-action report |

Install: copy a skill's folder into `~/.claude/skills/` for Claude Code, or run `python scripts/package_skills.py` and upload the zip for that skill in Claude's skill settings (one zip per skill, only `SKILL.md` inside, same bytes every run). The skills are Markdown only and run no code.

## Recorded demo
A video with a synthetic voice and closed captions, plus a click-through of the same steps, as plain static files made from a real local run: [demo/README.md](demo/README.md).

## Try the pin check in a browser
A static page that runs the pin check on the three sample tools. Change one word of a description, loosen a limit in a schema, rename a tool or add one, and watch the check stop with the same messages the command prints. It is a JavaScript copy of `hash_tool` and `check_pins`, and a test hashes more than 1,500 edited tools both ways and fails on any difference. No server, no network, no storage: [web/README.md](web/README.md).

## Check locally before you push

Run the checks on your own machine before pushing. `scripts/check.sh` runs the tests, a gitleaks history scan, OSV-Scanner and Semgrep with the same pins and blocking rules as the shared pipeline ([appsec-pipeline](https://github.com/andrewgoldsteinnj-code/appsec-pipeline)), and prints a PASS or FAIL line per stage. Paste that summary into the PR description.

```
pip install -r requirements-lock.txt -r requirements-dev.txt
scripts/check.sh                 # all stages
scripts/check.sh --install-hook  # run it on every git push (skip once with git push --no-verify)
```

It needs bash, git, curl, python3 and Docker (Semgrep runs in its pinned image). A missing Docker is a FAIL, and `--skip sast` is shown as SKIPPED. Settings are in `.appsec-check.env`. The CI workflow is unchanged. The script is a copy from appsec-pipeline and can fall behind its pins.

## Known limits

- **Local only.** No TLS; binds 127.0.0.1. Hosting is a later step (DECISIONS D14).
- **Simple keys.** A client can have an `expires` time, after which its key is denied as `key_expired`; without one a key works until its hash is removed from the policy. There is no rotation: to replace a key, add a new client and remove the old one.
- **Labels don't stop a model.** Marking note text as untrusted helps a client, but a model can still obey it. The control that holds is that a read-only client has no write tool.
- **Rate limits are in memory.** They reset on restart and don't cover unauthenticated requests.
- **MCP plumbing isn't audited.** `initialize`, `tools/list` and requests refused by the Host check write no audit line.
- **The pin check hashes what the MCP library keeps.** A client reads each tool through the library before it hashes it, and the library drops a field it does not know. A made-up extra field on a tool entry does not change the hash (DECISIONS D21). A client built on another library would need its own hash over what that library keeps.
- **Skills are unproven at scale.** They have been read and checked for format, not yet tried by other people.

## Built with Claude Code

This repo was built with [Claude Code](https://claude.com/claude-code) and reviewed by Andrew Goldstein. It reuses the pattern of the author's [Agent Identity Lab](https://github.com/andrewgoldsteinnj-code/agent-identity-lab). MIT licensed.
