"""The one check every tool call passes, in this order (DECISIONS D2):

1. key: a Bearer key whose SHA-256 matches a client in the policy
2. expiry: the client's key has not passed its `expires` time, if it has one
   (checked after the key is verified, so the audit line can name the client)
3. tool: the name is a known tool
4. allowlist: the client may call it
5. rate: the client is under its calls_per_minute
6. args: the arguments pass the tool's field checks

Every outcome writes exactly one audit line. If the line can't be written the call is
denied (fail closed). An unexpected error is a logged deny, never a crash.
"""

from __future__ import annotations

import hashlib
import hmac
from datetime import datetime, timezone

from mcphard import validate
from mcphard.audit import AuditLog
from mcphard.policy import Client, Policy
from mcphard.ratelimit import RateLimiter
from mcphard.tools import TOOLS

AUDIT_UNAVAILABLE = "audit_unavailable"
INTERNAL_ERROR = "internal_error"
MAX_HEADER_CHARS = 512


class CallDenied(Exception):
    def __init__(self, reason: str, client: str | None = None, detail: str | None = None):
        super().__init__(reason)
        self.reason = reason
        self.client = client
        self.detail = detail


def client_for(auth_header, policy: Policy) -> Client:
    """Return the client whose key is in the header, or raise CallDenied (not logged here)."""
    if auth_header is None:
        raise CallDenied("missing_key")
    if not isinstance(auth_header, str) or len(auth_header) > MAX_HEADER_CHARS:
        raise CallDenied("bad_key")
    scheme, _, key = auth_header.partition(" ")
    if scheme.lower() != "bearer" or not key or " " in key.strip():
        raise CallDenied("bad_key")
    digest = hashlib.sha256(key.strip().encode("utf-8")).hexdigest()
    match = None
    for client in policy.clients.values():
        # Compare against every client, constant time each, so timing doesn't say which.
        if hmac.compare_digest(digest, client.key_sha256):
            match = client
    if match is None:
        raise CallDenied("bad_key")
    return match


class Gate:
    def __init__(self, policy: Policy, audit: AuditLog, limiter: RateLimiter | None = None, now=None):
        self.policy = policy
        self.audit = audit
        self.limiter = limiter or RateLimiter()
        self._now = now or (lambda: datetime.now(timezone.utc))

    def _expired(self, client: Client) -> bool:
        return client.expires is not None and self._now() >= client.expires

    def _log(self, client, tool, decision, reason, args) -> None:
        try:
            self.audit.record(client, tool, decision, reason, args)
        except Exception as exc:
            raise CallDenied(AUDIT_UNAVAILABLE, client) from exc

    def _deny(self, client, tool, reason, args, detail=None):
        self._log(client, tool, "deny", reason, args)
        raise CallDenied(reason, client, detail)

    def authorize(self, auth_header, tool, args) -> tuple[Client, dict]:
        """Return (client, checked args) if the call may run, else raise CallDenied."""
        try:
            return self._authorize(auth_header, tool, args)
        except CallDenied:
            raise
        except Exception as exc:
            self._log(None, tool, "deny", INTERNAL_ERROR, args)
            raise CallDenied(INTERNAL_ERROR) from exc

    def _authorize(self, auth_header, tool, args):
        try:
            client = client_for(auth_header, self.policy)
        except CallDenied as denied:
            # No verified identity, so nothing the caller claims is logged as the client.
            self._deny(None, tool, denied.reason, args)
        name = client.name
        if self._expired(client):
            self._deny(name, tool, "key_expired", args)
        if not isinstance(tool, str) or tool not in TOOLS:
            self._deny(name, tool, "unknown_tool", args)
        if tool not in client.tools:
            self._deny(name, tool, "tool_not_allowed", args)
        if not self.limiter.allow(name, client.calls_per_minute):
            self._deny(name, tool, "rate_limited", args)
        try:
            checked = validate.check(TOOLS[tool].fields, args)
        except validate.InvalidArgs as bad:
            self._deny(name, tool, "invalid_args", args, bad.detail)
        self._log(name, tool, "allow", "allowed", args)
        return client, checked

    def visible_tools(self, auth_header) -> list[str]:
        """Tools the caller may call, for tools/list. An unverified caller sees none."""
        try:
            client = client_for(auth_header, self.policy)
        except CallDenied:
            return []
        if self._expired(client):
            return []
        return [n for n in TOOLS if n in client.tools]
