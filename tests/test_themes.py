# -*- coding: utf-8 -*-
"""Themes (design.theme): the shipped catalog is valid, a theme fills palette/fonts/background/tokens
under explicit design fields, Hebrew decks get Hebrew-capable fonts, user themes are found and can be
created with theme_tool, and the renderers and theme previews pick themes up."""
import json
import os
import re
import unittest
from unittest import mock

from tests.helpers import SAMPLE, SHARED, TmpDirMixin, bl, load_json, run_script, write_tmp_blueprint


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def bp_with(design, language="en"):
    return {"meta": {"title": "T", "language": language},
            "design": design,
            "slides": [{"id": "c", "role": "cover", "actionTitle": "Hello"},
                       {"id": "k", "role": "concept", "actionTitle": "Idea", "bullets": [{"text": "one"}]}]}


class Catalog(unittest.TestCase):
    def test_shipped_themes_are_valid(self):
        themes = bl.list_themes()
        shipped = [t for t in themes.values() if t["origin"] == "shipped"]
        self.assertGreaterEqual(len(shipped), 34)
        for th in shipped:
            errors, warnings = bl.theme_errors(th)
            self.assertEqual(errors, [], th["id"])
            self.assertFalse([w for w in warnings if "contrast" in w], th["id"])
            for role in ("display", "body", "mono"):
                self.assertTrue(bl.font_family(th["fonts"][role]), (th["id"], th["fonts"][role]))
            for role in ("display", "body"):
                self.assertTrue(bl.font_family(th["fontsHe"][role])["hebrew"], (th["id"], th["fontsHe"][role]))

    def test_every_catalog_font_has_files(self):
        for fam in bl.font_catalog()["families"]:
            self.assertTrue(bl.font_files(fam["family"]), fam["id"])

    def test_attribution_is_shipped(self):
        notice = read(os.path.join(SHARED, "themes", "NOTICE.md"))
        self.assertIn("MIT License", notice)
        self.assertIn("beautiful-html-templates", notice)


class Apply(unittest.TestCase):
    def test_theme_fills_design(self):
        th = bl.find_theme("vellum")
        d = bl.normalise(bp_with({"theme": "vellum"}))["design"]
        self.assertEqual(d["palette"]["accent"], th["palette"]["accent"])
        self.assertEqual(bl.resolve_fonts(d)["display"], th["fonts"]["display"])
        self.assertEqual(d["background"], th["background"])
        self.assertEqual(bl.resolve_system(d)[1]["radius"], th["tokens"]["radius"])

    def test_explicit_fields_win(self):
        d = bl.normalise(bp_with({"theme": "vellum", "palette": {"accent": "123456"},
                                  "fonts": {"display": "Inter"}, "background": "dots",
                                  "tokens": {"radius": 3}}))["design"]
        self.assertEqual(bl.palette(d)["accent"], "123456")
        self.assertEqual(bl.palette(d)["bg"], bl.find_theme("vellum")["palette"]["bg"])
        self.assertEqual(bl.resolve_fonts(d)["display"], "Inter")
        self.assertEqual(d["background"], "dots")
        self.assertEqual(bl.resolve_system(d)[1]["radius"], 3)

    def test_explicit_pairing_beats_theme_fonts(self):
        d = bl.normalise(bp_with({"theme": "vellum", "fontPairing": "friendly"}))["design"]
        self.assertEqual(bl.resolve_fonts(d)["display"], "Rubik")

    def test_hebrew_deck_uses_hebrew_fonts(self):
        d = bl.normalise(bp_with({"theme": "neo-grid-bold"}, "he"))["design"]
        self.assertEqual(bl.resolve_fonts(d)["display"], bl.find_theme("neo-grid-bold")["fontsHe"]["display"])

    def test_unknown_theme_warns_and_falls_back(self):
        bp = bl.normalise(bp_with({"theme": "no-such-theme"}))
        self.assertEqual(bl.palette(bp["design"]), bl.DEFAULT_PALETTE)
        self.assertTrue(any("no-such-theme" in w for w in bl.validate(bp)[1]))


class UserThemes(TmpDirMixin, unittest.TestCase):
    def test_create_find_and_use(self):
        d = os.path.join(self.tmp, "themes")
        out = run_script(os.path.join("themes", "theme_tool.py"), "new", "campus-green", "--name=Campus Green",
                         "--from=soft-editorial", "--palette=accent=1F6F5C,dark=17322B", "--dir=" + d)
        self.assertIn("saved", out)
        th = load_json(os.path.join(d, "campus-green.json"))
        self.assertEqual(th["palette"]["accent"], "1F6F5C")
        self.assertEqual(th["fonts"], bl.find_theme("soft-editorial")["fonts"])
        self.assertEqual(th["derivedFrom"], "soft-editorial")
        # a theme in <deck>/themes is found when the deck is loaded from that folder
        path = write_tmp_blueprint(bp_with({"theme": "campus-green"}), self.tmp)
        self.assertEqual(bl.palette(bl.load(path)["design"])["accent"], "1F6F5C")
        # ... and through $PRESENTATION_THEMES from anywhere
        with mock.patch.dict(os.environ, {"PRESENTATION_THEMES": d}):
            self.assertIn("campus-green", bl.list_themes())

    def test_check_rejects_bad_theme(self):
        bad = os.path.join(self.tmp, "bad.json")
        with open(bad, "w") as f:
            json.dump({"id": "Bad Id", "palette": {"bg": "zzz"}}, f)
        errors, _ = bl.theme_errors(load_json(bad))
        self.assertTrue(any(e.startswith("id:") for e in errors))
        self.assertTrue(any(e.startswith("palette.bg") for e in errors))


class Render(TmpDirMixin, unittest.TestCase):
    def test_html_uses_theme_palette_and_fonts(self):
        bp = load_json(SAMPLE)
        bp["design"] = {"theme": "soft-editorial"}
        path = write_tmp_blueprint(bp, self.tmp)
        out = os.path.join(self.tmp, "out")
        run_script("render_html.py", path, out, os.path.dirname(SAMPLE))
        doc = read(os.path.join(out, "index.html"))
        th = bl.find_theme("soft-editorial")
        self.assertIn("--accent:#" + th["palette"]["accent"], doc)
        self.assertRegex(doc, re.escape('font-family:"%s"' % th["fonts"]["display"]))

    def test_theme_gallery_preview(self):
        out = os.path.join(self.tmp, "gallery")
        run_script("preview_directions.py", SAMPLE, out, "--themes=soft-editorial,vellum,coral")
        page = read(os.path.join(out, "index.html"))
        self.assertIn("Soft Editorial", page)
        for t in ("soft-editorial", "vellum", "coral"):
            self.assertTrue(os.path.isdir(os.path.join(out, t)))


if __name__ == "__main__":
    unittest.main()
