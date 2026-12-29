# Next

Ideas that are out of scope for v0.1. Each needs Andrew's go-ahead before it starts.

- Host the server on AWS (portfolio issue 15 says "on AWS"). Costs money, so it needs a plan with a monthly figure first. Needs TLS and a secret store for key hashes.
- Map the review skill's checklist to the OWASP Top 10 for LLM Applications and the OWASP MCP guidance, after checking the IDs against the source.
- Rate-limit unauthenticated requests per source address.
- Key rotation: two hashes per client during a changeover window (expiry is done, D16).
- Run the Identity Lab's 13 injection cases against this server.
- Publish the skills: a short page per skill. (The zip per skill is done: `scripts/package_skills.py`.)
- Dockerfile and compose file, like the Identity Lab.
- Stdio transport for local desktop clients, behind the same gate.
- Keep `requirements-sast-lock.txt` out of Dependabot's reach (its own folder, or generate it with pip-compile). All five Dependabot PRs that failed on it (#18, #21, #23, #24, #25) touched only that file, and it would let `mcp` and `mcp-types` move as a group (D19). Changes CI paths and the hygiene tests.
