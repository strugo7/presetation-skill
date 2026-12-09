#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Find free images for a deck, download one, and record it in blueprint.assets[] with its credit.

  find_images.py search "empty lecture hall morning light" [--providers openverse,wikimedia,unsplash]
                 [--n 6] [--orientation landscape|portrait|square] [--cache cands.json]
  find_images.py fetch 3 --out examples/x/assets --id cover-hall --alt "Empty lecture hall" \
                 [--blueprint deck.json --slide cover --as background|exhibit] [--cache cands.json]
  find_images.py providers        # which providers are usable here (keys are read from the environment)

Providers
  openverse  (no key)  CC-licensed images indexed from many sites. Openverse does not verify licences:
                       open the source page before publishing.
  wikimedia  (no key)  Wikimedia Commons, licence per file (author + licence from the file's metadata).
  unsplash   UNSPLASH_ACCESS_KEY  Unsplash License. Calls links.download_location when a photo is fetched.
  pexels     PEXELS_API_KEY       Pexels License.
  pixabay    PIXABAY_API_KEY      Pixabay Content License. Images are downloaded, never hot-linked.
  freepik    FREEPIK_API_KEY      Freepik free resources (attribution required). Premium items are skipped.

Keys only ever come from environment variables; they are never written into the blueprint or the cache.
Requests carry a generic User-Agent and no personal details. Wikimedia may refuse downloads (429) from
clients without contact details; set IMAGE_SEARCH_CONTACT (a URL or address you choose to share) to add one.
"""
import json
import os
import re
import sys
import urllib.parse
import urllib.request

UA = "presentation-studio-image-search/0.5 (deck builder; generic client)"
if os.environ.get("IMAGE_SEARCH_CONTACT"):   # Wikimedia throttles clients without contact details; opt-in only
    UA = "presentation-studio-image-search/0.5 (%s)" % os.environ["IMAGE_SEARCH_CONTACT"]
CACHE = ".image-candidates.json"
KEYS = {"unsplash": "UNSPLASH_ACCESS_KEY", "pexels": "PEXELS_API_KEY", "pixabay": "PIXABAY_API_KEY",
        "freepik": "FREEPIK_API_KEY"}
ORDER = ["unsplash", "pexels", "pixabay", "freepik", "openverse", "wikimedia"]

LICENSE_URLS = {"unsplash": "https://unsplash.com/license", "pexels": "https://www.pexels.com/license/",
                "pixabay": "https://pixabay.com/service/license-summary/",
                "freepik": "https://www.freepik.com/legal/terms-of-use"}


def http_json(url, headers=None):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json", **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def http_bytes(url, headers=None, retry=True):
    import time, urllib.error
    req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.read(), r.headers.get("Content-Type", "")
    except urllib.error.HTTPError as e:
        if e.code == 429 and retry:
            time.sleep(min(30, int(e.headers.get("Retry-After") or 8)))
            return http_bytes(url, headers, False)
        raise SystemExit("download refused (%d %s): %s" % (e.code, e.reason, url))
    except urllib.error.URLError as e:
        raise SystemExit("can't reach %s (%s). The file lives on the source site, not the search API: "
                         "allow that host in this environment's network settings, or pick another candidate."
                         % (urllib.parse.urlparse(url).netloc, e.reason))


def available():
    return [p for p in ORDER if p not in KEYS or os.environ.get(KEYS[p])]


def _strip_html(s):
    return re.sub(r"<[^>]+>", "", s or "").strip()


# ---------------------------------------------------------------------------------------------
# Providers: search(query, n, orientation) -> [candidate]
# A candidate: provider, id, title, thumb, full, width, height, creator, sourceUrl, license, licenseUrl,
# credit, and optional trigger (URL to call when the image is actually used).
# ---------------------------------------------------------------------------------------------
def s_openverse(q, n, orient):
    params = {"q": q, "page_size": n, "license_type": "commercial,modification", "mature": "false"}
    if orient in ("landscape", "portrait", "square"):
        params["aspect_ratio"] = {"landscape": "wide", "portrait": "tall", "square": "square"}[orient]
    d = http_json("https://api.openverse.org/v1/images/?" + urllib.parse.urlencode(params))
    out = []
    for r in d.get("results", []):
        lic = ("CC " + r.get("license", "").upper() + " " + (r.get("license_version") or "")).strip()
        if r.get("license") in ("cc0", "pdm"):
            lic = "CC0" if r["license"] == "cc0" else "Public Domain Mark"
        out.append({"provider": "openverse", "id": r["id"], "title": r.get("title") or "", "thumb": r.get("thumbnail"),
                    "full": r.get("url"), "width": r.get("width"), "height": r.get("height"),
                    "creator": r.get("creator") or "unknown", "sourceUrl": r.get("foreign_landing_url") or r.get("url"),
                    "license": lic, "licenseUrl": r.get("license_url") or "",
                    "credit": "%s, %s, via %s" % (r.get("creator") or "unknown", lic, r.get("source") or "Openverse"),
                    "verify": "Openverse does not verify licences: confirm author and licence on the source page."})
    return out


def s_wikimedia(q, n, orient):
    params = {"action": "query", "format": "json", "generator": "search", "gsrnamespace": 6, "gsrlimit": n,
              "gsrsearch": q + " filetype:bitmap", "prop": "imageinfo", "iiprop": "url|size|extmetadata", "iiurlwidth": 1920}   # a standard thumbnail step (others get 429)
    d = http_json("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(params))
    out = []
    for pg in sorted((d.get("query") or {}).get("pages", {}).values(), key=lambda p: p.get("index", 0)):
        ii = (pg.get("imageinfo") or [{}])[0]; md = ii.get("extmetadata") or {}
        g = lambda k: _strip_html((md.get(k) or {}).get("value", ""))
        lic = g("LicenseShortName") or "see file page"
        author = g("Artist") or "unknown"
        out.append({"provider": "wikimedia", "id": pg.get("title"), "title": g("ObjectName") or pg.get("title", ""),
                    "thumb": ii.get("thumburl"), "full": ii.get("thumburl") or ii.get("url"), "width": ii.get("thumbwidth") or ii.get("width"),
                    "height": ii.get("thumbheight") or ii.get("height"), "creator": author, "sourceUrl": ii.get("descriptionurl"),
                    "license": lic, "licenseUrl": g("LicenseUrl"), "credit": "%s, %s, via Wikimedia Commons" % (author, lic)})
    return out


def s_unsplash(q, n, orient):
    params = {"query": q, "per_page": n, "content_filter": "high"}
    if orient in ("landscape", "portrait"): params["orientation"] = orient
    if orient == "square": params["orientation"] = "squarish"
    d = http_json("https://api.unsplash.com/search/photos?" + urllib.parse.urlencode(params),
                  {"Authorization": "Client-ID " + os.environ[KEYS["unsplash"]], "Accept-Version": "v1"})
    out = []
    for r in d.get("results", []):
        if r.get("premium") or r.get("plus"):
            continue
        name = (r.get("user") or {}).get("name", "unknown")
        out.append({"provider": "unsplash", "id": r["id"], "title": r.get("alt_description") or "", "thumb": r["urls"]["small"],
                    "full": r["urls"]["raw"] + "&w=2400&q=85&fm=jpg", "width": r.get("width"), "height": r.get("height"),
                    "creator": name, "sourceUrl": r["links"]["html"], "license": "Unsplash License",
                    "licenseUrl": LICENSE_URLS["unsplash"], "credit": "Photo: %s / Unsplash" % name,
                    "trigger": r["links"]["download_location"]})
    return out


def s_pexels(q, n, orient):
    params = {"query": q, "per_page": n}
    if orient in ("landscape", "portrait", "square"): params["orientation"] = orient
    d = http_json("https://api.pexels.com/v1/search?" + urllib.parse.urlencode(params), {"Authorization": os.environ[KEYS["pexels"]]})
    return [{"provider": "pexels", "id": r["id"], "title": r.get("alt") or "", "thumb": r["src"]["medium"], "full": r["src"]["large2x"],
             "width": r.get("width"), "height": r.get("height"), "creator": r.get("photographer", "unknown"), "sourceUrl": r.get("url"),
             "license": "Pexels License", "licenseUrl": LICENSE_URLS["pexels"],
             "credit": "Photo: %s / Pexels" % r.get("photographer", "unknown")} for r in d.get("photos", [])]


def s_pixabay(q, n, orient):
    params = {"key": os.environ[KEYS["pixabay"]], "q": q[:100], "per_page": max(3, n), "image_type": "photo", "safesearch": "true"}
    if orient in ("landscape", "portrait"): params["orientation"] = {"landscape": "horizontal", "portrait": "vertical"}[orient]
    d = http_json("https://pixabay.com/api/?" + urllib.parse.urlencode(params))
    return [{"provider": "pixabay", "id": r["id"], "title": r.get("tags", ""), "thumb": r.get("webformatURL"), "full": r.get("largeImageURL"),
             "width": r.get("imageWidth"), "height": r.get("imageHeight"), "creator": r.get("user", "unknown"), "sourceUrl": r.get("pageURL"),
             "license": "Pixabay Content License", "licenseUrl": LICENSE_URLS["pixabay"],
             "credit": "Image: %s / Pixabay" % r.get("user", "unknown")} for r in d.get("hits", [])[:n]]


def s_freepik(q, n, orient):
    params = {"term": q, "limit": n, "filters[content_type][photo]": 1, "filters[license][freemium]": 1}
    if orient in ("landscape", "portrait", "square"): params["filters[orientation][%s]" % orient] = 1
    d = http_json("https://api.freepik.com/v1/resources?" + urllib.parse.urlencode(params),
                  {"x-freepik-api-key": os.environ[KEYS["freepik"]], "Accept-Language": "en-US"})
    out = []
    for r in d.get("data", []):
        lic = [l.get("type") for l in (r.get("licenses") or [])]
        if lic and "freemium" not in lic:
            continue
        name = (r.get("author") or {}).get("name", "unknown")
        img = (r.get("image") or {}).get("source") or {}
        out.append({"provider": "freepik", "id": r["id"], "title": r.get("title", ""), "thumb": img.get("url"),
                    "full": None, "width": None, "height": None, "creator": name, "sourceUrl": r.get("url"),
                    "license": "Freepik Free License (attribution required)", "licenseUrl": LICENSE_URLS["freepik"],
                    "credit": "Image: %s / Freepik" % name,
                    "trigger": "https://api.freepik.com/v1/resources/%s/download" % r["id"]})
    return out


SEARCH = {"openverse": s_openverse, "wikimedia": s_wikimedia, "unsplash": s_unsplash, "pexels": s_pexels,
          "pixabay": s_pixabay, "freepik": s_freepik}


def search(q, providers=None, n=6, orient=None):
    providers = providers or available()
    cands, errors = [], {}
    for p in providers:
        if p in KEYS and not os.environ.get(KEYS[p]):
            errors[p] = "no %s in the environment" % KEYS[p]; continue
        try:
            cands += SEARCH[p](q, n, orient)
        except Exception as e:  # one provider failing must not hide the others
            errors[p] = "%s: %s" % (type(e).__name__, str(e)[:160])
    return cands, errors


# ---------------------------------------------------------------------------------------------
def resolve_download(c):
    """URL of the file to download; calls the provider's 'image used' endpoint where its terms ask for it."""
    if c["provider"] == "unsplash":
        try:
            http_json(c["trigger"], {"Authorization": "Client-ID " + os.environ[KEYS["unsplash"]]})
        except Exception:
            pass
        return c["full"], {}
    if c["provider"] == "freepik":
        d = http_json(c["trigger"], {"x-freepik-api-key": os.environ[KEYS["freepik"]]})
        return ((d.get("data") or {}).get("url")), {}
    return c["full"], {}


def asset_entry(c, aid, rel_path, alt):
    return {"id": aid, "path": rel_path, "kind": "photo", "provider": c["provider"], "sourceUrl": c.get("sourceUrl") or "",
            "creator": c.get("creator") or "", "license": c.get("license") or "", "licenseUrl": c.get("licenseUrl") or "",
            "credit": c.get("credit") or "", "alt": alt}


def fetch(c, out_dir, aid, alt):
    url, hdr = resolve_download(c)
    if not url:
        raise SystemExit("no downloadable file for this candidate")
    data, ctype = http_bytes(url, hdr)
    os.makedirs(out_dir, exist_ok=True)
    if "png" in ctype or data[:8] == b"\x89PNG\r\n\x1a\n":
        ext = ".png"
    elif "jpeg" in ctype or "jpg" in ctype or data[:3] == b"\xff\xd8\xff":
        ext = ".jpg"
    else:   # webp/avif/gif...: PowerPoint can't place them, so store a JPEG
        import io
        from PIL import Image
        buf = io.BytesIO()
        Image.open(io.BytesIO(data)).convert("RGB").save(buf, "JPEG", quality=90)
        data, ext = buf.getvalue(), ".jpg"
    path = os.path.join(out_dir, aid + ext)
    with open(path, "wb") as f:
        f.write(data)
    return path


def add_to_blueprint(bp_path, entry, slide_id=None, role=None):
    bp = json.load(open(bp_path, encoding="utf-8"))
    bp.setdefault("assets", [])
    bp["assets"] = [a for a in bp["assets"] if a.get("id") != entry["id"]] + [entry]
    if slide_id:
        sl = next((s for s in bp.get("slides", []) if s.get("id") == slide_id), None)
        if sl is None:
            raise SystemExit("no slide %r in the blueprint" % slide_id)
        if role == "exhibit":
            sl["exhibit"] = {**(sl.get("exhibit") or {}), "type": "image", "ref": entry["id"], "alt": entry["alt"]}
        else:
            sl["background"] = {"kind": "photo", "assetRef": entry["id"]}
        entry.setdefault("usedIn", []).append(slide_id)
    with open(bp_path, "w", encoding="utf-8") as f:
        json.dump(bp, f, ensure_ascii=False, indent=1)


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__); return 0
    cmd, rest = argv[0], argv[1:]
    opt = {}; pos = []
    i = 0
    while i < len(rest):
        if rest[i].startswith("--"):
            opt[rest[i][2:]] = rest[i + 1] if i + 1 < len(rest) else ""; i += 2
        else:
            pos.append(rest[i]); i += 1
    cache = opt.get("cache", CACHE)
    if cmd == "providers":
        for p in ORDER:
            print("%-10s %s" % (p, "ready" if p in available() else "needs %s" % KEYS[p]))
        return 0
    if cmd == "search":
        q = " ".join(pos)
        provs = [p.strip() for p in opt["providers"].split(",")] if opt.get("providers") else None
        cands, errors = search(q, provs, int(opt.get("n", 6)), opt.get("orientation"))
        with open(cache, "w", encoding="utf-8") as f:
            json.dump({"query": q, "candidates": cands}, f, ensure_ascii=False, indent=1)
        for k, c in enumerate(cands):
            print("[%d] %-9s %sx%s  %s\n     %s\n     %s | %s" % (k, c["provider"], c.get("width"), c.get("height"),
                  (c.get("title") or "")[:70], c.get("thumb"), c.get("credit"), c.get("sourceUrl")))
        for p, e in errors.items():
            print("! %s: %s" % (p, e), file=sys.stderr)
        print("%d candidates -> %s" % (len(cands), cache))
        return 0 if cands else 1
    if cmd == "fetch":
        cands = json.load(open(cache, encoding="utf-8"))["candidates"]
        if not pos or not (0 <= int(pos[0]) < len(cands)):
            raise SystemExit("pick a candidate number from the last search (0..%d)" % (len(cands) - 1))
        c = cands[int(pos[0])]
        aid = opt.get("id") or "%s-%s" % (c["provider"], re.sub(r"[^A-Za-z0-9]+", "-", str(c["id"]))[:40])
        alt = opt.get("alt") or c.get("title") or ""
        out = opt.get("out", "assets")
        path = fetch(c, out, aid, alt)
        entry = asset_entry(c, aid, os.path.relpath(path, os.path.dirname(os.path.abspath(opt["blueprint"]))) if opt.get("blueprint") else path, alt)
        if opt.get("blueprint"):
            add_to_blueprint(opt["blueprint"], entry, opt.get("slide"), opt.get("as"))
        print(json.dumps(entry, ensure_ascii=False, indent=1))
        if c.get("verify"):
            print("note:", c["verify"], file=sys.stderr)
        return 0
    print(__doc__); return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
