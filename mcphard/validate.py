"""Strict argument checks for tool calls (DECISIONS D5).

Each tool declares its fields. A call is refused if it has an unknown field, misses a
required one, has the wrong type, is too long, fails the pattern, or holds control
characters. Small on purpose: no jsonschema dependency, and every rule is readable here.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# C0 and C1 controls, DEL, zero-width and bidi override characters. Newline and tab
# are allowed only in fields that set multiline=True.
_CONTROL = re.compile("[\x00-\x08\x0b-\x1f\x7f-\x9f​-‏‪-‮⁠-⁤﻿]")
_LINEBREAK = re.compile("[\n\t\r]")


class InvalidArgs(Exception):
    def __init__(self, detail: str):
        super().__init__(detail)
        self.detail = detail


@dataclass(frozen=True)
class Field:
    max_len: int
    required: bool = True
    pattern: str | None = None
    multiline: bool = False
    description: str = ""

    def json_schema(self) -> dict:
        schema = {"type": "string", "maxLength": self.max_len}
        if self.pattern:
            schema["pattern"] = self.pattern
        if self.description:
            schema["description"] = self.description
        return schema


def check(fields: dict[str, Field], args) -> dict[str, str]:
    """Return the checked args, or raise InvalidArgs."""
    if not isinstance(args, dict):
        raise InvalidArgs("arguments must be an object")
    extra = sorted(set(args) - set(fields))
    if extra:
        raise InvalidArgs(f"unknown field: {extra[0]!r}"[:120])
    out = {}
    for name, field in fields.items():
        if name not in args:
            if field.required:
                raise InvalidArgs(f"missing field: {name}")
            continue
        value = args[name]
        if not isinstance(value, str):
            raise InvalidArgs(f"{name} must be a string")
        if len(value) > field.max_len:
            raise InvalidArgs(f"{name} is longer than {field.max_len}")
        if _CONTROL.search(value) or (not field.multiline and _LINEBREAK.search(value)):
            raise InvalidArgs(f"{name} has control characters")
        if field.pattern and not re.fullmatch(field.pattern, value):
            raise InvalidArgs(f"{name} does not match {field.pattern}")
        out[name] = value
    return out


def input_schema(fields: dict[str, Field]) -> dict:
    return {
        "type": "object",
        "properties": {n: f.json_schema() for n, f in fields.items()},
        "required": [n for n, f in fields.items() if f.required],
        "additionalProperties": False,
    }
