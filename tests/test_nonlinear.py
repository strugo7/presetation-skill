# -*- coding: utf-8 -*-
"""Non-linear decks: canvas layout, slide links, nested details, build steps, strike reframes, and the
PPTX equivalents (click-by-click entrances, push, links, last-viewed back)."""
import json
import os
import subprocess
import unittest
import zipfile

from tests.helpers import (EXAMPLES, ROOT, TmpDirMixin, bl, load_json, node_playwright_available, run_script,
                           write_tmp_blueprint)

MIXED = os.path.join(EXAMPLES, "mixed-sources")
EXPLORE = os.path.join(MIXED, "explore-he.blueprint.json")


def mini(**nav):
    sl = lambda i, **k: {"id": "s%d" % i, "role": "concept", "actionTitle": "Slide %d" % i, **k}
    return {"meta": {"title": "t", "language": "en"},
            "sections": [{"id": "a", "title": "A", "slideIds": ["s2", "s3"]}, {"id": "b", "title": "B", "slideIds": ["s4"]}],
            "navigation": {"mode": "canvas", **nav},
            "slides": [sl(1), sl(2, section="a"), sl(3, section="a"), sl(4, section="b"), sl(5)]}


class CanvasLayout(unittest.TestCase):
    def boxes(self, bp):
        slides = bl.expand_slides(bp, "live")
        return slides, bl.canvas_positions(bp, slides)

    def test_auto_layout_has_no_overlaps(self):
        slides, pos = self.boxes(load_json(EXPLORE))
        top = [p for s, p in zip(slides, pos) if not ((s.get("animation") or {}).get("place") or {}).get("parent")]
        for i, a in enumerate(top):
            for b in top[i + 1:]:
                self.assertFalse(abs(a["x"] - b["x"]) < 1920 * (a["s"] + b["s"]) / 2 and abs(a["y"] - b["y"]) < 1080 * (a["s"] + b["s"]) / 2,
                                 (a, b))

    def test_nested_detail_sits_inside_parent(self):
        bp = load_json(EXPLORE)
        slides, pos = self.boxes(bp)
        ids = [s["id"] for s in slides]
        par, det = pos[ids.index("sign1")], pos[ids.index("sign1d")]
        self.assertAlmostEqual(det["s"], 0.16)
        self.assertLess(abs(det["x"] - par["x"]), 960)
        self.assertLess(abs(det["y"] - par["y"]), 540)

    def test_rtl_rows_read_right_to_left(self):
        bp = mini(); bp["meta"].update(language="he", rtl=True)
        _, pos = self.boxes(bp)
        self.assertGreater(pos[1]["x"], pos[2]["x"])                # s2 before s3, to its right

    def test_validator_checks_links_and_places(self):
        bp = mini(startSlideId="nope", canvas={"layout": "manual"})
        bp["slides"][0]["links"] = [{"to": "missing"}, {"to": "", "kind": "back"}]
        bp["slides"][1]["animation"] = {"place": {"parent": "s3"}}
        bp["slides"][2]["animation"] = {"place": {"parent": "s2"}}
        errors, warnings = bl.validate(bl.normalise(bp))
        txt = "\n".join(errors)
        self.assertIn("links[0].to 'missing'", txt)
        self.assertNotIn("links[1]", txt)                            # back needs no target
        self.assertIn("cycle", txt)
        self.assertIn("startSlideId", txt)
        self.assertTrue(any("manual" in w for w in warnings))

    def test_example_is_clean(self):
        errors, warnings = bl.validate(bl.load(EXPLORE), MIXED)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])


class HtmlNonLinear(TmpDirMixin, unittest.TestCase):
    def build(self):
        out = os.path.join(self.tmp, "h")
        run_script("render_html.py", EXPLORE, out, MIXED)
        with open(os.path.join(out, "index.html"), encoding="utf-8") as f:
            return out, f.read()

    def test_markup(self):
        _, h = self.build()
        self.assertIn('"CANVAS": true', h)
        self.assertIn('class="hot" data-link=', h)                  # hotspot over the email
        self.assertIn('data-kind="back"', h)
        self.assertRegex(h, r'id="s-model" data-max="5"')            # 4 nodes + the zoom step
        self.assertIn('class="strike"><span class="st">', h)
        self.assertIn('id="s-myth" data-max="2"', h)                 # struck on the next click, with the correction
        self.assertIn("window.deck", h)
        self.assertNotIn("<script src=", h)                          # still one offline file

    @unittest.skipUnless(node_playwright_available(), "node + playwright not installed")
    def test_navigation_in_browser(self):
        out, _ = self.build()
        p = subprocess.run(["node", os.path.join(ROOT, "tests", "js", "canvas_check.js"), os.path.join(out, "index.html")],
                           capture_output=True, text=True, timeout=120)
        r = json.loads(p.stdout.strip().splitlines()[-1])
        self.assertEqual(r["errors"], [])
        self.assertTrue(r["tile"])
        self.assertGreater(r["zoomK"], 1.5)                         # region zoom on step 1
        self.assertTrue(r["detail"])
        self.assertGreater(r["detailK"], 5)                         # the detail is 0.16 of a slide: camera zooms in
        self.assertEqual(r["hist"], 2)
        self.assertTrue(r["back"])                                  # U returns to the same slide and step
        self.assertEqual(r["hash"], "#sign1/1")
        self.assertEqual(r["repeatIdx"], 1)                         # a held key advances once
        self.assertEqual(r["deep"], [True, 1, -4])                  # deep link, rotated slide upright


class PptxNonLinear(TmpDirMixin, unittest.TestCase):
    def test_clicks_push_links_strike(self):
        out = os.path.join(self.tmp, "d.pptx")
        run_script("render_pptx.py", EXPLORE, out, MIXED)
        ids = [s["id"] for s in bl.expand_slides(bl.load(EXPLORE), "pptx")]
        with zipfile.ZipFile(out) as z:
            x = {sid: z.read("ppt/slides/slide%d.xml" % (i + 1)).decode("utf-8") for i, sid in enumerate(ids)}
        self.assertEqual(x["myth"].count('nodeType="clickEffect"'), 2)   # one click per reveal step
        self.assertIn('<p:pRg st="2" end="2"/>', x["myth"])               # by paragraph
        self.assertIn('strike="sngStrike"', x["myth"])
        self.assertIn('<p:push dir="r"/>', x["worked"])                   # RTL push
        self.assertIn("lastslideviewed", x["sign1d"])                     # back link
        with zipfile.ZipFile(out) as z:
            self.assertIn("p14:sectionLst", z.read("ppt/presentation.xml").decode("utf-8"))
            rels = z.read("ppt/slides/_rels/slide%d.xml.rels" % (ids.index("hub") + 1)).decode("utf-8")
        self.assertGreaterEqual(rels.count("relationships/slide\""), 3)            # agenda tiles jump to their sections

    def test_reduced_motion_has_no_click_builds(self):
        bp = load_json(EXPLORE); bp["meta"]["accessibility"] = {"reducedMotion": True}
        path = write_tmp_blueprint(bp, MIXED, name="_rm_tmp.json")
        try:
            out = os.path.join(self.tmp, "d.pptx")
            run_script("render_pptx.py", path, out, MIXED)
        finally:
            os.remove(path)
        with zipfile.ZipFile(out) as z:
            self.assertFalse(any("p:timing" in z.read(n).decode("utf-8") for n in z.namelist() if n.startswith("ppt/slides/slide")))


if __name__ == "__main__":
    unittest.main()
