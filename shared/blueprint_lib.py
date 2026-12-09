# -*- coding: utf-8 -*-
"""Shared logic for every renderer: loading + normalising a blueprint, validation (schema +
cross-references), asset resolution with stable unique names, sources/citations/credits, synthetic
slides (quiz answers, sources pages), design-system tokens, chart normalisation and stage merging.

Pure stdlib. `jsonschema` is used for schema validation when it is installed; the cross-reference
checks run either way. Both render_html.py and render_pptx.py import this so the formats stay in step.
"""
import copy
import math
import hashlib
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMA_PATH = os.path.join(HERE, "blueprint.schema.json")
FONT_DIR = os.path.join(HERE, "fonts")
DEFAULT_FONT = os.path.join(FONT_DIR, "Assistant[wght].ttf")
DEFAULT_FONT_FAMILY = "Assistant"

DEFAULT_PALETTE = {"bg": "FFFFFF", "bgAlt": "F6F7F9", "ink": "1A2230", "mute": "5B6472",
                   "accent": "2C5F7C", "accent2": "B4722E", "hair": "E2E5EA", "dark": "1C2A3A"}

LAYOUTS = ("statement", "split", "full-exhibit", "big-number")
DEVICES = ("laptop", "phone", "tablet", "browser")
CHART_KINDS = ("column", "bar", "line", "scatter")
DIAGRAM_KINDS = ("chain", "timeline", "sequence")
RTL_LANGS = ("he", "ar", "fa", "ur", "yi")
RASTER_EXT = (".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tif", ".tiff")

# ---------------------------------------------------------------------------------------------
# Design-system tokens. These are what make `design.system` change composition, not just colour.
#   titleScale   multiplier on the base title size      titleWeight  400..800
#   coverAlign   start | center                         motif        grid | none | rule | numbers
#   frame        card | hairline | bleed                margin       px at 1920 wide (144 px = 1 in)
#   kicker       accent | caps | number                 lightBg      bg | bgAlt  (content canvas)
#   bodyScale    multiplier on body size                radius       exhibit corner radius px
# Every preset id that already existed is kept. Aliases add new directions on top of a preset.
# ---------------------------------------------------------------------------------------------
SYSTEM_TOKENS = {
    "cobalt-grid": {"titleScale": 1.0, "titleWeight": 800, "coverAlign": "start", "motif": "grid",
                    "frame": "card", "margin": 110, "kicker": "accent", "lightBg": "bg",
                    "bodyScale": 1.0, "radius": 18},
    "signal": {"titleScale": 0.95, "titleWeight": 800, "coverAlign": "start", "motif": "rule",
               "frame": "card", "margin": 110, "kicker": "caps", "lightBg": "bg",
               "bodyScale": 1.0, "radius": 10},
    "swiss": {"titleScale": 1.1, "titleWeight": 700, "coverAlign": "start", "motif": "numbers",
              "frame": "hairline", "margin": 130, "kicker": "number", "lightBg": "bg",
              "bodyScale": 1.0, "radius": 0,
              "palette": {"accent": "D52B1E", "accent2": "D52B1E", "ink": "111111", "mute": "4A4A4A",
                          "dark": "111111", "hair": "DADADA", "bgAlt": "F4F4F4"}},
    "editorial": {"titleScale": 1.3, "titleWeight": 400, "coverAlign": "center", "motif": "none",
                  "frame": "bleed", "margin": 150, "kicker": "caps", "lightBg": "bgAlt",
                  "bodyScale": 1.05, "radius": 0,
                  "palette": {"bgAlt": "FBFAF7", "accent": "8C3B2E", "accent2": "C08A2D",
                              "ink": "1E1B18", "mute": "5E5850", "dark": "1E1B18", "hair": "E6E1D8"}},
    "mono": {"titleScale": 1.0, "titleWeight": 700, "coverAlign": "start", "motif": "rule",
             "frame": "hairline", "margin": 130, "kicker": "caps", "lightBg": "bg",
             "bodyScale": 1.0, "radius": 0,
             "palette": {"accent": "1A1A1A", "accent2": "1A1A1A", "ink": "1A1A1A", "mute": "555555",
                         "dark": "1A1A1A", "hair": "D9D9D9", "bgAlt": "F5F5F2"}},
}
SYSTEM_TOKENS["custom"] = dict(SYSTEM_TOKENS["cobalt-grid"])
# default backgrounds per system (shared/backgrounds.py); design.background overrides, slide.background.kind wins
for _k, _v in {"cobalt-grid": ("grid", "solid"), "signal": ("solid", "spotlight"), "swiss": ("solid", "solid"),
               "editorial": ("paper", "solid"), "mono": ("solid", "solid"), "custom": ("grid", "solid")}.items():
    SYSTEM_TOKENS[_k]["bgLight"], SYSTEM_TOKENS[_k]["bgDark"] = _v

# alias -> (base preset, token overrides). Documented in deck-designer/references/design-systems.md.
SYSTEM_ALIASES = {
    "editorial-report": ("editorial", {"titleScale": 1.15, "coverAlign": "start", "motif": "rule"}),
    "product-demo": ("cobalt-grid", {"motif": "none", "frame": "card", "radius": 22, "lightBg": "bgAlt",
                                     "bgLight": "gradient", "bgDark": "mesh"}),
    "executive-data-briefing": ("signal", {"titleScale": 0.9, "margin": 100, "kicker": "caps",
                                           "motif": "rule", "frame": "hairline", "radius": 0}),
    "classroom-workshop": ("cobalt-grid", {"titleScale": 1.05, "kicker": "number", "radius": 26,
                                           "bodyScale": 1.08, "bgLight": "dots", "bgDark": "topo",
                                           "palette": {"accent": "1F6F5C", "accent2": "D9822B",
                                                       "dark": "17322B", "bgAlt": "F3F7F5"}}),
    "keynote": ("editorial", {"titleScale": 1.45, "coverAlign": "center", "motif": "none",
                              "lightBg": "bg", "bgLight": "spotlight", "bgDark": "mesh"}),
    "technical-case": ("swiss", {"kicker": "number", "motif": "numbers", "titleScale": 1.0,
                                 "bgLight": "blueprint", "bgDark": "blueprint",
                                 "palette": {"accent": "2C5F7C", "accent2": "C2410C", "dark": "16202B"}}),
}


def resolve_system(design):
    """Return (base_preset_id, tokens) for a blueprint's design block."""
    design = design or {}
    name = design.get("system") or "cobalt-grid"
    over = {}
    if name in SYSTEM_ALIASES:
        base, over = SYSTEM_ALIASES[name]
    else:
        base = name if name in SYSTEM_TOKENS else "cobalt-grid"
    tok = copy.deepcopy(SYSTEM_TOKENS[base])
    pal = dict(tok.pop("palette", {}))
    o = copy.deepcopy(over)
    pal.update(o.pop("palette", {}))
    tok.update(o)
    tok.update({k: v for k, v in (design.get("tokens") or {}).items()})  # explicit per-deck overrides
    tok["palette"] = pal
    if design.get("gridBackground") is False and tok["motif"] == "grid":
        tok["motif"] = "none"
    return base, tok


# ---------------------------------------------------------------------------------------------
# Fonts: a shipped OFL library (shared/fonts/catalog.json) + named pairings. Every deck gets a
# display / body / mono trio; HTML embeds the files (offline), PPTX names them.
# ---------------------------------------------------------------------------------------------
FONT_CATALOG = os.path.join(FONT_DIR, "catalog.json")
SYSTEM_FONT_PAIRING = {"cobalt-grid": "clear", "signal": "modern", "swiss": "geometric", "editorial": "editorial",
                       "mono": "technical", "custom": "clear", "editorial-report": "editorial", "product-demo": "modern",
                       "executive-data-briefing": "modern", "classroom-workshop": "friendly", "keynote": "poster",
                       "technical-case": "technical"}
UNICODE_RANGE = {"hebrew": "U+0307-0308,U+0590-05FF,U+200C-2010,U+20AA,U+25CC,U+FB1D-FB4F",
                 "latin": "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,"
                          "U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD"}
_FONT_CACHE = {}


def font_catalog():
    if "cat" not in _FONT_CACHE:
        with open(FONT_CATALOG, encoding="utf-8") as f:
            _FONT_CACHE["cat"] = json.load(f)
    return _FONT_CACHE["cat"]


