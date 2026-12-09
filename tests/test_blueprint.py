# -*- coding: utf-8 -*-
"""Contract tests: schema, backward compatibility, cross-references, assets, merge, charts."""
import copy
import os
import unittest

from tests.helpers import FEATURES, SAMPLE, EXAMPLES, TmpDirMixin, bl, load_json


class SchemaAndRefs(unittest.TestCase):
    def test_sample_still_valid(self):
        errors, _ = bl.validate(bl.load(SAMPLE), EXAMPLES)
        self.assertEqual(errors, [])

    def test_features_valid(self):
        errors, _ = bl.validate(bl.load(FEATURES), EXAMPLES)
        self.assertEqual(errors, [])

    def test_old_blueprint_normalises(self):
        bp = bl.load(SAMPLE)
        self.assertEqual(bp["meta"]["audience"]["profile"], "L&D team")  # who -> profile
        self.assertEqual(bp["sources"], [])
        self.assertEqual(len(bl.expand_slides(bp, "pptx")), 6)  # no sources -> no generated slides

    def _broken(self, mutate):
        bp = load_json(FEATURES)
        mutate(bp)
        return bl.validate(bl.normalise(bp), EXAMPLES)[0]

    def test_unknown_source_id(self):
        errs = self._broken(lambda bp: bp["slides"][1]["citations"].__setitem__(0, {"sourceId": "nope"}))
        self.assertTrue(any("nope" in e for e in errs), errs)

    def test_wrong_correct_option(self):
        def m(bp):
            next(s for s in bp["slides"] if s["id"] == "quiz")["engagement"]["correctOptionId"] = "z"
        self.assertTrue(any("correctOptionId" in e for e in self._broken(m)))

    def test_unknown_asset_id(self):
        def m(bp):
            next(s for s in bp["slides"] if s["id"] == "screens")["exhibit"]["ref"] = "missing_asset"
        self.assertTrue(any("missing_asset" in e for e in self._broken(m)))

    def test_section_reference(self):
        self.assertTrue(any("ghost" in e for e in self._broken(lambda bp: bp["sections"][0]["slideIds"].append("ghost"))))

    def test_chart_length_mismatch(self):
        def m(bp):
            next(s for s in bp["slides"] if s["id"] == "trend")["exhibit"]["data"]["series"][0]["values"].pop()
        self.assertTrue(any("values for" in e for e in self._broken(m)))

    def test_unsafe_url_rejected(self):
        self.assertTrue(any("http" in e for e in self._broken(lambda bp: bp["sources"][0].__setitem__("url", "javascript:alert(1)"))))


class Assets(TmpDirMixin, unittest.TestCase):
    def test_same_basename_two_files(self):
        bp = bl.load(FEATURES)
        A = bl.Assets(bp, EXAMPLES)
        a, b = A.file_for("dash_a"), A.file_for("dash_b")
        self.assertEqual(os.path.basename(a), os.path.basename(b))
        self.assertNotEqual(A.dest_name("dash_a", a), A.dest_name("dash_b", b))
        self.assertEqual(A.dest_name("dash_a", a), A.dest_name("dash_a", a))  # stable

    def test_svg_fallback(self):
        A = bl.Assets(bl.load(FEATURES), EXAMPLES)
        self.assertTrue(A.file_for("flow_svg").endswith(".svg"))
        self.assertTrue(A.file_for("flow_svg", raster_only=True).endswith(".png"))
        self.assertIsNone(A.file_for("flow_nofb", raster_only=True))
        self.assertTrue(any("flow_nofb" in w for w in A.warnings))


