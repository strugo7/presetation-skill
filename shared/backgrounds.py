# -*- coding: utf-8 -*-
"""Slide backgrounds: one recipe, two outputs.

Every kind is described once (colours + seeded geometry) and drawn twice: as CSS/SVG for the HTML
deck (crisp at any zoom) and as a PNG for PPTX (python-pptx can't draw gradients/patterns well).
Generative kinds are animated in HTML (deck_runtime.js draws them on a <canvas>) and fall back to
a still of the same look everywhere else (PPTX, PDF, reduced motion).

Kinds
  solid      flat colour                     grid       the classic squared paper
  dots       dot grid                        paper      warm tint + fine grain
  gradient   soft diagonal tint              mesh       blurred colour fields (aurora still)
  spotlight  radial light from one point     diagonal   fine diagonal hatching
  topo       contour lines                   waves      stacked flowing lines
  halftone   dot screen fading across        blueprint  fine grid on a deep tint (dark)
  generative animated: preset aurora | particles | flow | waves (HTML), still elsewhere
"""
import base64
import io
import math
import random

KINDS = ["solid", "grid", "dots", "paper", "gradient", "mesh", "spotlight", "diagonal", "topo", "waves",
         "halftone", "blueprint", "generative"]
GEN_PRESETS = ["aurora", "particles", "flow", "waves"]
GEN_STILL = {"aurora": "mesh", "particles": "dots", "flow": "topo", "waves": "waves"}


def _hex(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _mix(a, b, t):
    a, b = _hex(a), _hex(b)
    return "%02X%02X%02X" % tuple(round(a[i] * (1 - t) + b[i] * t) for i in range(3))


def _lum(h):
    r, g, b = _hex(h)
    return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255


# ---------------------------------------------------------------------------------------------
# Resolve: which kind and colours a slide gets
# ---------------------------------------------------------------------------------------------
def resolve(bp, slide, dark, tok, pal, light_hex):
    """Spec dict for one slide. Order: slide.background.kind > design.background.{light|dark} >
    the system's default (tokens bgLight/bgDark, else grid motif -> grid, else solid)."""
    d = (bp.get("design") or {})
    sb = slide.get("background") or {}
    db = d.get("background")
    if isinstance(db, str):
        db = {"light": db, "dark": db}
    db = db or {}
    kind = sb.get("kind")
    if kind in (None, "photo", "navy"):
        kind = None
    if not kind:
        kind = db.get("dark" if dark else "light") or tok.get("bgDark" if dark else "bgLight")
    if not kind:
        kind = "grid" if tok.get("motif") == "grid" else "solid"
    if kind not in KINDS:
        kind = "solid"
    preset = sb.get("preset") or db.get("preset") or "aurora"
    if preset not in GEN_PRESETS:
        preset = "aurora"
    base = pal["dark"] if dark else light_hex
    ink = "FFFFFF" if dark else pal["ink"]
    seed = sum(ord(c) for c in str(slide.get("id", ""))) + (7 if dark else 0)
    inten = float(sb.get("intensity", db.get("intensity", 1.0)))
    return {"kind": kind, "preset": preset, "base": base, "ink": ink, "a1": pal["accent"], "a2": pal["accent2"],
            "dark": dark, "seed": seed, "intensity": max(0.2, min(2.0, inten))}


def still_kind(spec):
    return GEN_STILL[spec["preset"]] if spec["kind"] == "generative" else spec["kind"]


# ---------------------------------------------------------------------------------------------
# Shared geometry (seeded): used by both the SVG and the PNG painters
# ---------------------------------------------------------------------------------------------
def _field(seed, n=7):
    r = random.Random(seed)
    bumps = [(r.uniform(0, 1.78), r.uniform(0, 1), r.uniform(.18, .45), r.choice([-1, 1]) * r.uniform(.6, 1))
             for _ in range(n)]
    def f(x, y):
        return sum(a * math.exp(-((x - bx) ** 2 + (y - by) ** 2) / (2 * s * s)) for bx, by, s, a in bumps) + \
            0.15 * math.sin(3.1 * x + seed) * math.cos(2.3 * y - seed)
    return f


def topo_segments(seed, W=1920, H=1080, levels=11, nx=96):
    """Marching squares over a smooth random field -> line segments in px."""
    ny = round(nx * H / W)
    f = _field(seed)
    g = [[f(i / nx * 1.78, j / ny) for i in range(nx + 1)] for j in range(ny + 1)]
    lo = min(min(r) for r in g); hi = max(max(r) for r in g)
    segs = []
    sx, sy = W / nx, H / ny
    for L in range(1, levels + 1):
        v = lo + (hi - lo) * L / (levels + 1)
        for j in range(ny):
            for i in range(nx):
                c = [g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]]
                pts = []
                corners = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                for k in range(4):
                    a, b = c[k], c[(k + 1) % 4]
                    if (a < v) != (b < v):
                        t = (v - a) / (b - a)
                        (x0, y0), (x1, y1) = corners[k], corners[(k + 1) % 4]
                        pts.append(((x0 + (x1 - x0) * t) * sx, (y0 + (y1 - y0) * t) * sy))
                if len(pts) >= 2:
                    segs.append((pts[0], pts[1]))
                if len(pts) == 4:
                    segs.append((pts[2], pts[3]))
    return segs


