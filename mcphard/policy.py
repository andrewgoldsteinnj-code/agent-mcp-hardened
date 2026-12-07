"""Who may call which tool, loaded from a TOML file (stdlib tomllib, DECISIONS D4).

    [clients.reader]
    key_sha256 = "<64 hex chars from python -m mcphard.keys>"
    tools = ["list_notes", "read_note"]
    calls_per_minute = 30
    expires = 2027-03-01T00:00:00Z   # optional; a key stops working at this moment

The loader is strict: an unknown key, an unknown tool, a bad hash or a duplicate
key hash stops the server from starting. Deny by default: a tool not listed is denied.
"""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass
from datetime import datetime
from types import MappingProxyType

from mcphard.tools import TOOLS

_HASH = re.compile(r"[0-9a-f]{64}")
_NAME = re.compile(r"[a-z][a-z0-9_-]{0,31}")
_CLIENT_KEYS = {"key_sha256", "tools", "calls_per_minute", "expires"}
MAX_CALLS_PER_MINUTE = 600


class PolicyError(Exception):
    pass


@dataclass(frozen=True)
class Client:
    name: str
    key_sha256: str
    tools: frozenset[str]
    calls_per_minute: int
    expires: datetime | None = None  # timezone-aware; None means the key never expires


@dataclass(frozen=True)
class Policy:
    clients: MappingProxyType  # name -> Client

    @classmethod
    def load(cls, path) -> "Policy":
        with open(path, "rb") as f:
            return cls.parse(tomllib.load(f))

    @classmethod
    def parse(cls, data: dict) -> "Policy":
        if set(data) != {"clients"} or not isinstance(data["clients"], dict) or not data["clients"]:
            raise PolicyError("policy must have one [clients] table with at least one client")
        clients, hashes = {}, set()
        for name, entry in data["clients"].items():
            if not _NAME.fullmatch(name):
                raise PolicyError(f"bad client name: {name!r}")
            if not isinstance(entry, dict) or set(entry) - _CLIENT_KEYS or "key_sha256" not in entry \
                    or "tools" not in entry:
                raise PolicyError(f"{name}: needs key_sha256 and tools, and nothing else but "
                                  "calls_per_minute or expires")
            digest = entry["key_sha256"]
            if not isinstance(digest, str) or not _HASH.fullmatch(digest):
                raise PolicyError(f"{name}: key_sha256 must be 64 lowercase hex characters")
            if digest in hashes:
                raise PolicyError(f"{name}: key_sha256 is shared with another client")
            hashes.add(digest)
            tools = entry["tools"]
            if not isinstance(tools, list) or not all(isinstance(t, str) for t in tools):
                raise PolicyError(f"{name}: tools must be a list of names")
            unknown = sorted(set(tools) - set(TOOLS))
            if unknown:
                raise PolicyError(f"{name}: unknown tool {unknown[0]!r}")
            rate = entry.get("calls_per_minute", 60)
            if type(rate) is not int or not 1 <= rate <= MAX_CALLS_PER_MINUTE:
                raise PolicyError(f"{name}: calls_per_minute must be 1 to {MAX_CALLS_PER_MINUTE}")
            expires = entry.get("expires")
            if expires is not None and (not isinstance(expires, datetime) or expires.tzinfo is None):
                raise PolicyError(f"{name}: expires must be a TOML datetime with a timezone, "
                                  "like 2027-03-01T00:00:00Z")
            clients[name] = Client(name, digest, frozenset(tools), rate, expires)
        return cls(MappingProxyType(clients))
