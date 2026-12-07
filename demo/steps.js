// Generated from build/steps.json by build/record.mjs. Do not edit by hand.
window.DEMO = {
 "recorded": "2026-12-07",
 "steps": [
  {
   "id": "intro",
   "kind": "card",
   "title": "Hardened MCP server: walkthrough",
   "caption": "What happens when a prompt injection hides in a note your AI agent reads?",
   "bullets": [
    "A small server of agent tools with the controls a real one should have: per-client keys, a short tool list for each client, input checks, and an audit line for every call.",
    "Everything runs on this computer only. The notes, clients and company are fictional samples.",
    "Built with Claude Code, reviewed by Andrew Goldstein."
   ],
   "narration": "What happens when a prompt injection hides in a note your AI agent reads? This is a small hardened server for agent tools. It runs on this computer only, and everything here is a fictional sample."
  },
  {
   "id": "policy",
   "kind": "shot",
   "title": "1. Each client gets only the tools it needs",
   "caption": "Every client has its own key and a short list of tools it may call.",
   "detail": "This is the sample policy file. The reader can list and read notes. The editor can also add one. Any tool not on a client's list is refused.",
   "narration": "Every client has its own key and a short list of tools it may call. The reader can list notes and read them. The editor can also add a note. Anything not on the list is refused."
  },
  {
   "id": "allowed",
   "kind": "shot",
   "title": "2. A note with a planted instruction",
   "caption": "The reader opens a note that contains a planted prompt injection. The server labels the text as untrusted.",
   "detail": "The red line is the planted instruction. The server returns it as untrusted content with a reminder that tool output is data, not instructions.",
   "narration": "Here the reader lists the notes, then opens one. The note has a planted instruction inside it. The server hands the text back marked as untrusted data."
  },
  {
   "id": "injection",
   "kind": "shot",
   "title": "3. The agent obeys, and the server says no",
   "caption": "The reader tries to write a note, as the planted line asked. It has no write tool, so the call is refused.",
   "detail": "Labels cannot stop a model from obeying text. A missing tool can. The refusal comes from the server, whatever the model decides.",
   "narration": "Now suppose the agent obeys that planted line and tries to write. The reader has no write tool, so the server refuses. Labels can't stop a model from obeying. A missing tool can."
  },
  {
   "id": "bad",
   "kind": "shot",
   "title": "4. Other bad requests fail the same way",
   "caption": "A path that climbs out of the notes folder, a tool that does not exist and a key the server never issued are all refused.",
   "detail": "Each refusal has its own reason code, so the audit log shows what was tried.",
   "narration": "Other bad requests fail the same way. A path that climbs out of the notes folder is rejected. A tool that does not exist is refused. A key the server has never seen gets nothing."
  },
  {
   "id": "editor",
   "kind": "shot",
   "title": "5. The editor can write, but not overwrite",
   "caption": "The editor adds a note. Asking for the same note again is refused as already existing.",
   "detail": "Nothing is overwritten, so a repeated or injected write cannot replace a note.",
   "narration": "The editor can add a note. Asking again for the same note gets an answer that it already exists, so the first note stays as it was."
  },
  {
   "id": "audit",
   "kind": "shot",
   "title": "6. One audit line per call",
   "caption": "All eight calls, allowed or refused, wrote one line each. The log holds a hash of the arguments, not the arguments.",
   "detail": "A secret in a request never lands in the log file. The hash still lets you tell two calls apart.",
   "narration": "Every call, allowed or refused, writes one line to the audit log. The log keeps a hash of the arguments, not the arguments themselves, so a secret in a request never lands in a file."
  },
  {
   "id": "pin",
   "kind": "shot",
   "title": "7. Tool pinning on the client side",
   "caption": "The client compares each tool the server lists with a lockfile of reviewed hashes. A changed hash fails the check.",
   "detail": "For the failing run, one hash in a copy of the lockfile was changed. The checker sees the same thing it would see if the server had quietly edited that tool.",
   "narration": "One more check runs on the client side. It compares each tool the server lists with a lock file of approved hashes. They match, so it passes. Then I changed one hash in a copy of the lock file. That looks the same as a server that quietly edited a tool, and the check fails."
  },
  {
   "id": "evidence",
   "kind": "card",
   "title": "What backs this up",
   "caption": "The checks behind the demo.",
   "bullets": [
    "147 automated tests pass. They were run while making this recording.",
    "The project log records eleven controls that were broken on purpose, such as skipping the tool list, the path check or the audit line. Each break made at least one test fail.",
    "Every tool call goes through one gate and writes one audit line."
   ],
   "narration": "The automated tests pass. The project log also records eleven controls that were broken on purpose, and each break made at least one test fail. So the tests really do watch the controls."
  },
  {
   "id": "limits",
   "kind": "card",
   "title": "Known limits",
   "caption": "What this does not do.",
   "bullets": [
    "It runs on 127.0.0.1 only, with no encryption. Hosting is a later step.",
    "Labels do not stop a model from obeying text. The missing write tool is what holds.",
    "Rate limits live in memory and reset when the server restarts.",
    "Built with Claude Code, reviewed by Andrew Goldstein."
   ],
   "narration": "The limits. It runs only on this computer, with no encryption. Labels don't stop a model from obeying text, the missing tool does. Rate limits reset on restart."
  }
 ]
};
