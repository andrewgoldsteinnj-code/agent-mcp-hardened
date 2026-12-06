import io
import json
import pathlib
import shutil
from types import SimpleNamespace

import pytest

from mcphard.audit import AuditLog
from mcphard.gate import Gate
from mcphard.keys import key_hash, new_key
from mcphard.policy import Policy
from mcphard.ratelimit import RateLimiter
from mcphard.server import ServerThread, make_app
from mcphard.tools import NotesStore

ROOT = pathlib.Path(__file__).resolve().parent.parent


class FakeClock:
    def __init__(self, t=1_000.0):
        self.t = t

    def __call__(self):
        return self.t


@pytest.fixture
def keys():
    return {"reader": new_key(), "editor": new_key()}


@pytest.fixture
def policy(keys):
    return Policy.parse({"clients": {
        "reader": {"key_sha256": key_hash(keys["reader"]), "tools": ["list_notes", "read_note"],
                   "calls_per_minute": 5},
        "editor": {"key_sha256": key_hash(keys["editor"]),
                   "tools": ["list_notes", "read_note", "add_note"]},
    }})


@pytest.fixture
def notes(tmp_path):
    dest = tmp_path / "notes"
    shutil.copytree(ROOT / "examples" / "notes", dest)
    return dest


@pytest.fixture
def audit_sink():
    return io.StringIO()


@pytest.fixture
def clock():
    return FakeClock()


@pytest.fixture
def gate(policy, audit_sink, clock):
    return Gate(policy, AuditLog(audit_sink), RateLimiter(clock=clock))


def lines(sink):
    return [json.loads(l) for l in sink.getvalue().splitlines()]


@pytest.fixture
def server(policy, notes, tmp_path, keys):
    audit_path = tmp_path / "audit.jsonl"
    audit = AuditLog.open(audit_path)
    srv = ServerThread(make_app(gate=Gate(policy, audit), store=NotesStore(notes))).start()
    yield SimpleNamespace(url=srv.url, port=srv.port, keys=keys, notes=notes,
                          audit=lambda: [json.loads(l) for l in audit_path.read_text().splitlines()])
    srv.stop()
    audit.close()