def font_family(name):
    """Catalog entry for a family name or id (case-insensitive), else None."""
    n = (name or "").strip().strip('"').lower()
    return next((f for f in font_catalog()["families"] if n in (f["id"], f["family"].lower())), None)


def resolve_fonts(design):
    """{display, body, mono, pairing} family names. Order: design.fonts (explicit) > design.fontPairing >
    the system's default pairing > "clear". Unknown family names are kept (the user's own font)."""
    design = design or {}
    pairs = font_catalog()["pairings"]
    pid = design.get("fontPairing") or SYSTEM_FONT_PAIRING.get(design.get("system") or "cobalt-grid", "clear")
    base = dict(pairs.get(pid) or pairs["clear"])
    base.pop("for", None)
    out = {**base, **{k: v for k, v in (design.get("fonts") or {}).items() if k in ("display", "body", "mono") and v}}
    out["pairing"] = pid if pid in pairs else "clear"
    return out


def font_max_weight(name):
    f = font_family(name)
    if not f:
        return 800
    return 800 if f.get("variable") else max(f.get("weights") or [400])


def font_files(name, subsets=("latin", "hebrew")):
    """[(path, subset, weight-range string)] for a catalog family; [] when not shipped."""
    f = font_family(name)
    if not f:
        return []
    if f.get("bundled"):
        return [(os.path.join(FONT_DIR, f["bundled"]), None, "200 800")]
    d = os.path.join(FONT_DIR, "lib", f["id"])
    out = []
    for sub in subsets:
        if f.get("variable"):
            p = os.path.join(d, "%s-%s-wght-normal.woff2" % (f["id"], sub))
            if os.path.exists(p):
                out.append((p, sub, "100 900"))
        else:
            for w in f.get("weights") or [400]:
                p = os.path.join(d, "%s-%s-%d-normal.woff2" % (f["id"], sub, w))
                if os.path.exists(p):
                    out.append((p, sub, str(w)))
    return out


def font_face_css(name, subsets=("latin", "hebrew")):
    """@font-face rules (base64, no network) for one family; '' if the family isn't shipped."""
    import base64
    rules = []
    for path, sub, wt in font_files(name, subsets):
        b64 = base64.b64encode(open(path, "rb").read()).decode()
        fmt, mime = ("truetype", "font/ttf") if path.endswith(".ttf") else ("woff2", "font/woff2")
        rng = (";unicode-range:" + UNICODE_RANGE[sub]) if sub else ""
        rules.append('@font-face{font-family:"%s";src:url(data:%s;base64,%s) format("%s");font-weight:%s;'
                     'font-display:block%s}' % (font_family(name)["family"], mime, b64, fmt, wt, rng))
    return "".join(rules)


def has_hebrew(name):
    f = font_family(name)
    return bool(f and f.get("hebrew"))


def palette(design):
    _, tok = resolve_system(design)
    return {**DEFAULT_PALETTE, **tok["palette"], **((design or {}).get("palette") or {})}


def _mix(a, b, t):
    """Blend hex colour a toward b by t (0..1)."""
    a, b = a.lstrip("#"), b.lstrip("#")
    return "".join("%02X" % round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t) for i in (0, 2, 4))


def chart_colors(pal):
    """(series colours, highlight colour, single-series base colour) for both renderers.

    Series colours are always distinct, even in systems where accent == accent2 (swiss, mono), and
    a single-series highlight always differs from the other bars."""
    ser = []
    for k in ("accent", "accent2", "mute", "ink", "dark"):
        v = str(pal[k]).upper().lstrip("#")
        if v not in ser:
            ser.append(v)
    for t in (0.45, 0.7):  # lighter tints of the accent when the palette has too few distinct inks
        if len(ser) >= 4:
            break
        ser.append(_mix(ser[0], "FFFFFF", t))
    hl = str(pal["accent2"]).upper().lstrip("#")
    base = ser[1] if ser[0] == hl else ser[0]
    return ser[:4], hl, base


# ---------------------------------------------------------------------------------------------
# Device frames: one geometry for both renderers (HTML draws it as SVG, PPTX as shapes).
# Generic, original drawings: no brand shapes (no notch/island replica, no logos, no traffic-light
# colours), so they carry no trademark or licence. The screen takes the screenshot's own aspect
# (within a range per device), so a screenshot is never cropped; outside the range it is letterboxed.
# Units: screen width = 1 for phone/tablet/laptop/browser; callers scale the result into a box.
# ---------------------------------------------------------------------------------------------
DEVICE_COLORS = {"body": "1B1D22", "edge": "3A3F47", "screen": "000000", "camera": "2E3238",
                 "base": "C9CDD3", "notch": "A9AEB6", "chrome": "E9ECEF", "dot": "C3C7CD",
                 "pill": "FFFFFF", "web": "FFFFFF"}
DEVICE_AR = {"phone": (0.42, 0.62), "tablet": (0.62, 1.6), "laptop": (1.3, 1.8), "browser": (0.5, 3.2)}
DEVICE_ROW_HEIGHT = {"laptop": 1.0, "browser": 1.0, "tablet": 0.86, "phone": 0.74}


def device_geometry(device, img_ar):
    """Parts of a device frame for an image of aspect img_ar (w/h). Returns
    {"W", "H", "parts": [{"kind", "x", "y", "w", "h", "r", ...}], "screen": part}."""
    lo, hi = DEVICE_AR.get(device, (0.5, 3.2))
    a = min(hi, max(lo, img_ar or 1.0))
    P = []
    if device in ("phone", "tablet"):
        sw, sh = 1.0, 1.0 / a
        b = 0.05 if device == "phone" else 0.045 * min(sw, sh)
        W, H = sw + 2 * b, sh + 2 * b
        rb = (0.15 if device == "phone" else 0.06) * min(W, H)
        P.append({"kind": "body", "x": 0, "y": 0, "w": W, "h": H, "r": rb})
        scr = {"kind": "screen", "x": b, "y": b, "w": sw, "h": sh, "r": max(0.0, rb - b * 0.9)}
        P.append(scr)
        cr = 0.022 if device == "phone" else 0.012
        cy = b + 0.035 if device == "phone" else b / 2
        P.append({"kind": "camera", "x": W / 2 - cr, "y": cy - cr, "w": 2 * cr, "h": 2 * cr, "r": cr})
    elif device == "laptop":
        sw, sh = 1.0, 1.0 / a
        b, bt = 0.028, 0.042
        lw, lh = sw + 2 * b, sh + b + bt
        bw, bh = lw * 1.16, 0.034
        W, H = bw, lh + bh
        lx = (W - lw) / 2
        P.append({"kind": "body", "x": lx, "y": 0, "w": lw, "h": lh, "r": 0.03})
        scr = {"kind": "screen", "x": lx + b, "y": bt, "w": sw, "h": sh, "r": 0.004}
        P.append(scr)
        P.append({"kind": "camera", "x": W / 2 - 0.006, "y": bt / 2 - 0.006, "w": 0.012, "h": 0.012, "r": 0.006})
        P.append({"kind": "base", "x": 0, "y": lh, "w": bw, "h": bh, "r": 0.016})
        P.append({"kind": "notch", "x": W / 2 - 0.08, "y": lh, "w": 0.16, "h": bh * 0.38, "r": 0.008})
    else:  # browser
        bar = 0.062
        W, H = 1.0, bar + 1.0 / a
        P.append({"kind": "chrome", "x": 0, "y": 0, "w": W, "h": H, "r": 0.016})
        for i in range(3):
            P.append({"kind": "dot", "x": 0.022 + i * 0.022 - 0.0065, "y": bar / 2 - 0.0065, "w": 0.013, "h": 0.013, "r": 0.0065})
        P.append({"kind": "pill", "x": 0.25, "y": bar * 0.22, "w": 0.5, "h": bar * 0.56, "r": bar * 0.28})
        scr = {"kind": "screen", "x": 0, "y": bar, "w": 1.0, "h": 1.0 / a, "r": 0.0}
        P.append(scr)
    return {"W": W, "H": H, "parts": P, "screen": scr, "device": device}


