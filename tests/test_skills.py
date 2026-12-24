"""Each skill is a folder with a SKILL.md whose front matter a Claude skill loader accepts."""
import pathlib
import re

import pytest

from tests.conftest import ROOT

SKILLS = sorted((ROOT / "skills").glob("*/SKILL.md"))


def front_matter(path):
    text = path.read_text()
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    assert m, f"{path}: no front matter"
    fields = dict(line.split(": ", 1) for line in m.group(1).splitlines())
    return fields, text[m.end():]


def test_three_skills():
    assert [p.parent.name for p in SKILLS] == [
        "agent-threat-model-writer", "ai-incident-tabletop-facilitator", "mcp-server-security-review"]


@pytest.mark.parametrize("path", SKILLS, ids=lambda p: p.parent.name)
def test_front_matter(path):
    fields, body = front_matter(path)
    assert set(fields) == {"name", "description"}
    assert fields["name"] == path.parent.name
    assert re.fullmatch(r"[a-z0-9-]{1,64}", fields["name"])
    assert "claude" not in fields["name"] and "anthropic" not in fields["name"]
    assert 50 < len(fields["description"]) <= 1024
    assert "<" not in fields["description"] and ">" not in fields["description"]
    assert body.strip().startswith("# ")


@pytest.mark.parametrize("path", SKILLS, ids=lambda p: p.parent.name)
def test_skills_tell_the_model_to_treat_inputs_as_data_or_use_fictional_names(path):
    text = path.read_text().lower()
    assert "data" in text or "fictional" in text


def test_packaged_zips_hold_only_the_skill_and_repeat_exactly(tmp_path):
    import importlib.util
    import zipfile

    spec = importlib.util.spec_from_file_location("package_skills", ROOT / "scripts" / "package_skills.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    first, second = tmp_path / "a", tmp_path / "b"
    for out in (first, second):
        for skill in SKILLS:
            mod.package(skill.parent, out)
    for skill in SKILLS:
        name = skill.parent.name
        with zipfile.ZipFile(first / f"{name}.zip") as zf:
            assert zf.namelist() == [f"{name}/SKILL.md"]
            assert zf.read(f"{name}/SKILL.md") == skill.read_bytes()
        assert (first / f"{name}.zip").read_bytes() == (second / f"{name}.zip").read_bytes()


def test_packager_refuses_a_skill_with_extra_files(tmp_path):
    import importlib.util

    spec = importlib.util.spec_from_file_location("package_skills", ROOT / "scripts" / "package_skills.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    bad = tmp_path / "skills" / "x"
    bad.mkdir(parents=True)
    (bad / "SKILL.md").write_text("---\nname: x\n---\n")
    (bad / "run.sh").write_text("echo hi\n")
    with pytest.raises(SystemExit):
        mod.package(bad, tmp_path / "out")