def wave_lines(seed, W=1920, H=1080, n=22):
    r = random.Random(seed)
    ph = [r.uniform(0, 6.28) for _ in range(3)]
    lines = []
    for k in range(n):
        y0 = H * (0.25 + 0.75 * k / n)
        pts = []
        for x in range(0, W + 40, 40):
            u = x / W
            y = y0 + 60 * math.sin(2.2 * u * 3.14 + ph[0] + k * .12) + 30 * math.sin(5.1 * u + ph[1] - k * .2) \
                - 90 * math.exp(-((u - .7) ** 2) / .05) * (k / n)
            pts.append((x, y))
        lines.append(pts)
    return lines


def mesh_blobs(seed, spec):
    r = random.Random(seed)
    cols = [spec["a1"], spec["a2"], _mix(spec["a1"], spec["a2"], .5)]
    t = (0.32 if spec["dark"] else 0.22) * spec["intensity"]
    out = []
    for k, c in enumerate(cols):
        out.append((r.uniform(.05, .95), r.uniform(.05, .95), r.uniform(.35, .6), _mix(spec["base"], c, min(.9, t * (1.4 if k == 0 else 1)))))
    return out


def _line_col(spec, t=0.07):
    return _mix(spec["base"], spec["ink"], t * spec["intensity"])


# ---------------------------------------------------------------------------------------------
# HTML: CSS background (+ optional inline SVG / generative canvas)
# ---------------------------------------------------------------------------------------------
def _svg_uri(svg):
    return "url('data:image/svg+xml;base64,%s')" % base64.b64encode(svg.encode()).decode()