class SourcesAndSlides(unittest.TestCase):
    def test_numbering_and_footer(self):
        bp = bl.load(FEATURES)
        nums = bl.source_numbers(bp)
        self.assertEqual(nums["rfc8446"], 1)
        foot = bl.slide_footer(bp, next(s for s in bp["slides"] if s["id"] == "seq"))
        self.assertIn("RFC 8446", foot)
        self.assertIn("§2, Figure 1", foot)

    def test_credits_deduped_with_slides(self):
        bp = bl.load(FEATURES)
        entries = bl.source_entries(bp)
        credits = [e for e in entries if e["n"] is None]
        texts = [" ".join(e["parts"]) for e in credits]
        self.assertEqual(len([t for t in texts if "צילום מסך מקורי" in t]), 1)  # dash_a + dash_b merged

    def test_expand_targets(self):
        bp = bl.load(FEATURES)
        live = [s["id"] for s in bl.expand_slides(bp, "live")]
        pptx = [s["id"] for s in bl.expand_slides(bp, "pptx")]
        self.assertNotIn("quiz__answer", live)
        self.assertEqual(pptx[pptx.index("quiz") + 1], "quiz__answer")
        self.assertTrue(pptx[-1].startswith("_sources_"))

    def test_sources_split_across_slides(self):
        bp = load_json(FEATURES)
        bp["meta"]["sourcesPerSlide"] = 2
        out = bl.expand_slides(bl.normalise(bp), "live")
        self.assertEqual(sum(1 for s in out if s["id"].startswith("_sources_")), 2)


class SystemsAndCharts(unittest.TestCase):
    def test_presets_kept_and_aliases_resolve(self):
        for name in ("signal", "cobalt-grid", "swiss", "editorial", "mono"):
            self.assertEqual(bl.resolve_system({"system": name})[0], name)
        base, tok = bl.resolve_system({"system": "executive-data-briefing"})
        self.assertEqual(base, "signal")
        self.assertEqual(tok["frame"], "hairline")
        self.assertNotEqual(bl.resolve_system({"system": "keynote"})[1]["titleScale"],
                            bl.resolve_system({"system": "cobalt-grid"})[1]["titleScale"])

    def test_chart_spec(self):
        sp = bl.chart_spec({"kind": "line", "categories": ["a", "b"], "series": [{"name": "x", "values": [1.25, 2.5]}], "unit": "ms"})
        self.assertEqual(sp["decimals"], 2)
        self.assertEqual(bl.fmt_num(96.3, 1, "ms"), "96.3 ms")
        self.assertEqual(bl.fmt_num(38, 0, "%"), "38%")
        self.assertEqual(bl.excel_format(1, "ms"), '#,##0.0" ms"')
        self.assertEqual(bl.chart_spec({"kind": "pie"})["kind"], "unsupported")


class Merge(unittest.TestCase):
    def test_stage_ownership(self):
        base = bl.load(SAMPLE)
        designer = copy.deepcopy(base)
        designer["design"]["system"] = "swiss"
        designer["slides"][3]["layout"] = "full-exhibit"
        designer["slides"][3]["actionTitle"] = "designer must not change this"
        writer = copy.deepcopy(base)
        writer["slides"][3]["actionTitle"] = "Writer's sharper title"
        writer["slides"][3]["layout"] = "split"  # not the writer's field
        out = bl.merge(base, {"designer": designer, "writer": writer})
        self.assertEqual(out["design"]["system"], "swiss")
        self.assertEqual(out["slides"][3]["layout"], "full-exhibit")
        self.assertEqual(out["slides"][3]["actionTitle"], "Writer's sharper title")


if __name__ == "__main__":
    unittest.main()


STUDENTS_HE = os.path.join(EXAMPLES, "mixed-sources", "students-he.blueprint.json")


