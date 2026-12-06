"""Audit log: one JSON line per tool call, allowed or denied (DECISIONS D8).

Fields: time, client, tool, decision, reason, args_sha256. Arguments are logged only as
a SHA-256 of their canonical JSON, so a secret pasted into a tool call never lands in the
log, but a known payload can still be matched. JSON escaping means a caller-chosen tool
name can't forge a second line.
"""

from __future__ import annotations

import hashlib
import json
import threading
import time
from collections.abc import Callable
from datetime import datetime, timezone
from typing import TextIO

DECISIONS = ("allow", "deny")


def _text(value) -> str | None:
    if value is None or isinstance(value, str):
        return value[:200] if isinstance(value, str) else None
    return repr(value)[:200]


def args_digest(args) -> str | None:
    if args is None:
        return None
    try:
        canonical = json.dumps(args, sort_keys=True, ensure_ascii=True, separators=(",", ":"))
    except (TypeError, ValueError):
        canonical = repr(args)
    return hashlib.sha256(canonical.encode()).hexdigest()


class AuditLog:
    def __init__(self, sink: TextIO, clock: Callable[[], float] = time.time):
        self._sink = sink
        self._clock = clock
        self._lock = threading.Lock()

    @classmethod
    def open(cls, path, clock: Callable[[], float] = time.time) -> "AuditLog":
        return cls(open(path, "a", encoding="utf-8"), clock=clock)

    def close(self) -> None:
        self._sink.close()

    def record(self, client, tool, decision: str, reason: str, args=None) -> None:
        if decision not in DECISIONS:
            raise ValueError(f"decision must be one of {DECISIONS}")
        entry = {
            "time": datetime.fromtimestamp(self._clock(), timezone.utc).isoformat(),
            "client": _text(client),
            "tool": _text(tool),
            "decision": decision,
            "reason": reason,
            "args_sha256": args_digest(args),
        }
        line = json.dumps(entry, ensure_ascii=True, allow_nan=False) + "\n"
        with self._lock:
            self._sink.write(line)
            self._sink.flush()
