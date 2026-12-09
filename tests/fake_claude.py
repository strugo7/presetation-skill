#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A stand-in for the `claude` CLI used by the studio tests (no network, no login).

Reads the prompt from stdin like `claude -p`, records argv/cwd/prompt to $FAKE_CLAUDE_LOG (JSON lines)
and prints canned stream-json:
  grill-me prompt / later chat turn  -> init, a Skill tool_use, text deltas, a question; writes brief.json
                                        on the turn whose text contains "ready"
  presentation-studio build prompt   -> Agent tool_use for each pipeline agent, copies $FAKE_BLUEPRINT
                                        to ./blueprint.json, builds nothing else
  editor "ask" prompt                -> sets speakerNotes of the scoped slide(s) to FAKE-SHORT ("NOOP": no write)
  theme prompt                       -> runs the real theme_tool to make ./themes/forest-lecture.json
  a prompt containing "sleep"        -> waits (to test stop)
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time

argv = sys.argv[1:]
if argv == ["--version"]:
    print("9.9.9 (Fake Claude Code)")
    sys.exit(0)
prompt = sys.stdin.read()
with open(os.environ.get("FAKE_CLAUDE_LOG", os.devnull), "a", encoding="utf-8") as f:
    f.write(json.dumps({"argv": argv, "cwd": os.getcwd(), "prompt": prompt}, ensure_ascii=False) + "\n")


def out(obj):
    print(json.dumps(obj, ensure_ascii=False), flush=True)


sid = argv[argv.index("--resume") + 1] if "--resume" in argv else "fake-session-1"
out({"type": "system", "subtype": "init", "session_id": sid, "tools": []})


def say(text):
    for i in range(0, len(text), 6):
        out({"type": "stream_event", "event": {"type": "content_block_delta", "index": 0,
                                                "delta": {"type": "text_delta", "text": text[i:i + 6]}}})
        time.sleep(0.01)
    out({"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}})


def tool(name, inp, parent=None):
    out({"type": "assistant", "parent_tool_use_id": parent,
         "message": {"content": [{"type": "tool_use", "id": "t%d" % time.time_ns(), "name": name, "input": inp}]}})


if "Edit ./blueprint.json" in prompt:                       # editor: "ask Claude"
    tool("Read", {"file_path": os.path.join(os.getcwd(), "blueprint.json")})
    with open("blueprint.json", encoding="utf-8") as f:
        bp = json.load(f)
    m = re.search(r'slide with id "([^"]+)"', prompt)
    for s in bp["slides"]:
        if m is None or s["id"] == m.group(1):
            s["speakerNotes"] = "FAKE-SHORT"
    if "NOOP" not in prompt:
        with open("blueprint.json", "w", encoding="utf-8") as f:
            json.dump(bp, f, ensure_ascii=False, indent=2)
        tool("Edit", {"file_path": os.path.join(os.getcwd(), "blueprint.json")})
    say("קיצרתי את הערות הדובר.")
elif "Create ONE new presentation theme" in prompt:         # editor: theme from a description
    tool_path = re.search(r"python3 (\S+theme_tool\.py) list", prompt).group(1)
    tool("Bash", {"command": "python3 theme_tool.py new forest-lecture"})
    subprocess.run([sys.executable, tool_path, "new", "forest-lecture", "--name=Forest Lecture", "--from=soft-editorial",
                    "--palette=accent=1F6F5C", "--dir=./themes"], check=True, capture_output=True)
    say("יצרתי את Forest Lecture.")
elif "sleep" in prompt:
    say("חושב…")
    time.sleep(30)
elif "presentation-studio:presentation-studio" in prompt:
    tool("Skill", {"skill": "presentation-studio:presentation-studio"})
    for a in ("presentation-engineer", "deck-designer", "deck-writer", "deck-animator"):
        tool("Agent", {"subagent_type": "presentation-studio:" + a, "description": a})
        tool("Read", {"file_path": "/x/inside-subagent.md"}, parent="sub")        # must not reach the UI
    shutil.copy(os.environ["FAKE_BLUEPRINT"], "blueprint.json")
    tool("Write", {"file_path": os.path.join(os.getcwd(), "blueprint.json")})
    tool("Bash", {"command": "python3 shared/render_html.py blueprint.json build/html"})
    say("בניתי את המצגת: 6 שקפים, HTML.")
else:
    if "grill-me" in prompt:
        tool("Skill", {"skill": "presentation-studio:grill-me"})
    if "I am ready" in prompt:
        with open("brief.json", "w", encoding="utf-8") as f:
            json.dump({"oneSentence": "Spaced practice beats cramming", "audience": {"profile": "L&D team"},
                       "ask": "Pilot four sessions", "objectives": {"know": ["forgetting curve"]}}, f)
        tool("Write", {"file_path": os.path.join(os.getcwd(), "brief.json")})
        say("התקציר מוכן. אפשר לבנות.")
    else:
        say("מה המשפט האחד שהקהל צריך לזכור?")
out({"type": "result", "subtype": "success", "is_error": False, "result": "ok", "session_id": sid,
     "total_cost_usd": 0.01})