def device_row(items, rtl=False, gap=0.06, arrangement="row"):
    """Lay out up to three device frames side by side on one baseline.
    items: [{"device", "ar", ...}] -> (W, H, [(item, geometry, x, y, scale)]) in row units.
    Heights follow a rough real-world ratio (a phone is smaller than a laptop); the first item sits
    at the reading start (right in RTL)."""
    if arrangement == "overlap" and len(items) == 2:
        # Hero device (first) with the second overlapping its bottom start corner (left in LTR,
        # right in RTL): the "same product on desktop and phone" composition seen in launch keynotes.
        ga, gb = (device_geometry(it.get("device", "phone"), it.get("ar")) for it in items)
        sa = DEVICE_ROW_HEIGHT.get(ga["device"], 1.0) / ga["H"]
        sb = 0.8 * DEVICE_ROW_HEIGHT.get(gb["device"], 1.0) / gb["H"]
        wa, wb = ga["W"] * sa, gb["W"] * sb
        H = max(ga["H"] * sa, gb["H"] * sb * 1.06)
        if rtl:
            xa, xb = 0.0, wa - wb * 0.55
        else:
            xa, xb = wb * 0.55, 0.0
        W = max(xa + wa, xb + wb)
        return W, H, [(items[0], ga, xa, H - ga["H"] * sa, sa), (items[1], gb, xb, H - gb["H"] * sb, sb)]
    placed, x = [], 0.0
    seq = list(reversed(items)) if rtl else list(items)
    for it in seq:
        g = device_geometry(it.get("device", "phone"), it.get("ar"))
        sc = DEVICE_ROW_HEIGHT.get(g["device"], 1.0) / g["H"]
        placed.append([it, g, x, 0.0, sc])
        x += g["W"] * sc + gap
    W = max(0.0, x - gap)
    H = max((g["H"] * sc for _, g, _, _, sc in placed), default=1.0)
    for p in placed:
        p[3] = H - p[1]["H"] * p[4]  # bottom-align
    return W, H, [tuple(p) for p in placed]


def loupe_geometry(screen, img_ar, region, mag=2.2):
    """A round magnifier over one region of the screenshot (the static twin of a region zoom).
    screen: the device's screen part; region: {"x","y","w","h"} as fractions of the screenshot.
    Returns {"cx","cy","d", "img": (x, y, w, h) of the magnified image, "crop": (l, t, r, b) fractions}
    in screen units, or None."""
    if not region:
        return None
    sx, sy, sw, sh = screen["x"], screen["y"], screen["w"], screen["h"]
    ar = img_ar or (sw / sh)
    iw, ih = (sw, sw / ar) if ar > sw / sh else (sh * ar, sh)          # contain, as the renderers draw it
    ix, iy = sx + (sw - iw) / 2, sy + (sh - ih) / 2
    rx, ry = float(region.get("x", 0.4)), float(region.get("y", 0.4))
    rw, rh = float(region.get("w", 0.2)), float(region.get("h", 0.2))
    side = max(rw * iw, rh * ih)                                        # square window onto the image
    d = min(side * mag, 0.62 * min(sw, sh))
    m = d / side
    rcx, rcy = ix + (rx + rw / 2) * iw, iy + (ry + rh / 2) * ih
    half = side / 2
    rcx = min(max(rcx, ix + half), ix + iw - half)                      # keep the window inside the image
    rcy = min(max(rcy, iy + half), iy + ih - half)
    cx = min(max(rcx, sx + d / 2), sx + sw - d / 2)                     # keep the lens on the screen
    cy = min(max(rcy, sy + d / 2), sy + sh - d / 2)
    img = (cx - (rcx - ix) * m, cy - (rcy - iy) * m, iw * m, ih * m)
    crop = ((rcx - half - ix) / iw, (rcy - half - iy) / ih, (ix + iw - rcx - half) / iw, (iy + ih - rcy - half) / ih)
    return {"cx": cx, "cy": cy, "d": d, "img": img, "crop": crop}


def image_ar(path):
    """Width/height of an image file (raster via Pillow, SVG via its viewBox/width/height); None if unknown."""
    if not path or not os.path.exists(path):
        return None
    try:
        if path.lower().endswith(".svg"):
            with open(path, encoding="utf-8", errors="ignore") as f:
                head = f.read(4000)
            m = re.search(r'viewBox="\s*[-\d.]+[\s,]+[-\d.]+[\s,]+([\d.]+)[\s,]+([\d.]+)', head)
            if m and float(m.group(2)):
                return float(m.group(1)) / float(m.group(2))
            return None
        from PIL import Image
        with Image.open(path) as im:
            return im.size[0] / float(im.size[1])
    except Exception:
        return None


def exhibit_devices(ex):
    """Normalise exhibit.device / exhibit.devices into [{"device", "ref", "label", "alt"}] (empty if none)."""
    ex = ex or {}
    if ex.get("devices"):
        return [d for d in ex["devices"] if d.get("device") in DEVICES and d.get("ref")][:3]
    if ex.get("device") in DEVICES and ex.get("ref") and ex.get("type") in ("screenshot", "image"):
        return [{"device": ex["device"], "ref": ex["ref"], "label": "", "alt": ex.get("alt", ""),
                 "loupe": ex.get("loupe")}]
    return []


# ---------------------------------------------------------------------------------------------
# Localised UI strings the renderers print (sources pages, quiz controls, credits).
# ---------------------------------------------------------------------------------------------
STRINGS = {
    "en": {"sources": "Sources & credits", "source": "Source", "sourcesShort": "Sources",
           "credit": "Image", "accessed": "accessed", "answer": "Answer", "correct": "Correct.",
           "incorrect": "Not quite.", "reveal": "Reveal answer", "poll": "Local poll: counts on this device only",
           "back": "Back to the question", "usedOn": "slide", "license": "License", "try": "Choose an answer",
           "demo": "Demo", "activity": "Activity", "question": "Question", "cont": "cont.",
           "goBack": "Back", "next": "Next", "notes": "Notes", "end": "End", "step": "step",
           "presenter": "Presenter", "help": "Keys"},
    "he": {"sources": "מקורות וקרדיטים", "source": "מקור", "sourcesShort": "מקורות",
           "credit": "תמונה", "accessed": "נבדק", "answer": "תשובה", "correct": "נכון.",
           "incorrect": "לא בדיוק.", "reveal": "חשיפת התשובה", "poll": "סקר מקומי: נספר במכשיר הזה בלבד",
           "back": "חזרה לשאלה", "usedOn": "שקף", "license": "רישיון", "try": "בחרו תשובה",
           "demo": "הדגמה", "activity": "פעילות", "question": "שאלה", "cont": "המשך",
           "goBack": "חזרה", "next": "הבא", "notes": "הערות", "end": "סוף", "step": "צעד",
           "presenter": "מסך מציג", "help": "מקשים"},
}


def strings(lang):
    return {**STRINGS["en"], **STRINGS.get((lang or "en").split("-")[0], {})}


# ---------------------------------------------------------------------------------------------
# Load + normalise (backward compatible: old blueprints and briefs keep working)
# ---------------------------------------------------------------------------------------------
def load(path):
    with open(path, encoding="utf-8") as f:
        return normalise(json.load(f), base_dir=os.path.dirname(os.path.abspath(path)))


# ---------------------------------------------------------------------------------------------
# Themes: a named palette + font trio (+ Hebrew counterparts) + background + tokens, applied with
# design.theme. Shipped themes live in shared/themes/catalog.json; a user's own themes are single
# JSON files of the same shape in <blueprint dir>/themes/, ~/.presentation-studio/themes/ or any
# directory listed in $PRESENTATION_THEMES. Explicit design.* fields always win over the theme.
# ---------------------------------------------------------------------------------------------
THEME_CATALOG = os.path.join(HERE, "themes", "catalog.json")
USER_THEME_DIR = os.path.join(os.path.expanduser("~"), ".presentation-studio", "themes")


def theme_dirs(base_dir=None):
    dirs = [os.path.join(base_dir, "themes")] if base_dir else []
    dirs += [d for d in os.environ.get("PRESENTATION_THEMES", "").split(os.pathsep) if d]
    dirs.append(USER_THEME_DIR)
    return dirs


def list_themes(base_dir=None):
    """{id: theme}: shipped themes, then user themes (a user theme with a shipped id replaces it)."""
    out = {}
    if os.path.exists(THEME_CATALOG):
        with open(THEME_CATALOG, encoding="utf-8") as f:
            for th in json.load(f).get("themes", []):
                out[th["id"]] = dict(th, origin="shipped")
    for d in reversed(theme_dirs(base_dir)):
        if not os.path.isdir(d):
            continue
        for fn in sorted(os.listdir(d)):
            if not fn.endswith(".json"):
                continue
            try:
                with open(os.path.join(d, fn), encoding="utf-8") as f:
                    th = json.load(f)
            except (OSError, ValueError):
                continue
            if isinstance(th, dict) and th.get("id") and isinstance(th.get("palette"), dict):
                out[th["id"]] = dict(th, origin="user", file=os.path.join(d, fn))
    return out


