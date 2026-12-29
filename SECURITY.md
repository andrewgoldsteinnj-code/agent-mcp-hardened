# Security

This is a reference server, not a product. It runs on 127.0.0.1 with fictional sample notes.

## Reporting a problem
Please don't open a public issue for a vulnerability. Once the repo is public, use GitHub's "Report a vulnerability" button on the Security tab, which opens a private advisory.

## What CI blocks (DECISIONS D11, D12)
| Finding | What happens |
|---|---|
| A secret in any commit (gitleaks, full history) | Blocks the merge |
| A dependency finding rated high or critical that has a fixed release (OSV-Scanner) | Blocks the merge |
| A dependency finding with no known severity that has a fixed release | Blocks the merge (fail closed) |
| A medium or low finding, or any finding with no fix yet | Doesn't block. It goes in the list below and gets a GitHub issue. |
| A Semgrep finding rated ERROR, or a Semgrep scan that fails | Blocks the merge |
| A Semgrep WARNING or INFO finding | Doesn't block. Real ones go in the list below; false positives get a `# nosemgrep: <rule>` comment with the reason. |

## Known issues
- Server dependencies: none known. Every package in `requirements-lock.txt` is also in the Identity Lab's lockfile, which OSV checked on 2026-12-05 with no results. This repo's own CI scan runs on the first PR.
- CI tooling only: `semgrep` pins an older `mcp` with advisories (listed in the Identity Lab's SECURITY.md). It isn't installed with the server and the OSV gate scans only `requirements-lock.txt`.

Design limits (not scanner findings) are in README.md and THREAT_MODEL.md.

## Adding a dependency
Ask Andrew first (CLAUDE.md). Then, for each new package:
1. It exists on PyPI under this exact name (no typosquat) and links to its source repo.
2. It is maintained: a release or commit in the last 12 months.
3. Its license is OSI-approved and fine for an MIT repo.
4. It is pinned in `requirements.txt`, and `requirements-lock.txt` is regenerated (steps at the top of that file).
5. The OSV-Scanner job passes.

## Repo settings
- Actions are pinned to full commit SHAs, and every workflow's token is read-only. `tests/test_repo_hygiene.py` checks both.
- Dependabot opens update PRs for pip and Actions. The CI-only Semgrep lock is in `sast/`, and only Semgrep itself gets PRs there. `httpx2` with `httpcore2`, and `mcp` with `mcp-types`, update as groups (DECISIONS D19, D20).
- CODEOWNERS covers `.github/`, `tests/`, `skills/`, `THREAT_MODEL.md` and `tools.lock.json`.
- Branch ruleset on `main`: see DECISIONS D15.
