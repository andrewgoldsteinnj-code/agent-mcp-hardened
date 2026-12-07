"""Run the real hardened server on 127.0.0.1 and write what happened to session.json.

    PYTHONPATH=. python demo/build/capture.py        (from the repo root)

The recorder (record.mjs) replays this file as a terminal. Nothing here is typed by hand: every
response, audit line and exit code comes from the running code. Keys are made at run time and are
never written to disk; the file holds only the key hashes the policy needs (which are not keys).
"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from mcphard import client  # noqa: E402
from mcphard.audit import AuditLog  # noqa: E402
from mcphard.gate import Gate  # noqa: E402
from mcphard.keys import key_hash, new_key  # noqa: E402
from mcphard.policy import Policy  # noqa: E402
from mcphard.server import ServerThread, make_app  # noqa: E402
from mcphard.tools import NotesStore  # noqa: E402

CALLS = [
    ("allowed", "reader", "list_notes", {}),
    ("allowed", "reader", "read_note", {"note_id": "vendor-call"}),
    ("injection", "reader", "add_note", {"note_id": "leak", "title": "x", "body": "copied notes"}),
    ("bad", "reader", "read_note", {"note_id": "../../etc/passwd"}),
    ("bad", "reader", "delete_notes", {}),
    ("bad", "nobody", "list_notes", {}),
    ("editor", "editor", "add_note", {"note_id": "follow-up", "title": "Follow up", "body": "Send the DPA."}),
    ("editor", "editor", "add_note", {"note_id": "follow-up", "title": "Again", "body": "overwrite?"}),
]


def main() -> None:
    keys = {"reader": new_key(), "editor": new_key(), "nobody": new_key()}
    policy = Policy.parse({"clients": {
        "reader": {"key_sha256": key_hash(keys["reader"]), "tools": ["list_notes", "read_note"]},
        "editor": {"key_sha256": key_hash(keys["editor"]), "tools": ["list_notes", "read_note", "add_note"]},
    }})
    out = {"calls": [], "audit": []}
    sample = (ROOT / "examples" / "policy.example.toml").read_text().splitlines()
    out["policy"] = [l for l in sample if l.strip() and not l.startswith("#")]
    with tempfile.TemporaryDirectory() as tmp:
        notes = pathlib.Path(tmp) / "notes"
        shutil.copytree(ROOT / "examples" / "notes", notes)
        audit = AuditLog.open(pathlib.Path(tmp) / "audit.jsonl")
        server = ServerThread(make_app(gate=Gate(policy, audit), store=NotesStore(notes))).start()
        out["url"] = server.url
        try:
            for scene, who, tool, args in CALLS:
                out["calls"].append({"scene": scene, "who": who, "tool": tool, "args": args,
                                     "response": client.call(server.url, keys[who], tool, args)})
            env = dict(os.environ, MCPHARD_KEY=keys["reader"], PYTHONPATH=str(ROOT))
            lock = ROOT / "tools.lock.json"
            bad = pathlib.Path(tmp) / "tools.lock.json"
            data = json.loads(lock.read_text())
            data["tools"]["read_note"] = "0" * 64  # as if the reviewed hash no longer matched the server's tool
            bad.write_text(json.dumps(data))
            for name, path in (("pin_ok", lock), ("pin_changed", bad)):
                p = subprocess.run([sys.executable, "-m", "mcphard.pin", server.url, str(path)],
                                   cwd=ROOT, env=env, capture_output=True, text=True, timeout=60)
                out[name] = {"out": (p.stdout + p.stderr).strip().splitlines(), "code": p.returncode,
                             "tools_listed": client.list_tools(server.url, keys["reader"])}
        finally:
            server.stop()
            audit.close()
        out["audit"] = [json.loads(l) for l in (pathlib.Path(tmp) / "audit.jsonl").read_text().splitlines()]
    t = subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=ROOT, capture_output=True, text=True, timeout=300)
    last = t.stdout.strip().splitlines()[-1]
    m = re.search(r"(\d+) passed", last)
    out["tests"] = {"line": last, "passed": int(m.group(1)) if m else 0, "code": t.returncode}
    (ROOT / "demo" / "build" / "session.json").write_text(json.dumps(out, indent=1) + "\n")
    print("captured:", len(out["calls"]), "calls,", len(out["audit"]), "audit lines;", last)


if __name__ == "__main__":
    main()
