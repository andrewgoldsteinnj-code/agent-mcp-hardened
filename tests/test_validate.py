import pytest

from mcphard.validate import Field, InvalidArgs, check, input_schema

FIELDS = {"id": Field(max_len=8, pattern=r"[a-z]+"), "body": Field(max_len=20, multiline=True),
          "opt": Field(max_len=5, required=False)}


def test_good_args_pass():
    assert check(FIELDS, {"id": "abc", "body": "line\nline"}) == {"id": "abc", "body": "line\nline"}


@pytest.mark.parametrize("args, detail", [
    ({"id": "abc", "body": "b", "extra": "x"}, "unknown field"),
    ({"body": "b"}, "missing field: id"),
    ({"id": 5, "body": "b"}, "must be a string"),
    ({"id": "abcdefghi", "body": "b"}, "longer than 8"),
    ({"id": "ABC", "body": "b"}, "does not match"),
    ({"id": "abc", "body": "b\x00"}, "control characters"),
    ({"id": "abc", "body": "zero​width"}, "control characters"),
    ({"id": "abc", "body": "bidi‮"}, "control characters"),
    ({"id": "ab\nc", "body": "b"}, "control characters"),
    ({"id": "abc", "body": "b", "opt": "x\ty"}, "control characters"),
])
def test_bad_args_are_refused(args, detail):
    with pytest.raises(InvalidArgs) as e:
        check(FIELDS, args)
    assert detail in e.value.detail


@pytest.mark.parametrize("args", [None, [], "x", 3])
def test_args_must_be_an_object(args):
    with pytest.raises(InvalidArgs):
        check(FIELDS, args)


def test_pattern_must_match_the_whole_value():
    with pytest.raises(InvalidArgs):
        check(FIELDS, {"id": "abc1", "body": "b"})


def test_schema_forbids_extra_fields():
    s = input_schema(FIELDS)
    assert s["additionalProperties"] is False
    assert s["required"] == ["id", "body"]
    assert s["properties"]["id"] == {"type": "string", "maxLength": 8, "pattern": "[a-z]+"}
