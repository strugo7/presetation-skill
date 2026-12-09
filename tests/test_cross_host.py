"""The Codex / Gemini CLI packaging: manifests parse and agree, and install.py yields a working toolkit."""
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VAR = "${CLAUDE_PLUGIN_ROOT}"


def _json(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def test_manifests_agree():
    claude, codex, gem = _json(".claude-plugin/plugin.json"), _json(".codex-plugin/plugin.json"), _json("gemini-extension.json")
    assert claude["name"] == codex["name"] == gem["name"] == "presentation-studio"
    assert claude["version"] == codex["version"] == gem["version"]
    assert (ROOT / codex["skills"]).is_dir()
    assert (ROOT / gem["contextFileName"]).is_file()
    mp = _json(".agents/plugins/marketplace.json")
    assert [p["name"] for p in mp["plugins"]] == ["presentation-studio"]


def test_gemini_commands_point_at_real_files():
    for name in ("new-deck", "grill-me"):
        cmd = tomllib.loads((ROOT / "commands" / f"{name}.toml").read_text(encoding="utf-8"))
        assert cmd["description"] and "{{args}}" in cmd["prompt"]
        assert (ROOT / "commands" / f"{name}.md").is_file()  # the prompt tells the model to read this
        assert f"commands/{name}.md" in cmd["prompt"]


def test_every_skill_has_frontmatter_and_neutral_path_note():
    for skill in sorted((ROOT / "skills").glob("*/SKILL.md")):
        text = skill.read_text(encoding="utf-8")
        head = re.match(r"---\n(.*?)\n---\n", text, re.S)
        assert head and "name: " in head.group(1) and "description:" in head.group(1), skill
        assert "substitute the folder yourself" in text, skill  # host-neutral path rule


def test_install_py_makes_a_working_copy(tmp_path):
    r = subprocess.run([sys.executable, "-I", str(ROOT / "install.py"), "--home", str(tmp_path)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert not r.stderr, r.stderr  # no unresolved ${CLAUDE_PLUGIN_ROOT}
    skill = tmp_path / ".agents/skills/build-html/SKILL.md"
    text = skill.read_text(encoding="utf-8")
    assert VAR not in text
    root = tmp_path / ".presentation-studio"
    assert root.as_posix() in text
    assert (root / "shared/render_html.py").is_file() and (root / "agents/deck-writer.md").is_file()
    # the installed copy can really build a deck
    out = tmp_path / "deck"
    b = subprocess.run([sys.executable, "-I", str(root / "shared/render_html.py"),
                        str(ROOT / "examples/sample-blueprint.json"), str(out), str(ROOT / "examples")],
                       capture_output=True, text=True)
    assert b.returncode == 0, b.stderr
    assert (out / "index.html").is_file()
    # re-running updates in place, uninstall removes only our files
    assert subprocess.run([sys.executable, "-I", str(ROOT / "install.py"), "--home", str(tmp_path)],
                          capture_output=True).returncode == 0
    assert subprocess.run([sys.executable, "-I", str(ROOT / "install.py"), "--home", str(tmp_path), "--uninstall"],
                          capture_output=True).returncode == 0
    assert not root.exists() and not (tmp_path / ".agents/skills/build-html").exists()


def test_install_py_never_overwrites_foreign_skill(tmp_path):
    foreign = tmp_path / ".agents/skills/grill-me"
    foreign.mkdir(parents=True)
    (foreign / "SKILL.md").write_text("mine", encoding="utf-8")
    r = subprocess.run([sys.executable, "-I", str(ROOT / "install.py"), "--home", str(tmp_path)],
                       capture_output=True, text=True)
    assert r.returncode == 1 and (foreign / "SKILL.md").read_text(encoding="utf-8") == "mine"
