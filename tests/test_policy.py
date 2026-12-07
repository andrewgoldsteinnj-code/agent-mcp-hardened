import pytest

from mcphard.policy import Policy, PolicyError
from mcphard import policy as policy_mod
from tests.conftest import ROOT

H1, H2 = "a" * 64, "b" * 64


def good():
    return {"clients": {"r": {"key_sha256": H1, "tools": ["read_note"]}}}


def test_good_policy_loads_with_default_rate():
    p = Policy.parse(good())
    assert p.clients["r"].tools == frozenset({"read_note"})
    assert p.clients["r"].calls_per_minute == 60


def test_example_file_loads():
    p = Policy.load(ROOT / "examples" / "policy.example.toml")
    assert set(p.clients) == {"reader", "editor"}
    assert "add_note" not in p.clients["reader"].tools


@pytest.mark.parametrize("change", [
    lambda d: d.update(extra=1),
    lambda d: d.update(clients={}),
    lambda d: d["clients"]["r"].update(admin=True),
    lambda d: d["clients"]["r"].pop("tools"),
    lambda d: d["clients"]["r"].update(key_sha256="A" * 64),
    lambda d: d["clients"]["r"].update(key_sha256="a" * 63),
    lambda d: d["clients"]["r"].update(tools=["read_note", "delete_everything"]),
    lambda d: d["clients"]["r"].update(tools="read_note"),
    lambda d: d["clients"]["r"].update(calls_per_minute=0),
    lambda d: d["clients"]["r"].update(calls_per_minute=10_000),
    lambda d: d["clients"]["r"].update(calls_per_minute=True),
    lambda d: d["clients"].update({"Bad Name": {"key_sha256": H2, "tools": []}}),
    lambda d: d["clients"].update({"s": {"key_sha256": H1, "tools": []}}),
])
def test_bad_policies_stop_the_server(change):
    d = good()
    change(d)
    with pytest.raises(PolicyError):
        Policy.parse(d)


def test_clients_mapping_is_read_only():
    p = Policy.parse(good())
    with pytest.raises(TypeError):
        p.clients["x"] = None
    assert policy_mod.MAX_CALLS_PER_MINUTE == 600


def test_expires_must_be_a_datetime_with_a_timezone():
    import datetime as dt
    ok = good(); ok["clients"]["r"]["expires"] = dt.datetime(2027, 3, 1, tzinfo=dt.timezone.utc)
    assert Policy.parse(ok).clients["r"].expires == dt.datetime(2027, 3, 1, tzinfo=dt.timezone.utc)
    assert Policy.parse(good()).clients["r"].expires is None
    for bad in (dt.datetime(2027, 3, 1), dt.date(2027, 3, 1), "2027-03-01", 5):
        d = good(); d["clients"]["r"]["expires"] = bad
        with pytest.raises(PolicyError, match="expires"):
            Policy.parse(d)


def test_expires_loads_from_toml_text():
    import tomllib
    data = tomllib.loads('[clients.r]\nkey_sha256 = "' + H1 + '"\ntools = ["read_note"]\nexpires = 2027-03-01T00:00:00Z\n')
    assert Policy.parse(data).clients["r"].expires.year == 2027
