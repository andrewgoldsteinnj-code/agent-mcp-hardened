"""Plain writing rule: no em dashes in docs, skills or code."""
from tests.conftest import ROOT

SKIP = {".git", ".pytest_cache", "__pycache__"}


def test_no_em_dashes():
    bad = []
    for p in ROOT.rglob("*"):
        if p.is_file() and not SKIP & set(p.parts) and p.suffix in {".md", ".py", ".toml", ".yml", ".txt"}:
            if "\u2014" in p.read_text(encoding="utf-8"):
                bad.append(str(p.relative_to(ROOT)))
    assert bad == []