def find_theme(theme_id, base_dir=None):
    return list_themes(base_dir).get(theme_id) if theme_id else None


PALETTE_KEYS = ("bg", "bgAlt", "ink", "mute", "accent", "accent2", "hair", "dark")
TOKEN_NAMES = ("titleScale", "titleWeight", "coverAlign", "motif", "frame", "margin", "kicker", "lightBg",
               "bodyScale", "radius", "bgLight", "bgDark")


def _contrast(a, b):
    def lum(h):
        h = str(h).lstrip("#")
        c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def theme_errors(th):
    """(errors, warnings) for a theme dict (shipped or user-made)."""
    errors, warnings = [], []
    if not isinstance(th, dict):
        return ["theme is not a JSON object"], []
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,47}", str(th.get("id", ""))):
        errors.append("id: lower-case letters, digits and '-' only (max 48)")
    if not th.get("name"):
        errors.append("name: required")
    pal = th.get("palette") or {}
    for k in PALETTE_KEYS:
        if not re.fullmatch(r"#?[0-9A-Fa-f]{6}", str(pal.get(k, ""))):
            errors.append("palette.%s: 6-digit hex colour required" % k)
    if not errors:
        if _contrast(pal["ink"], pal["bg"]) < 4.5:
            warnings.append("palette: ink on bg contrast %.1f:1 is below 4.5:1" % _contrast(pal["ink"], pal["bg"]))
        if _contrast(pal["accent"], pal["bg"]) < 3:
            warnings.append("palette: accent on bg contrast %.1f:1 is below 3:1 (accent is used for text)" % _contrast(pal["accent"], pal["bg"]))
        if _contrast("FFFFFF", pal["dark"]) < 4.5:
            warnings.append("palette: white text on dark is only %.1f:1" % _contrast("FFFFFF", pal["dark"]))
    for key in ("fonts", "fontsHe"):
        for role, name in (th.get(key) or {}).items():
            if role not in ("display", "body", "mono"):
                errors.append("%s.%s: roles are display, body, mono" % (key, role))
            elif not font_family(name):
                warnings.append("%s.%s: '%s' is not in the font catalog; it will only show if installed" % (key, role, name))
    if th.get("fontsHe"):
        for role in ("display", "body"):
            n = (th["fontsHe"] or {}).get(role)
            if n and font_family(n) and not font_family(n).get("hebrew"):
                warnings.append("fontsHe.%s: '%s' has no Hebrew glyphs" % (role, n))
    bg = th.get("background")
    if bg is not None and not isinstance(bg, (str, dict)):
        errors.append("background: a kind string or {light, dark}")
    for k in (th.get("tokens") or {}):
        if k not in TOKEN_NAMES:
            errors.append("tokens.%s: unknown token (known: %s)" % (k, ", ".join(TOKEN_NAMES)))
    return errors, warnings


def apply_theme(design, theme, hebrew=False):
    """Return design with the theme's values filled in under any explicit design.* values."""
    d = dict(design or {})
    d.setdefault("system", theme.get("base") or "custom")
    d["palette"] = {**{k: str(v).lstrip("#").upper() for k, v in (theme.get("palette") or {}).items()},
                    **(design.get("palette") or {})}
    if not design.get("fontPairing") or design.get("fonts"):
        fonts = (theme.get("fontsHe") if hebrew else None) or theme.get("fonts") or {}
        d["fonts"] = {**fonts, **(design.get("fonts") or {})}
    if theme.get("background") and not design.get("background"):
        d["background"] = theme["background"]
    d["tokens"] = {**(theme.get("tokens") or {}), **(design.get("tokens") or {})}
    return d


def normalise(bp, base_dir=None):
    bp = copy.deepcopy(bp)
    meta = bp.setdefault("meta", {})
    meta.setdefault("language", "en")
    if "rtl" not in meta:
        meta["rtl"] = meta["language"].split("-")[0] in RTL_LANGS
    design = bp.get("design") or {}
    if design.get("theme"):
        th = find_theme(design["theme"], base_dir)
        if th:
            bp["design"] = apply_theme(design, th, hebrew=meta["language"].split("-")[0] == "he")
    aud = meta.get("audience")
    if isinstance(aud, dict) and "profile" not in aud and aud.get("who"):
        aud["profile"] = aud["who"]
    bp.setdefault("slides", [])
    bp.setdefault("assets", [])
    bp.setdefault("sources", [])
    return bp


def is_safe_url(u):
    return isinstance(u, str) and re.match(r"^https?://[^\s<>\"']+$", u) is not None


# ---------------------------------------------------------------------------------------------
# Validation: schema + cross-references
# ---------------------------------------------------------------------------------------------
def code_errors(data, base_dir, where):
    """A code exhibit must load from its file and parse (shared/codeblock.py); steps/focus/explain must point inside it."""
    import codeblock as cb   # noqa: E402
    try:
        code, lang, _, first = cb.load(data, base_dir)
    except (OSError, ValueError) as e:
        return ["%s: code exhibit: %s" % (where, e)]
    out = []
    near = os.path.join(base_dir, data["src"]) if data.get("src") else base_dir
    ok, msg = cb.check(code, lang, data.get("check", "auto"), near=near)
    if not ok:
        out.append("%s: code exhibit (%s) does not parse: %s" % (where, data.get("src") or "inline", msg))
    last = first + code.count("\n")
    for k, st in enumerate(data.get("steps") or []):
        bad = [n for n in cb.parse_ranges(st.get("lines")) if not first <= n <= last]
        if bad:
            out.append("%s: code steps[%d].lines %s outside the shown lines %d-%d" % (where, k, st.get("lines"), first, last))
    for needle in (data.get("explain") or {}):
        if needle not in code:
            out.append("%s: code explain token %r does not occur in the code" % (where, needle))
    return out


def react_errors(data, base_dir, where):
    """A live React exhibit needs its bundle (built from the project) and a stage id the bundle registers."""
    b, m = data.get("bundle"), data.get("mount")
    if not b or not m:
        return ["%s: react exhibit needs data.bundle (the built demo script) and data.mount (a stage id)" % where]
    p = os.path.join(base_dir, b)
    if not os.path.exists(p):
        return ["%s: react bundle %s not found (build it from the project, e.g. npm run bundle)" % (where, b)]
    txt = open(p, encoding="utf-8").read()
    if ('"%s"' % m) not in txt and ("'%s'" % m) not in txt:
        return ["%s: react bundle %s does not register stage %r" % (where, b, m)]
    return []


