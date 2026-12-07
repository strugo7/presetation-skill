# -*- coding: utf-8 -*-
"""Image search: every provider normalised to one candidate shape, keys only from the environment,
credits and licences carried into assets[] (network mocked)."""
import json
import os
import unittest
from unittest import mock

from tests.helpers import TmpDirMixin, write_tmp_blueprint

import find_images as FI  # noqa: E402

FAKE = {
    "api.openverse.org": {"results": [{"id": "ov1", "title": "Hall", "thumbnail": "t", "url": "https://x/ov1.jpg", "width": 1600,
                                       "height": 900, "creator": "Ana", "foreign_landing_url": "https://flickr/1", "license": "by",
                                       "license_version": "2.0", "license_url": "https://cc/by/2.0", "source": "flickr"}]},
    "commons.wikimedia.org": {"query": {"pages": {"1": {"index": 1, "title": "File:A.jpg", "imageinfo": [{
        "thumburl": "https://u/A.jpg", "url": "https://u/A.jpg", "descriptionurl": "https://commons/A", "width": 3000, "height": 2000,
        "extmetadata": {"Artist": {"value": "<a href='x'>Ben</a>"}, "LicenseShortName": {"value": "CC BY-SA 4.0"},
                        "LicenseUrl": {"value": "https://cc/by-sa/4.0"}}}]}}}},
    "api.unsplash.com": {"results": [{"id": "u1", "alt_description": "desk", "width": 4000, "height": 3000,
                                      "urls": {"small": "s", "raw": "https://images.unsplash.com/u1?ixid=1"},
                                      "links": {"html": "https://unsplash.com/photos/u1", "download_location": "https://api.unsplash.com/photos/u1/download"},
                                      "user": {"name": "Cara"}},
                                     {"id": "u2", "premium": True, "urls": {"small": "s", "raw": "r"}, "links": {"html": "h", "download_location": "d"}, "user": {"name": "P"}}]},
    "api.pexels.com": {"photos": [{"id": 7, "alt": "team", "width": 1, "height": 1, "src": {"medium": "m", "large2x": "https://p/7.jpg"},
                                   "photographer": "Dan", "url": "https://pexels.com/photo/7"}]},
    "pixabay.com": {"hits": [{"id": 9, "tags": "office", "webformatURL": "w", "largeImageURL": "https://px/9.jpg", "imageWidth": 1,
                              "imageHeight": 1, "user": "Eli", "pageURL": "https://pixabay.com/9"}]},
    "api.freepik.com": {"data": [{"id": 11, "title": "meeting", "url": "https://freepik.com/11", "author": {"name": "Fay"},
                                  "image": {"source": {"url": "https://fp/11-thumb.jpg"}}, "licenses": [{"type": "freemium"}]},
                                 {"id": 12, "title": "premium", "url": "u", "author": {"name": "G"}, "image": {"source": {"url": "x"}},
                                  "licenses": [{"type": "premium"}]}]},
}
CALLS = []


def fake_json(url, headers=None):
    CALLS.append((url, headers or {}))
    if "/download" in url and "freepik" in url:
        return {"data": {"url": "https://fp/11-full.jpg"}}
    if "/download" in url:
        return {"url": "ok"}
    host = url.split("/")[2]
    return FAKE[host]


KEYS = {"UNSPLASH_ACCESS_KEY": "k1", "PEXELS_API_KEY": "k2", "PIXABAY_API_KEY": "k3", "FREEPIK_API_KEY": "k4"}


class FindImages(TmpDirMixin, unittest.TestCase):
    def setUp(self):
        super().setUp(); CALLS.clear()

    def test_keyed_providers_need_their_key(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(FI.available(), ["openverse", "wikimedia"])
            with mock.patch.object(FI, "http_json", fake_json):
                cands, errors = FI.search("x", ["unsplash", "openverse"])
            self.assertIn("UNSPLASH_ACCESS_KEY", errors["unsplash"])
            self.assertEqual([c["provider"] for c in cands], ["openverse"])

    def test_every_provider_normalises_with_credit_and_licence(self):
        with mock.patch.dict(os.environ, KEYS), mock.patch.object(FI, "http_json", fake_json):
            cands, errors = FI.search("team", n=3)
        self.assertEqual(errors, {})
        by = {c["provider"]: c for c in cands}
        self.assertEqual(set(by), set(FI.ORDER))
        self.assertEqual(sum(c["provider"] == "unsplash" for c in cands), 1)   # Unsplash+ / premium skipped
        self.assertEqual(sum(c["provider"] == "freepik" for c in cands), 1)
        self.assertEqual(by["wikimedia"]["creator"], "Ben")                  # HTML stripped
        self.assertEqual(by["openverse"]["license"], "CC BY 2.0")
        for c in cands:
            for k in ("credit", "license", "sourceUrl", "creator"):
                self.assertTrue(c[k], (c["provider"], k))
        # keys travel in headers / query only, never into candidates
        self.assertNotIn("k1", json.dumps(cands))
        hdr = next(h for u, h in CALLS if "unsplash" in u)
        self.assertEqual(hdr["Authorization"], "Client-ID k1")

    def test_fetch_triggers_download_endpoint_and_writes_asset(self):
        with mock.patch.dict(os.environ, KEYS), mock.patch.object(FI, "http_json", fake_json):
            c = FI.s_unsplash("desk", 2, None)[0]
            with mock.patch.object(FI, "http_bytes", return_value=(b"\xff\xd8jpeg", "image/jpeg")) as hb:
                path = FI.fetch(c, os.path.join(self.tmp, "assets"), "cover-desk", "A desk")
            self.assertTrue(any(u.endswith("/u1/download") for u, _ in CALLS))
            self.assertIn("images.unsplash.com/u1", hb.call_args[0][0])
            fp = FI.s_freepik("m", 2, None)[0]
            with mock.patch.object(FI, "http_bytes", return_value=(b"png", "image/png")) as hb:
                FI.fetch(fp, os.path.join(self.tmp, "assets"), "fp", "x")
            self.assertEqual(hb.call_args[0][0], "https://fp/11-full.jpg")
        self.assertTrue(path.endswith("cover-desk.jpg") and os.path.exists(path))
        bp = write_tmp_blueprint({"slides": [{"id": "cover", "role": "cover"}], "assets": []}, self.tmp)
        entry = FI.asset_entry(c, "cover-desk", "assets/cover-desk.jpg", "A desk")
        FI.add_to_blueprint(bp, entry, "cover", "background")
        out = json.load(open(bp, encoding="utf-8"))
        self.assertEqual(out["slides"][0]["background"], {"kind": "photo", "assetRef": "cover-desk"})
        a = out["assets"][0]
        self.assertEqual((a["provider"], a["license"], a["credit"]), ("unsplash", "Unsplash License", "Photo: Cara / Unsplash"))
        self.assertEqual(a["usedIn"], ["cover"])


if __name__ == "__main__":
    unittest.main()
