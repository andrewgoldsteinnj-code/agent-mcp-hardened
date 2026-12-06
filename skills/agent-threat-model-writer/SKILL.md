---
name: agent-threat-model-writer
description: Write a threat model for an AI agent or agentic workflow from a description of its tools, data and credentials. Use when asked to threat model an agent, an MCP setup, or an LLM feature that can take actions.
---

# Agent threat model writer

Produce a THREAT_MODEL.md a security reviewer can check line by line. Plain words, no
filler. Every threat names the asset, the path, the control, and how to test the control.

## 1. Gather the facts

Ask for anything missing, in one message, before writing:
- What the agent is for, and who uses it.
- Every tool or MCP server it can call, and what each can read, write or send.
- Every credential it holds, and whose access that is (a user's, a service account's).
- Every source of untrusted text it reads: web pages, email, tickets, documents, other agents' output.
- Where a human approves an action, if anywhere.

If the person can't answer, write the threat model anyway and list the gaps as open questions.

## 2. Draw the flows

List each flow as `source -> agent -> tool -> destination`. Mark the trust boundaries:
where untrusted text enters, where the agent acts with someone's credentials, and where
data leaves the system.

## 3. Find the threats

Work through these for every tool, not just the obvious one:
- **Prompt injection**: untrusted text the agent reads tells it to call a tool. Which tools could it call, with what effect?
- **Excessive agency**: the agent can do more than the task needs (write when it only reads, all repos when it needs one).
- **Lethal trifecta**: one agent has private data, untrusted input, and a way to send data out. Flag each place all three meet.
- **Confused deputy**: the agent uses its own broad credential on behalf of a user with less access.
- **Tool poisoning or rug pull**: a tool's description or behavior changes after it was approved.
- **Data leakage**: secrets or personal data end up in prompts, logs, tool arguments or outputs.
- **Unbounded use**: loops or floods of calls that cost money or hit rate limits.
- **Repudiation**: an action that leaves no record of which agent and which user caused it.

## 4. Write the file

Use this layout:

```
# Threat model: <agent name>
## What it does
## Assets (what an attacker wants)
## Trust boundaries and flows
## Threats
| # | Threat | Path | Impact | Control | Test that proves the control | Status |
## Assumptions
## Out of scope
## Open questions
```

Status is one of: in place, partial, missing. A control without a test is "partial".
Rank threats by impact if the control fails, not by how clever the attack is.

## 5. Suggest the smallest cuts

End with the three changes that remove the most risk for the least work, usually:
split read and write tools, narrow a credential, add a human approval before anything
that sends data out.