def html_layer(spec):
    """(css for .bgx, extra html inside it). The slide itself keeps spec['base'] as its colour."""
    k = still_kind(spec); b = spec["base"]; lc = _line_col(spec)
    css = "background-color:#%s;" % b
    extra = ""
    if k == "grid":
        c1, c2 = _line_col(spec, .05), _line_col(spec, .09)
        css += ("background-image:linear-gradient(#{0} 1px,transparent 1px),linear-gradient(90deg,#{0} 1px,transparent 1px),"
                "linear-gradient(#{1} 1px,transparent 1px),linear-gradient(90deg,#{1} 1px,transparent 1px);"
                "background-size:40px 40px,40px 40px,200px 200px,200px 200px;").format(c1, c2)
    elif k == "blueprint":
        c1, c2 = _line_col(spec, .07), _line_col(spec, .13)
        css += ("background-image:linear-gradient(#{0} 1px,transparent 1px),linear-gradient(90deg,#{0} 1px,transparent 1px),"
                "linear-gradient(#{1} 1.5px,transparent 1.5px),linear-gradient(90deg,#{1} 1.5px,transparent 1.5px);"
                "background-size:24px 24px,24px 24px,120px 120px,120px 120px;").format(c1, c2)
    elif k == "dots":
        css += "background-image:radial-gradient(#%s 2.2px,transparent 2.6px);background-size:36px 36px;" % _line_col(spec, .16)
    elif k == "diagonal":
        css += "background-image:repeating-linear-gradient(135deg,#%s 0 2px,transparent 2px 22px);" % _line_col(spec, .10)
    elif k == "gradient":
        css += "background-image:linear-gradient(135deg,#%s,#%s 55%%,#%s);" % (
            _mix(b, spec["a1"], .10 * spec["intensity"]), b, _mix(b, spec["a2"], .12 * spec["intensity"]))
    elif k == "spotlight":
        hi = _mix(b, "FFFFFF" if spec["dark"] else spec["a1"], (.14 if spec["dark"] else .08) * spec["intensity"])
        css += "background-image:radial-gradient(ellipse 70%% 80%% at 72%% 30%%,#%s,#%s 70%%);" % (hi, b)
    elif k == "mesh":
        layers = ",".join("radial-gradient(circle at %.0f%% %.0f%%,#%s,transparent %.0f%%)" % (x * 100, y * 100, c, s * 100)
                          for x, y, s, c in mesh_blobs(spec["seed"], spec))
        css += "background-image:%s;" % layers
    elif k == "paper":
        noise = ('<svg xmlns="http://www.w3.org/2000/svg" width="300" height="300"><filter id="n"><feTurbulence type="fractalNoise" '
                 'baseFrequency=".9" numOctaves="2" stitchTiles="stitch"/><feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 %.2f 0"/>'
                 '</filter><rect width="300" height="300" filter="url(#n)"/></svg>') % (0.10 * spec["intensity"])
        css = "background-color:#%s;background-image:%s;" % (b if spec["dark"] else _mix(b, "F3E9D2", .35), _svg_uri(noise))
    elif k in ("topo", "waves", "halftone"):
        css += "background-image:%s;background-size:100%% 100%%;" % _svg_uri(svg_pattern(spec, k))
    if spec["kind"] == "generative":
        extra = '<canvas class="gen" data-gen="%s" data-c="%s,%s,%s,%s" data-i="%.2f" width="960" height="540"></canvas>' % (
            spec["preset"], b, spec["a1"], spec["a2"], spec["ink"], spec["intensity"])
    return css, extra


def svg_pattern(spec, k):
    lc = _line_col(spec, .10 if k == "topo" else .09)
    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1920 1080" preserveAspectRatio="xMidYMid slice">']
    if k == "topo":
        d = "".join("M%.0f %.0fL%.0f %.0f" % (a[0], a[1], b[0], b[1]) for a, b in topo_segments(spec["seed"]))
        o.append('<path d="%s" stroke="#%s" stroke-width="1.6" fill="none"/>' % (d, lc))
    elif k == "waves":
        for pts in wave_lines(spec["seed"]):
            o.append('<polyline points="%s" stroke="#%s" stroke-width="1.6" fill="none"/>' % (" ".join("%.0f,%.0f" % p for p in pts), lc))
    elif k == "halftone":
        for x, y, rr in halftone_dots():
            o.append('<circle cx="%d" cy="%d" r="%.1f" fill="#%s"/>' % (x, y, rr, _line_col(spec, .14)))
    o.append("</svg>")
    return "".join(o)


