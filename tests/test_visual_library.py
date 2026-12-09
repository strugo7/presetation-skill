# -*- coding: utf-8 -*-
"""Fonts, backgrounds and the diagram library: one recipe, the same result in HTML and PPTX."""
import os
import re
import unittest
import zipfile

from tests.helpers import EXAMPLES, TmpDirMixin, bl, load_json, run_script, write_tmp_blueprint

import backgrounds as BGS  # noqa: E402  (shared/ is on sys.path via helpers)
import diagrams as DG  # noqa: E402

GALLERY = os.path.join(EXAMPLES, "gallery", "gallery-he.blueprint.json")
PAL = {"accent": "1F6F5C", "accent2": "D9822B", "dark": "17322B", "hair": "DDE3E8", "ink": "1A2230", "mute": "5B6675"}


class Fonts(unittest.TestCase):
    def test_pairings_resolve_to_bundled_files(self):
        cat = bl.font_catalog()
        for pid in cat["pairings"]:
            f = bl.resolve_fonts({"fontPairing": pid})
            self.assertEqual(f["pairing"], pid)
            for role in ("display", "body"):
                self.assertTrue(bl.font_files(f[role], ["latin"]), (pid, role, f[role]))

    def test_explicit_fonts_win_and_system_has_a_default(self):
        self.assertEqual(bl.resolve_fonts({"fontPairing": "playful", "fonts": {"display": "Suez One"}})["display"], "Suez One")
        self.assertEqual(bl.resolve_fonts({"system": "editorial"})["pairing"], "editorial")

    def test_every_family_has_its_licence(self):
        lib = os.path.join(os.path.dirname(bl.__file__), "fonts", "lib")
        for d in os.listdir(lib):
            self.assertTrue(os.path.exists(os.path.join(lib, d, "OFL.txt")), d)


class Backgrounds(unittest.TestCase):
    def spec(self, kind, dark=False):
        return BGS.resolve({"design": {}}, {"id": "s1", "background": {"kind": kind}}, dark, {"motif": "none"}, PAL, "FFFFFF")

    def test_every_kind_paints_css_and_png(self):
        for k in BGS.KINDS:
            for dark in (False, True):
                sp = self.spec(k, dark)
                css, extra = BGS.html_layer(sp)
                self.assertNotIn('"', css, k)   # lives inside style="..."
                self.assertEqual(bool(extra), k == "generative")
                self.assertGreater(len(BGS.png_bytes(sp)), 1000)

    def test_order_slide_then_deck_then_system(self):
        tok = {"motif": "grid", "bgLight": "dots"}
        r = lambda bp, sl: BGS.resolve(bp, sl, False, tok, PAL, "FFFFFF")["kind"]
        self.assertEqual(r({}, {"id": "a"}), "dots")
        self.assertEqual(r({"design": {"background": "paper"}}, {"id": "a"}), "paper")
        self.assertEqual(r({"design": {"background": "paper"}}, {"id": "a", "background": {"kind": "topo"}}), "topo")


class Diagrams(unittest.TestCase):
    def samples(self):
        for st in DG.STEP_STYLES:
            yield {"kind": "steps", "style": st, "items": ["a", {"title": "b", "text": "t"}, "c"]}
        for k in DG.KINDS:
            yield {"kind": k, "items": ["a", "b", "c", "d"], "center": "x", "left": {"items": ["l"]},
                   "right": {"items": ["r"]}, "above": ["u"], "below": ["d"]}

    def test_every_kind_has_build_groups_and_stays_on_canvas(self):
        for d in self.samples():
            for rtl in (False, True):
                lay = DG.layout(d, PAL, rtl)
                self.assertGreaterEqual(len([g for g in DG.groups(lay) if g]), 2, d)
                for p in lay.p:
                    xs = [x for x, _ in p["pts"]] if "pts" in p else [p["x"], p["x"] + p["w"]]
                    self.assertGreaterEqual(min(xs), -60, (d["kind"], p))
                    self.assertLessEqual(max(xs), lay.W + 60, (d["kind"], p))

    def test_rtl_mirrors_step_order(self):
        d = {"kind": "steps", "style": "arrows", "items": ["first", "second"]}
        x = lambda lay: next(p["x"] for p in lay.p if p["t"] == "text" and p["text"] == "first")
        self.assertLess(x(DG.layout(d, PAL, False)), x(DG.layout(d, PAL, True)))

    def test_classic_chain_unchanged(self):
        self.assertFalse(DG.handles({"kind": "chain", "steps": ["a"]}))
        self.assertTrue(DG.handles({"kind": "chain", "style": "chevrons"}))


class GalleryBuilds(TmpDirMixin, unittest.TestCase):
    def test_html_and_pptx_click_counts_match(self):
        bp = load_json(GALLERY)
        out = os.path.join(self.tmp, "h")
        run_script("render_html.py", GALLERY, out, os.path.dirname(GALLERY))
        html = open(os.path.join(out, "index.html"), encoding="utf-8").read()
        pp = os.path.join(self.tmp, "g.pptx")
        run_script("render_pptx.py", GALLERY, pp, os.path.dirname(GALLERY))
        z = zipfile.ZipFile(pp)
        ids = [s["id"] for s in bl.expand_slides(bp, "pptx")]
        for sid in ("chev", "cycle", "fun", "mx"):
            m = re.search(r'id="s-%s" data-max="(\d+)"' % sid, html)
            xml = z.read("ppt/slides/slide%d.xml" % (ids.index(sid) + 1)).decode()
            self.assertEqual(int(m.group(1)), xml.count('delay="indefinite"'), sid)
        self.assertIn('class="gen"', html)
        self.assertIn('class="dg-svg"', html)


if __name__ == "__main__":
    unittest.main()
