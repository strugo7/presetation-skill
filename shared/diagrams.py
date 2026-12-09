# -*- coding: utf-8 -*-
"""Diagram component library: one layout, two painters.

A diagram is laid out once as a list of primitives on a virtual canvas (W x H px). The HTML renderer
paints them as SVG (text in <foreignObject> so it wraps and follows RTL); the PPTX renderer paints them
as native, editable shapes. Every primitive carries a group `g`: 0 = always shown (frame, axes), 1..n =
one build step each, so `animation.build:"steps"` adds one part per click in both formats.

exhibit.data.kind
  steps / chain + style   cards | chevrons | stairs | path | numbered | arrows | circles
  cycle      nodes around a loop (data.center optional)
  hub        a centre and its spokes (data.center)
  pyramid    layers, top = first item
  funnel     narrowing stages (item.value optional)
  matrix     2x2 (data.x / data.y {label, low, high}; data.items = 4 quadrants TL, TR, BL, BR)
  venn       2-3 sets (data.items) + data.center for the overlap
  layers     a stack, top = first item (architecture, onion)
  stats      KPI tiles (item.value, item.title, item.text)
  compare    two columns (data.left / data.right {title, items[], tone good|bad})
  iceberg    what shows (data.above[]) vs what is underneath (data.below[])
Items are strings or {title, text, value}. data.highlight = index of the item to emphasise.
"""
import math

KINDS = ["cycle", "hub", "pyramid", "funnel", "matrix", "venn", "layers", "stats", "compare", "iceberg"]
STEP_STYLES = ["cards", "chevrons", "stairs", "path", "numbered", "arrows", "circles"]


def handles(data):
    k = (data or {}).get("kind", "chain")
    return k in KINDS or k == "steps" or (k == "chain" and (data or {}).get("style") not in (None, "classic"))


