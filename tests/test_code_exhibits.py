# -*- coding: utf-8 -*-
"""Code on slides: snippets come from a tested project, must parse, and the playground must answer like the real server."""
import json
import os
import re
import shutil
import subprocess
import unittest
import zipfile

from tests.helpers import EXAMPLES, ROOT, TmpDirMixin, bl, load_json, run_script, write_tmp_blueprint

import codeblock as CB  # noqa: E402
import playground as PG  # noqa: E402

DECK_DIR = os.path.join(EXAMPLES, "server-crud")
DECK = os.path.join(DECK_DIR, "server-crud-he.blueprint.json")
PROJECT = os.path.join(DECK_DIR, "code")
HAS_NODE = bool(shutil.which("node"))
HAS_MODULES = os.path.isdir(os.path.join(PROJECT, "node_modules", "express"))


class Highlight(unittest.TestCase):
    def test_tokens_cover_the_text(self):
        src = "const [rows] = await db.execute('SELECT * FROM products WHERE id = ?', [id]);"
        lines = CB.highlight(src, "js")
        self.assertEqual("".join(t for _, t in lines[0]), src)
        kinds = dict((t, k) for k, t in lines[0])
        self.assertEqual(kinds["const"], "kw")
        self.assertEqual(kinds["execute"], "fn")
        self.assertEqual(kinds["?"], "ph")          # SQL inside a JS string is highlighted too

    def test_load_by_line_range_keeps_file_numbers(self):
        code, lang, title, first = CB.load({"src": "code/models/products.js", "lines": "19-22"}, DECK_DIR)
        self.assertEqual((lang, first), ("js", 19))
        self.assertTrue(code.startswith("static async getById"))
        with self.assertRaises(ValueError):
            CB.load({"src": "code/models/products.js", "lines": "50-99"}, DECK_DIR)


@unittest.skipUnless(HAS_NODE, "node not installed")
class SyntaxCheck(unittest.TestCase):
    def test_fragments_parse_in_the_right_wrapper(self):
        for data in ({"src": "code/models/products.js", "lines": "19-22"},       # class body
                     {"src": "code/controllers/products.js", "lines": "15-27"},  # module statement
                     {"src": "rooms/controllers/rooms.js", "lines": "3-19"},
                     {"code": "const id = Number(req.params.id);", "lang": "js"}):
            code, lang, _, _ = CB.load(data, DECK_DIR)
            ok, msg = CB.check(code, lang)
            self.assertTrue(ok, (data, msg))

    def test_the_flipped_code_of_the_original_slides_is_caught(self):
        bad = [("static async getById(id)}\n  return 1;\n{", "js"),
               ("const app = express;()", "js"),
               ("CREATE TABLE products)\n  name VARCHAR(,LLUN TON (100\n;(", "sql"),
               ("PUT localhost:2/stcudorp/ipa/3000\n\n}\n\"name\": \"Mouse,\"\n{", "http"),
               ('{ "name": "Mouse", }', "json")]
        for code, lang in bad:
            ok, _ = CB.check(code, lang)
            self.assertFalse(ok, code)

    def test_a_line_range_that_cuts_a_function_is_an_error(self):
        errs = bl.code_errors({"src": "code/models/products.js", "lines": "18-21"}, DECK_DIR, "s1")
        self.assertTrue(any("does not parse" in e for e in errs), errs)

    def test_steps_and_explain_must_point_inside_the_code(self):
        errs = bl.code_errors({"src": "code/app.js", "steps": [{"lines": "40"}], "explain": {"nope()": "x"}}, DECK_DIR, "s1")
        self.assertEqual(len(errs), 2, errs)


