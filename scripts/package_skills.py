"""Zip each skill folder for upload in Claude's skill settings.

    python scripts/package_skills.py [--out dist]

One zip per skill, holding only <name>/SKILL.md. The zips are the same bytes every run
(fixed timestamps and permissions), so a changed zip means a changed skill. Standard library only.
"""
from __future__ import annotations

import argparse
import pathlib
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIXED_TIME = (2026, 1, 1, 0, 0, 0)


def package(skill_dir: pathlib.Path, out_dir: pathlib.Path) -> pathlib.Path:
    files = sorted(p for p in skill_dir.rglob("*") if p.is_file())
    if [p.name for p in files] != ["SKILL.md"]:
        raise SystemExit(f"{skill_dir.name}: a skill folder holds SKILL.md and nothing else (D13)")
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / f"{skill_dir.name}.zip"
    info = zipfile.ZipInfo(f"{skill_dir.name}/SKILL.md", FIXED_TIME)
    info.external_attr = 0o644 << 16
    info.compress_type = zipfile.ZIP_DEFLATED
    with zipfile.ZipFile(target, "w") as zf:
        zf.writestr(info, files[0].read_bytes())
    return target


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", default="dist", type=pathlib.Path)
    args = parser.parse_args(argv)
    for skill_dir in sorted(p for p in (ROOT / "skills").iterdir() if p.is_dir()):
        print(package(skill_dir, args.out))


if __name__ == "__main__":
    main()
