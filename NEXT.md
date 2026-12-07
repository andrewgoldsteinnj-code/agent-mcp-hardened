# Next

Ideas that are out of scope for v0.1. Each needs Andrew's go-ahead before it starts.

- Host the server on AWS (portfolio issue 15 says "on AWS"). Costs money, so it needs a plan with a monthly figure first. Needs TLS and a secret store for key hashes.
- Map the review skill's checklist to the OWASP Top 10 for LLM Applications and the OWASP MCP guidance, after checking the IDs against the source.
- Rate-limit unauthenticated requests per source address.
- Key rotation: two hashes per client during a changeover window (expiry is done, D16).
- A client-side check that pins `tools.lock.json` hashes and refuses a server whose tools changed.
- Run the Identity Lab's 13 injection cases against this server.
- Publish the skills: a short page per skill, and a zip per skill for upload to Claude.
- Dockerfile and compose file, like the Identity Lab.
- Stdio transport for local desktop clients, behind the same gate.