def validate(bp, assets_dir=None):
    """Return (errors, warnings). Errors make the blueprint inconsistent; warnings are quality hints."""
    errors, warnings = [], []
    try:
        import jsonschema  # optional
        with open(SCHEMA_PATH, encoding="utf-8") as f:
            schema = json.load(f)
        v = jsonschema.Draft7Validator(schema)
        for e in sorted(v.iter_errors(bp), key=lambda e: list(e.path)):
            loc = "/".join(str(p) for p in e.path) or "(root)"
            errors.append("schema: %s: %s" % (loc, e.message))
    except ImportError:
        warnings.append("jsonschema not installed: schema check skipped (cross-reference checks still ran)")

    tid = (bp.get("design") or {}).get("theme")
    if tid and not find_theme(tid, assets_dir):
        warnings.append("design.theme '%s' is not a shipped or user theme; the system defaults are used" % tid)

    slides = bp.get("slides", [])
    slide_ids = [s.get("id") for s in slides]
    dup = {i for i in slide_ids if slide_ids.count(i) > 1}
    for i in sorted(x for x in dup if x):
        errors.append("slides: duplicate slide id '%s'" % i)
    sid = set(slide_ids)

    src_ids = [s.get("id") for s in bp.get("sources", [])]
    for i in sorted({x for x in src_ids if src_ids.count(x) > 1}):
        errors.append("sources: duplicate source id '%s'" % i)
    srcs = set(src_ids)

    asset_ids = [a.get("id") for a in bp.get("assets", [])]
    for i in sorted({x for x in asset_ids if asset_ids.count(x) > 1}):
        errors.append("assets: duplicate asset id '%s'" % i)
    aset = set(asset_ids)

    sec_ids = {s.get("id") for s in bp.get("sections", [])}
    for sec in bp.get("sections", []):
        for x in sec.get("slideIds", []):
            if x not in sid:
                errors.append("sections[%s]: slideIds references unknown slide '%s'" % (sec.get("id"), x))

    def asset_ref_ok(ref, where):
        if not ref:
            return
        if ref in aset:
            return
        if assets_dir and os.path.exists(ref if os.path.isabs(ref) else os.path.join(assets_dir, ref)):
            return  # legacy: a bare path is still allowed
        if "/" in ref or "." in ref:
            warnings.append("%s: '%s' is a path, not an assets[] id; credit/licence can't be tracked" % (where, ref))
        else:
            errors.append("%s: references unknown asset '%s'" % (where, ref))

    for s in slides:
        w = "slide '%s'" % s.get("id")
        if s.get("section") and sec_ids and s["section"] not in sec_ids:
            errors.append("%s: section '%s' is not in sections[]" % (w, s["section"]))
        for c in s.get("citations", []) or []:
            if c.get("sourceId") not in srcs:
                errors.append("%s: citation sourceId '%s' does not resolve to sources[]" % (w, c.get("sourceId")))
        ex = s.get("exhibit") or {}
        if ex.get("type") in ("image", "screenshot") and not ex.get("devices"):
            asset_ref_ok(ex.get("ref"), w + " exhibit.ref")
        for k, dv in enumerate(ex.get("devices") or []):
            asset_ref_ok(dv.get("ref"), w + " exhibit.devices[%d].ref" % k)
        if (ex.get("device") not in (None, "none") or ex.get("devices")) and ex.get("type") not in ("screenshot", "image"):
            warnings.append("%s: exhibit.device/devices only frame screenshots or images (type is '%s')" % (w, ex.get("type")))
        if len(ex.get("devices") or []) > 3:
            warnings.append("%s: more than 3 devices in one exhibit; only the first 3 are drawn" % w)
        if ex.get("type") == "code" and isinstance(ex.get("data"), dict):
            errors.extend(code_errors(ex["data"], assets_dir or ".", w))
        if ex.get("type") == "react":
            errors.extend(react_errors(ex.get("data") or {}, assets_dir or ".", w))
        if ex.get("type") == "playground":
            import playground as _pg   # noqa: E402 - optional engine, only for decks that use it
            errors.extend("%s: %s" % (w, e) for e in _pg.check(ex.get("data") or {}, assets_dir or "."))
        bg = s.get("background") or {}
        asset_ref_ok(bg.get("assetRef"), w + " background.assetRef")
        if ex.get("type") == "chart":
            d = ex.get("data") or {}
            k = d.get("kind", "column")
            if k in ("column", "bar", "line"):
                n = len(d.get("categories", []))
                for se in d.get("series", []):
                    if len(se.get("values", [])) != n:
                        errors.append("%s: chart series '%s' has %d values for %d categories"
                                      % (w, se.get("name", ""), len(se.get("values", [])), n))
                if k in ("column", "bar") and d.get("yMin") not in (None, 0):
                    warnings.append("%s: bar/column chart with a non-zero baseline exaggerates differences" % w)
            if not d.get("unit") and k != "scatter" and not ex.get("bigNumber"):
                warnings.append("%s: chart has no unit" % w)
        if s.get("layout") == "big-number" and not (ex.get("bigNumber") or {}).get("value"):
            warnings.append("%s: layout big-number without exhibit.bigNumber.value" % w)
        eng = s.get("engagement") or {}
        opts = [o.get("id") for o in eng.get("options", []) or []]
        if len(opts) != len(set(opts)):
            errors.append("%s: engagement option ids are not unique" % w)
        if eng.get("correctOptionId") and eng["correctOptionId"] not in opts:
            errors.append("%s: correctOptionId '%s' is not one of the options" % (w, eng["correctOptionId"]))
        if eng.get("assetRef"):
            asset_ref_ok(eng["assetRef"], w + " engagement.assetRef")
        if len(s.get("bullets", []) or []) > 3:
            warnings.append("%s: more than 3 bullets" % w)
        words = sum(len((b.get("text", "") + " " + b.get("lead", "")).split()) for b in s.get("bullets", []) or [])
        if words > 45:
            warnings.append("%s: ~%d words of body text (target <= 40)" % (w, words))

    nav = bp.get("navigation") or {}
    if nav.get("hubSlideId") and nav["hubSlideId"] not in sid:
        errors.append("navigation.hubSlideId '%s' is not a slide" % nav["hubSlideId"])
    for z in nav.get("zoomTargets", []) or []:
        if z not in sid:
            errors.append("navigation.zoomTargets: '%s' is not a slide" % z)

    for a in bp.get("assets", []):
        if a.get("kind") in ("photo", "image", "icon", "illustration") and not (a.get("credit") or a.get("license") or a.get("creator")):
            warnings.append("asset '%s': no credit/license recorded" % a.get("id"))
        if a.get("sourceUrl") and not is_safe_url(a["sourceUrl"]):
            errors.append("asset '%s': sourceUrl is not an http(s) URL" % a.get("id"))
    for s in bp.get("sources", []):
        if s.get("url") and not is_safe_url(s["url"]):
            errors.append("source '%s': url is not an http(s) URL" % s.get("id"))
    for s in slides:
        w = "slide '%s'" % s.get("id")
        for k, ln in enumerate(s.get("links") or []):
            if ln.get("to") not in sid and ln.get("kind") != "back":
                errors.append("%s: links[%d].to '%s' is not a slide" % (w, k, ln.get("to")))
        if len(s.get("links") or []) > 9:
            warnings.append("%s: more than 9 links; only 1-9 have keys" % w)
        pl = (s.get("animation") or {}).get("place") or {}
        if pl.get("parent") and pl["parent"] not in sid:
            errors.append("%s: animation.place.parent '%s' is not a slide" % (w, pl["parent"]))
    par = {s.get("id"): ((s.get("animation") or {}).get("place") or {}).get("parent") for s in slides}
    for i0 in par:
        seen, cur = set(), i0
        while cur and par.get(cur):
            if cur in seen:
                errors.append("animation.place.parent forms a cycle through '%s'" % i0)
                break
            seen.add(cur)
            cur = par[cur]
    nav = bp.get("navigation") or {}
    if nav.get("mode") == "canvas" and (nav.get("canvas") or {}).get("layout") == "manual":
        miss = [s.get("id") for s in slides if not (s.get("animation") or {}).get("place")]
        if miss:
            warnings.append("navigation.canvas.layout is manual but %d slide(s) have no animation.place "
                            "(auto-placed): %s" % (len(miss), ", ".join(miss[:5])))
    if nav.get("startSlideId") and nav["startSlideId"] not in sid:
        errors.append("navigation.startSlideId '%s' is not a slide" % nav["startSlideId"])
    warnings.extend(kfd_warnings(bp))
    return errors, warnings


# ---------------------------------------------------------------------------------------------
# Canvas (non-linear) layout: every slide gets a place in one shared space. Pixels, slide centres.
# ---------------------------------------------------------------------------------------------
SW, SH = 1920, 1080


def _boxes_overlap(a, b, pad):
    return not (a[2] + pad <= b[0] or b[2] + pad <= a[0] or a[3] + pad <= b[1] or b[3] + pad <= a[1])


