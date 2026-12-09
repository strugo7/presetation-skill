#!/usr/bin/env python3
"""Install presentation-studio for Codex (or any host that reads ~/.agents/skills).

    python3 install.py              # install / update
    python3 install.py --uninstall  # remove everything this script installed
    python3 install.py --home DIR   # install under DIR instead of your home folder (testing)

What it does (standard library only, works on macOS, Linux and Windows):
  1. copies shared/, skills/, agents/, commands/ to ~/.presentation-studio/
  2. copies each skill to ~/.agents/skills/<skill>/ so Codex discovers it (as $presentation-studio, $grill-me, ...)
  3. replaces ${CLAUDE_PLUGIN_ROOT} in every .md with the absolute path of step 1, because only Claude Code sets it.
Use this OR the Codex plugin marketplace, not both.
"""
import argparse
import shutil
import sys
from pathlib import Path

VAR = "${CLAUDE_PLUGIN_ROOT}"
COPY = ("shared", "skills", "agents", "commands")
MARK = ".presentation-studio-install"


def rewrite(folder: Path, root: Path) -> int:
    n = 0
    for f in folder.rglob("*.md"):
        t = f.read_text(encoding="utf-8")
        if VAR in t:
            f.write_text(t.replace(VAR, root.as_posix()), encoding="utf-8")
            n += 1
    return n


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--uninstall", action="store_true")
    ap.add_argument("--home", type=Path, default=Path.home())
    a = ap.parse_args()
    src = Path(__file__).resolve().parent
    root = a.home / ".presentation-studio"
    skills_dir = a.home / ".agents" / "skills"
    names = sorted(p.name for p in (src / "skills").iterdir() if (p / "SKILL.md").is_file())

    removed = []
    for name in names:  # remove only folders this script created
        d = skills_dir / name
        if (d / MARK).exists():
            shutil.rmtree(d); removed.append(name)
    if root.exists() and (root / MARK).exists():
        shutil.rmtree(root)
    if a.uninstall:
        print(f"removed {len(removed)} skills and {root}")
        return 0

    for name in names:  # never overwrite a skill of the same name that someone else put there
        d = skills_dir / name
        if d.exists():
            print(f"stop: {d} already exists and was not installed by this script; move it away and re-run", file=sys.stderr)
            return 1

    root.mkdir(parents=True)
    (root / MARK).write_text("installed by presentation-studio install.py\n", encoding="utf-8")
    for part in COPY:
        shutil.copytree(src / part, root / part, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    skills_dir.mkdir(parents=True, exist_ok=True)
    for name in names:
        shutil.copytree(root / "skills" / name, skills_dir / name)
        (skills_dir / name / MARK).write_text("installed by presentation-studio install.py\n", encoding="utf-8")
    changed = rewrite(root, root) + sum(rewrite(skills_dir / n, root) for n in names)

    left = [str(f) for base in [root, *(skills_dir / n for n in names)] for f in base.rglob("*.md")
            if VAR in f.read_text(encoding="utf-8")]
    print(f"installed {len(names)} skills -> {skills_dir}")
    print(f"toolkit files  -> {root}  ({changed} docs had their paths filled in)")
    if left:
        print("warning: unresolved plugin-root variable in:", *left, sep="\n  ", file=sys.stderr)
    print("Restart Codex, then ask:  $presentation-studio build me a 10-slide deck about ...")
    print("HTML decks need only python3. PPTX: python3 -m pip install python-pptx Pillow. PDF also needs Chrome/Chromium.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
