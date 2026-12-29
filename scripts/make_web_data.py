"""Write web/data.js: the sample tools and the lockfile for the browser pin check.

    python scripts/make_web_data.py          # write web/data.js
    python scripts/make_web_data.py --check  # exit 1 if web/data.js is out of date

The tools are what the demo server lists, in the form the MCP client library gives them to
mcphard/manifest.py hash_tool. The lockfile is tools.lock.json. DECISIONS D21.
"""

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from mcphard.server import mcp_tool  # noqa: E402
from mcphard.tools import TOOLS  # noqa: E402

TARGET = ROOT / "web" / "data.js"


def render() -> str:
    lock = json.loads((ROOT / "tools.lock.json").read_text(encoding="utf-8"))
    tools = [mcp_tool(name).model_dump(mode="json", by_alias=True, exclude_none=True) for name in sorted(TOOLS)]
    data = {"server": lock["server"], "lockfile": lock["tools"], "tools": tools}
    return (
        "// Written by scripts/make_web_data.py from the server's tools and tools.lock.json. Do not edit by hand.\n"
        "globalThis.PIN_DATA = " + json.dumps(data, indent=2, ensure_ascii=True) + ";\n"
    )


def main(argv: list[str]) -> int:
    if argv not in ([], ["--check"]):
        print("usage: python scripts/make_web_data.py [--check]", file=sys.stderr)
        return 2
    text = render()
    if argv == ["--check"]:
        current = TARGET.read_text(encoding="utf-8") if TARGET.exists() else None
        if current != text:
            print("web/data.js is out of date: run python scripts/make_web_data.py", file=sys.stderr)
            return 1
        print("web/data.js is up to date")
        return 0
    TARGET.write_text(text, encoding="utf-8")
    print(f"wrote {TARGET.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
