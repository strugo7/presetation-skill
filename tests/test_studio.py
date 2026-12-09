# -*- coding: utf-8 -*-
"""Presentation Studio server (shared/studio/server.py): reads and writes the blueprint safely
(validation, atomic write, one backup, conflict detection), re-renders the preview with the real
renderer, serves options/themes/fonts, refuses non-local or header-less mutating requests, and
the browser editor round-trips an edit into the preview."""
import json
import os
import shutil
import subprocess
import sys
import threading
import unittest
import urllib.error
import urllib.request
from unittest import mock

from tests.helpers import ROOT, SAMPLE, SHARED, TmpDirMixin, bl, load_json, node_playwright_available

sys.path.insert(0, os.path.join(SHARED, "studio"))
import server as studio  # noqa: E402


class StudioServer(TmpDirMixin, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.bp_path = os.path.join(self.tmp, "deck", "blueprint.json")
        os.makedirs(os.path.dirname(self.bp_path))
        shutil.copy(SAMPLE, self.bp_path)
        self.user_themes = os.path.join(self.tmp, "user-themes")
        self.patch = mock.patch.object(bl, "USER_THEME_DIR", self.user_themes)
        self.patch.start()
        self.deck = studio.Deck(self.bp_path, os.path.join(ROOT, "examples"), os.path.join(self.tmp, "preview"))
        self.srv = studio.make_server(self.deck, 0)
        self.base = "http://127.0.0.1:%d" % self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        self.deck.stop()
        self.patch.stop()
        super().tearDown()

    def call(self, method, path, body=None, headers=None):
        h = {"X-Studio": "1"}
        h.update(headers or {})
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            h["Content-Type"] = "application/json"
        req = urllib.request.Request(self.base + path, data=data, method=method, headers=h)
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                raw = r.read()
                return r.status, (json.loads(raw) if r.headers.get_content_type() == "application/json" else raw)
        except urllib.error.HTTPError as e:
            raw = e.read()
            e.close()
            try:
                return e.code, json.loads(raw)
            except ValueError:
                return e.code, raw

    def read_file(self, path):
        with open(path, encoding="utf-8") as f:
            return f.read()

    def preview_html(self):
        st = self.deck.wait_rendered(60)
        self.assertIsNone(st["error"])
        code, html = self.call("GET", st["previewUrl"])
        self.assertEqual(code, 200)
        return html.decode("utf-8")

    def test_get_deck_and_options(self):
        code, d = self.call("GET", "/api/deck")
        self.assertEqual(code, 200)
        self.assertEqual(d["blueprint"], load_json(SAMPLE))
        self.assertEqual(d["errors"], [])
        code, o = self.call("GET", "/api/options")
        self.assertEqual(code, 200)
        self.assertGreaterEqual(len(o["themes"]), 34)
        self.assertEqual(len(o["paletteKeys"]), 8)
        self.assertIn("statement", o["layouts"])
        self.assertTrue(any(s["id"] == "swiss" for s in o["systems"]))
        self.assertTrue(any(f["family"] == "Heebo" for f in o["families"]))
        code, css = self.call("GET", "/fonts.css")
        self.assertIn(b'font-family:"Heebo"', css)
        url = css.decode().split("url(")[1].split(")")[0]
        code, font = self.call("GET", url)
        self.assertEqual(code, 200)
        self.assertGreater(len(font), 1000)

    def test_edit_saves_backs_up_and_rerenders(self):
        _, d = self.call("GET", "/api/deck")
        bp = d["blueprint"]
        bp["slides"][1]["actionTitle"] = "Edited in the studio"
        bp["slides"][1]["speakerNotes"] = "New notes from the studio"
        code, r = self.call("PUT", "/api/deck", {"blueprint": bp, "baseVersion": d["version"]})
        self.assertEqual(code, 200, r)
        saved = load_json(self.bp_path)
        self.assertEqual(saved["slides"][1]["actionTitle"], "Edited in the studio")
        self.assertEqual(load_json(self.bp_path[:-5] + ".bak.json"), load_json(SAMPLE))   # original kept once
        self.assertEqual(r["version"], studio.file_version(self.bp_path))
        html = self.preview_html()
        self.assertIn("Edited in the studio", html)
        self.assertIn("New notes from the studio", html)
        self.assertIn('<aside class="notes"', html)
        self.assertEqual(self.deck.preview_state()["previewVersion"], r["version"])
        # a second save does not overwrite the backup
        bp["slides"][1]["actionTitle"] = "Second edit"
        self.call("PUT", "/api/deck", {"blueprint": bp, "baseVersion": r["version"]})
        self.assertEqual(load_json(self.bp_path[:-5] + ".bak.json"), load_json(SAMPLE))

    def test_invalid_edit_is_refused_and_file_unchanged(self):
        before = self.read_file(self.bp_path)
        _, d = self.call("GET", "/api/deck")
        bp = d["blueprint"]
        bp["slides"][1]["id"] = bp["slides"][0]["id"]          # duplicate id
        code, r = self.call("PUT", "/api/deck", {"blueprint": bp, "baseVersion": d["version"]})
        self.assertEqual(code, 422)
        self.assertTrue(r["errors"])
        code, r = self.call("PUT", "/api/deck", {"blueprint": [1, 2], "baseVersion": d["version"]})
        self.assertEqual(code, 400)
        self.assertEqual(self.read_file(self.bp_path), before)

    def test_stale_version_conflicts(self):
        _, d = self.call("GET", "/api/deck")
        other = load_json(self.bp_path)
        other["meta"]["title"] = "Changed by Claude"
        with open(self.bp_path, "w", encoding="utf-8") as f:
            json.dump(other, f)
        bp = d["blueprint"]
        bp["slides"][0]["actionTitle"] = "Mine"
        code, r = self.call("PUT", "/api/deck", {"blueprint": bp, "baseVersion": d["version"]})
        self.assertEqual(code, 409)
        self.assertEqual(r["blueprint"]["meta"]["title"], "Changed by Claude")
        self.assertEqual(load_json(self.bp_path)["meta"]["title"], "Changed by Claude")

    def test_theme_pick_applies_in_preview(self):
        _, d = self.call("GET", "/api/deck")
        bp = d["blueprint"]
        bp["design"] = {"theme": "soft-editorial"}
        code, r = self.call("PUT", "/api/deck", {"blueprint": bp, "baseVersion": d["version"]})
        self.assertEqual(code, 200, r)
        th = bl.find_theme("soft-editorial")
        html = self.preview_html()
        self.assertIn("--accent:#" + th["palette"]["accent"].upper(), html.upper().replace("--ACCENT", "--accent"))

    def test_save_user_theme(self):
        th = {"id": "studio-test", "name": "Studio test", "scheme": "light",
              "palette": dict(bl.DEFAULT_PALETTE), "fonts": {"display": "Heebo", "body": "Heebo", "mono": "JetBrains Mono"},
              "background": "solid", "origin": "shipped", "swatches": ["x"]}
        code, r = self.call("POST", "/api/themes", {"theme": th})
        self.assertEqual(code, 200, r)
        path = os.path.join(self.user_themes, "studio-test.json")
        saved = load_json(path)
        self.assertNotIn("origin", saved)
        self.assertNotIn("swatches", saved)
        _, o = self.call("GET", "/api/options")
        self.assertTrue(any(t["id"] == "studio-test" and t["origin"] == "user" for t in o["themes"]))
        code, _ = self.call("POST", "/api/themes", {"theme": th})                     # no silent overwrite
        self.assertEqual(code, 409)
        code, _ = self.call("POST", "/api/themes", {"theme": dict(th, id="deck-only"), "scope": "deck"})
        self.assertEqual(code, 200)
        self.assertTrue(os.path.exists(os.path.join(self.tmp, "deck", "themes", "deck-only.json")))
        bad = dict(th, id="Bad Id!", palette={"bg": "zzz"})
        code, r = self.call("POST", "/api/themes", {"theme": bad})
        self.assertEqual(code, 422)
        self.assertTrue(r["errors"])

    def test_guards(self):
        _, d = self.call("GET", "/api/deck")
        req = urllib.request.Request(self.base + "/api/deck", method="PUT",
                                     data=json.dumps({"blueprint": d["blueprint"]}).encode(),
                                     headers={"Content-Type": "application/json"})   # no X-Studio header
        with self.assertRaises(urllib.error.HTTPError) as cm:
            urllib.request.urlopen(req, timeout=10)
        self.assertEqual(cm.exception.code, 403)
        cm.exception.close()
        code, _ = self.call("GET", "/api/deck", headers={"Host": "evil.example:80"})  # DNS rebinding
        self.assertEqual(code, 403)
        code, _ = self.call("GET", "/static/../server.py")
        self.assertEqual(code, 404)
        code, _ = self.call("GET", "/preview/%2e%2e/%2e%2e/etc/passwd")
        self.assertEqual(code, 404)
        code, html = self.call("GET", "/")
        self.assertIn(b"Presentation Studio", html)

    @unittest.skipUnless(node_playwright_available(), "node + playwright not installed")
    def test_editor_in_browser(self):
        p = subprocess.run(["node", os.path.join(ROOT, "tests", "js", "studio_check.js"), self.base + "/#/p/deck/edit"],
                           capture_output=True, text=True, timeout=180)
        r = json.loads(p.stdout.strip().splitlines()[-1])
        self.assertEqual(r["errors"], [])
        self.assertEqual(r["thumbs"], len(load_json(SAMPLE)["slides"]))
        self.assertTrue(r["previewHasTitle"])
        self.assertEqual(r["previewIdx"], 1)                      # preview stays on the edited slide
        self.assertEqual(r["notesStrip"], "STUDIO-EDIT notes")
        self.assertGreaterEqual(r["themes"], 34)
        self.assertLess(r["darkThemes"], r["themes"])
        self.assertEqual(r["picked"], "true")
        self.assertEqual(r["unpicked"], "false")
        saved = load_json(self.bp_path)
        self.assertEqual(saved["slides"][1]["actionTitle"], "STUDIO-EDIT title")
        self.assertEqual(saved["slides"][1]["speakerNotes"], "STUDIO-EDIT notes")
        self.assertNotIn("theme", saved.get("design", {}))         # undo was saved too


if __name__ == "__main__":
    unittest.main()
