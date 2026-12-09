# -*- coding: utf-8 -*-
"""Presentation Studio, phase 2: workspace projects, uploads, and the Claude runner (agent.py) —
driven with a fake `claude` (tests/fake_claude.py) so no login or network is needed. Checks the CLI
is called the way the plan says (headless, stream-json, plugin skills, no AskUserQuestion, prompt on
stdin, cwd = project), that events stream over SSE, the session resumes, runs are exclusive and
stoppable, and a build hands the new blueprint to the editor."""
import json
import os
import shutil
import stat
import subprocess
import sys
import threading
import time
import unittest
import urllib.error
import urllib.request
from unittest import mock

from tests.helpers import (ROOT, SAMPLE, SHARED, TmpDirMixin, chrome_available, load_json,
                           node_playwright_available)

sys.path.insert(0, os.path.join(SHARED, "studio"))
import agent  # noqa: E402
import projects  # noqa: E402
import server as studio  # noqa: E402

FAKE = os.path.join(ROOT, "tests", "fake_claude.py")


class StudioProjects(TmpDirMixin, unittest.TestCase):
    def setUp(self):
        super().setUp()
        bindir = os.path.join(self.tmp, "bin")
        os.makedirs(bindir)
        self.claude = os.path.join(bindir, "claude")
        with open(self.claude, "w") as f:
            f.write("#!/bin/sh\nexec %s %s \"$@\"\n" % (sys.executable, FAKE))
        os.chmod(self.claude, os.stat(self.claude).st_mode | stat.S_IEXEC)
        self.log = os.path.join(self.tmp, "claude.log")
        self.env = mock.patch.dict(os.environ, {"STUDIO_CLAUDE": self.claude, "FAKE_CLAUDE_LOG": self.log,
                                                "FAKE_BLUEPRINT": SAMPLE})
        self.env.start()
        agent._status.clear()
        self.ws = projects.Workspace(os.path.join(self.tmp, "ws"))
        self.studio = studio.Studio(self.ws, os.path.join(self.tmp, "preview"))
        self.srv = studio.make_server(self.studio, 0)
        self.base = "http://127.0.0.1:%d" % self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def tearDown(self):
        self.studio.closing = True
        for r in self.studio.runners.values():
            r.stop()
        self.srv.shutdown()
        self.srv.server_close()
        self.studio.close()
        self.env.stop()
        agent._status.clear()
        super().tearDown()

    # ---- helpers ------------------------------------------------------------------------------
    def call(self, method, path, body=None, raw=None, headers=None):
        h = {"X-Studio": "1"}
        h.update(headers or {})
        data = raw
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            h["Content-Type"] = "application/json"
        req = urllib.request.Request(self.base + path, data=data, method=method, headers=h)
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status, json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            raw = e.read()
            e.close()
            return e.code, json.loads(raw or b"{}")

    def events_until(self, pid, since=0, stop_type="done", timeout=30):
        """Read the SSE stream until an event of stop_type arrives."""
        req = urllib.request.Request(self.base + "/api/projects/%s/events?since=%d" % (pid, since))
        evs = []
        with urllib.request.urlopen(req, timeout=timeout) as r:
            self.assertTrue(r.headers["Content-Type"].startswith("text/event-stream"))
            for line in r:
                line = line.decode("utf-8").rstrip("\n")
                if line.startswith("data: "):
                    ev = json.loads(line[6:])
                    evs.append(ev)
                    if ev["type"] == stop_type:
                        break
        return evs

    def calls(self):
        with open(self.log, encoding="utf-8") as f:
            return [json.loads(x) for x in f]

    def create(self, **kw):
        body = dict({"title": "Spaced practice", "topic": "למידה מרווחת", "audience": "team", "duration": "10",
                     "formats": ["html"], "language": "he"}, **kw)
        code, p = self.call("POST", "/api/projects", body)
        self.assertEqual(code, 201, p)
        return p

    # ---- tests --------------------------------------------------------------------------------
    def test_create_and_list(self):
        p = self.create()
        self.assertEqual(p["id"], "spaced-practice")
        d = os.path.join(self.ws.root, p["id"])
        self.assertTrue(os.path.isdir(os.path.join(d, "sources")))
        self.assertEqual(load_json(os.path.join(d, ".studio", "project.json"))["topic"], "למידה מרווחת")
        self.assertEqual(self.create()["id"], "spaced-practice-2")
        self.assertTrue(self.create(title="שיעור בעברית")["id"].startswith("deck-"))      # no ASCII: dated id
        code, lst = self.call("GET", "/api/projects")
        self.assertEqual(len(lst["projects"]), 3)
        code, upd = self.call("PATCH", "/api/projects/" + p["id"], {"topic": "חדש", "sessionId": "hack"})
        self.assertEqual(upd["topic"], "חדש")
        self.assertNotIn("sessionId", upd)                                    # only meta fields are writable
        self.assertEqual(self.call("GET", "/api/projects/nope")[0], 404)
        self.assertEqual(self.call("GET", "/api/projects/..%2f..%2fetc")[0], 404)

    def test_uploads(self):
        pid = self.create()["id"]
        up = lambda name, data: self.call("POST", "/api/projects/%s/sources" % pid, raw=data,
                                          headers={"X-Filename": urllib.request.quote(name)})
        code, r = up("../../evil.txt", b"hello")
        self.assertEqual(code, 201, r)
        self.assertEqual(r["saved"]["name"], "evil.txt")
        self.assertEqual(up("evil.txt", b"again")[1]["saved"]["name"], "evil (2).txt")
        self.assertEqual(up("סיכום.md", "שלום".encode())[1]["saved"]["name"], "סיכום.md")
        src = os.path.join(self.ws.root, pid, "sources")
        self.assertEqual(sorted(os.listdir(src)), ["evil (2).txt", "evil.txt", "סיכום.md"])
        with mock.patch.object(projects, "MAX_UPLOAD", 10):
            code, r = up("big.bin", b"x" * 11)
        self.assertEqual(code, 413)
        code, r = self.call("DELETE", "/api/projects/%s/sources/%s" % (pid, urllib.request.quote("evil.txt")))
        self.assertEqual(code, 200)
        self.assertEqual([s["name"] for s in r["sources"]], ["evil (2).txt", "סיכום.md"])
        self.assertEqual(self.call("DELETE", "/api/projects/%s/sources/..%%2fx" % pid)[0], 404)

    def test_chat_runs_grill_me_headless_and_resumes(self):
        pid = self.create()["id"]
        self.call("POST", "/api/projects/%s/sources" % pid, raw=b"notes", headers={"X-Filename": "notes.txt"})
        code, r = self.call("POST", "/api/projects/%s/chat" % pid, {"text": "הרצאה על למידה מרווחת"})
        self.assertEqual(code, 202, r)
        evs = self.events_until(pid)
        types = [e["type"] for e in evs]
        for t in ("start", "user", "session", "tool", "delta", "text", "done"):
            self.assertIn(t, types)
        self.assertEqual([e["seq"] for e in evs], sorted(e["seq"] for e in evs))
        self.assertEqual(next(e for e in evs if e["type"] == "tool")["stage"], "brief")
        self.assertEqual(next(e for e in evs if e["type"] == "text")["text"], "מה המשפט האחד שהקהל צריך לזכור?")
        self.assertTrue(evs[-1]["ok"])
        c = self.calls()[0]
        self.assertEqual(os.path.realpath(c["cwd"]), os.path.realpath(os.path.join(self.ws.root, pid)))
        a = c["argv"]
        self.assertEqual(a[0], "-p")
        self.assertIn("stream-json", a)
        self.assertIn("--include-partial-messages", a)
        self.assertEqual(a[a.index("--permission-mode") + 1], "acceptEdits")
        self.assertEqual(a[a.index("--disallowedTools") + 1], "AskUserQuestion")
        self.assertIn("Bash(python3:*)", a)
        self.assertEqual(a[a.index("--plugin-dir") + 1], ROOT)
        self.assertNotIn("--resume", a)
        self.assertIn("presentation-studio:grill-me", c["prompt"])
        self.assertIn("notes.txt", c["prompt"])
        self.assertIn("הרצאה על למידה מרווחת", c["prompt"])
        self.assertNotIn("הרצאה", " ".join(a))                                  # prompt on stdin only
        self.assertEqual(load_json(os.path.join(self.ws.root, pid, ".studio", "project.json"))["sessionId"], "fake-session-1")
        # second turn resumes the session; text that looks like a flag stays text
        last = evs[-1]["seq"]
        code, _ = self.call("POST", "/api/projects/%s/chat" % pid, {"text": "--dangerously-skip-permissions I am ready"})
        self.assertEqual(code, 202)
        evs = self.events_until(pid, since=last)
        c = self.calls()[1]
        self.assertEqual(c["argv"][c["argv"].index("--resume") + 1], "fake-session-1")
        self.assertNotIn("--dangerously-skip-permissions", c["argv"])
        self.assertEqual(c["prompt"], "--dangerously-skip-permissions I am ready")
        self.assertTrue(any(e["type"] == "tool" and e.get("stageDone") == "brief" for e in evs))
        code, p = self.call("GET", "/api/projects/" + pid)
        self.assertTrue(p["status"]["hasBrief"])
        self.assertEqual(p["status"]["brief"]["ask"], "Pilot four sessions")
        code, chat = self.call("GET", "/api/projects/%s/chat" % pid)
        self.assertEqual([m["role"] for m in chat["messages"]], ["user", "assistant", "user", "assistant"])

    def test_busy_and_stop(self):
        pid = self.create()["id"]
        self.assertEqual(self.call("POST", "/api/projects/%s/chat" % pid, {"text": "sleep please"})[0], 202)
        code, r = self.call("POST", "/api/projects/%s/chat" % pid, {"text": "again"})
        self.assertEqual(code, 409)
        self.assertEqual(self.call("POST", "/api/projects/%s/build" % pid, {})[0], 409)
        time.sleep(0.5)
        t0 = time.time()
        self.assertTrue(self.call("POST", "/api/projects/%s/stop" % pid, {})[1]["stopped"])
        evs = self.events_until(pid)
        self.assertTrue(evs[-1].get("stopped"))
        self.assertLess(time.time() - t0, 10)
        self.assertFalse(self.call("GET", "/api/projects/" + pid)[1]["agent"]["running"])

    def test_build_hands_blueprint_to_editor(self):
        pid = self.create(formats=["html", "pptx"])["id"]
        self.assertEqual(self.call("GET", "/api/projects/%s/deck" % pid)[0], 404)
        code, r = self.call("POST", "/api/projects/%s/build" % pid, {"formats": ["html", "pdf", "exe"]})
        self.assertEqual(code, 202, r)
        evs = self.events_until(pid, stop_type="ready")
        stages = [e["stage"] for e in evs if e["type"] == "tool" and e.get("stage")]
        self.assertEqual(stages, ["structure", "design", "design", "motion", "build"])
        self.assertFalse(any("inside-subagent" in (e.get("label") or "") for e in evs))
        self.assertEqual(evs[-1]["editUrl"], "#/p/%s/edit" % pid)
        prompt = self.calls()[0]["prompt"]
        self.assertIn("presentation-studio:presentation-studio", prompt)
        self.assertIn("html, pdf", prompt)
        self.assertIn("missing", prompt)                                         # no brief.json yet
        code, d = self.call("GET", "/api/projects/%s/deck" % pid)
        self.assertEqual(code, 200)
        self.assertEqual(d["blueprint"], load_json(SAMPLE))
        st = self.studio.decks[pid].wait_rendered(60)
        self.assertTrue(st["previewUrl"].startswith("/preview/%s/" % pid))
        req = urllib.request.urlopen(self.base + st["previewUrl"], timeout=10)
        self.assertIn(b"Spaced practice", req.read())
        req.close()
        # the editor saves into the project's own blueprint
        bp = d["blueprint"]
        bp["slides"][0]["speakerNotes"] = "from the editor"
        code, _ = self.call("PUT", "/api/projects/%s/deck" % pid, {"blueprint": bp, "baseVersion": d["version"]})
        self.assertEqual(code, 200)
        self.assertEqual(load_json(os.path.join(self.ws.root, pid, "blueprint.json"))["slides"][0]["speakerNotes"],
                         "from the editor")

    def test_without_claude(self):
        with mock.patch.dict(os.environ, {"STUDIO_CLAUDE": "", "PATH": os.path.join(self.tmp, "empty")}):
            agent._status.clear()
            code, a = self.call("GET", "/api/agent")
            self.assertFalse(a["available"])
            self.assertIn("Claude Code", a["hint"])
            pid = self.create()["id"]
            code, r = self.call("POST", "/api/projects/%s/chat" % pid, {"text": "hi"})
            self.assertEqual(code, 503)
            self.assertTrue(r["hint"])
        agent._status.clear()

    def test_plugin_dir_override(self):
        with mock.patch.dict(os.environ, {"STUDIO_PLUGIN_DIR": ""}):
            self.assertIsNone(agent.plugin_dir())
        self.assertEqual(agent.plugin_dir(), ROOT)

    # ---- phase 3: Claude in the editor, exports ---------------------------------------------
    def deck_project(self):
        pid = self.create()["id"]
        shutil.copy(SAMPLE, os.path.join(self.ws.root, pid, "blueprint.json"))
        self.ws.get(pid).update(sessionId="planning-session")
        return pid

    def test_ask_claude_edits_one_slide(self):
        pid = self.deck_project()
        code, r = self.call("POST", "/api/projects/%s/ask" % pid, {"text": "shorten the notes", "slideId": "problem"})
        self.assertEqual(code, 202, r)
        evs = self.events_until(pid, stop_type="changed")
        self.assertTrue(evs[-1]["changed"])
        bp = load_json(os.path.join(self.ws.root, pid, "blueprint.json"))
        notes = {s["id"]: s.get("speakerNotes") for s in bp["slides"]}
        self.assertEqual(notes["problem"], "FAKE-SHORT")
        self.assertEqual(sum(n == "FAKE-SHORT" for n in notes.values()), 1)
        c = self.calls()[-1]
        self.assertNotIn("--resume", c["argv"])                        # editor runs don't touch the planning chat
        self.assertIn('slide with id "problem"', c["prompt"])
        self.assertIn("presentation-studio:deck-writer", c["prompt"])
        self.assertIn("validate_blueprint.py", c["prompt"])
        self.assertEqual(self.ws.get(pid).meta()["sessionId"], "planning-session")
        self.assertEqual(self.call("GET", "/api/projects/%s/chat" % pid)[1]["messages"], [])
        code, d = self.call("GET", "/api/projects/%s/deck" % pid)              # the editor sees the change
        self.assertEqual(d["blueprint"]["slides"][1]["speakerNotes"], "FAKE-SHORT")
        last = evs[-1]["seq"]
        self.call("POST", "/api/projects/%s/ask" % pid, {"text": "NOOP"})
        self.assertFalse(self.events_until(pid, since=last, stop_type="changed")[-1]["changed"])
        self.assertEqual(self.call("POST", "/api/projects/%s/ask" % pid, {"text": "x", "slideId": "nope"})[0], 404)
        self.assertEqual(self.call("POST", "/api/projects/%s/ask" % pid, {"text": " "})[0], 400)
        self.assertEqual(self.call("POST", "/api/projects/%s/ask" % self.create()["id"], {"text": "x"})[0], 404)

    def test_new_theme_from_description(self):
        pid = self.deck_project()
        code, r = self.call("POST", "/api/projects/%s/new-theme" % pid, {"text": "warm academic, forest green"})
        self.assertEqual(code, 202, r)
        evs = self.events_until(pid, stop_type="theme")
        self.assertEqual(evs[-1]["ids"], ["forest-lecture"])
        self.assertIn("theme_tool.py", self.calls()[-1]["prompt"])
        self.assertTrue(os.path.isfile(os.path.join(self.ws.root, pid, "themes", "forest-lecture.json")))
        _, o = self.call("GET", "/api/projects/%s/options" % pid)
        self.assertTrue(any(t["id"] == "forest-lecture" for t in o["themes"]))

    def test_export(self):
        pid = self.deck_project()
        self.assertEqual(self.call("POST", "/api/projects/%s/export" % pid, {"format": "exe"})[0], 400)
        self.assertEqual(self.call("POST", "/api/projects/%s/export" % self.create()["id"], {"format": "pptx"})[0], 404)
        fmts = ["html"]
        try:
            import pptx  # noqa: F401
            fmts.append("pptx")
        except ImportError:
            pass
        if chrome_available():
            fmts.append("pdf")
        for fmt in fmts:
            code, r = self.call("POST", "/api/projects/%s/export" % pid, {"format": fmt})
            self.assertEqual(code, 200, (fmt, r))
            self.assertTrue(os.path.isfile(os.path.join(self.ws.root, pid, "build", r["name"])), fmt)
            with urllib.request.urlopen(self.base + r["url"], timeout=30) as resp:
                self.assertIn("attachment", resp.headers["Content-Disposition"])
                self.assertEqual(len(resp.read()), r["size"])
        self.assertEqual(self.call("GET", "/api/projects/%s/download/..%%2fblueprint.json" % pid)[0], 404)

    @unittest.skipUnless(node_playwright_available(), "node + playwright not installed")
    def test_editor_claude_and_export_in_browser(self):
        pid = self.deck_project()
        p = subprocess.run(["node", os.path.join(ROOT, "tests", "js", "studio_editor_ai_check.js"),
                            self.base + "/#/p/%s/edit" % pid], capture_output=True, text=True, timeout=240)
        r = json.loads(p.stdout.strip().splitlines()[-1])
        self.assertEqual(r["errors"], [])
        self.assertEqual(r["notesAfterAsk"], "FAKE-SHORT")
        self.assertTrue(r["previewHasChange"])
        self.assertNotEqual(r["notesAfterUndo"], "FAKE-SHORT")
        self.assertTrue(r["pickedTheme"].startswith("Forest Lecture"))
        self.assertTrue(r["download"].endswith("-html.zip"))
        self.assertEqual(load_json(os.path.join(self.ws.root, pid, "blueprint.json"))["design"].get("theme"), "forest-lecture")

    @unittest.skipUnless(node_playwright_available(), "node + playwright not installed")
    def test_start_screen_in_browser(self):
        up = os.path.join(self.tmp, "notes.txt")
        with open(up, "w", encoding="utf-8") as f:
            f.write("spaced practice notes")
        p = subprocess.run(["node", os.path.join(ROOT, "tests", "js", "studio_start_check.js"), self.base + "/", up],
                           capture_output=True, text=True, timeout=240)
        r = json.loads(p.stdout.strip().splitlines()[-1])
        self.assertEqual(r["errors"], [])
        self.assertTrue(r["agentOn"])
        self.assertEqual(r["files"], ["notes.txt"])
        self.assertEqual(r["firstReply"], "מה המשפט האחד שהקהל צריך לזכור?")
        self.assertTrue(r["brief"])
        self.assertTrue(r["reloadedChat"] >= 4)
        self.assertGreaterEqual(r["pipelineDone"], 3)
        self.assertEqual(r["editorThumbs"], 6)
        self.assertTrue(r["homeHasProject"])
        proj = self.ws.list()[0]
        self.assertEqual(load_json(os.path.join(proj["dir"], ".studio", "project.json"))["audience"], "students")


if __name__ == "__main__":
    unittest.main()