def halftone_dots(W=1920, H=1080, step=30):
    for y in range(step // 2, H, step):
        for x in range(step // 2, W, step):
            t = max(0.0, (x / W - .35) / .65) * (0.4 + 0.6 * (1 - y / H))
            if t > .03:
                yield x, y, 1 + 9 * t


# ---------------------------------------------------------------------------------------------
# PPTX / stills: PNG painter (Pillow + numpy)
# ---------------------------------------------------------------------------------------------
def png(spec, path, W=2000, H=1125):
    from PIL import Image, ImageDraw, ImageFilter
    import numpy as np
    k = still_kind(spec); b = spec["base"]
    im = Image.new("RGB", (W, H), _hex(b)); dr = ImageDraw.Draw(im)
    sx, sy = W / 1920, H / 1080
    lc = _hex(_line_col(spec))
    if k in ("grid", "blueprint"):
        small, big = (40, 200) if k == "grid" else (24, 120)
        c1, c2 = _hex(_line_col(spec, .05 if k == "grid" else .07)), _hex(_line_col(spec, .09 if k == "grid" else .13))
        for x in range(0, 1920, small): dr.line([(x * sx, 0), (x * sx, H)], fill=c2 if x % big == 0 else c1)
        for y in range(0, 1080, small): dr.line([(0, y * sy), (W, y * sy)], fill=c2 if y % big == 0 else c1)
    elif k == "dots":
        c = _hex(_line_col(spec, .16))
        for y in range(18, 1080, 36):
            for x in range(18, 1920, 36):
                dr.ellipse([x * sx - 2.4, y * sy - 2.4, x * sx + 2.4, y * sy + 2.4], fill=c)
    elif k == "diagonal":
        c = _hex(_line_col(spec, .10))
        for o in range(-1080, 1920, 22):
            dr.line([(o * sx, H), ((o + 1080) * sx, 0)], fill=c, width=2)
    elif k in ("gradient", "spotlight", "mesh", "paper"):
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        u, v = xx / W, yy / H
        arr = np.zeros((H, W, 3), np.float32) + np.array(_hex(b), np.float32)
        def blend(col, w):
            c = np.array(_hex(col), np.float32)
            arr[:] = arr * (1 - w[..., None]) + c * w[..., None]
        if k == "gradient":
            t = (u * 0.5 + v * 0.5)
            blend(_mix(b, spec["a1"], .10 * spec["intensity"]), np.clip(1 - t / .55, 0, 1))
            blend(_mix(b, spec["a2"], .12 * spec["intensity"]), np.clip((t - .55) / .45, 0, 1))
        elif k == "spotlight":
            hi = _mix(b, "FFFFFF" if spec["dark"] else spec["a1"], (.14 if spec["dark"] else .08) * spec["intensity"])
            dd = np.sqrt(((u - .72) / .7) ** 2 + ((v - .3) / .8) ** 2)
            blend(hi, np.clip(1 - dd / .7, 0, 1))
        elif k == "mesh":
            for x, y, s, c in mesh_blobs(spec["seed"], spec):
                dd = np.sqrt(((u - x) * W) ** 2 + ((v - y) * H) ** 2) / math.hypot(W, H) * 1.414
                blend(c, np.clip(1 - dd / s, 0, 1))
        elif k == "paper":
            arr[:] = np.array(_hex(b if spec["dark"] else _mix(b, "F3E9D2", .35)), np.float32)
            rng = np.random.default_rng(spec["seed"])
            arr += (rng.standard_normal((H, W, 1)) * 6 * spec["intensity"]).astype(np.float32)
        im = Image.fromarray(np.clip(arr, 0, 255).astype("uint8"))
        dr = ImageDraw.Draw(im)
    elif k == "topo":
        c = _hex(_line_col(spec, .10))
        for a, bb in topo_segments(spec["seed"]):
            dr.line([(a[0] * sx, a[1] * sy), (bb[0] * sx, bb[1] * sy)], fill=c, width=2)
    elif k == "waves":
        c = _hex(_line_col(spec, .09))
        for pts in wave_lines(spec["seed"]):
            dr.line([(x * sx, y * sy) for x, y in pts], fill=c, width=2, joint="curve")
    elif k == "halftone":
        c = _hex(_line_col(spec, .14))
        for x, y, rr in halftone_dots():
            dr.ellipse([x * sx - rr, y * sy - rr, x * sx + rr, y * sy + rr], fill=c)
    im.save(path, format="PNG")
    return path


def png_bytes(spec):
    buf = io.BytesIO()
    png(spec, buf)
    return buf.getvalue()