class KnowFeelDo(TmpDirMixin, unittest.TestCase):
    """narrative.objectives + slide.intent: the Know / Feel / Do arc checks."""

    def kfd(self, bp):
        return [w for w in bl.validate(bl.normalise(bp), EXAMPLES)[1] if w.startswith("kfd:")]

    def base(self):
        return load_json(STUDENTS_HE)

    def test_example_arc_is_clean(self):
        errors, warnings = bl.validate(bl.load(STUDENTS_HE), os.path.dirname(STUDENTS_HE))
        self.assertEqual(errors, [])
        self.assertEqual([w for w in warnings if w.startswith("kfd:")], [])

    def test_layer_off_for_old_blueprints(self):
        self.assertEqual(self.kfd(load_json(SAMPLE)), [])
        self.assertEqual(self.kfd(load_json(FEATURES)), [])

    def test_must_end_on_do(self):
        bp = self.base()
        bp["slides"][-1]["intent"] = {"type": "know", "energy": 2}
        self.assertTrue(any("last beat" in w for w in self.kfd(bp)))

    def test_long_know_run(self):
        bp = self.base()
        for s in bp["slides"][:6]:
            s["intent"] = {"type": "know", "energy": 2}
            s.pop("engagement", None)
        self.assertTrue(any("in a row" in w for w in self.kfd(bp)))

    def test_engagement_breaks_know_run(self):
        bp = self.base()
        for s in bp["slides"][:6]:
            s["intent"] = {"type": "know", "energy": 2}
        bp["slides"][2]["engagement"] = {"type": "question", "prompt": "?"}
        bp["slides"][1]["engagement"] = {"type": "none"}
        self.assertFalse(any("in a row" in w for w in self.kfd(bp)))

    def test_vague_do_hebrew_and_english(self):
        for act in ("להבין את הסיכונים", "understand phishing"):
            bp = self.base()
            bp["narrative"]["objectives"]["do"]["action"] = act
            self.assertTrue(any("not observable" in w for w in self.kfd(bp)), act)

    def test_missing_feel_and_flat_energy(self):
        bp = self.base()
        for s in bp["slides"]:
            if s["intent"]["type"] == "feel":
                s["intent"] = {"type": "know", "energy": 3}
            s["intent"]["energy"] = 3
        ws = self.kfd(bp)
        self.assertTrue(any("no 'feel' slide" in w for w in ws), ws)
        self.assertTrue(any("flat" in w for w in ws), ws)

    def test_unserved_know_objective(self):
        bp = self.base()
        bp["narrative"]["objectives"]["know"].append("a third thing nobody teaches")
        self.assertTrue(any("know[2]" in w for w in self.kfd(bp)))

    def test_section_without_feel(self):
        bp = self.base()
        ids = [s["id"] for s in bp["slides"]]
        bp["sections"] = [{"id": "s1", "title": "x", "slideIds": ids[2:5]}, {"id": "s2", "title": "y", "slideIds": ids[:2] + ids[5:]}]
        for s in bp["slides"]:
            s["section"] = "s1" if s["id"] in ids[2:5] else "s2"
        bp["slides"][4]["intent"] = {"type": "know", "energy": 3}
        self.assertTrue(any("section 's1'" in w for w in self.kfd(bp)))

    def test_schema_rejects_bad_intent(self):
        try:
            import jsonschema  # noqa: F401
        except ImportError:
            self.skipTest("jsonschema not installed")
        bp = self.base()
        bp["slides"][0]["intent"] = {"type": "joy", "energy": 7}
        errors = bl.validate(bl.normalise(bp), EXAMPLES)[0]
        self.assertTrue(any("intent" in e for e in errors), errors)

    def test_merge_ownership(self):
        base = self.base()
        eng, wri = copy.deepcopy(base), copy.deepcopy(base)
        eng["slides"][0]["intent"] = {"type": "do", "energy": 1}
        wri["slides"][1]["intent"] = {"type": "do", "energy": 1}
        out = bl.merge(base, {"engineer": eng, "writer": wri})
        self.assertEqual(out["slides"][0]["intent"]["type"], "do")       # engineer owns intent
        self.assertEqual(out["slides"][1]["intent"]["type"], "feel")     # writer can't change it

    def test_arc_report_cli(self):
        from tests.helpers import run_script
        svg = os.path.join(self.tmp, "arc.svg")
        out = run_script("arc_report.py", STUDENTS_HE, "--svg", svg)
        self.assertIn("arc:    FFKKFDKD", out)
        with open(svg, encoding="utf-8") as f:
            s = f.read()
        self.assertTrue(s.startswith("<svg") and s.count("<circle") >= 8)