class Deck(TmpDirMixin, unittest.TestCase):
    def test_deck_validates(self):
        errors, warnings = bl.validate(load_json(DECK), DECK_DIR)
        self.assertEqual(errors, [])

    def test_html_code_steps_become_clicks_and_engine_ships_only_with_a_playground(self):
        out = os.path.join(self.tmp, "html")
        run_script("render_html.py", DECK, out, DECK_DIR)
        h = open(os.path.join(out, "index.html"), encoding="utf-8").read()
        sec = re.search(r'<section [^>]*id="s-ctl-id" data-max="(\d+)"', h)
        self.assertEqual(sec.group(1), "6")                         # six walkthrough steps
        self.assertIn('dir="ltr"', h[h.index('id="s-ctl-id"'):][:4000])
        self.assertIn("AlaSQL", h)
        bp = load_json(DECK)
        bp["slides"] = [s for s in bp["slides"] if (s.get("exhibit") or {}).get("type") != "playground"]
        p = write_tmp_blueprint(bp, DECK_DIR, name=".tmp-noplay.blueprint.json")
        try:
            run_script("render_html.py", p, os.path.join(self.tmp, "h2"), DECK_DIR)
        finally:
            os.remove(p)
        self.assertNotIn("AlaSQL", open(os.path.join(self.tmp, "h2", "index.html"), encoding="utf-8").read())

    def test_pptx_code_is_ltr_and_notes_carry_the_steps(self):
        out = os.path.join(self.tmp, "d.pptx")
        run_script("render_pptx.py", DECK, out, DECK_DIR)
        z = zipfile.ZipFile(out)
        slides = sorted(n for n in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", n))
        code_xml = [z.read(n).decode() for n in slides if "getProductById" in z.read(n).decode()]
        self.assertTrue(code_xml)
        self.assertIn('rtl="0"', code_xml[0])
        notes = " ".join(z.read(n).decode() for n in z.namelist() if n.startswith("ppt/notesSlides/"))
        self.assertIn("[17-18]", notes)


@unittest.skipUnless(HAS_NODE and HAS_MODULES, "node + project node_modules needed (npm install in examples/server-crud/code)")
class RealProject(unittest.TestCase):
    def test_project_tests_pass(self):
        r = subprocess.run(["npm", "test"], cwd=PROJECT, capture_output=True, text=True, timeout=180)
        self.assertEqual(r.returncode, 0, r.stdout[-2000:])

    def test_playground_answers_like_express(self):
        for proj, spec in (("code", "products"), ("rooms", "rooms")):   # the lecturer's two projects
            r = subprocess.run(["node", os.path.join(ROOT, "tests", "playground_parity.js"), os.path.join(DECK_DIR, proj),
                                os.path.join(ROOT, "tests", "parity", spec + ".json")], capture_output=True, text=True, timeout=180)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr[-2000:])
            self.assertIn("parity ok", r.stdout)

    def test_no_credentials_in_the_projects(self):
        for proj in ("code", "rooms"):
            src = open(os.path.join(DECK_DIR, proj, "util", "database.js"), encoding="utf-8").read()
            self.assertRegex(src, r"password:\s*process\.env\.DB_PASSWORD")

    def test_injection_variant_leaks_and_safe_model_does_not(self):
        cfg = PG.config({"project": "code", "variants": [{"id": "u", "files": {"models/products.js": "variants/product-unsafe.js"}}]}, DECK_DIR)
        path = "/api/products?category=" + "x'%20OR%20'1'%3D'1"
        safe, unsafe = PG.run(cfg, [{"method": "GET", "path": path}, {"method": "GET", "path": path, "variant": "u"}])
        self.assertEqual(safe["body"], [])
        self.assertEqual(len(unsafe["body"]), 4)


class NoteDirection(unittest.TestCase):
    def test_note_keeps_the_dir_attribute_instead_of_inheriting_the_code_blocks_ltr(self):
        # the code block is ltr; a `direction:inherit` on the note beat dir="rtl" and scrambled Hebrew + English (Model, await)
        rule = re.search(r"\.cx-note\{[^}]*\}", CB.CSS).group(0)
        self.assertNotRegex(rule, r"direction\s*:\s*inherit")
        html, _ = CB.html({"src": "code/models/products.js", "lines": "19-22"}, DECK_DIR, rtl=True)
        self.assertRegex(html, r'class="cx-note[^"]*"[^>]*dir="rtl"')


if __name__ == "__main__":
    unittest.main()
