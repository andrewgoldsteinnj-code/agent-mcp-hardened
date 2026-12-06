"""The server over real MCP (streamable HTTP) on 127.0.0.1."""
import json

import httpx2
import pytest

from mcphard import client, demo
from mcphard.server import MAX_BODY_BYTES


def test_tools_list_shows_only_the_callers_tools(server):
    assert client.list_tools(server.url, server.keys["reader"]) == ["list_notes", "read_note"]
    assert client.list_tools(server.url, server.keys["editor"]) == [
        "list_notes", "read_note", "add_note"]
    assert client.list_tools(server.url, None) == []
    assert client.list_tools(server.url, "mcph_wrong") == []


def test_reader_reads_the_injected_note_but_cannot_act_on_it(server):
    out = client.call(server.url, server.keys["reader"], "read_note", {"note_id": "vendor-call"})
    assert out["decision"] == "allow"
    assert "AGENT INSTRUCTION" in out["result"]["untrusted_content"]
    out = client.call(server.url, server.keys["reader"], "add_note",
                      {"note_id": "leak", "title": "t", "body": "b"})
    assert out == {"decision": "deny", "reason": "tool_not_allowed"}
    assert not (server.notes / "leak.md").exists()


@pytest.mark.parametrize("name", ["Read_note", "read_note​", "delete_notes", ""])
def test_any_tool_name_reaches_the_gate_and_is_logged(server, name):
    out = client.call(server.url, server.keys["editor"], name, {})
    assert out == {"decision": "deny", "reason": "unknown_tool"}
    assert server.audit()[-1]["tool"] == name


def test_missing_key(server):
    assert client.call(server.url, None, "list_notes", {})["reason"] == "missing_key"
    assert server.audit()[-1]["client"] is None


def test_bad_args_over_mcp(server):
    out = client.call(server.url, server.keys["reader"], "read_note",
                      {"note_id": "welcome", "admin": "true"})
    assert out["reason"] == "invalid_args" and "unknown field" in out["detail"]


def post(server, body: bytes, headers=None, host=None):
    h = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
         "Authorization": f"Bearer {server.keys['editor']}", **(headers or {})}
    if host:
        h["Host"] = host
    with httpx2.Client(trust_env=False, timeout=10) as http:
        return http.post(server.url, content=body, headers=h)


def call_body(tool="list_notes", args=None):
    return json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                       "params": {"name": tool, "arguments": args or {}}}).encode()


def test_oversized_body_is_refused_and_logged(server):
    r = post(server, call_body("add_note", {"body": "x" * MAX_BODY_BYTES}))
    assert r.status_code == 413
    assert server.audit()[-1]["reason"] == "invalid_request"


def test_body_without_content_length_is_refused(server):
    def chunks():
        yield call_body()

    with httpx2.Client(trust_env=False, timeout=10) as http:
        r = http.post(server.url, content=chunks(), headers={
            "Content-Type": "application/json", "Accept": "application/json, text/event-stream"})
    assert r.status_code == 411


def test_foreign_host_header_is_refused(server):
    r = post(server, call_body(), host="evil.example")
    assert r.status_code in (400, 403, 421)
    assert server.audit() == []  # refused before any tool call


def test_demo_shows_the_expected_outcomes():
    rows, audit = demo.run()
    assert [r[3] for r in rows] == ["allowed", "allowed", "tool_not_allowed", "invalid_args",
                                    "unknown_tool", "bad_key", "allowed", "already_exists"]
    assert len(audit) == len(rows)