def canvas_positions(bp, slides):
    """[{x, y, z, s, r, tx, ty}] per slide (centre in px; s scale; r/tx/ty degrees).
    Auto layout: the opening slides (cover, agenda/hub) in a centre row, each section as a row of
    slides on a ring around it, closing/generated slides in a row underneath. Any slide with
    animation.place overrides its spot; place.parent nests it inside another slide (a detail)."""
    nav = bp.get("navigation") or {}
    cv = nav.get("canvas") or {}
    gap = float(cv.get("spacing", 0.35)) * SW
    rtl = bool((bp.get("meta") or {}).get("rtl"))
    ids = [s.get("id") for s in slides]
    sec_of = {}
    for sec in bp.get("sections", []):
        for x in sec.get("slideIds", []):
            sec_of.setdefault(x, sec.get("id"))
    for s in slides:
        if s.get("section") and s.get("id") not in sec_of:
            sec_of[s["id"]] = s["section"]
    nested = {i for i, sl in enumerate(slides) if ((sl.get("animation") or {}).get("place") or {}).get("parent")}
    first_sec = next((i for i, x in enumerate(ids) if x in sec_of), len(ids))
    head = [i for i in range(first_sec) if ids[i] not in sec_of and i not in nested]
    groups, order = {}, []
    for i, x in enumerate(ids):
        g = sec_of.get(x)
        if g and i not in nested:
            if g not in groups:
                groups[g] = []
                order.append(g)
            groups[g].append(i)
    tail = [i for i in range(first_sec, len(ids)) if ids[i] not in sec_of and i not in nested]
    pos = [None] * len(slides)
    step = SW + gap
    direction = -1 if rtl else 1

    def row(idx, cx, cy):
        n = len(idx)
        for k, i in enumerate(idx):
            pos[i] = {"x": cx + direction * (k - (n - 1) / 2.0) * step, "y": cy}

    if not groups:  # no sections: a reading-order grid, 4 per row
        flat = [i for i in range(len(slides)) if i not in nested]
        for k, i in enumerate(flat):
            pos[i] = {"x": direction * (k % 4) * step, "y": (k // 4) * (SH + gap)}
    else:
        row(head, 0, 0)
        hb = (-(len(head) * step) / 2.0, -SH / 2.0, (len(head) * step) / 2.0, SH / 2.0) if head else (0, 0, 0, 0)
        n = len(order)
        widths = [len(groups[g]) * step - gap for g in order]
        rx, ry = max(max(widths), SW) * 0.9 + gap, SH * 1.6 + gap
        for _ in range(40):
            centres, boxes = [], []
            for k, g in enumerate(order):
                th = math.radians(-90 + 360.0 * k / n) if n > 1 else math.radians(90)
                cx, cy = direction * rx * math.cos(th), ry * math.sin(th)
                centres.append((cx, cy))
                boxes.append((cx - widths[k] / 2, cy - SH / 2, cx + widths[k] / 2, cy + SH / 2))
            bad = any(_boxes_overlap(boxes[a], boxes[b], gap) for a in range(n) for b in range(a + 1, n))
            bad = bad or (head and any(_boxes_overlap(b, hb, gap) for b in boxes))
            if not bad:
                break
            rx, ry = rx * 1.15, ry * 1.15
        for k, g in enumerate(order):
            row(groups[g], *centres[k])
        if tail:
            low = max(b[3] for b in boxes + ([hb] if head else []))
            row(tail, 0, low + gap + SH / 2.0)
    pos = [p or {"x": 0.0, "y": 0.0} for p in pos]
    for p in pos:
        p.update({"z": 0, "s": 1.0, "r": 0, "tx": 0, "ty": 0})
    # explicit places (resolved parent-first)
    byid = {x: i for i, x in enumerate(ids)}
    placed = {}

    def resolve(i, depth=0):
        if i in placed or depth > 20:
            return
        pl = (slides[i].get("animation") or {}).get("place")
        if not pl:
            placed[i] = True
            return
        par = byid.get(pl.get("parent")) if pl.get("parent") else None
        if par is not None and par != i:
            resolve(par, depth + 1)
            P = pos[par]
            lx, ly = float(pl.get("x", 0)) * SW * P["s"], float(pl.get("y", 0)) * SH * P["s"]
            a = math.radians(P["r"])
            pos[i]["x"] = P["x"] + lx * math.cos(a) - ly * math.sin(a)
            pos[i]["y"] = P["y"] + lx * math.sin(a) + ly * math.cos(a)
            pos[i]["s"] = P["s"] * float(pl.get("scale", 0.25))
            pos[i]["r"] = P["r"] + float(pl.get("rotate", 0))
            pos[i]["z"] = P["z"] + float(pl.get("z", 0)) * SW
        else:
            if "x" in pl:
                pos[i]["x"] = float(pl["x"]) * SW
            if "y" in pl:
                pos[i]["y"] = float(pl["y"]) * SH
            pos[i]["s"] = float(pl.get("scale", 1))
            pos[i]["r"] = float(pl.get("rotate", 0))
            pos[i]["z"] = float(pl.get("z", 0)) * SW
        if cv.get("depth"):
            pos[i]["tx"], pos[i]["ty"] = float(pl.get("tiltX", 0)), float(pl.get("tiltY", 0))
        placed[i] = True

    for i in range(len(slides)):
        resolve(i)
    return [{k: round(v, 2) for k, v in p.items()} for p in pos]


# ---------------------------------------------------------------------------------------------
# Know / Feel / Do arc (narrative.objectives + slide.intent). All checks are warnings, and they
# only run when the deck uses the layer, so older blueprints are untouched.
# ---------------------------------------------------------------------------------------------
KFD_TYPES = ("know", "feel", "do")
ARC_SKIP_ROLES = ("references", "appendix")
MAX_KNOW_RUN = 4          # ~4-5 minutes of pure information before attention sags
VAGUE_DO = ("understand", "know", "be aware", "appreciate", "learn about", "think about", "consider",
            "להבין", "לדעת", "להכיר", "להיות מודע", "לחשוב על", "להעריך")


def kfd_arc(bp):
    """[(index, slide_id, type|None, energy|None, device)] for the slides on the arc."""
    out = []
    for i, s in enumerate(bp.get("slides", []), 1):
        if s.get("role") in ARC_SKIP_ROLES:
            continue
        it = s.get("intent") or {}
        out.append((i, s.get("id"), it.get("type"), it.get("energy"), it.get("device", "")))
    return out


def kfd_warnings(bp):
    obj = (bp.get("narrative") or {}).get("objectives") or {}
    slides = [s for s in bp.get("slides", []) if s.get("role") not in ARC_SKIP_ROLES]
    tagged = [s for s in slides if (s.get("intent") or {}).get("type")]
    if not obj and not tagged:
        return []
    w = []
    if len(obj.get("know") or []) > 3:
        w.append("kfd: %d 'know' objectives; an audience keeps about 3, move the rest to the appendix"
                 % len(obj["know"]))
    do = obj.get("do") or {}
    act = (do.get("action") or "").strip().lower()
    if obj and not act:
        w.append("kfd: narrative.objectives.do.action is empty; a talk without a 'do' is a document")
    elif act and any(act == v or act.startswith(v + " ") for v in VAGUE_DO):
        w.append("kfd: objectives.do.action '%s' is not observable; name something they will do" % do["action"])
    if obj and not tagged:
        w.append("kfd: narrative.objectives is set but no slide has intent.type; the arc can't be checked")
        return w
    types = [s["intent"]["type"] for s in tagged]
    for t in ("feel", "do"):
        if t not in types:
            w.append("kfd: no '%s' slide; the deck informs but %s" % (
                t, "moves no one" if t == "feel" else "asks for no action"))
    last = tagged[-1]
    if last["intent"]["type"] != "do":
        w.append("kfd: the last beat (slide '%s') is '%s'; end on a 'do' (the first step, the ask)"
                 % (last.get("id"), last["intent"]["type"]))
    run = []
    for s in slides + [None]:
        it = (s or {}).get("intent") or {}
        eng = ((s or {}).get("engagement") or {}).get("type", "none")
        if s is not None and it.get("type") == "know" and eng in (None, "none"):
            run.append(s.get("id"))
            continue
        if len(run) > MAX_KNOW_RUN:
            w.append("kfd: %d 'know' slides in a row ('%s' .. '%s') with no feel/do beat or engagement"
                     % (len(run), run[0], run[-1]))
        run = []
    for k, _ in enumerate(obj.get("know") or []):
        served = [s for s in tagged if "know:%d" % k in (s["intent"].get("serves") or [])]
        if any(s["intent"].get("serves") for s in tagged) and not served:
            w.append("kfd: objectives.know[%d] is served by no slide (intent.serves)" % k)
    for sec in bp.get("sections", []):
        ids = set(sec.get("slideIds", []))
        ts = [s["intent"]["type"] for s in tagged if s.get("id") in ids or s.get("section") == sec.get("id")]
        if len(ts) >= 3 and "feel" not in ts:
            w.append("kfd: section '%s' has %d slides and no 'feel' beat (give it a payoff)" % (sec.get("id"), len(ts)))
    energies = [s["intent"].get("energy") for s in tagged if s["intent"].get("energy")]
    if len(energies) >= 6 and max(energies) - min(energies) <= 1:
        w.append("kfd: energy curve is flat (%d..%d); give each section a peak and a rest"
                 % (min(energies), max(energies)))
    for s in tagged:
        if s["intent"]["type"] == "feel" and not s["intent"].get("device"):
            w.append("kfd: slide '%s' is 'feel' with no device (story, contrast, human, surprise, stakes, vision…)"
                     % s.get("id"))
    return w


# ---------------------------------------------------------------------------------------------
# Assets: one resolver, stable collision-free output names, SVG/raster fallbacks
# ---------------------------------------------------------------------------------------------
def _slug(s):
    s = re.sub(r"[^A-Za-z0-9_-]+", "-", s or "").strip("-")
    return s[:40] or "asset"


class Assets:
    def __init__(self, bp, assets_dir):
        self.bp = bp
        self.dir = assets_dir
        self.by_id = {a["id"]: a for a in bp.get("assets", []) if a.get("id")}
        self.warnings = []

    def _abs(self, p):
        if not p:
            return None
        q = p if os.path.isabs(p) else os.path.join(self.dir, p)
        return q if os.path.exists(q) else None

    def record(self, ref):
        return self.by_id.get(ref)

    def candidates(self, ref):
        """Existing files for a ref (asset id or legacy path), primary first then fallbackPath."""
        a = self.by_id.get(ref)
        out = []
        if a:
            for k in ("path", "fallbackPath"):
                p = self._abs(a.get(k))
                if p:
                    out.append(p)
        else:
            p = self._abs(ref)
            if p:
                out.append(p)
        return out

    def file_for(self, ref, raster_only=False):
        """Best existing file for ref. raster_only=True skips SVG (python-pptx can't place SVG)."""
        if not ref:
            return None
        cands = self.candidates(ref)
        if raster_only:
            ras = [c for c in cands if os.path.splitext(c)[1].lower() in RASTER_EXT]
            if cands and not ras:
                self.warnings.append("asset '%s': only SVG available and no raster fallbackPath; placeholder used" % ref)
            return ras[0] if ras else None
        if not cands:
            self.warnings.append("asset '%s': file not found" % ref)
        return cands[0] if cands else None

    @staticmethod
    def dest_name(ref, src):
        """Stable, collision-free output file name: <slug>-<content hash8><ext>."""
        h = hashlib.sha1(open(src, "rb").read()).hexdigest()[:8]
        stem = _slug(ref if ref and "/" not in ref and "." not in ref else os.path.splitext(os.path.basename(src))[0])
        return "%s-%s%s" % (stem, h, os.path.splitext(src)[1].lower())

    def alt(self, ref, fallback=""):
        a = self.by_id.get(ref) or {}
        return a.get("alt") or fallback


# ---------------------------------------------------------------------------------------------
# Sources, citations, credits
# ---------------------------------------------------------------------------------------------
def source_numbers(bp):
    """Deck-wide citation numbers by order of first citation (uncited sources numbered after)."""
    order = []
    for s in bp.get("slides", []):
        for c in s.get("citations", []) or []:
            if c.get("sourceId") and c["sourceId"] not in order:
                order.append(c["sourceId"])
    for s in bp.get("sources", []):
        if s.get("id") not in order:
            order.append(s.get("id"))
    return {sid: i + 1 for i, sid in enumerate(order)}


def _src_short(src):
    return src.get("shortTitle") or src.get("title") or src.get("id")


def slide_footer(bp, slide, assets_ids=()):
    """One short line for the slide foot: numbered citations + image credits on this slide."""
    S = strings(bp.get("meta", {}).get("language"))
    nums = source_numbers(bp)
    by = {s.get("id"): s for s in bp.get("sources", [])}
    parts = []
    seen = set()
    for c in slide.get("citations", []) or []:
        sid = c.get("sourceId")
        if sid not in by:
            continue
        key = (sid, c.get("locator"))
        if key in seen:
            continue
        seen.add(key)
        t = "[%d]%s %s" % (nums[sid], RLM if bp.get("meta", {}).get("rtl") else "", _src_short(by[sid]))
        if c.get("locator"):
            t += ", " + c["locator"]
        parts.append(t)
    cred = []
    for aid in assets_ids:
        a = next((x for x in bp.get("assets", []) if x.get("id") == aid), None)
        if a and (a.get("credit") or a.get("creator")):
            c = a.get("credit") or " / ".join(x for x in (a.get("creator"), a.get("provider")) if x)
            if c not in cred:
                cred.append(c)
    out = ""
    if parts:
        out = S["sourcesShort"] + ": " + " · ".join(parts)
    if cred:
        out += ("   " if out else "") + S["credit"] + ": " + " · ".join(cred)
    return out


def slide_asset_ids(slide):
    ids = []
    ex = slide.get("exhibit") or {}
    if ex.get("ref"):
        ids.append(ex["ref"])
    for dv in (ex.get("devices") or []):
        if dv.get("ref") and dv["ref"] not in ids:
            ids.append(dv["ref"])
    for r in (ex.get("assetRefs") or []):
        ids.append(r)
    bg = slide.get("background") or {}
    if bg.get("assetRef"):
        ids.append(bg["assetRef"])
    eng = slide.get("engagement") or {}
    if eng.get("assetRef"):
        ids.append(eng["assetRef"])
    return ids


def source_entries(bp):
    """Entries for sources pages: [{n, parts, url}] (n=None for image credits).
    Credits are deduped by (credit, sourceUrl, license) and keep the slide numbers that use them.
    Renderers join `parts` with an isolating separator (bidi-safe in RTL); see entry_text()."""
    meta = bp.get("meta", {})
    S = strings(meta.get("language"))
    nums = source_numbers(bp)
    entries = []
    for s in sorted(bp.get("sources", []), key=lambda s: nums.get(s.get("id"), 999)):
        parts = []
        if s.get("creator"):
            parts.append(s["creator"])
        t = s.get("title") or s.get("id")
        if s.get("publishedAt"):
            t += " (%s)" % s["publishedAt"]
        parts.append(t)
        f = s.get("file")
        loc = s.get("url") or ((f.get("name") or f.get("path")) if isinstance(f, dict) else f)
        if loc and not is_safe_url(loc):
            parts.append(str(loc))
        if s.get("accessedAt"):
            parts.append("%s %s" % (S["accessed"], s["accessedAt"]))
        if s.get("license"):
            parts.append("%s: %s" % (S["license"], s["license"]))
        entries.append({"n": nums.get(s.get("id")), "parts": parts,
                        "url": s.get("url") if is_safe_url(s.get("url")) else None})
    used = {}
    for i, sl in enumerate(bp.get("slides", []), 1):
        for aid in slide_asset_ids(sl):
            used.setdefault(aid, []).append(i)
    groups = {}
    for a in bp.get("assets", []):
        if not (a.get("credit") or a.get("creator") or a.get("license")):
            continue
        key = (a.get("credit") or a.get("creator"), a.get("sourceUrl"), a.get("license"))
        g = groups.setdefault(key, {"a": a, "slides": []})
        g["slides"].extend(used.get(a.get("id"), []))
    for (credit, url, lic), g in groups.items():
        a = g["a"]
        parts = [S["credit"] + ": " + (credit or "")]
        if a.get("provider") and a.get("provider") not in (credit or ""):
            parts.append(a["provider"])
        if lic:
            parts.append("%s: %s" % (S["license"], lic))
        if g["slides"]:
            parts.append("%s %s" % (S["usedOn"], ", ".join(str(x) for x in sorted(set(g["slides"])))))
        entries.append({"n": None, "parts": parts, "url": url if is_safe_url(url) else None})
    return entries


RLM = "\u200f"


LRM = "\u200e"


def url_label(u):
    """Readable link text: the URL without scheme or trailing slash."""
    return re.sub(r"^https?://(www\.)?", "", u or "").rstrip("/")


def entry_text(e, rtl=False):
    """Plain-text form of a source entry (without its link). In RTL the separators and the [n] carry
    RLM marks so the number stays at the reading start and English titles don't reorder the line."""
    sep = (RLM + " — " + RLM) if rtl else " — "
    num = ("[%d]" % e["n"] + (RLM if rtl else "") + " ") if e.get("n") else ""
    return num + sep.join(e["parts"])


def ltr(text, rtl):
    """Keep a Latin/number token (e.g. '179.9 ms', '-46.5%') in visual LTR order inside RTL text."""
    return (LRM + str(text) + LRM) if rtl else str(text)


# ---------------------------------------------------------------------------------------------
# Synthetic slides: quiz answers + sources pages, per target
# ---------------------------------------------------------------------------------------------
def _answer_slide(bp, sl):
    S = strings(bp.get("meta", {}).get("language"))
    eng = sl.get("engagement") or {}
    opts = {o.get("id"): o.get("text", "") for o in eng.get("options", []) or []}
    corr = opts.get(eng.get("correctOptionId"), "")
    fb = eng.get("feedback") or {}
    expl = fb.get(eng.get("correctOptionId")) or fb.get("correct") or fb.get("explanation") or ""
    return {"id": sl["id"] + "__answer", "section": sl.get("section"), "role": "concept", "layout": "statement",
            "dark": False, "kicker": S["answer"] + (" · " + sl.get("kicker") if sl.get("kicker") else ""),
            "actionTitle": corr, "bullets": [{"text": expl}] if expl else [],
            "citations": sl.get("citations", []), "_answerFor": sl["id"],
            "speakerNotes": eng.get("presenterCue", "")}


def expand_slides(bp, target):
    """Slides to render for a target: 'live' (HTML in the browser), 'print' (PDF), 'pptx'.
    Adds answer slides for quizzes where the format can't do live feedback, and sources pages
    built from sources[] / credited assets. Hand-written references slides are kept untouched."""
    meta = bp.get("meta", {})
    out, appendix = [], []
    self_read = meta.get("deliveryMode") == "self-read"
    for sl in bp.get("slides", []):
        out.append(sl)
        eng = sl.get("engagement") or {}
        if target in ("print", "pptx") and eng.get("correctOptionId"):
            place = eng.get("answerPlacement") or ("inline" if self_read else "next-slide")
            if place == "next-slide":
                out.append(_answer_slide(bp, sl))
            elif place == "appendix":
                appendix.append(_answer_slide(bp, sl))
    if meta.get("autoSources", True):
        entries = source_entries(bp)
        if entries:
            S = strings(meta.get("language"))
            per = int(meta.get("sourcesPerSlide", 7))
            chunks = [entries[i:i + per] for i in range(0, len(entries), per)]
            for k, ch in enumerate(chunks):
                appendix.append({"id": "_sources_%d" % (k + 1), "role": "references", "dark": False,
                                 "kicker": S["sources"] + ((" · %s %d" % (S["cont"], k + 1)) if k else ""),
                                 "actionTitle": S["sources"], "_entries": ch})
    return out + appendix


# ---------------------------------------------------------------------------------------------
# Charts: one normalised spec so HTML and PPTX show the same values, units and labels
# ---------------------------------------------------------------------------------------------
def _decimals_of(vals):
    d = 0
    for v in vals:
        if isinstance(v, float):
            s = repr(v)
            if "." in s and "e" not in s:
                d = max(d, len(s.split(".")[1].rstrip("0")))
    return min(d, 3)


def chart_spec(data):
    data = data or {}
    kind = data.get("kind", "column")
    if kind not in CHART_KINDS:
        return {"kind": "unsupported", "requested": kind, "data": data}
    series = []
    for s in data.get("series", []) or []:
        series.append({"name": s.get("name", ""), "values": list(s.get("values", []) or []),
                       "points": [list(p) for p in (s.get("points") or [])]})
    allv = [v for s in series for v in s["values"]] + [p[1] for s in series for p in s["points"]]
    dec = data.get("decimals")
    if dec is None:
        dec = _decimals_of(allv)
    hl = data.get("highlight")
    cats = list(data.get("categories", []) or [])
    if isinstance(hl, str) and hl in cats:
        hl = cats.index(hl)
    return {"kind": kind, "categories": cats, "series": series, "unit": data.get("unit", ""),
            "decimals": int(dec), "xLabel": data.get("xLabel", ""), "yLabel": data.get("yLabel", ""),
            "yMin": data.get("yMin"), "highlight": hl if isinstance(hl, int) else None,
            "title": data.get("title", "")}


def fmt_num(v, decimals=0, unit=""):
    try:
        s = ("{:,.%df}" % decimals).format(float(v))
    except (TypeError, ValueError):
        return str(v)
    if unit in ("%", "‰"):
        return s + unit
    return (s + " " + unit) if unit else s


def excel_format(decimals, unit, rtl=False):
    base = "#,##0" + (("." + "0" * decimals) if decimals else "")
    if rtl and unit and re.search(r"[A-Za-z]", unit):
        base = '"%s"' % LRM + base
    if unit:
        base += '"%s%s"' % ("" if unit in ("%", "‰") else " ", unit.replace('"', ""))
    return base


def nice_max(v):
    if v <= 0:
        return 1
    import math
    e = 10 ** math.floor(math.log10(v))
    for m in (1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10):
        if m * e >= v:
            return m * e
    return 10 * e


def nice_ticks(vmax, vmin=0, n=4):
    """Round axis: returns (lo, hi, step) with a 1/2/2.5/5 x 10^k step and ~n intervals."""
    import math
    span = (vmax - vmin) or 1
    raw = span / n
    e = 10 ** math.floor(math.log10(raw))
    step = next(m * e for m in (1, 2, 2.5, 5, 10) if m * e >= raw)
    lo = math.floor(vmin / step) * step
    hi = math.ceil(vmax / step) * step
    return lo, hi, step


def table_from_chart(spec):
    data = spec.get("data") or {}
    cats = data.get("categories", [])
    ser = data.get("series", [])
    return {"columns": [""] + [s.get("name", "") for s in ser],
            "rows": [[c] + [s.get("values", [""] * len(cats))[i] for s in ser] for i, c in enumerate(cats)]}


# ---------------------------------------------------------------------------------------------
# Text sizing: step a title down by length, never below the floor
# ---------------------------------------------------------------------------------------------
def title_scale_for(text):
    n = len(text or "")
    if n <= 48:
        return 1.0
    if n <= 70:
        return 0.86
    if n <= 95:
        return 0.74
    return 0.66


# ---------------------------------------------------------------------------------------------
# Stage merge: apply each stage's output onto the base, but only the fields that stage owns
# ---------------------------------------------------------------------------------------------
OWNERSHIP = {
    "designer": {"top": ["design"], "slide": ["layout", "background", "dark"],
                 "exhibit": ["device"], "assets": "upsert"},
    "writer": {"meta": ["title", "subtitle"], "slide": ["actionTitle", "kicker", "bullets", "speakerNotes"],
               "exhibit": ["caption"], "engagement": ["prompt", "feedback", "presenterCue"],
               "assetFields": ["alt"]},
    "animator": {"top": ["navigation"], "slide": ["animation"]},
    "engineer": {"top": ["meta", "narrative", "sections", "sources"],
                 "slide": ["role", "section", "exhibit", "engagement", "citations", "intent", "links"], "addSlides": True},
}


def merge(base, stage_outputs):
    """merge(base, {"designer": bp_d, "writer": bp_w}) -> new blueprint.
    Each stage may only change the fields it owns (see OWNERSHIP / blueprint-spec.md)."""
    out = copy.deepcopy(base)
    for stage, bp in stage_outputs.items():
        own = OWNERSHIP[stage]
        for k in own.get("top", []):
            if k in bp:
                if k == "meta" and stage == "engineer":
                    keep = {x: out.get("meta", {}).get(x) for x in ("title", "subtitle") if x in out.get("meta", {})}
                    out["meta"] = {**copy.deepcopy(bp["meta"]), **keep}
                else:
                    out[k] = copy.deepcopy(bp[k])
        for k in own.get("meta", []):
            if k in bp.get("meta", {}):
                out.setdefault("meta", {})[k] = bp["meta"][k]
        by = {s.get("id"): s for s in out.get("slides", [])}
        for s in bp.get("slides", []):
            t = by.get(s.get("id"))
            if t is None:
                if own.get("addSlides"):
                    out["slides"].append(copy.deepcopy(s))
                continue
            for k in own.get("slide", []):
                if k in s:
                    t[k] = copy.deepcopy(s[k])
            for k in own.get("exhibit", []):
                if k in (s.get("exhibit") or {}) and t.get("exhibit") is not None:
                    t["exhibit"][k] = s["exhibit"][k]
            for k in own.get("engagement", []):
                if k in (s.get("engagement") or {}) and t.get("engagement") is not None:
                    t["engagement"][k] = copy.deepcopy(s["engagement"][k])
        if own.get("assets") == "upsert" or own.get("assetFields"):
            ab = {a.get("id"): a for a in out.setdefault("assets", [])}
            for a in bp.get("assets", []):
                if a.get("id") in ab:
                    if own.get("assets") == "upsert":
                        alt = ab[a["id"]].get("alt")
                        ab[a["id"]].update(copy.deepcopy(a))
                        if alt is not None:
                            ab[a["id"]]["alt"] = alt
                    for f in own.get("assetFields", []):
                        if f in a:
                            ab[a["id"]][f] = a[f]
                elif own.get("assets") == "upsert":
                    out["assets"].append(copy.deepcopy(a))
    return out
