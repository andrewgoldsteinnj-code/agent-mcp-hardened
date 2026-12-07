# Threat model: hardened MCP server

## What it does
A local MCP server (streamable HTTP on 127.0.0.1) with three tools over a folder of fictional Markdown notes: `list_notes`, `read_note` (read only) and `add_note` (write). Clients are AI agents, each with its own API key and its own tool list.

## Assets
- The notes, some of which may hold private data.
- The ability to write notes (a stand-in for any tool that acts or sends data).
- Client keys.
- The audit log, as the record of who did what.

## Trust boundaries
1. Client to server: every request is untrusted until its key is checked.
2. Note text to model: notes are written by others and may carry prompt injections. They go back to the model as data.
3. Server to file system: tool arguments decide which file is touched.

## Threats and controls

| # | Threat | Control | Code | Test |
|---|--------|---------|------|------|
| T1 | Call with no key, a wrong key, or a stolen-looking header | Key hash check on every call; `client` logged as null when unverified | `gate.client_for` | `test_gate.py::test_bad_keys_are_denied_and_logged_with_no_client`, `test_server.py::test_missing_key` |
| T2 | A fooled model calls a tool its client shouldn't have (prompt injection in a note) | Deny-by-default allowlist per client; `tools/list` hides other tools | `gate._authorize`, `gate.visible_tools` | `test_server.py::test_reader_reads_the_injected_note_but_cannot_act_on_it`, `test_tools_list_shows_only_the_callers_tools` |
| T3 | Look-alike or unknown tool names (`Read_note`, zero-width space) slip past checks or logging | Exact-match lookup; low-level MCP server sends every name to the gate | `gate._authorize`, `server.make_app` | `test_server.py::test_any_tool_name_reaches_the_gate_and_is_logged` |
| T4 | Path traversal or symlink reads outside the notes folder | Id pattern, then resolved-path and symlink check | `validate.check`, `NotesStore.path_for` | `test_tools.py` symlink and containment tests, `test_gate.py::test_bad_args_are_denied_with_a_detail` |
| T5 | Overwrite or write through a planted symlink | `O_CREAT | O_EXCL | O_NOFOLLOW`, mode 0600 | `tools._add_note` | `test_tools.py::test_add_note_never_overwrites`, `test_add_note_does_not_write_through_a_planted_symlink` |
| T6 | Smuggled fields or hidden characters in arguments | Unknown fields, control, zero-width and bidi characters refused | `validate.check` | `test_validate.py` |
| T7 | Flood of calls from one client | Per-client sliding-window limit | `ratelimit.RateLimiter` | `test_gate.py::test_rate_limit_per_client_and_window` |
| T8 | Huge or unbounded request bodies | 411/413 before MCP parses, logged | `server.RequestGuard` | `test_server.py::test_oversized_body_is_refused_and_logged`, `test_body_without_content_length_is_refused` |
| T9 | DNS rebinding from a browser page | Host and Origin allowlist | `server.make_app` | `test_server.py::test_foreign_host_header_is_refused` |
| T10 | Secrets leak into the audit log | Arguments hashed; keys never logged | `audit.AuditLog.record` | `test_gate.py::test_args_are_logged_as_a_hash_not_raw`, `test_key_is_never_logged` |
| T11 | Forged audit lines, or actions with no record | JSON escaping; fail closed if a line can't be written | `audit`, `gate._log` | `test_gate.py::test_newline_in_tool_name_cannot_forge_a_line`, `test_audit_failure_denies_even_an_allowed_call` |
| T12 | Tool description changed to steer the model (tool poisoning, rug pull) | `tools.lock.json` hashes checked by a test, owned in CODEOWNERS | `manifest.py` | `test_manifest.py` |
| T13 | Huge tool output floods the model's context | Output capped at 8,000 characters, flagged `truncated` | `tools._untrusted` | `test_tools.py::test_output_is_capped` |
| T14 | Vulnerable or swapped dependency | Lockfile, OSV gate, Dependabot, SHA-pinned Actions | CI | `test_repo_hygiene.py`, `test_osv_gate.py` |

Each control was checked by breaking it on purpose and confirming at least one test failed (see PROGRESS.md).

## Assumptions
- The machine running the server is trusted, and so is whoever edits the policy file.
- Clients keep their keys secret. A leaked key gives that client's tools until the hash is removed from the policy.

## Out of scope for v0.1
- TLS. The server binds 127.0.0.1 only; anything beyond localhost needs TLS in front.
- Key rotation. A key can expire (D16) but there is no changeover window; to replace one, add a new client and remove the old.
- Stopping a model from obeying injected text. The server labels it; it can't control the model.
- Rate limits on unauthenticated requests, and limits that survive a restart.

## Open questions
- Should `read_note` strip or flag lines that look like instructions, beyond labelling the whole output?
- Hosting on AWS (D14): which service, and at what monthly cost.