def _hex(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    a, b = _hex(a), _hex(b)
    return "%02X%02X%02X" % tuple(round(a[i] * (1 - t) + b[i] * t) for i in range(3))


def colors(pal, dark=False):
    card = "FFFFFF"
    return {
        "accent": pal["accent"], "accent2": pal["accent2"], "dark": pal["dark"], "hair": pal["hair"], "card": card,
        "ink": "FFFFFF" if dark else pal["ink"], "mute": "C9D2DB" if dark else pal["mute"],
        "cardInk": pal["ink"], "cardMute": pal["mute"], "white": "FFFFFF",
        "tint": mix(card, pal["accent"], .12), "tint2": mix(card, pal["accent2"], .16),
        "line": mix(pal["dark"] if not dark else "FFFFFF", pal["hair"], .55 if not dark else .2),
    }


def ramp(C, n, k):
    """k-th of n tones from a light tint of the accent to the full accent."""
    t = .28 + .72 * (k / max(n - 1, 1))
    return mix(C["card"], C["accent"], t)


def on(fill):
    r, g, b = _hex(fill)
    return "FFFFFF" if (0.2126 * r + 0.7152 * g + 0.0722 * b) < 150 else None


def items_of(data, key="items"):
    raw = data.get(key) or data.get("steps") or []
    out = []
    for it in raw:
        out.append({"title": str(it), "text": "", "value": ""} if not isinstance(it, dict) else
                   {"title": str(it.get("title") or it.get("label") or ""), "text": str(it.get("text", "")),
                    "value": str(it.get("value", ""))})
    return out


class L:
    """Primitive collector."""
    def __init__(s, W, H):
        s.W, s.H, s.p = W, H, []

    def rect(s, x, y, w, h, fill=None, stroke=None, r=0, g=0, alpha=1, sw=2, dash=False):
        s.p.append(dict(t="rect", x=x, y=y, w=w, h=h, fill=fill, stroke=stroke, r=r, g=g, alpha=alpha, sw=sw, dash=dash))

    def ell(s, cx, cy, rx, ry, fill=None, stroke=None, g=0, alpha=1, sw=2):
        s.p.append(dict(t="ell", x=cx - rx, y=cy - ry, w=2 * rx, h=2 * ry, fill=fill, stroke=stroke, g=g, alpha=alpha, sw=sw))

    def poly(s, pts, fill=None, stroke=None, g=0, alpha=1, sw=2):
        s.p.append(dict(t="poly", pts=[tuple(p) for p in pts], fill=fill, stroke=stroke, g=g, alpha=alpha, sw=sw))

    def line(s, pts, stroke, sw=3, arrow=False, dash=False, g=0):
        s.p.append(dict(t="line", pts=[tuple(p) for p in pts], stroke=stroke, sw=sw, arrow=arrow, dash=dash, g=g))

    def text(s, x, y, w, h, txt, size=28, color="ink", bold=False, align="center", valign="middle", font="body", g=0):
        if txt:
            s.p.append(dict(t="text", x=x, y=y, w=w, h=h, text=txt, size=size, color=color, bold=bold, align=align,
                            valign=valign, font=font, g=g))

    def mirror(s):
        W = s.W
        for p in s.p:
            if p["t"] in ("poly", "line"):
                p["pts"] = [(W - x, y) for x, y in p["pts"]]
            else:
                p["x"] = W - p["x"] - p["w"]
            if p["t"] == "text":
                p["align"] = {"start": "end", "end": "start"}.get(p["align"], p["align"])


# ---------------------------------------------------------------------------------------------
def layout(data, pal, rtl=False, dark=False):
    """-> L with primitives. Colour fields hold palette keys of colors() or hex strings."""
    C = colors(pal, dark)
    k = data.get("kind", "chain")
    if k in ("chain", "steps"):
        st = data.get("style") or "cards"
        fn = globals().get("_steps_" + st, _steps_cards)
    else:
        fn = globals()["_" + k]
    lay = fn(data, C)
    if rtl and not getattr(fn, "symmetric", False):
        lay.mirror()
    boost = 1.1 * min(1.35, max(1.0, lay.H / lay.W * 2.6))   # tall diagrams are scaled down to fit: keep text readable
    for p in lay.p:
        if p["t"] == "text":
            p["size"] = round(p["size"] * boost)
    lay.C = C
    return lay


def _hl(data, i):
    return data.get("highlight") == i


# ---- steps -----------------------------------------------------------------------------------
def _steps_cards(data, C):
    it = items_of(data); n = max(len(it), 1); W = 1600; gap = 28; cw = (W - gap * (n - 1)) / n
    has_t = any(i["text"] for i in it); H = 420 if has_t else 280
    o = L(W, H)
    for i, s in enumerate(it):
        x = i * (cw + gap); hl = _hl(data, i) or (data.get("highlight") is None and i == n - 1)
        o.rect(x, 0, cw, H, "dark" if hl else "card", None if hl else "hair", r=18, g=i + 1)
        o.ell(x + 56, 58, 30, 30, "accent2" if hl else "accent", g=i + 1)
        o.text(x + 26, 28, 60, 60, "%d" % (i + 1), 26, "white", True, font="disp", g=i + 1)
        o.text(x + 26, 110, cw - 52, 110 if has_t else H - 130, s["title"], 30, "white" if hl else "cardInk", True, "start", "top", "disp", g=i + 1)
        o.text(x + 26, 220, cw - 52, H - 240, s["text"], 23, "C9D2DB" if hl else "cardMute", False, "start", "top", g=i + 1)
    return o


def _steps_chevrons(data, C):
    it = items_of(data); n = max(len(it), 1); W = 1600; tip = 46; cw = (W + tip * (n - 1)) / n
    has_t = any(i["text"] for i in it); bh = 170; H = bh + (190 if has_t else 10)
    o = L(W, H)
    for i, s in enumerate(it):
        x = i * (cw - tip); fill = "accent2" if _hl(data, i) else ramp(C, n, i)
        pts = [(x, 0), (x + cw - tip, 0), (x + cw, bh / 2), (x + cw - tip, bh), (x, bh)]
        pts += [(x + tip, bh / 2)] if i else []
        o.poly(pts if i else pts, fill, g=i + 1)
        tc = on(C.get(fill, fill)) or "cardInk"
        o.text(x + (tip if i else 24) + 8, 10, cw - tip - (tip if i else 24) - 16, bh - 20, s["title"], 28, tc, True, font="disp", g=i + 1)
        o.text(x + 14, bh + 26, cw - tip - 20, H - bh - 30, s["text"], 23, "mute", False, "start", "top", g=i + 1)
    return o


def _steps_stairs(data, C):
    it = items_of(data); n = max(len(it), 1); W = 1600; gap = 14; bw = (W - gap * (n - 1)) / n
    H = 660; base = 230; rise = (H - base - 120) / max(n - 1, 1)
    o = L(W, H)
    for i, s in enumerate(it):
        x = i * (bw + gap); h = base + rise * i; y = H - h; fill = "accent2" if _hl(data, i) else ramp(C, n, i)
        o.rect(x, y, bw, h, fill, r=10, g=i + 1)
        tc = on(C.get(fill, fill)) or "cardInk"
        o.text(x + 20, y + 14, 90, 50, "%02d" % (i + 1), 32, tc, True, "start", "top", "disp", g=i + 1)
        o.text(x + 20, y + 64, bw - 40, 70, s["title"], 27, tc, True, "start", "top", "disp", g=i + 1)
        o.text(x + 20, y + 140, bw - 40, max(10, h - 150), s["text"], 21, tc, False, "start", "top", g=i + 1)
    o.line([(0, H - 1), (W, H - 1)], "line", 3)
    return o


def _steps_path(data, C):
    it = items_of(data); n = max(len(it), 1); W = 1600; H = 620; mid = H / 2
    pts = [(x, mid + 70 * math.sin(x / W * math.pi * 2 * 1.25)) for x in range(0, W + 1, 20)]
    o = L(W, H)
    o.line(pts, "hair", 26)
    o.line(pts, "card", 4, dash=True)
    for i, s in enumerate(it):
        x = 90 + (W - 180) * (i / max(n - 1, 1)); y = mid + 70 * math.sin(x / W * math.pi * 2 * 1.25)
        up = i % 2 == 0; hl = _hl(data, i)
        o.ell(x, y, 34, 34, "accent2" if hl else "accent", "card", g=i + 1, sw=6)
        o.text(x - 34, y - 34, 68, 68, "%d" % (i + 1), 26, "white", True, font="disp", g=i + 1)
        ty = y - 250 if up else y + 56
        o.line([(x, y - 36), (x, y - 70)] if up else [(x, y + 36), (x, y + 52)], "line", 2, g=i + 1)
        w = min(340, (W - 100) / max(n / 2, 1)); lx = min(max(0, x - w / 2), W - w)
        o.text(lx, ty, w, 64, s["title"], 27, "ink", True, valign="bottom" if up else "top", font="disp", g=i + 1)
        o.text(lx, ty + 66 if not up else ty + 64, w, 120, s["text"], 21, "mute", False, valign="top", g=i + 1)
    return o


def _steps_numbered(data, C):
    it = items_of(data); n = max(len(it), 1); W = 1600; rh = 128; H = rh * n
    o = L(W, H)
    o.line([(70, 60), (70, H - 60)], "hair", 4)
    for i, s in enumerate(it):
        y = i * rh; hl = _hl(data, i)
        o.ell(70, y + rh / 2, 46, 46, "accent2" if hl else ("dark" if i == n - 1 else "accent"), g=i + 1)
        o.text(24, y + rh / 2 - 46, 92, 92, "%02d" % (i + 1), 32, "white", True, font="disp", g=i + 1)
        o.text(150, y + 10, 560, rh - 20, s["title"], 31, "ink", True, "start", "middle", "disp", g=i + 1)
        o.text(740, y + 10, W - 740, rh - 20, s["text"], 24, "mute", False, "start", "middle", g=i + 1)
        if i < n - 1:
            o.line([(150, y + rh), (W, y + rh)], "hair", 2, g=i + 1)
    return o


def _steps_arrows(data, C):
    it = items_of(data); n = max(len(it), 1); W = 1600; ag = 70; cw = (W - ag * (n - 1)) / n
    has_t = any(i["text"] for i in it); H = 300 if has_t else 180
    o = L(W, H)
    for i, s in enumerate(it):
        x = i * (cw + ag); hl = _hl(data, i)
        o.rect(x, 0, cw, H, "tint2" if hl else "tint", "accent2" if hl else None, r=22, g=i + 1, sw=3)
        o.text(x + 20, 14, cw - 40, 90 if has_t else H - 28, s["title"], 28, "cardInk", True, font="disp", g=i + 1)
        o.text(x + 20, 110, cw - 40, H - 124, s["text"], 22, "cardMute", False, valign="top", g=i + 1)
        if i:
            o.line([(x - ag + 10, H / 2), (x - 10, H / 2)], "accent", 5, arrow=True, g=i + 1)
    return o


def _steps_circles(data, C):
    it = items_of(data); n = max(len(it), 1); W = 1600; d = min(420, W / (n - (n - 1) * .12)); ov = d * .12
    H = d + 10; o = L(W, H); x0 = (W - (n * d - (n - 1) * ov)) / 2
    for i, s in enumerate(it):
        cx = x0 + i * (d - ov) + d / 2; fill = "accent2" if _hl(data, i) else ramp(C, n, i)
        o.ell(cx, H / 2, d / 2, d / 2, fill, "card", g=i + 1, alpha=.92, sw=6)
        tc = on(C.get(fill, fill)) or "cardInk"
        o.text(cx - d * .36, H / 2 - d * .3, d * .72, d * .24, s["title"], 28, tc, True, valign="bottom", font="disp", g=i + 1)
        o.text(cx - d * .36, H / 2 - d * .04, d * .72, d * .32, s["text"], 20, tc, False, valign="top", g=i + 1)
    return o


# ---- other kinds -------------------------------------------------------------------------------
def _cycle(data, C):
    it = items_of(data); n = max(len(it), 1); W = 1600; H = 820; cx, cy = W / 2, H / 2; R = 300
    o = L(W, H)
    if data.get("center"):
        o.ell(cx, cy, 150, 150, "tint")
        o.text(cx - 120, cy - 60, 240, 120, data["center"], 30, "cardInk", True, font="disp")
    ang = lambda i: -math.pi / 2 + 2 * math.pi * i / n
    for i, s in enumerate(it):
        a = ang(i); x, y = cx + R * math.cos(a), cy + R * math.sin(a); hl = _hl(data, i)
        a0, a1 = a + .22, ang(i + 1) - .22
        arc = [(cx + R * math.cos(a0 + (a1 - a0) * t / 16), cy + R * math.sin(a0 + (a1 - a0) * t / 16)) for t in range(17)]
        o.line(arc, "line", 4, arrow=True, g=i + 1)
        o.ell(x, y, 50, 50, "accent2" if hl else "accent", "card", g=i + 1, sw=6)
        o.text(x - 50, y - 50, 100, 100, "%d" % (i + 1), 32, "white", True, font="disp", g=i + 1)
        c, sn = math.cos(a), math.sin(a)
        bw, bh = 330, 150
        bx = x + c * 90 - bw / 2 + (bw / 2 - 20) * (1 if c > .3 else -1 if c < -.3 else 0)
        by = y + sn * 90 - bh / 2 + (bh / 2 - 10) * (1 if sn > .5 else -1 if sn < -.5 else 0)
        al = "start" if c > .3 else "end" if c < -.3 else "center"
        o.text(bx, by, bw, 56, s["title"], 27, "ink", True, al, "bottom", "disp", g=i + 1)
        o.text(bx, by + 58, bw, 100, s["text"], 21, "mute", False, al, "top", g=i + 1)
    return o


def _hub(data, C):
    it = items_of(data); n = max(len(it), 1); W = 1600; H = 800; cx, cy = W / 2, H / 2; rx, ry = 560, 280
    o = L(W, H)
    for i, s in enumerate(it):
        a = -math.pi / 2 + 2 * math.pi * i / n; x, y = cx + rx * math.cos(a), cy + ry * math.sin(a)
        d = math.hypot(x - cx, y - cy) or 1   # spokes start at the circle's rim: they are painted after it (build groups)
        o.line([(cx + (x - cx) * 152 / d, cy + (y - cy) * 152 / d), (x, y)], "line", 3, g=i + 1)
        hl = _hl(data, i); bw, bh = 330, 120 if any(t["text"] for t in it) else 84
        o.rect(x - bw / 2, y - bh / 2, bw, bh, "dark" if hl else "card", None if hl else "hair", r=16, g=i + 1)
        o.text(x - bw / 2 + 16, y - bh / 2 + 8, bw - 32, 46 if bh > 90 else bh - 16, s["title"], 26, "white" if hl else "cardInk", True, font="disp", g=i + 1)
        o.text(x - bw / 2 + 16, y - bh / 2 + 56, bw - 32, bh - 62, s["text"], 19, "C9D2DB" if hl else "cardMute", g=i + 1)
    o.ell(cx, cy, 150, 150, "accent")
    lab = data.get("center", ""); longest = max([len(w) for w in lab.split()] or [1])
    fs = max(16, min(32, int(240 / (0.85 * longest * 1.45))))   # one long word ("ProductPage") must fit the circle after layout()'s text boost (<=1.45)
    o.text(cx - 120, cy - 70, 240, 140, lab, fs, "white", True, font="disp")
    return o


def _pyramid(data, C):
    it = items_of(data); n = max(len(it), 1); W = 1600; H = 760; pw = 820; lh = H / n
    o = L(W, H)
    for i, s in enumerate(it):
        y0, y1 = i * lh, (i + 1) * lh
        w0, w1 = pw * (y0 / H), pw * (y1 / H)
        c = pw / 2; g = 6
        pts = [(c - w0 / 2 + g, y0 + g), (c + w0 / 2 - g, y0 + g), (c + w1 / 2 - g, y1 - g), (c - w1 / 2 + g, y1 - g)]
        if i == 0: pts = [(c, y0 + g), (c + w1 / 2 - g, y1 - g), (c - w1 / 2 + g, y1 - g)]
        fill = "accent2" if _hl(data, i) else ramp(C, n, n - 1 - i)
        o.poly(pts, fill, g=i + 1)
        o.line([(c + (w0 + w1) / 4 + 20, (y0 + y1) / 2), (pw + 60, (y0 + y1) / 2)], "hair", 2, g=i + 1)
        o.text(pw + 80, y0, W - pw - 80, lh * .5, s["title"], 29, "ink", True, "start", "bottom", "disp", g=i + 1)
        o.text(pw + 80, y0 + lh * .5, W - pw - 80, lh * .5, s["text"], 22, "mute", False, "start", "top", g=i + 1)
    return o


def _funnel(data, C):
    it = items_of(data); n = max(len(it), 1); W = 1600; H = 720; lh = H / n; fw = 900; minw = 260
    o = L(W, H)
    for i, s in enumerate(it):
        w0 = fw - (fw - minw) * i / n; w1 = fw - (fw - minw) * (i + 1) / n; c = fw / 2; y0, y1 = i * lh + 5, (i + 1) * lh - 5
        fill = "accent2" if _hl(data, i) else ramp(C, n, i)
        o.poly([(c - w0 / 2, y0), (c + w0 / 2, y0), (c + w1 / 2, y1), (c - w1 / 2, y1)], fill, g=i + 1)
        tc = on(C.get(fill, fill)) or "cardInk"
        o.text(c - w1 / 2, y0, w1, y1 - y0, s["value"] or s["title"], 34 if s["value"] else 27, tc, True, font="disp", g=i + 1)
        o.text(fw + 60, y0, W - fw - 60, (y1 - y0) * .5, s["title"] if s["value"] else "", 28, "ink", True, "start", "bottom", "disp", g=i + 1)
        o.text(fw + 60, y0 + (y1 - y0) * (.5 if s["value"] else 0), W - fw - 60, (y1 - y0) * (.5 if s["value"] else 1), s["text"], 22, "mute", False, "start", "top" if s["value"] else "middle", g=i + 1)
    return o


def _matrix(data, C):
    it = items_of(data)[:4]; W = 1600; H = 820; L0, B0 = 90, 70; gw, gh = W - L0, H - B0
    o = L(W, H); qw, qh = gw / 2, gh / 2
    xa, ya = data.get("x") or {}, data.get("y") or {}
    for i, s in enumerate(it):
        col, row = i % 2, i // 2; x, y = L0 + col * qw, row * qh; hl = _hl(data, i)
        o.rect(x + 8, y + 8, qw - 16, qh - 16, "accent" if hl else ("tint" if (col + row) % 2 else "card"), None if hl else "hair", r=16, g=i + 1)
        o.text(x + 36, y + 30, qw - 72, 70, s["title"], 32, "white" if hl else "cardInk", True, "start", "top", "disp", g=i + 1)
        o.text(x + 36, y + 106, qw - 72, qh - 140, s["text"], 23, "white" if hl else "cardMute", False, "start", "top", g=i + 1)
    o.line([(L0, gh + 20), (W, gh + 20)], "line", 3, arrow=True)
    o.line([(L0 - 20, gh), (L0 - 20, 0)], "line", 3, arrow=True)
    o.text(L0, gh + 28, gw, 40, xa.get("label", ""), 22, "mute", True)
    o.text(L0, gh + 28, 200, 40, xa.get("low", ""), 19, "mute", False, "start")
    o.text(W - 200, gh + 28, 200, 40, xa.get("high", ""), 19, "mute", False, "end")
    o.text(0, 0, 60, gh, ya.get("label", ""), 22, "mute", True)
    o.text(0, gh - 50, 60, 50, ya.get("low", ""), 17, "mute")
    o.text(0, 0, 60, 50, ya.get("high", ""), 17, "mute")
    return o


def _venn(data, C):
    it = items_of(data)[:3]; n = len(it) or 2; W = 1600; H = 760; r = 270
    o = L(W, H); cx, cy = W / 2, H / 2
    cs = [(cx - 170, cy), (cx + 170, cy)] if n == 2 else [(cx - 165, cy - 95), (cx + 165, cy - 95), (cx, cy + 190)]
    if n == 3: r = 250
    cols = ["accent", "accent2", "dark"]
    for i, s in enumerate(it):
        x, y = cs[i]
        o.ell(x, y, r, r, cols[i], g=i + 1, alpha=.22)
        o.ell(x, y, r, r, None, cols[i], g=i + 1, sw=3)
        dx, dy = (x - cx), (y - cy)
        d = math.hypot(dx, dy) or 1
        tx, ty = x + dx / d * r * .42, y + dy / d * r * .42
        o.text(tx - 150, ty - 60, 300, 54, s["title"], 30, "ink", True, font="disp", g=i + 1)
        o.text(tx - 150, ty, 300, 90, s["text"], 20, "mute", False, valign="top", g=i + 1)
    if data.get("center"):
        o.text(cx - 110, cy - (0 if n == 3 else 40) - 10, 220, 80, data["center"], 26, "ink", True, font="disp", g=n + 1)
    return o
_venn.symmetric = True


def _layers(data, C):
    it = items_of(data); n = max(len(it), 1); W = 1600; lh = 118; H = lh * n
    o = L(W, H)
    for i, s in enumerate(it):
        y = i * lh; inset = i * 26; fill = "accent2" if _hl(data, i) else ramp(C, n, n - 1 - i)
        o.rect(inset, y + 6, W - 2 * inset, lh - 12, fill, r=14, g=i + 1)
        tc = on(C.get(fill, fill)) or "cardInk"
        o.text(inset + 36, y + 6, 520, lh - 12, s["title"], 30, tc, True, "start", font="disp", g=i + 1)
        o.text(inset + 580, y + 6, W - 2 * inset - 616, lh - 12, s["text"], 23, tc, False, "start", g=i + 1)
    return o


def _stats(data, C):
    it = items_of(data); n = max(len(it), 1); W = 1600; gap = 30; cw = (W - gap * (n - 1)) / n; H = 380
    o = L(W, H)
    for i, s in enumerate(it):
        x = i * (cw + gap); hl = _hl(data, i)
        o.rect(x, 0, cw, H, "dark" if hl else "card", None if hl else "hair", r=20, g=i + 1)
        o.rect(x + 34, 36, 60, 8, "accent2" if hl else "accent", r=4, g=i + 1)
        o.text(x + 34, 64, cw - 68, 140, s["value"], 96 if n <= 3 else 76, "white" if hl else "accent", True, "start", "middle", "disp", g=i + 1)
        o.text(x + 34, 212, cw - 68, 56, s["title"], 27, "white" if hl else "cardInk", True, "start", "top", "disp", g=i + 1)
        o.text(x + 34, 272, cw - 68, 96, s["text"], 21, "C9D2DB" if hl else "cardMute", False, "start", "top", g=i + 1)
    return o


def _compare(data, C):
    W = 1600; lt, rt = data.get("left") or {}, data.get("right") or {}
    rows = max(len(lt.get("items", [])), len(rt.get("items", [])), 1); rh = 84; H = 120 + rh * rows + 30
    o = L(W, H); cw = (W - 120) / 2
    for side, col, x, g in ((lt, "left", 0, 1), (rt, "right", cw + 120, 2)):
        good = side.get("tone", "good" if col == "right" else "bad") == "good"
        head = "accent" if good else "dark"
        o.rect(x, 0, cw, H, "card", "hair", r=20, g=g)
        o.rect(x, 0, cw, 100, head, r=20, g=g)
        o.rect(x, 60, cw, 40, head, g=g)
        o.text(x + 30, 0, cw - 60, 100, side.get("title", ""), 34, "white", True, "start", font="disp", g=g)
        for j, t in enumerate(side.get("items", [])):
            y = 120 + j * rh
            o.ell(x + 56, y + rh / 2, 22, 22, "tint" if good else "F1F1F1", g=g)
            o.text(x + 34, y + rh / 2 - 22, 44, 44, "✓" if good else "✕", 24, "accent" if good else "cardMute", True, g=g)
            o.text(x + 100, y, cw - 130, rh, str(t), 25, "cardInk", False, "start", g=g)
    o.ell(W / 2, H / 2, 54, 54, "accent2")
    o.text(W / 2 - 54, H / 2 - 54, 108, 108, data.get("vs", "VS"), 28, "white", True, font="disp")
    return o


def _iceberg(data, C):
    W = 1600; H = 820; wl = 250
    up = [str(x) for x in data.get("above", [])]; dn = [str(x) for x in data.get("below", [])]
    o = L(W, H)
    o.rect(0, wl, W, H - wl, "tint", r=0)
    o.line([(0, wl), (W, wl)], "accent", 3)
    o.poly([(800, 30), (980, wl), (620, wl)], "card", "line", sw=3, g=1)
    o.poly([(620, wl), (980, wl), (1180, 470), (1060, 760), (720, 800), (430, 560)], "dark", g=2, alpha=.92)
    o.text(1020, 30, 560, 210, "\n".join(up), 27, "ink", True, "start", "middle", "disp", g=1)
    o.text(40, 40, 520, 200, data.get("aboveLabel", ""), 22, "mute", False, "end", "middle", g=1)
    o.text(620, wl + 60, 480, 420, "\n".join(dn), 26, "white", True, "center", "middle", "disp", g=2)
    o.text(1200, wl + 40, 380, 400, data.get("belowLabel", ""), 22, "mute", False, "start", "middle", g=2)
    return o


def groups(lay):
    return sorted({p["g"] for p in lay.p})


# ---------------------------------------------------------------------------------------------
# SVG painter (HTML)
# ---------------------------------------------------------------------------------------------
def _c(lay, k):
    if k is None: return "none"
    return "#" + lay.C.get(k, k)


def _esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))


