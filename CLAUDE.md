# Hardened MCP server and Agent Security Skills: rules for Claude Code

Read DECISIONS.md and THREAT_MODEL.md before starting work. Log finished work in PROGRESS.md.

## Rules
- Build fresh. No code, configs or client details from any company or college. Sample notes and clients are fictional and labelled as samples.
- No secrets ever. Keys are made at run time (`python -m mcphard.keys`). Never commit keys, real policy files, audit logs, tokens or .env files.
- The server binds 127.0.0.1 only. Nothing points at real accounts or outside services.
- Every tool call goes through `Gate.authorize` and writes one audit line. Don't add a path around it.
- Changing a tool's name, description or schema means regenerating `tools.lock.json` in the same commit, so the change is visible in review.
- Plain writing: no em dashes, no filler. `tests/test_writing.py` checks the em dash rule.
- Framework IDs (OWASP, NIST, MITRE ATLAS) are checked against the source before they go in.
- The README says it was built with Claude Code and reviewed by Andrew Goldstein, and lists known limits.
- Andrew reviews and merges every change. Ask before adding any dependency or cloud resource that costs money.
- Small and done beats big. New ideas go in NEXT.md, not into the current task.

## Workflow
- Work on a feature branch and open a draft PR. Never push to main.
- One issue per session. Stay inside its scope.
- Tests must pass before finishing (a Stop hook runs `pytest -q`).
- Setup: `pip install -r requirements-lock.txt -r requirements-dev.txt` on Python 3.12.
- Before every push or PR, run `scripts/check.sh` (tests, secret scan, dependency scan, Semgrep, the same checks CI runs) and paste its summary block into the PR description. GitHub Actions may be unavailable, so don't rely on it. `scripts/check.sh --install-hook` runs it on every push.
