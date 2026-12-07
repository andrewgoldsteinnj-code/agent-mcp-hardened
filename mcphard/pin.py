"""Client-side pin check: refuse a server whose tools changed since you reviewed them.

    MCPHARD_KEY=mcph_... python -m mcphard.pin http://127.0.0.1:8765/mcp tools.lock.json

Every tool the server lists must be in the lockfile with the same hash. A changed
description or schema, or a tool the lockfile has never seen, is a problem (exit 1).
A tool in the lockfile that this key is not shown is fine: the policy hides tools
from clients that may not call them. The key is read from MCPHARD_KEY, not from the
command line, so it does not show up in process lists (DECISIONS D17).
"""

from __future__ import annotations

import json
import os
import sys

from mcphard.manifest import hash_tool


def check_pins(listed: list, pinned: dict[str, str]) -> list[str]:
    """Problems found comparing `listed` (Tool objects) with `pinned` (name -> sha256)."""
    problems = []
    for tool in listed:
        want = pinned.get(tool.name)
        if want is None:
            problems.append(f"{tool.name}: not in the lockfile (a tool you never reviewed)")
        elif hash_tool(tool) != want:
            problems.append(f"{tool.name}: description or schema changed since the lockfile was made")
    return problems


def load_lockfile(path: str) -> dict[str, str]:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    tools = data.get("tools") if isinstance(data, dict) else None
    if not isinstance(tools, dict) or not all(isinstance(v, str) for v in tools.values()):
        raise ValueError("lockfile must have a 'tools' object of name to sha256")
    return tools


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: MCPHARD_KEY=... python -m mcphard.pin URL LOCKFILE", file=sys.stderr)
        return 2
    from mcphard import client  # imported late: it needs the MCP client packages
    try:
        pinned = load_lockfile(argv[1])
        listed = client.list_tool_objects(argv[0], os.environ.get("MCPHARD_KEY") or None)
    except Exception as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 2
    problems = check_pins(listed, pinned)
    for p in problems:
        print(f"CHANGED {p}")
    if problems:
        return 1
    print(f"OK: {len(listed)} tool(s) match the lockfile.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
