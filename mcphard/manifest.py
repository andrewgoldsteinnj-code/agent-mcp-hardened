"""Tool manifest: a SHA-256 per tool over its name, description, schema and hints (DECISIONS D9).

    python -m mcphard.manifest > tools.lock.json

A test fails when the committed tools.lock.json doesn't match the code, so any change to
what a model is told about a tool shows up in review as a lockfile diff. A client can pin
these hashes and refuse a server whose tools changed under it (a "rug pull").
"""

import hashlib
import json

from mcphard.server import mcp_tool
from mcphard.tools import TOOLS


def tool_hash(name: str) -> str:
    data = mcp_tool(name).model_dump(mode="json", by_alias=True, exclude_none=True)
    canonical = json.dumps(data, sort_keys=True, ensure_ascii=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


def manifest() -> dict:
    return {"server": "mcp-hardened", "tools": {n: tool_hash(n) for n in sorted(TOOLS)}}


if __name__ == "__main__":
    print(json.dumps(manifest(), indent=2))
