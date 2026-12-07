import json
import os
import subprocess
import sys

import pytest

from mcphard import client
from mcphard.manifest import manifest
from mcphard.pin import check_pins, load_lockfile
from tests.conftest import ROOT

LOCK = ROOT / "tools.lock.json"


def test_a_server_that_matches_the_lockfile_passes_for_every_client(server):
    pinned = load_lockfile(str(LOCK))
    for who in ("reader", "editor"):
        listed = client.list_tool_objects(server.url, server.keys[who])
        assert listed and check_pins(listed, pinned) == []


def test_a_changed_description_is_caught(server):
    listed = client.list_tool_objects(server.url, server.keys["editor"])
    pinned = dict(load_lockfile(str(LOCK)))
    pinned["read_note"] = "0" * 64  # as if the server's description had changed since review
    problems = check_pins(listed, pinned)
    assert len(problems) == 1 and problems[0].startswith("read_note: description or schema changed")


def test_an_unreviewed_tool_is_caught(server):
    listed = client.list_tool_objects(server.url, server.keys["editor"])
    pinned = {k: v for k, v in load_lockfile(str(LOCK)).items() if k != "add_note"}
    assert [p.split(":")[0] for p in check_pins(listed, pinned)] == ["add_note"]


def test_a_tool_the_key_is_not_shown_is_fine(server):
    listed = client.list_tool_objects(server.url, server.keys["reader"])
    assert "add_note" not in [t.name for t in listed]
    assert check_pins(listed, load_lockfile(str(LOCK))) == []


def test_bad_lockfiles_are_refused(tmp_path):
    for body in ("[]", "{}", '{"tools": {"a": 1}}'):
        p = tmp_path / "l.json"
        p.write_text(body)
        with pytest.raises(ValueError):
            load_lockfile(str(p))


def test_cli_passes_and_fails_with_the_right_exit_codes(server, tmp_path):
    env = dict(os.environ, MCPHARD_KEY=server.keys["editor"])
    ok = subprocess.run([sys.executable, "-m", "mcphard.pin", server.url, str(LOCK)], cwd=ROOT,
                        env=env, capture_output=True, text=True)
    assert ok.returncode == 0 and "OK: 3 tool(s)" in ok.stdout, ok.stdout + ok.stderr
    stale = json.loads(LOCK.read_text())
    stale["tools"]["read_note"] = "0" * 64
    bad_lock = tmp_path / "stale.json"
    bad_lock.write_text(json.dumps(stale))
    bad = subprocess.run([sys.executable, "-m", "mcphard.pin", server.url, str(bad_lock)], cwd=ROOT,
                         env=env, capture_output=True, text=True)
    assert bad.returncode == 1 and "CHANGED read_note" in bad.stdout
    assert server.keys["editor"] not in ok.stdout + ok.stderr + bad.stdout + bad.stderr


def test_the_lockfile_in_the_repo_is_what_the_code_makes():
    assert load_lockfile(str(LOCK)) == manifest()["tools"]
