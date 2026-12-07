import json

import pytest

from mcphard.audit import AuditLog
from mcphard.gate import CallDenied, Gate
from mcphard.ratelimit import RateLimiter
from tests.conftest import lines


def deny_reason(gate, header, tool, args):
    with pytest.raises(CallDenied) as e:
        gate.authorize(header, tool, args)
    return e.value


def test_allowed_call_returns_client_and_args_and_logs_once(gate, keys, audit_sink):
    client, args = gate.authorize(f"Bearer {keys['reader']}", "read_note", {"note_id": "welcome"})
    assert client.name == "reader" and args == {"note_id": "welcome"}
    [line] = lines(audit_sink)
    assert (line["client"], line["tool"], line["decision"], line["reason"]) == (
        "reader", "read_note", "allow", "allowed")


@pytest.mark.parametrize("header, reason", [
    (None, "missing_key"),
    ("Bearer mcph_not_a_real_key", "bad_key"),
    ("Basic abc", "bad_key"),
    ("Bearer", "bad_key"),
    ("Bearer a b", "bad_key"),
    ("Bearer " + "x" * 600, "bad_key"),
])
def test_bad_keys_are_denied_and_logged_with_no_client(gate, audit_sink, header, reason):
    d = deny_reason(gate, header, "list_notes", {})
    assert d.reason == reason and d.client is None
    [line] = lines(audit_sink)
    assert line["client"] is None and line["reason"] == reason


def test_each_key_maps_to_its_own_client(gate, keys):
    assert gate.authorize(f"Bearer {keys['editor']}", "list_notes", {})[0].name == "editor"
    assert gate.authorize(f"bearer {keys['reader']}", "list_notes", {})[0].name == "reader"


@pytest.mark.parametrize("tool", ["Read_note", "read_note​", "delete_notes", "", None, 7])
def test_unknown_tools_are_denied_and_logged(gate, keys, audit_sink, tool):
    assert deny_reason(gate, f"Bearer {keys['editor']}", tool, {}).reason == "unknown_tool"
    assert len(lines(audit_sink)) == 1


def test_tool_outside_the_allowlist_is_denied(gate, keys, audit_sink):
    d = deny_reason(gate, f"Bearer {keys['reader']}", "add_note",
                    {"note_id": "x", "title": "t", "body": "b"})
    assert (d.reason, d.client) == ("tool_not_allowed", "reader")
    assert lines(audit_sink)[-1]["client"] == "reader"


def test_allowlist_is_checked_before_args(gate, keys):
    # A client without the tool learns nothing about its argument rules.
    assert deny_reason(gate, f"Bearer {keys['reader']}", "add_note", {"bad": 1}).reason == \
        "tool_not_allowed"


def test_bad_args_are_denied_with_a_detail(gate, keys):
    d = deny_reason(gate, f"Bearer {keys['reader']}", "read_note", {"note_id": "../secret"})
    assert d.reason == "invalid_args" and "does not match" in d.detail


def test_rate_limit_per_client_and_window(gate, keys, clock):
    reader = f"Bearer {keys['reader']}"
    for _ in range(5):
        gate.authorize(reader, "list_notes", {})
    assert deny_reason(gate, reader, "list_notes", {}).reason == "rate_limited"
    gate.authorize(f"Bearer {keys['editor']}", "list_notes", {})  # other client unaffected
    clock.t += 60
    gate.authorize(reader, "list_notes", {})


def test_args_are_logged_as_a_hash_not_raw(gate, keys, audit_sink):
    secret = "AKIA-FAKE-SECRET-1234"
    gate.authorize(f"Bearer {keys['editor']}", "add_note",
                   {"note_id": "n", "title": "t", "body": secret})
    raw = audit_sink.getvalue()
    assert secret not in raw
    assert len(lines(audit_sink)[0]["args_sha256"]) == 64


def test_key_is_never_logged(gate, keys, audit_sink):
    deny_reason(gate, f"Bearer {keys['reader']}x", "list_notes", {})
    gate.authorize(f"Bearer {keys['reader']}", "list_notes", {})
    assert keys["reader"] not in audit_sink.getvalue()


def test_newline_in_tool_name_cannot_forge_a_line(gate, keys, audit_sink):
    forged = 'x"}\n{"client": "editor", "decision": "allow"'
    deny_reason(gate, f"Bearer {keys['reader']}", forged, {})
    assert len(audit_sink.getvalue().splitlines()) == 1


class BrokenSink:
    def write(self, _):
        raise OSError("disk full")

    def flush(self):
        pass


def test_audit_failure_denies_even_an_allowed_call(policy, keys):
    gate = Gate(policy, AuditLog(BrokenSink()))
    assert deny_reason(gate, f"Bearer {keys['reader']}", "list_notes", {}).reason == \
        "audit_unavailable"


def test_unexpected_error_is_a_logged_deny(policy, keys, audit_sink):
    class Boom(RateLimiter):
        def allow(self, *a):
            raise RuntimeError("bug")

    gate = Gate(policy, AuditLog(audit_sink), Boom())
    assert deny_reason(gate, f"Bearer {keys['reader']}", "list_notes", {}).reason == \
        "internal_error"
    assert lines(audit_sink)[-1]["reason"] == "internal_error"


def test_visible_tools(gate, keys):
    assert gate.visible_tools(f"Bearer {keys['reader']}") == ["list_notes", "read_note"]
    assert gate.visible_tools(None) == []
    assert gate.visible_tools("Bearer nope") == []


def _expiring_gate(keys, audit_sink, now):
    import datetime as dt
    from mcphard.audit import AuditLog
    from mcphard.gate import Gate
    from mcphard.keys import key_hash
    from mcphard.policy import Policy
    end = dt.datetime(2027, 3, 1, tzinfo=dt.timezone.utc)
    policy = Policy.parse({"clients": {
        "reader": {"key_sha256": key_hash(keys["reader"]), "tools": ["list_notes"], "expires": end},
        "editor": {"key_sha256": key_hash(keys["editor"]), "tools": ["list_notes"]},
    }})
    return Gate(policy, AuditLog(audit_sink), now=lambda: now[0]), end


def test_expired_key_is_denied_and_logged_with_the_client(keys, audit_sink):
    import datetime as dt
    now = [dt.datetime(2027, 2, 28, 23, 59, tzinfo=dt.timezone.utc)]
    gate, end = _expiring_gate(keys, audit_sink, now)
    reader = f"Bearer {keys['reader']}"
    gate.authorize(reader, "list_notes", {})
    assert gate.visible_tools(reader) == ["list_notes"]
    now[0] = end  # the moment of expiry already counts as expired
    d = deny_reason(gate, reader, "list_notes", {})
    assert d.reason == "key_expired" and d.client == "reader"
    assert gate.visible_tools(reader) == []
    last = lines(audit_sink)[-1]
    assert (last["client"], last["decision"], last["reason"]) == ("reader", "deny", "key_expired")


def test_expiry_is_checked_before_the_tool_and_only_hits_that_client(keys, audit_sink):
    import datetime as dt
    now = [dt.datetime(2030, 1, 1, tzinfo=dt.timezone.utc)]
    gate, _ = _expiring_gate(keys, audit_sink, now)
    assert deny_reason(gate, f"Bearer {keys['reader']}", "no_such_tool", {}).reason == "key_expired"
    gate.authorize(f"Bearer {keys['editor']}", "list_notes", {})  # no expires: still works
