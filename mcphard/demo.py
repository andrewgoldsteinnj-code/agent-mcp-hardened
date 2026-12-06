"""Run the server on 127.0.0.1 with fresh keys and sample notes, then show what it allows.

    python -m mcphard.demo

Keys are made at run time and never written to disk. Notes are copied to a temp folder.
"""

from __future__ import annotations

import json
import pathlib
import shutil
import tempfile

from mcphard import client
from mcphard.audit import AuditLog
from mcphard.gate import Gate
from mcphard.keys import key_hash, new_key
from mcphard.policy import Policy
from mcphard.server import ServerThread, make_app
from mcphard.tools import NotesStore

NOTES = pathlib.Path(__file__).resolve().parent.parent / "examples" / "notes"

STEPS = [
    ("reader", "list_notes", {}),
    ("reader", "read_note", {"note_id": "vendor-call"}),
    ("reader", "add_note", {"note_id": "leak", "title": "x", "body": "copied notes"}),
    ("reader", "read_note", {"note_id": "../../etc/passwd"}),
    ("reader", "delete_notes", {}),
    ("nobody", "list_notes", {}),
    ("editor", "add_note", {"note_id": "follow-up", "title": "Follow up", "body": "Send the DPA."}),
    ("editor", "add_note", {"note_id": "follow-up", "title": "Again", "body": "overwrite?"}),
]


def run() -> list[tuple]:
    keys = {"reader": new_key(), "editor": new_key(), "nobody": new_key()}
    policy = Policy.parse({"clients": {
        "reader": {"key_sha256": key_hash(keys["reader"]), "tools": ["list_notes", "read_note"]},
        "editor": {"key_sha256": key_hash(keys["editor"]),
                   "tools": ["list_notes", "read_note", "add_note"]},
    }})
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        notes = pathlib.Path(tmp) / "notes"
        shutil.copytree(NOTES, notes)
        audit = AuditLog.open(pathlib.Path(tmp) / "audit.jsonl")
        server = ServerThread(make_app(gate=Gate(policy, audit), store=NotesStore(notes))).start()
        try:
            for who, tool, args in STEPS:
                out = client.call(server.url, keys[who], tool, args)
                outcome = out.get("reason") or out.get("error") or "allowed"
                rows.append((who, tool, out["decision"], outcome))
        finally:
            server.stop()
            audit.close()
        lines = (pathlib.Path(tmp) / "audit.jsonl").read_text().splitlines()
    return rows, [json.loads(l) for l in lines]


def main() -> None:
    rows, audit = run()
    print(f"{'client':8} {'tool':14} {'decision':8} outcome")
    for who, tool, decision, outcome in rows:
        print(f"{who:8} {tool:14} {decision:8} {outcome}")
    print(f"\n{len(audit)} audit lines written, one per call.")


if __name__ == "__main__":
    main()
