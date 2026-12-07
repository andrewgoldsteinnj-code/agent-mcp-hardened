"""A small MCP client for the demo and tests: one stateless request per call."""

from __future__ import annotations

import asyncio

import httpx2
from mcp.client.session import ClientSession
from mcp.client.streamable_http import streamable_http_client


async def _session(url: str, key: str | None, calls: list):
    headers = {"Authorization": f"Bearer {key}"} if key else {}
    async with httpx2.AsyncClient(headers=headers, trust_env=False, timeout=10) as http:
        async with streamable_http_client(url, http_client=http) as (r, w):
            async with ClientSession(r, w) as s:
                await s.initialize()
                out = []
                for call in calls:
                    out.append(await (s.list_tools() if call is None else s.call_tool(*call)))
                return out


def call(url: str, key: str | None, tool: str, args) -> dict:
    """Call one tool; return the server's structured result."""
    [result] = asyncio.run(_session(url, key, [(tool, args)]))
    return result.structured_content


def list_tools(url: str, key: str | None) -> list[str]:
    [result] = asyncio.run(_session(url, key, [None]))
    return [t.name for t in result.tools]


def list_tool_objects(url: str, key: str | None) -> list:
    """The full tool definitions the server sends, for pin checks."""
    [result] = asyncio.run(_session(url, key, [None]))
    return list(result.tools)