def svg(data, pal, rtl=False, dark=False, label="diagram"):
    lay = layout(data, pal, rtl, dark)
    o = ['<svg class="dg-svg" data-kind="%s" viewBox="0 0 %d %d" role="img" aria-label="%s" style="width:100%%;height:auto;overflow:visible" preserveAspectRatio="xMidYMid meet">'
         % (_esc(data.get("kind", "chain")), lay.W, lay.H, _esc(label)),
         '<defs><marker id="dgah" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">'
         '<path d="M0 0L10 5L0 10z" fill="context-stroke"/></marker></defs>']
    for g in groups(lay):
        o.append('<g class="dg" data-g="%d">' % g if g else '<g class="dg0">')
        for p in lay.p:
            if p["g"] != g: continue
            t = p["t"]
            fo = ' fill-opacity="%.2f"' % p["alpha"] if p.get("alpha", 1) < 1 else ""
            st = ' stroke="%s" stroke-width="%s"' % (_c(lay, p.get("stroke")), p.get("sw", 2)) if p.get("stroke") else ""
            if t == "rect":
                da = ' stroke-dasharray="10 8"' if p.get("dash") else ""
                o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%.1f" fill="%s"%s%s%s/>' % (p["x"], p["y"], p["w"], p["h"], p["r"], _c(lay, p["fill"]), fo, st, da))
            elif t == "ell":
                o.append('<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="%s"%s%s/>' % (p["x"] + p["w"] / 2, p["y"] + p["h"] / 2, p["w"] / 2, p["h"] / 2, _c(lay, p["fill"]), fo, st))
            elif t == "poly":
                o.append('<polygon points="%s" fill="%s"%s%s stroke-linejoin="round"/>' % (" ".join("%.1f,%.1f" % q for q in p["pts"]), _c(lay, p["fill"]), fo, st))
            elif t == "line":
                o.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round" stroke-linejoin="round"%s%s/>' % (
                    " ".join("%.1f,%.1f" % q for q in p["pts"]), _c(lay, p["stroke"]), p["sw"],
                    ' stroke-dasharray="14 12"' if p.get("dash") else "", ' marker-end="url(#dgah)"' if p.get("arrow") else ""))
            elif t == "text":
                ta = {"start": "left", "end": "right"}.get(p["align"], "center")
                ai = {"top": "flex-start", "bottom": "flex-end"}.get(p["valign"], "center")
                o.append('<foreignObject x="%.1f" y="%.1f" width="%.1f" height="%.1f"><div xmlns="http://www.w3.org/1999/xhtml" class="dgt" style="'
                         'justify-content:%s;text-align:%s;font-size:%dpx;font-weight:%d;color:%s;font-family:var(--%s)">'
                         '<span>%s</span></div></foreignObject>' % (
                             p["x"], p["y"], p["w"], p["h"], ai, ta, p["size"],
                             800 if p["bold"] else 400, _c(lay, p["color"]), "disp" if p["font"] == "disp" else "body",
                             _esc(p["text"]).replace("\n", "<br/>")))
        o.append("</g>")
    o.append("</svg>")
    return "".join(o), len([g for g in groups(lay) if g])


CSS = (".dg-svg{display:block;margin:0 auto;max-height:610px}.bd.proc:has(.pts) .dg-svg{max-height:480px}"
       ".diagram:has(.cap) .dg-svg{max-height:550px}.bd.proc:has(.pts) .diagram:has(.cap) .dg-svg{max-height:430px}"
       ".dgt{width:100%;height:100%;display:flex;flex-direction:column;line-height:1.18;overflow:visible}"
       ".dgt span{display:block;width:100%}")
