# -*- coding: utf-8 -*-
"""blueprint.json -> a self-contained HTML deck folder.

Fixed 1920x1080 stage, camera-flight navigation (smooth zoom between slides; tiles on an agenda/hub
slide fly into their section), staged reveals, RTL-aware, embedded font (works offline: no CDN).
Design-system tokens drive composition (layout, type scale, motif, exhibit frame). Charts (column,
bar, line, scatter), tables and diagrams (chain, timeline, sequence) render inline with no libraries.
Quizzes/polls are real accessible controls with local feedback. prefers-reduced-motion is honoured.

Canvas mode (navigation.mode "canvas"): every slide sits in one shared space (x, y, scale, rotate,
optional 3D tilt) and the camera flies between them, Prezi-style, with real text. Per-slide
transitions (fade, push, morph = FLIP on shared elements, zoom = camera), region zoom on a reveal step,
diagram build-up, slide links with a back stack, a presenter window (P), deep links (#slide/step).

Usage:  python render_html.py blueprint.json out_dir [assets_dir] [--font=path.ttf] [--pdf] [--no-embed-font]
          --pdf  => print build (static, every reveal shown, quiz answers as slides, for Chrome --print-to-pdf)
"""
import sys, os, json, html, base64, shutil, re

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import blueprint_lib as bl  # noqa: E402
import backgrounds as BGS  # noqa: E402
import diagrams as DG  # noqa: E402
import codeblock as CB  # noqa: E402
import playground as PG  # noqa: E402

args = [a for a in sys.argv[1:] if not a.startswith("--")]
flags = [a for a in sys.argv[1:] if a.startswith("--")]
BP = bl.load(args[0])
OUT = args[1]
BPDIR = os.path.dirname(os.path.abspath(args[0]))   # code / playground files are relative to the blueprint
ASSETS = args[2] if len(args) > 2 else BPDIR
FONT = None
for f in flags:
    if f.startswith("--font="): FONT = f.split("=", 1)[1]
PDF = "--pdf" in flags
EMBED = "--no-embed-font" not in flags
os.makedirs(os.path.join(OUT, "assets"), exist_ok=True)

meta = BP.get("meta", {}); RTL = bool(meta.get("rtl")); LANG = meta.get("language", "en")
S = bl.strings(LANG)
d = BP.get("design", {})
SYS, TOK = bl.resolve_system(d)
pal = bl.palette(d)
fonts = bl.resolve_fonts(d)
LIGHT = pal[TOK["lightBg"]] if TOK["lightBg"] in pal else pal["bg"]
slides = bl.expand_slides(BP, "print" if PDF else "live")
sections = BP.get("sections", [])
nav = BP.get("navigation", {})
ZOOM = nav.get("mode") == "zoom"
CANVAS = nav.get("mode") == "canvas"
IDX = {s.get("id"): i for i, s in enumerate(slides)}
RM_META = bool((meta.get("accessibility") or {}).get("reducedMotion"))
A = bl.Assets(BP, ASSETS)
E = html.escape
START, END = ("right", "left") if RTL else ("left", "right")

def asset_src(ref):
    src = A.file_for(ref)
    if not src: return None
    name = A.dest_name(ref, src); dst = os.path.join(OUT, "assets", name)
    if not os.path.exists(dst): shutil.copy(src, dst)
    return "assets/" + name

def sec_index(sl):
    for i, s in enumerate(sections):
        if sl.get("section") == s.get("id") or sl.get("id") in (s.get("slideIds") or []): return i + 1
    return None

def link(text, url):
    if bl.is_safe_url(url):
        return f'<a href="{E(url)}" target="_blank" rel="noopener noreferrer">{E(text)}</a>'
    return E(text)

# ---------- charts (inline SVG, same spec as the PPTX builder) ----------
SER, HL, BASE1 = bl.chart_colors(pal)   # distinct series inks; highlight always differs from the base

def _legend(sp, W, y):
    if len(sp["series"]) < 2: return ""
    out, x = [], 90
    for i, s in enumerate(sp["series"]):
        out.append(f'<rect x="{x}" y="{y-16}" width="20" height="20" rx="4" fill="#{SER[i % 4]}"/>'
                   f'<text x="{x+30}" y="{y}" font-size="28" fill="#{pal["mute"]}">{E(s["name"])}</text>')
        x += 80 + 17 * len(s["name"])
    return "".join(out)

def _axis_labels(sp, W, H, L, B):
    o = ""
    yl = sp["yLabel"] or sp["unit"]
    if sp["kind"] == "bar":
        # Horizontal bars: the value axis runs along the bottom and the category labels fill the
        # start column, so a rotated label at x=22 would sit on top of them. An explicit yLabel goes
        # under the bars (the unit alone is already printed on every value), xLabel above the labels.
        if sp["yLabel"]: o += f'<text x="{(L + W - 100) / 2:.0f}" y="{H - B + 46}" font-size="26" fill="#{pal["mute"]}" text-anchor="middle" class="ax-v">{E(yl)}</text>'
        if sp["xLabel"]: o += f'<text x="{L - 16}" y="{(70 if len(sp["series"]) > 1 else 40) - 12}" font-size="24" fill="#{pal["mute"]}" text-anchor="end" class="ax-c">{E(sp["xLabel"])}</text>'
        return o
    if yl: o += f'<text x="22" y="{(H-B)/2+20:.0f}" font-size="26" fill="#{pal["mute"]}" text-anchor="middle" transform="rotate(-90 22 {(H-B)/2+20:.0f})">{E(yl)}</text>'
    if sp["xLabel"]: o += f'<text x="{(W+L)/2:.0f}" y="{H-12}" font-size="26" fill="#{pal["mute"]}" text-anchor="middle">{E(sp["xLabel"])}</text>'
    return o

def svg_chart(data):
    sp = bl.chart_spec(data)
    if sp["kind"] == "unsupported":
        return table_html(bl.table_from_chart(sp)) + f'<div class="cap">({E(sp["requested"])} → table)</div>'
    W, H = 1000, 600
    T = 70 if len(sp["series"]) > 1 else 40
    L, R, B = 100, 40, 90
    dec, unit = sp["decimals"], sp["unit"]
    k = sp["kind"]
    body = []
    if k == "scatter":
        pts = [p for s in sp["series"] for p in s["points"]]
        xs = [p[0] for p in pts] or [0]; ys = [p[1] for p in pts] or [0]
        xmx, ymx = bl.nice_max(max(xs)), bl.nice_max(max(ys)); xmn = min(0, min(xs)); ymn = min(0, min(ys))
        X = lambda v: L + (W-L-R) * (v - xmn) / ((xmx - xmn) or 1); Y = lambda v: H - B - (H-B-T) * (v - ymn) / ((ymx - ymn) or 1)
        for i in range(5):
            v = ymn + (ymx-ymn)*i/4; y = Y(v)
            body.append(f'<line x1="{L}" y1="{y:.0f}" x2="{W-R}" y2="{y:.0f}" stroke="#{pal["hair"]}" stroke-width="1.5"/><text x="{L-12}" y="{y+8:.0f}" text-anchor="end" font-size="26" fill="#{pal["mute"]}">{E(bl.fmt_num(v, dec))}</text>')
            xv = xmn + (xmx-xmn)*i/4
            body.append(f'<text x="{X(xv):.0f}" y="{H-B+34}" text-anchor="middle" font-size="26" fill="#{pal["mute"]}">{E(bl.fmt_num(xv, dec))}</text>')
        for si, s in enumerate(sp["series"]):
            for p in s["points"]:
                body.append(f'<circle cx="{X(p[0]):.0f}" cy="{Y(p[1]):.0f}" r="9" fill="#{SER[si % 4]}" fill-opacity=".85"/>')
                if len(p) > 2: body.append(f'<text x="{X(p[0])+14:.0f}" y="{Y(p[1])-10:.0f}" font-size="20" fill="#{pal["ink"]}">{E(str(p[2]))}</text>')
    else:
        cats = sp["categories"]; n = max(len(cats), 1); m = max(len(sp["series"]), 1)
        allv = [v for s in sp["series"] for v in s["values"]] or [0]
        base = sp["yMin"] if (k == "line" and sp["yMin"] is not None) else min(0, min(allv))
        vmn, vmx, vstep = bl.nice_ticks(max(allv), base)
        if k == "bar":
            L = 240
            X = lambda v: L + (W-L-R-60) * (v - vmn) / ((vmx - vmn) or 1)
            band = (H-T-B) / n
            for i, c in enumerate(cats):
                yc = T + band * (i + 0.5)
                body.append(f'<text x="{L-16}" y="{yc+9:.0f}" text-anchor="end" font-size="30" fill="#{pal["ink"]}">{E(str(c))}</text>')
                bh = band * 0.7 / m
                for si, s in enumerate(sp["series"]):
                    v = s["values"][i]; y = yc - band*0.35 + si*bh
                    col = (HL if sp["highlight"] == i else (BASE1 if sp["highlight"] is not None else SER[0])) if m == 1 else SER[si % 4]
                    x0, x1 = X(0), X(v)
                    body.append(f'<rect x="{min(x0,x1):.0f}" y="{y:.0f}" width="{abs(x1-x0):.0f}" height="{bh-6:.0f}" rx="4" fill="#{col}"/>'
                                f'<text x="{max(x0,x1)+10:.0f}" y="{y+bh/2+10:.0f}" font-size="30" font-weight="800" fill="#{pal["ink"]}">{E(bl.fmt_num(v, dec, unit))}</text>')
            body.append(f'<line x1="{X(0):.0f}" y1="{T}" x2="{X(0):.0f}" y2="{H-B}" stroke="#{pal["mute"]}" stroke-width="2"/>')
        else:
            Y = lambda v: H - B - (H-B-T) * (v - vmn) / ((vmx - vmn) or 1)
            nt = int(round((vmx - vmn) / vstep))
            for i in range(nt + 1):
                v = vmn + vstep * i; y = Y(v)
                body.append(f'<line x1="{L}" y1="{y:.0f}" x2="{W-R}" y2="{y:.0f}" stroke="#{pal["hair"]}" stroke-width="1.5"/><text x="{L-12}" y="{y+8:.0f}" text-anchor="end" font-size="26" fill="#{pal["mute"]}">{E(bl.fmt_num(v, 0 if float(v).is_integer() else dec))}</text>')
            band = (W-L-R) / n
            for i, c in enumerate(cats):
                body.append(f'<text x="{L+band*(i+.5):.0f}" y="{H-B+36}" text-anchor="middle" font-size="30" fill="#{pal["mute"]}">{E(str(c))}</text>')
            if k == "column":
                gw = band * 0.7; bw = gw / m
                for si, s in enumerate(sp["series"]):
                    for i, v in enumerate(s["values"]):
                        x = L + band*i + (band-gw)/2 + si*bw
                        col = (HL if sp["highlight"] == i else (BASE1 if sp["highlight"] is not None else SER[0])) if m == 1 else SER[si % 4]
                        y0, y1 = Y(0), Y(v)
                        body.append(f'<rect x="{x+3:.0f}" y="{min(y0,y1):.0f}" width="{bw-6:.0f}" height="{abs(y1-y0):.0f}" rx="6" fill="#{col}"/>'
                                    f'<text x="{x+bw/2:.0f}" y="{min(y0,y1)-12:.0f}" text-anchor="middle" font-size="{32 if m==1 else 26}" font-weight="800" fill="#{pal["ink"]}">{E(bl.fmt_num(v, dec, unit))}</text>')
                body.append(f'<line x1="{L}" y1="{Y(0):.0f}" x2="{W-R}" y2="{Y(0):.0f}" stroke="#{pal["mute"]}" stroke-width="2"/>')
            else:  # line
                for si, s in enumerate(sp["series"]):
                    pts = [(L + band*(i+.5), Y(v)) for i, v in enumerate(s["values"])]
                    col = SER[si % 4]
                    body.append(f'<polyline fill="none" stroke="#{col}" stroke-width="5" stroke-linejoin="round" points="{" ".join("%.0f,%.0f" % p for p in pts)}"/>')
                    for i, (x, y) in enumerate(pts):
                        body.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="7" fill="#{col}"/>')
                        if i == len(pts)-1 or sp["highlight"] == i:
                            body.append(f'<text x="{x:.0f}" y="{y-18:.0f}" text-anchor="middle" font-size="30" font-weight="800" fill="#{pal["ink"]}">{E(bl.fmt_num(s["values"][i], dec, unit))}</text>')
    title = f'<text x="{L}" y="28" font-size="24" font-weight="700" fill="#{pal["ink"]}">{E(sp["title"])}</text>' if sp["title"] else ""
    return (f'<svg class="chart-svg" data-kind="{k}" viewBox="0 0 {W} {H}" role="img" aria-label="{E(sp["title"] or k)}" style="width:100%;height:auto">'
            + title + _legend(sp, W, 40 if sp["title"] else 30) + "".join(body) + _axis_labels(sp, W, H, L, B) + '</svg>')

def table_html(data):
    cols = data.get("columns", []); rows = data.get("rows", [])   # dir=rtl already mirrors the columns
    th = "".join(f"<th>{E(str(c))}</th>" for c in cols)
    trs = "".join("<tr>" + "".join(f"<td>{E(str(c))}</td>" for c in r) + "</tr>" for r in rows)
    return f'<table class="ex-table"><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table>'

CUR_DARK = [False]
CODE_CTX = {"base": 0, "steps": []}   # code walkthrough steps of the slide being rendered
PG_USED = [False]
RX_BUNDLES = []   # react exhibits: each built bundle is embedded once
def diagram_html(data):
    kind = data.get("kind", "chain")
    if DG.handles(data): return DG.svg(data, pal, RTL, CUR_DARK[0], data.get("title") or kind)[0]
    if kind == "sequence": return svg_sequence(data)
    if kind == "timeline":
        evs = data.get("events") or [{"label": s} for s in data.get("steps", [])]
        cells = "".join(f'<div class="ev"><div class="dot"></div><div class="when">{E(str(e.get("when","")))}</div><div class="nm">{E(str(e.get("label","")))}</div></div>' for e in evs)
        return f'<div class="timeline">{cells}</div>'
    steps = data.get("steps", [])  # flex follows the slide's direction: step 1 sits at the reading start
    cells = []
    for i, s in enumerate(steps):
        cells.append(f'<div class="node {"last" if i == len(steps)-1 else ""}"><div class="nn">{i+1:02d}</div><div class="nm">{E(str(s))}</div></div>')
    return '<div class="chain">' + "".join(cells) + '</div>'

def svg_sequence(data):
    actors = data.get("actors", []); msgs = data.get("messages", [])
    n = max(len(actors), 1); W = 1500; top = 120; step = 96; H = top + 40 + step * len(msgs) + 30
    xs = {a: 130 + (W - 260) * (i / max(n - 1, 1)) for i, a in enumerate(actors)}
    if RTL: xs = {a: W - x for a, x in xs.items()}
    o = [f'<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="#{pal["ink"]}"/></marker></defs>']
    for a, x in xs.items():
        o.append(f'<rect x="{x-130:.0f}" y="10" width="260" height="76" rx="10" fill="#{pal["dark"]}"/><text x="{x:.0f}" y="59" text-anchor="middle" font-size="32" font-weight="700" fill="#fff">{E(a)}</text>'
                 f'<line x1="{x:.0f}" y1="86" x2="{x:.0f}" y2="{H-10}" stroke="#{pal["hair"]}" stroke-width="3" stroke-dasharray="8 8"/>')
    for i, mm in enumerate(msgs):
        y = top + 30 + i * step; x1 = xs.get(mm.get("from"), 130); x2 = xs.get(mm.get("to"), W - 130)
        col = pal["accent2"] if mm.get("emphasis") else pal["ink"]
        o.append(f'<g class="msg"><line x1="{x1:.0f}" y1="{y}" x2="{x2:.0f}" y2="{y}" stroke="#{col}" stroke-width="3" marker-end="url(#ah)"/>'
                 f'<text x="{(x1+x2)/2:.0f}" y="{y-14}" text-anchor="middle" font-size="30" fill="#{pal["ink"]}">{E(mm.get("label",""))}</text></g>')
    return f'<svg class="seq-svg" viewBox="0 0 {W} {H}" role="img" aria-label="sequence diagram" style="width:100%;height:auto">' + "".join(o) + '</svg>'

_DEV_N = [0]
def device_svg(ex):
    """Generic device frame(s) around screenshots, from blueprint_lib.device_geometry (same as PPTX)."""
    items = []
    for d in bl.exhibit_devices(ex):
        cands = A.candidates(d["ref"])
        src = asset_src(d["ref"])
        items.append({**d, "src": src, "ar": bl.image_ar(cands[0]) if cands else None,
                      "alt": d.get("alt") or ex.get("alt") or A.alt(d["ref"], ex.get("caption", ""))})
    W, H, placed = bl.device_row(items, RTL, arrangement=ex.get("arrangement", "row"))
    lab = any(it.get("label") for it in items)
    LH = 0.13 if lab else 0.0
    U = 1000.0; C = bl.DEVICE_COLORS
    o = []
    for it, g, x, y, sc in placed:
        _DEV_N[0] += 1; cid = "dv%d" % _DEV_N[0]
        o.append(f'<g transform="translate({x*U:.1f} {y*U:.1f}) scale({sc*U:.3f})">')
        for pt in g["parts"]:
            k = pt["kind"]; geo = f'x="{pt["x"]:.4f}" y="{pt["y"]:.4f}" width="{pt["w"]:.4f}" height="{pt["h"]:.4f}" rx="{pt["r"]:.4f}"'
            if k == "screen":
                bgc = C["web"] if g["device"] == "browser" else C["screen"]
                o.append(f'<clipPath id="{cid}"><rect {geo}/></clipPath><rect {geo} fill="#{bgc}"/>')
                if it["src"]:
                    o.append(f'<image href="{it["src"]}" {geo.split(" rx=")[0]} preserveAspectRatio="xMidYMid meet" clip-path="url(#{cid})"/>')
            elif k == "body":
                o.append(f'<rect {geo} fill="#{C["body"]}" stroke="#{C["edge"]}" stroke-width="0.006"/>')
            elif k == "pill":
                o.append(f'<rect {geo} fill="#{C["pill"]}"/>')
                if ex.get("url"):
                    o.append(f'<text x="{pt["x"]+pt["w"]/2:.4f}" y="{pt["y"]+pt["h"]*0.68:.4f}" font-size="{pt["h"]*0.52:.4f}" text-anchor="middle" fill="#{pal["mute"]}" direction="ltr">{E(ex["url"])}</text>')
            elif k == "chrome":
                o.append(f'<rect {geo} fill="#{C["chrome"]}" stroke="#{C["dot"]}" stroke-width="0.003"/>')
            else:
                o.append(f'<rect {geo} fill="#{C.get(k, C["body"])}"/>')
        lp = bl.loupe_geometry(g["screen"], it["ar"], it.get("loupe")) if it["src"] else None
        if lp:
            lx, ly, lw, lh = lp["img"]; r = lp["d"] / 2
            o.append(f'<clipPath id="{cid}l"><circle cx="{lp["cx"]:.4f}" cy="{lp["cy"]:.4f}" r="{r:.4f}"/></clipPath>'
                     f'<circle cx="{lp["cx"]:.4f}" cy="{lp["cy"]:.4f}" r="{r + 0.012:.4f}" fill="#000" fill-opacity=".18"/>'
                     f'<image href="{it["src"]}" x="{lx:.4f}" y="{ly:.4f}" width="{lw:.4f}" height="{lh:.4f}" preserveAspectRatio="none" clip-path="url(#{cid}l)"/>'
                     f'<circle cx="{lp["cx"]:.4f}" cy="{lp["cy"]:.4f}" r="{r:.4f}" fill="none" stroke="#fff" stroke-width="0.012" class="loupe"/>')
        o.append('</g>')
        if it.get("label"):
            cx = (x + g["W"] * sc / 2) * U
            o.append(f'<text x="{cx:.1f}" y="{(H + LH*0.72)*U:.1f}" font-size="{LH*0.55*U:.1f}" font-weight="700" text-anchor="middle" fill="#{pal["mute"]}" class="dv-l">{E(it["label"])}</text>')
    alt = " · ".join(it["alt"] for it in items if it.get("alt"))
    return (f'<svg class="device-svg" viewBox="0 0 {W*U:.1f} {(H+LH)*U:.1f}" role="img" aria-label="{E(alt)}" '
            f'preserveAspectRatio="xMidYMid meet">' + "".join(o) + '</svg>')

def exhibit_html(ex, bleed=False):
    if not ex: return ""
    t = ex.get("type"); cap = ex.get("caption", "")
    inner = ""
    if bl.exhibit_devices(ex):
        capdiv = f'<figcaption>{E(cap)}</figcaption>' if cap else ""
        return f'<figure class="shot device">{device_svg(ex)}{capdiv}</figure>'
    if t in ("image", "screenshot"):
        src = asset_src(ex.get("ref"))
        alt = ex.get("alt") or A.alt(ex.get("ref"), cap)
        inner = f'<div class="frame img"><img src="{src}" alt="{E(alt)}"></div>' if src else f'<div class="frame ph">[{E(ex.get("ref") or "image")}]</div>'
    elif t == "chart": inner = f'<div class="frame chart">{svg_chart(ex.get("data", {}))}</div>'
    elif t == "table": inner = table_html(ex.get("data", {}))
    elif t == "diagram": return f'<div class="diagram">{diagram_html(ex.get("data", {}))}{f"<div class=cap>{E(cap)}</div>" if cap else ""}</div>'
    elif t == "code":
        dat = ex.get("data", "")
        if isinstance(dat, dict):   # from the project file, highlighted, with focus steps (shared/codeblock.py)
            h_, st_ = CB.html(dat, BPDIR, CODE_CTX["base"], static=PDF, rtl=RTL)
            CODE_CTX["steps"] += st_
            return f'<figure class="shot code-x">{h_}{f"<figcaption>{E(cap)}</figcaption>" if cap else ""}</figure>'
        inner = '<pre class="frame code">' + E(str(dat)) + '</pre>'
    elif t == "react":   # the lecture's own components, bundled with React, running inside the slide
        dat = ex.get("data") or {}
        b = dat.get("bundle", "")
        if b and b not in RX_BUNDLES: RX_BUNDLES.append(b)
        url = dat.get("url", "http://localhost:5173/")
        hint = dat.get("hint", "")
        h = int(dat.get("height", 0) or 0)
        sty = f' style="min-height:{h}px"' if h else ""
        capdiv = f'<figcaption>{E(cap)}</figcaption>' if cap else ""
        hintdiv = f'<div class="rx-hint">{E(hint)}</div>' if hint else ""
        return (f'<figure class="shot rx"><div class="rx-bar" dir="ltr"><span class="cx-dots" aria-hidden="true"><b></b><b></b><b></b></span>'
                f'<span class="rx-url">{E(url)}</span><button type="button" class="rx-reset" title="reload (resets state)" aria-label="reload">↻</button></div>'
                f'<div class="rx-page" dir="ltr"{sty}><div data-rx-mount="{E(dat.get("mount", ""))}"></div></div>{hintdiv}{capdiv}</figure>')
    elif t == "playground":   # the real project, running in the page (shared/playground.js)
        cfg = PG.config(ex.get("data") or {}, BPDIR, LANG)
        if PDF:
            rows_ = PG.static_rows(cfg, PG.run(cfg))
            trs = "".join(f'<tr><td class="lb">{E(a)}</td><td>{E(b)}</td><td class="{"bad" if c.startswith(("4","5")) else "ok"}">{E(c)}</td><td>{E(d_)}</td></tr>' for a, b, c, d_ in rows_)
            return f'<figure class="shot pg-static"><table class="pgs"><tr><th></th><th>request</th><th>status</th><th>response</th></tr>{trs}</table></figure>'
        PG_USED[0] = True
        pub = {k: cfg[k] for k in ("files", "entry", "db", "table", "presets", "variants", "labels", "hint")}
        js = json.dumps(pub, ensure_ascii=False).replace("</", "<\\/")
        return f'<div class="pg" data-pg><script type="application/json" class="pg-data">{js}</script><noscript>JavaScript is needed for the live playground.</noscript></div>'
    capdiv = f'<figcaption>{E(cap)}</figcaption>' if cap else ""
    return f'<figure class="shot{" bleed" if bleed else ""}">{inner}{capdiv}</figure>'

# ---------- bullets + engagement ----------
def bullets_html(bs, tag="ul"):
    out = []
    for i, b in enumerate(bs or []):
        lead = f'<b>{E(b["lead"])}</b> ' if b.get("lead") else ""
        c = " ".join(x for x in ("mono" if b.get("mono") else "", "strike" if b.get("strike") else "") if x)
        cls = f' class="{c}"' if c else ""
        txt = E(b.get("text", ""))
        if b.get("strike"): txt = f'<span class="st">{txt}</span>'
        out.append(f'<li data-rk="bullet:{i}"{cls}>{lead}{txt}</li>')
    return f'<{tag} class="pts">' + "".join(out) + f"</{tag}>" if out else ""

def engage_html(sl):
    eng = sl.get("engagement") or {}; t = eng.get("type")
    if not t or t == "none" or sl.get("_answerFor"): return ""
    opts = eng.get("options") or []; corr = eng.get("correctOptionId"); fb = eng.get("feedback") or {}
    label = {"poll": S["question"], "activity": S["activity"], "demo": S["demo"]}.get(t, S["question"])
    prompt = eng.get("prompt", "")
    h = f'<div class="eg-k">{E(label)}</div>' + (f'<p class="eg-p" id="eg-{E(sl["id"])}">{E(prompt)}</p>' if prompt else "")
    mode = "info"
    if opts and t in ("quiz", "question", "poll"):
        mode = "quiz" if corr else "poll"
        btns = []
        for o in opts:
            ok = o["id"] == corr
            f = fb.get(o["id"]) or (fb.get("correct") if ok else fb.get("incorrect")) or ""
            btns.append(f'<button type="button" class="opt" role="radio" aria-checked="false" data-opt="{E(o["id"])}" data-fb="{E(f)}">'
                        f'<span class="ot">{E(o.get("text",""))}</span><span class="bar"></span><span class="cnt"></span></button>')
        h += f'<div class="opts" role="radiogroup" aria-labelledby="eg-{E(sl["id"])}">' + "".join(btns) + '</div>'
        h += '<div class="eg-fb" aria-live="polite"></div>'
        if mode == "quiz":
            ctext = next((o.get("text", "") for o in opts if o["id"] == corr), "")
            expl = fb.get(corr) or fb.get("correct") or fb.get("explanation") or ""
            h += f'<button type="button" class="eg-reveal">{E(S["reveal"])}</button>'
            inline = (eng.get("answerPlacement") == "inline") or (meta.get("deliveryMode") == "self-read" and not eng.get("answerPlacement"))
            h += f'<div class="eg-ans{" inline" if inline else ""}"><b>{E(S["answer"])}:</b> {E(ctext)}{(" — " + E(expl)) if expl else ""}</div>'
        else:
            h += f'<div class="eg-note">{E(S["poll"])}</div>'
    elif t == "demo":
        if eng.get("assetRef"):
            src = asset_src(eng["assetRef"])
            if src: h += f'<img class="eg-img" src="{src}" alt="{E(A.alt(eng["assetRef"], prompt))}">'
        if eng.get("url"): h += f'<div class="eg-link">{link(eng["url"], eng["url"])}</div>'
    return f'<div class="engage" data-mode="{mode}" data-correct="{E(corr or "")}">{h}</div>'

# ---------- reveal wiring ----------
def reveal_attrs(sl):
    steps = (sl.get("animation") or {}).get("reveals", [])
    tok_step = {}
    for r in steps:
        for tok in r.get("show", []): tok_step[tok] = r.get("step", 1)
    return tok_step, (max([r.get("step", 1) for r in steps], default=0))

def reveal_extras(sl):
    """step -> zoom region, step -> presenter note (JSON for the runtime)."""
    zs, ns = {}, {}
    for r in (sl.get("animation") or {}).get("reveals", []):
        st = str(r.get("step", 1))
        z = r.get("zoom")
        if isinstance(z, dict) and all(k in z for k in "xywh"):
            zs[st] = {k: float(z[k]) for k in "xywh"}
        if r.get("note"):
            ns[st] = r["note"]
    return zs, ns

def build_steps(body_html, start):
    """animation.build "steps": each diagram node / timeline event / sequence message gets its own click."""
    n = [start]
    def rep_(m):
        n[0] += 1
        return f'{m.group(0)} data-step="{n[0]}"'
    out = re.sub(r'<(?:div|g) class="(?:node[^"]*|ev|msg|dg)"', rep_, body_html)
    return out, n[0]

def links_html(sl):
    hot, row = [], []
    for k, ln in enumerate(sl.get("links") or []):
        kind = ln.get("kind", "branch"); j = IDX.get(ln.get("to"), -1)
        lab = ln.get("label") or (slides[j].get("actionTitle", "") if j >= 0 else S["goBack"])
        attrs = f'data-link="{j}" data-kind="{E(kind)}" data-n="{k+1}"'
        r = ln.get("region")
        if r:
            hot.append(f'<button type="button" class="hot" {attrs} aria-label="{E(lab)}" title="{E(lab)}" '
                       f'style="left:{100*float(r.get("x",0)):.2f}%;top:{100*float(r.get("y",0)):.2f}%;width:{100*float(r.get("w",.2)):.2f}%;height:{100*float(r.get("h",.2)):.2f}%"></button>')
        else:
            row.append(f'<button type="button" class="lk lk-{E(kind)}" {attrs}><span class="lk-n">{k+1}</span>{E(lab)}</button>')
    return "".join(hot) + (f'<nav class="links">{"".join(row)}</nav>' if row else "")

def with_steps(body_html, tok_step):
    def rep(m):
        rk = m.group(1)
        return f' data-rk="{rk}"' + (f' data-step="{tok_step[rk]}"' if rk in tok_step else "")
    return re.sub(r' data-rk="([^"]+)"', rep, body_html)

# ---------- slide renderers ----------
def kicker_html(sl, kicker):
    if TOK["kicker"] == "number" and sec_index(sl):
        return f'<div class="kicker"><span class="kn">{sec_index(sl):02d}</span>{(" — " + kicker) if kicker else ""}</div>'
    return f'<div class="kicker">{kicker}</div>' if kicker else ""

def head(sl, kicker, title):
    ls = bl.title_scale_for(sl.get("actionTitle", ""))
    return f'<div class="hd">{kicker_html(sl, kicker)}<h2 class="title" data-rk="title" style="--ls:{ls}">{title}</h2></div>'

def slide_section(sl):
    role = sl.get("role", "concept"); lay = sl.get("layout")
    dark = sl.get("dark", role in ("cover", "stakes", "close", "quote", "divider")); CUR_DARK[0] = dark
    bgk = (sl.get("background") or {}); photo = asset_src(bgk.get("assetRef") or bgk.get("photo"))
    cls = "slide " + ("dark" if dark else "light") + (f" lay-{lay}" if lay else "") + f" role-{role}"
    if photo: cls += " has-photo"
    tok_step, mx = reveal_attrs(sl)
    title = E(sl.get("actionTitle", "")); kicker = E(sl.get("kicker", ""))
    ex = sl.get("exhibit"); eng = engage_html(sl)
    CODE_CTX["base"] = mx; CODE_CTX["steps"] = []
    bg = ""
    kb = " kb" if (sl.get("animation") or {}).get("background") == "kenburns" else ""
    if not photo:
        _css, _extra = BGS.html_layer(BGS.resolve(BP, sl, dark, TOK, pal, LIGHT))
        bg = f'<div class="bgx" style="{_css}" aria-hidden="true">{_extra}</div>'
    if photo: bg = f'<div class="photo{kb}" style="background-image:url({photo})" role="img" aria-label="{E(A.alt(bgk.get("assetRef"), ""))}"></div><div class="scrim"></div>'
    body = ""
    if role == "cover" and not lay:
        body = (f'<div class="c cover"><div class="col">'
                f'{f"<div class=eyebrow>{kicker}</div>" if kicker else ""}'
                f'<h1>{title or E(meta.get("title",""))}</h1>'
                f'{"<div class=sub>" + E(meta.get("subtitle","")) + "</div>" if meta.get("subtitle") else ""}'
                f'{"<div class=team>" + " · ".join(E(a) for a in meta.get("authors",[])) + "</div>" if meta.get("authors") else ""}'
                f'</div></div>')
    elif lay == "statement" or (not lay and role in ("stakes", "close", "quote", "divider")):
        extra = "".join(f'<p data-rk="bullet:{i}" class="strike"><span class="st">{E(b.get("text",""))}</span></p>' if b.get("strike")
                        else f'<p data-rk="bullet:{i}">{E(b.get("text",""))}</p>' for i, b in enumerate(sl.get("bullets", [])))
        num = f'<div class="bigsec">{sec_index(sl):02d}</div>' if role == "divider" and sec_index(sl) else ""
        body = f'<div class="c statement"><div class="col">{num}{kicker_html(sl, kicker) if lay else ""}<h2 data-rk="title">{title}</h2>{extra}{eng}</div></div>'
    elif lay == "big-number":
        bn = (ex or {}).get("bigNumber") or {}
        body = (f'<div class="bign"><div class="col">{kicker_html(sl, kicker)}'
                f'<div class="bn-v" data-rk="exhibit">{E(str(bn.get("value","")))}<span class="bn-u">{E(bn.get("unit",""))}</span></div>'
                f'{"<div class=bn-c>" + E(bn.get("context","")) + "</div>" if bn.get("context") else ""}'
                f'<h2 class="bn-t" data-rk="title">{title}</h2>{bullets_html(sl.get("bullets"))}{eng}</div></div>')
    elif lay == "split":
        side = (ex or {}).get("side", "left")
        img = ex and ex.get("type") == "image" and not bl.exhibit_devices(ex)
        vis = f'<div class="sp-vis{" fill" if img else ""}" data-rk="exhibit">{exhibit_html(ex, bleed=bool(img))}</div>'
        txt = f'<div class="sp-txt">{kicker_html(sl, kicker)}<h2 class="title" data-rk="title" style="--ls:{bl.title_scale_for(sl.get("actionTitle",""))*0.82:.2f}">{title}</h2>{bullets_html(sl.get("bullets"))}{eng}</div>'
        body = f'<div class="split side-{side}">{vis + txt if side == "left" else txt + vis}</div>'
    elif lay == "full-exhibit":
        strip = " · ".join(E(b.get("text", "")) for b in sl.get("bullets", []))
        body = (f'<div class="stack">{head(sl, kicker, title)}<div class="full"><div class="fx" data-rk="exhibit">{exhibit_html(ex)}</div>'
                + (f'<div class="strip" data-rk="bullet:0">{strip}</div>' if strip else "") + f'{eng}</div></div>')
    elif role == "agenda":
        tiles = []
        # the hub's own section is "you are here", not a destination; sections can opt out with "hub": false
        secs = [sec for sec in sections if sl["id"] not in (sec.get("slideIds") or []) and sec.get("hub", True)]
        for i, sec in enumerate(secs):
            first = (sec.get("slideIds") or [None])[0]
            goto = (next((j for j, s in enumerate(slides) if s["id"] == first), 0)) if first else 0
            sm = f'<span class="tsum">{E(sec["summary"])}</span>' if sec.get("summary") else ""
            tiles.append(f'<button type="button" class="tile" data-goto="{goto}"><span class="tn">{i+1:02d}</span><span class="ts">{E(sec.get("title",""))}</span>{sm}</button>')
        many = " many" if len(tiles) > 4 else ""
        body = head(sl, kicker, title) + f'<div class="bd"><div class="tiles{many}">{"".join(tiles)}</div></div>'
    else:
        bl_ = bullets_html(sl.get("bullets", []))
        exh = exhibit_html(ex)
        if role in ("references", "appendix"):
            if sl.get("_entries"):
                lis = "".join('<li>' + (f'<span class="rn">[{e["n"]}]</span> ' if e.get("n") else "")
                              + " — ".join(f"<bdi>{E(p)}</bdi>" for p in e["parts"])
                              + (f' — <a href="{E(e["url"])}" target="_blank" rel="noopener noreferrer"><bdi>{E(bl.url_label(e["url"]))}</bdi></a>' if e.get("url") else "")
                              + '</li>' for e in sl["_entries"])
            else:
                lis = "".join(f'<li>{E(b.get("text",""))}</li>' for b in sl.get("bullets", []))
            body = head(sl, kicker if kicker != title else "", title) + f'<div class="bd"><ol class="refs">{lis}</ol></div>'
        elif (ex and ex.get("type") == "diagram") or (role == "process" and ex):
            body = head(sl, kicker, title) + f'<div class="bd proc"><div data-rk="exhibit">{exh}</div>{bl_}{eng}</div>'
        elif (ex and ex.get("type") == "table") or (role == "comparison" and ex):
            body = head(sl, kicker, title) + f'<div class="bd"><div data-rk="exhibit">{exh}</div>{bl_}{eng}</div>'
        elif ex:
            side = ex.get("side", "left")
            vis = f'<div class="vis" data-rk="exhibit">{exh}</div>'; txt = f'<div class="txt">{bl_}{eng}</div>'
            body = head(sl, kicker, title) + f'<div class="bd"><div class="two side-{side}">{vis + txt if side == "left" else txt + vis}</div></div>'
        else:
            body = head(sl, kicker, title) + f'<div class="bd">{bl_}{eng}</div>'
    for st_ in CODE_CTX["steps"]:   # a code walkthrough: one click per step, after the slide's own reveals
        mx = max(mx, st_["step"])
        for tok_ in st_["show"]: tok_step[tok_] = st_["step"]
    body = with_steps(body, tok_step)
    anim = sl.get("animation") or {}
    for i_, b_ in enumerate(sl.get("bullets") or []):   # a struck belief appears first; the next click strikes it
        if b_.get("strike") and tok_step.get(f"bullet:{i_}", 0) >= mx:
            mx = tok_step.get(f"bullet:{i_}", 0) + 1
    if anim.get("build") == "steps" and not PDF:   # builds follow the reveals that show something; zoom/note-only steps may sit on a build step
        shown_max = max([r.get("step", 1) for r in anim.get("reveals", []) if r.get("show")], default=0)
        ex_step = max([r.get("step", 1) for r in anim.get("reveals", []) if "exhibit" in (r.get("show") or [])], default=-1)
        first_with_exhibit = 'class="dg"' in body and ex_step == shown_max and shown_max > 0   # no empty click: part 1 arrives with the diagram
        body, bend = build_steps(body, shown_max - 1 if first_with_exhibit else shown_max)
        mx = max(mx, bend)
    zs, ns = reveal_extras(sl)
    extra_attrs = ""
    if anim.get("transition"): extra_attrs += f' data-tr="{E(anim["transition"])}"'
    if zs: extra_attrs += f" data-zooms='{E(json.dumps(zs))}'"
    if ns: extra_attrs += f" data-snotes='{E(json.dumps(ns, ensure_ascii=False))}'"
    lk = links_html(sl)
    if '<nav class="links">' in lk: cls += " has-lk"   # reserve a row at the bottom so link chips never sit on content
    deco = ""
    si = sec_index(sl)
    if not dark and TOK["motif"] == "rule" and role not in ("cover",):
        st = next((s.get("title", "") for s in sections if si and s is sections[si-1]), "")
        deco += f'<div class="runhead"><span>{E(meta.get("title",""))}{(" · " + E(st)) if st else ""}</span><span class="pg"></span></div>'
    if not dark and TOK["motif"] == "numbers" and si and role not in ("references", "appendix"):
        deco += f'<div class="secnum" aria-hidden="true">{si:02d}</div>'
    foot = bl.slide_footer(BP, sl, bl.slide_asset_ids(sl))
    foot = f'<div class="foot"><cite>{E(foot)}</cite></div>' if foot and role not in ("references",) else ""
    notes = f'<aside class="notes">{E(sl.get("speakerNotes",""))}</aside>' if sl.get("speakerNotes") else ""
    return (f'<section class="{cls}" id="s-{E(sl["id"])}" data-max="{mx}"{extra_attrs} aria-roledescription="slide" aria-label="{E(sl.get("actionTitle") or role)}">'
            f'{bg}{deco}<div class="ov"></div>{body}{lk}{foot}{notes}</section>')

SECTIONS_HTML = "".join(slide_section(s) for s in slides)

rows = []
if sections:
    idset = {s["id"]: i for i, s in enumerate(slides)}
    used = set()
    for sec in sections:
        r = [idset[x] for x in sec.get("slideIds", []) if x in idset]; used |= set(r)
        if r: rows.append(r)
    leftover = [i for i in range(len(slides)) if i not in used]
    if leftover: rows.append(leftover)
else:
    rows = [list(range(len(slides)))]
ROWS = [len(r) for r in rows]
ORDER = [i for r in rows for i in r]
if CANVAS:
    POS = bl.canvas_positions(BP, slides)
else:  # the classic grid: one row per section, reading order left to right
    POS = [None] * len(slides)
    for r_, row_ in enumerate(rows):
        for c_, i_ in enumerate(row_):
            POS[i_] = {"x": c_ * (1920 + 520) + 960, "y": r_ * (1080 + 520) + 540, "z": 0, "s": 1, "r": 0, "tx": 0, "ty": 0}
DEPTH = CANVAS and any(p["tx"] or p["ty"] or p["z"] for p in POS)
HUB_I = IDX.get(nav.get("hubSlideId"), next((i for i, s in enumerate(slides) if s.get("role") == "agenda"), 0))
START_I = IDX.get(nav.get("startSlideId"), 0)

# ---------- fonts: embedded from the shipped OFL library, never a CDN (the deck must open offline) ----------
NEED_HE = RTL or bool(re.search("[\u0590-\u05FF]", json.dumps(BP, ensure_ascii=False)))
SUBS = ("latin", "hebrew") if NEED_HE else ("latin",)
font_face = ""; embedded = set()
def _embed(name):
    global font_face
    if name in embedded or not EMBED: return
    css = bl.font_face_css(name, SUBS)
    if css: font_face += css; embedded.add(name)
if FONT and os.path.exists(FONT):   # --font=path.ttf: the user's own display font
    b64 = base64.b64encode(open(FONT, "rb").read()).decode()
    font_face = f'@font-face{{font-family:"{fonts["display"]}";src:url(data:font/ttf;base64,{b64}) format("truetype");font-weight:200 800}}'
    embedded.add(fonts["display"])
for _n in (fonts["display"], fonts["body"], fonts["mono"]): _embed(_n)
# Hebrew text always has an embedded Hebrew-capable face behind it (Latin-only display fonts fall back per glyph)
HE_FALLBACK = next((n for n in (fonts["body"], fonts["display"]) if bl.has_hebrew(n) and n in embedded), None)
if NEED_HE and not HE_FALLBACK:
    _embed("Assistant"); HE_FALLBACK = "Assistant" if "Assistant" in embedded else None
def _stack(*names):
    seen = []
    for n in names:
        if n and n not in seen: seen.append(n)
    return ",".join(f'"{n}"' for n in seen) + ',system-ui,"Segoe UI","Noto Sans Hebrew","Arial Hebrew",Arial,sans-serif'
stack = _stack(fonts["display"], HE_FALLBACK, fonts["body"])
body_stack = _stack(fonts["body"], HE_FALLBACK)
mono_stack = f'"{fonts["mono"]}",ui-monospace,Menlo,Consolas,monospace'
if bl.font_max_weight(fonts["display"]) < 600 and not FONT:   # single-weight display faces: no faux bold
    TOK["titleWeight"] = 400

M = TOK["margin"]; TS = TOK["titleScale"]; TW = TOK["titleWeight"]; BS = TOK["bodyScale"]; RAD = TOK["radius"]
FRAME = TOK["frame"]
BODYCLS = f'sys-{SYS} frame-{FRAME} motif-{TOK["motif"]} kick-{TOK["kicker"]} cover-{TOK["coverAlign"]}' + (" pdf" if PDF else "") + (" rm" if RM_META else "")

_HE = LANG.split("-")[0] == "he"
_KEYS = [("→ / Space", "הבא", "next"), ("←", "הקודם", "back"), ("Home / End", "התחלה / סוף", "first / last"),
         ("1–9", "קפיצה לקישור בשקף", "follow a link on the slide"), ("U", "חזרה מקפיצה", "return from a jump"),
         ("M", "מפה (שקף הרכזת)", "map (hub slide)"), ("O", "מבט־על", "overview"), ("N", "הערות", "notes"),
         ("P", "מסך מציג בחלון נפרד", "presenter window"), ("B / .", "מסך שחור", "black screen"),
         ("R", "תנועה מופחתת", "reduced motion"), ("F", "מסך מלא", "full screen"), ("?", "המקשים האלה", "these keys")]
HELP = "<b>" + E(S["help"]) + "</b><br>" + "<br>".join(f"<kbd>{E(k)}</kbd>{E(h if _HE else en)}" for k, h, en in _KEYS)
CFG = {"POS": POS, "ROWS": ROWS, "RTL": RTL, "CANVAS": CANVAS, "HUB": HUB_I, "START": START_I,
       "IDS": [s.get("id") for s in slides], "TITLES": [s.get("actionTitle") or s.get("role", "") for s in slides],
       "T": {k: S[k] for k in ("correct", "incorrect", "answer", "next", "notes", "end", "step", "presenter", "goBack")},
       "RM": RM_META, "LANG": LANG, "PDF": PDF}
RUNTIME = open(os.path.join(HERE, "deck_runtime.js"), encoding="utf-8").read().replace(
    "/*CFG*/{}", json.dumps(CFG, ensure_ascii=False).replace("</", "<\\/")) + CB.RUNTIME

PG_SCRIPTS = ""
for _b in RX_BUNDLES:   # live React demos: the bundle mounts every [data-rx-mount]; ↻ remounts (fresh state)
    _js = open(os.path.join(BPDIR, _b), encoding="utf-8").read().replace("</script", "<\\/script")
    PG_SCRIPTS += f'<script>{_js}</script>'
if RX_BUNDLES:
    PG_SCRIPTS += ('<script>document.addEventListener("click",function(e){var b=e.target.closest&&e.target.closest(".rx-reset");'
                   'if(!b||!window.ReactDeck)return;e.stopPropagation();var m=b.closest(".rx").querySelector("[data-rx-mount]");'
                   'var f=document.createElement("div");f.setAttribute("data-rx-mount",m.getAttribute("data-rx-mount"));m.replaceWith(f);window.ReactDeck.mount(f);});</script>')
if PG_USED[0]:   # only decks with a playground carry the SQL engine (~0.5 MB)
    _al, _pg = PG.vendor_js()
    PG_SCRIPTS = (f'<script>{_al}</script><script>{_pg}\ndocument.querySelectorAll(".pg[data-pg]").forEach(function (e) {{ Playground.mount(e); }});</script>')

HTML = r'''<!DOCTYPE html><html lang="''' + E(LANG) + '"' + (' dir="rtl"' if RTL else '') + r'''><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>''' + E(meta.get("title", "Deck")) + r'''</title><style>
''' + font_face + r'''
:root{--bg:#''' + pal["bg"] + r''';--bgAlt:#''' + pal["bgAlt"] + r''';--ink:#''' + pal["ink"] + r''';--mute:#''' + pal["mute"] + r''';
--accent:#''' + pal["accent"] + r''';--accent2:#''' + pal["accent2"] + r''';--hair:#''' + pal["hair"] + r''';--dark:#''' + pal["dark"] + r''';--light:#''' + LIGHT + r''';
--disp:''' + stack + r''';--body:''' + body_stack + r''';--mono:''' + mono_stack + r''';--ease:cubic-bezier(.65,0,.2,1);--m:''' + str(M) + r'''px;--ts:''' + str(TS) + r''';--tw:''' + str(TW) + r''';--bs:''' + str(BS) + r''';--r:''' + str(RAD) + r'''px}
*{margin:0;padding:0;box-sizing:border-box}html,body{height:100%;overflow:hidden;background:#0b141d;font-family:var(--body)}
.title,.cover h1,.statement h2,.bn-v,.bn-t,.bigsec,.tile .tn,.tile .ts,.secnum,.eyebrow,.kicker{font-family:var(--disp)}
.vp{position:fixed;inset:0;overflow:hidden}.stage{position:absolute;left:0;top:0;width:1920px;height:1080px;transform-origin:0 0;overflow:hidden;background:var(--dark)}
.world{position:absolute;left:0;top:0;transform-origin:0 0;direction:ltr}
.slide{position:absolute;width:1920px;height:1080px;overflow:hidden;''' + ('direction:rtl;text-align:right' if RTL else 'text-align:left') + r''';box-shadow:0 40px 120px rgba(0,0,0,.45)}
.slide.light{background-color:var(--light);color:var(--ink)}
''' + DG.CSS + CB.CSS + PG.CSS + r'''
.rx{display:flex;flex-direction:column;padding:0!important;overflow:hidden;background:#fff}
.rx-bar{display:flex;align-items:center;gap:16px;padding:12px 18px;background:#eef1f5;border-bottom:1px solid #d9dee6;font:600 20px var(--mono);color:#56607a}
.rx-url{flex:1;background:#fff;border:1px solid #d9dee6;border-radius:999px;padding:6px 18px;color:#2c3550;text-align:left}
.rx-reset{background:none;border:1px solid #c5ccd8;border-radius:8px;font-size:22px;padding:0 12px;cursor:pointer;color:#3d4766}.rx-reset:hover,.rx-reset:focus-visible{border-color:var(--accent);color:var(--accent)}
.rx-page{flex:1;min-height:300px;padding:30px 44px;background:#fff;color:#111;text-align:left;font:400 30px/1.35 system-ui,"Segoe UI",Roboto,Arial,sans-serif;overflow:auto}
.rx-page h1{font-size:2.1em;font-weight:700;margin:.2em 0 .35em;line-height:1.1}.rx-page h2{font-size:1.5em;font-weight:700;margin:.35em 0}.rx-page p{margin:.5em 0}
.rx-page button{font:inherit;font-size:.9em;padding:.2em .9em;margin:.2em .3em .2em 0;border:1px solid #8f96a3;border-radius:6px;background:#f1f2f4;color:#111;cursor:pointer}
.rx-page button:hover{background:#e4e7ec}.rx-page button:active{transform:translateY(1px)}
.rx-hint{padding:12px 22px;background:var(--bgAlt);border-top:1px solid var(--hair);font-size:24px;color:var(--mute)}
.rx figcaption{padding:10px 22px}

.slide{isolation:isolate}.bgx{position:absolute;inset:0;z-index:-1;pointer-events:none}.bgx .gen{position:absolute;inset:0;width:100%;height:100%;opacity:0;transition:opacity .8s}.bgx .gen.on{opacity:1}
.slide.dark{background:var(--dark);color:#fff}
.photo{position:absolute;inset:-4%;background-size:cover;background-position:center;filter:saturate(.8)}
.scrim{position:absolute;inset:0;background:linear-gradient(''' + ('270deg' if RTL else '90deg') + r''',rgba(28,42,58,.96),rgba(28,42,58,.62) 70%,rgba(28,42,58,.4))}
.hd{position:absolute;right:var(--m);left:var(--m);top:74px;z-index:2}
.kicker{font-size:28px;font-weight:700;color:var(--accent);margin-bottom:12px}
.kick-caps .kicker{font-size:22px;letter-spacing:.14em;text-transform:uppercase;color:var(--mute)}.kick-number .kn{color:var(--accent);font-variant-numeric:tabular-nums}
.title{font-size:max(46px,calc(70px * var(--ts) * var(--ls,1)));font-weight:var(--tw);line-height:1.07;color:var(--ink);letter-spacing:-.01em}
.slide.dark .title{color:#fff}
.bd{position:absolute;right:var(--m);left:var(--m);top:300px;bottom:140px;z-index:2}
.two{display:grid;grid-template-columns:5fr 6fr;gap:70px;height:100%;align-items:center;direction:ltr}.two.side-right{grid-template-columns:6fr 5fr}
.two>*{direction:''' + ('rtl' if RTL else 'ltr') + r''';min-width:0}
.pts{list-style:none}.pts li{position:relative;font-size:calc(34px * var(--bs));line-height:1.35;color:var(--mute);margin-bottom:22px;padding-''' + START + r''':46px}
.pts li::before{content:"";position:absolute;''' + START + r''':0;top:.55em;width:16px;height:16px;border-radius:4px;background:var(--accent)}
.pts li b{color:var(--ink);font-weight:800}.pts li.mono{font-family:var(--mono);direction:ltr;unicode-bidi:isolate}
.refs{list-style:none;counter-reset:r}.refs li{font-size:25px;line-height:1.4;color:var(--mute);margin-bottom:14px}.refs a{color:var(--accent);text-decoration:underline;text-underline-offset:4px}
.shot{background:#fff;border:1px solid var(--hair);border-radius:var(--r);padding:16px;box-shadow:0 20px 50px rgba(26,34,48,.14)}
.frame-hairline .shot{box-shadow:none;padding:0;border-radius:var(--r)}.frame-hairline .shot figcaption{padding:10px 14px}
.frame-bleed .shot{background:none;border:0;box-shadow:none;padding:0}
.shot .frame{border-radius:calc(var(--r) * .6);overflow:hidden;background:#0f1a26;display:flex;align-items:center;justify-content:center;min-height:200px}
.shot .frame.chart{background:#fff;padding:14px}.frame-bleed .shot .frame.chart{background:none}.shot .frame.ph{color:#8aa;font-family:var(--mono);padding:60px}
.shot img{display:block;max-width:100%;max-height:560px}.shot figcaption{font-size:22px;color:var(--mute);margin-top:10px}
.chart-svg,.seq-svg{direction:ltr}svg text{unicode-bidi:plaintext}.refs .rn{font-weight:800;color:var(--ink);unicode-bidi:isolate}
pre.code{color:#cfe;font-family:var(--mono);font-size:22px;padding:24px;text-align:left;direction:ltr;unicode-bidi:plaintext;overflow:auto;white-space:pre-wrap}
.ex-table{width:100%;border-collapse:collapse;font-size:28px}.ex-table th{background:var(--dark);color:#fff;font-weight:700;padding:20px;text-align:''' + START + r'''}
.ex-table td{padding:20px;color:var(--mute);border-bottom:1px solid var(--hair)}.ex-table tbody tr:nth-child(odd){background:var(--bgAlt)}
.ex-table td:first-child{color:var(--ink);font-weight:700}
.proc .pts{margin-top:40px}
.diagram .chain{display:flex;gap:16px;align-items:stretch}.diagram .node{flex:1;background:#fff;border:1px solid var(--hair);border-radius:var(--r);padding:26px 16px;text-align:center;box-shadow:0 14px 34px rgba(26,34,48,.1)}
.frame-hairline .diagram .node,.frame-bleed .diagram .node{box-shadow:none}
.node .nn{font:700 24px var(--mono);color:var(--accent)}.node .nm{font-size:30px;font-weight:800;color:var(--ink);margin-top:8px}
.node.last{background:var(--dark)}.node.last .nn{color:var(--accent2)}.node.last .nm{color:#fff}.diagram .cap{margin-top:22px;font-size:26px;color:var(--mute)}
.timeline{display:flex;position:relative;padding-top:40px}.timeline::before{content:"";position:absolute;top:58px;left:0;right:0;height:3px;background:var(--hair)}
.timeline .ev{flex:1;position:relative;padding:0 10px}.timeline .dot{width:36px;height:36px;border-radius:50%;background:var(--accent);border:6px solid var(--light);position:relative;z-index:1}
.timeline .ev:last-child .dot{background:var(--accent2)}.timeline .when{font:800 28px var(--disp);color:var(--accent);margin-top:18px}.timeline .nm{font-size:28px;color:var(--ink);margin-top:6px;line-height:1.25}
.cover .col{position:absolute;right:calc(var(--m) + 30px);left:calc(var(--m) + 30px);top:50%;transform:translateY(-52%)}.cover-center .cover .col,.cover-center .statement .col{text-align:center}
.eyebrow{font-size:30px;font-weight:700;color:var(--accent);margin-bottom:18px}
.cover h1{font-size:calc(150px * var(--ts));font-weight:var(--tw);line-height:.98;color:#fff;letter-spacing:-.02em}.cover .sub{font-size:44px;color:#cdd6de;margin-top:26px}.cover .team{font-size:34px;font-weight:700;color:var(--accent);margin-top:44px}
.has-photo .eyebrow,.has-photo .cover .team{color:#e6eef7;text-shadow:0 1px 10px rgba(8,16,28,.75)}.has-photo .eyebrow{opacity:.92}
.statement .col{position:absolute;right:calc(var(--m) + 30px);left:calc(var(--m) + 30px);top:50%;transform:translateY(-52%)}
.statement h2{font-size:calc(96px * var(--ts));font-weight:var(--tw);line-height:1.1;color:inherit}.statement p{font-size:38px;margin-top:28px}
.slide.dark .statement p{color:#aeb9c4}.slide.light .statement p{color:var(--mute)}.slide.light .statement h2{color:var(--ink)}
.bigsec{font-size:200px;font-weight:800;color:var(--accent2);line-height:1;margin-bottom:10px}
.bign .col{position:absolute;right:var(--m);left:var(--m);top:50%;transform:translateY(-50%)}
.bn-v{font-size:290px;font-weight:800;line-height:.9;color:var(--accent2);letter-spacing:-.03em;font-variant-numeric:tabular-nums;direction:ltr;unicode-bidi:isolate;display:inline-block}
.bn-u{font-size:110px;margin-inline-start:16px;color:var(--accent)}.bn-c{font-size:30px;color:var(--mute);margin-top:12px}
.bn-t{font-size:calc(58px * var(--ts));font-weight:var(--tw);line-height:1.12;margin:34px 0 26px;max-width:1500px;color:inherit}
.slide.light .bn-t{color:var(--ink)}
.split{position:absolute;inset:0;display:grid;grid-template-columns:1fr 1fr;direction:ltr}.split>*{direction:''' + ('rtl' if RTL else 'ltr') + r''';min-width:0}
.sp-vis{background:var(--bgAlt);display:flex;align-items:center;justify-content:center;padding:70px;overflow:hidden}
.sp-vis.fill{padding:0}.sp-vis.fill .shot,.sp-vis.fill .frame{width:100%;height:100%;border-radius:0;border:0;padding:0;box-shadow:none;background:none}
.sp-vis.fill img{width:100%;height:100%;max-height:none;object-fit:cover}.sp-vis.fill figcaption{position:absolute;bottom:0;padding:14px 24px;background:rgba(255,255,255,.88)}
.shot.device{background:none;box-shadow:none;border:0;padding:0;display:flex;flex-direction:column;align-items:center}
.device-svg{display:block;width:100%;height:600px;filter:drop-shadow(0 22px 34px rgba(10,16,24,.22));color:var(--mute)}
.sp-vis .device-svg{height:800px}.full .device-svg{height:620px!important}.two .device-svg{height:640px}
.sp-vis:has(.device){padding:48px}.lay-full-exhibit.dark .device-svg,.slide.dark .two .device-svg{filter:drop-shadow(0 22px 40px rgba(0,0,0,.5))}.shot.device figcaption{margin-top:14px}
.sp-vis>*{width:100%}.sp-vis .shot img{max-height:760px;margin:0 auto}.sp-vis{position:relative}
.sp-txt{padding:120px var(--m);display:flex;flex-direction:column;justify-content:center;position:relative;z-index:2}.sp-txt .title{margin-bottom:46px}
.stack{position:absolute;top:74px;bottom:120px;right:var(--m);left:var(--m);display:flex;flex-direction:column;z-index:2}.motif-rule .stack{top:96px}
.stack .hd{position:static;margin-bottom:34px}.full{flex:1;min-height:0;display:flex;flex-direction:column}
.full .fx{flex:1;min-height:0;display:flex;align-items:center;justify-content:center}.full .fx>*{max-width:100%;max-height:100%}
.full .shot{display:flex;flex-direction:column;max-height:100%}.full .shot .frame{min-height:0}
.full .fx>*{width:100%}.full .chart-svg,.full .seq-svg{width:100%!important;height:560px!important}
.full .shot img{max-height:560px;margin:0 auto}.strip{font-size:28px;color:var(--mute);margin-top:14px}
.tiles{display:flex;gap:40px;height:100%;align-items:center}.tile{flex:1;height:460px;border-radius:24px;padding:40px;cursor:pointer;background:rgba(255,255,255,.06);border:1.5px solid rgba(255,255,255,.16);transition:transform .4s,border-color .3s;font:inherit;text-align:inherit;display:block}
.slide.light .tile{background:#fff;border-color:var(--hair)}
.tiles.many{display:grid;grid-template-columns:repeat(3,1fr);gap:30px;align-content:center}.tiles.many .tile{height:auto;min-height:250px;padding:30px 34px}
.tiles.many .tile .tn{font-size:60px}.tiles.many .tile .ts{font-size:40px;margin-top:6px}.tile .tsum{display:block;font-size:25px;line-height:1.35;color:#b9c4cf;margin-top:12px}.slide.light .tile .tsum{color:var(--mute)}.tile:hover,.tile:focus-visible{transform:translateY(-10px);border-color:var(--accent2)}.tile .tn{display:block;font-size:90px;font-weight:800;color:var(--accent2)}.tile .ts{display:block;font-size:48px;font-weight:800;color:#fff;margin-top:14px}.slide.light .tile .ts{color:var(--ink)}
.runhead{position:absolute;top:30px;right:var(--m);left:var(--m);display:flex;justify-content:space-between;font-size:20px;letter-spacing:.06em;color:var(--mute);padding-bottom:12px;border-bottom:1px solid var(--hair);z-index:2}
.motif-rule .hd{top:96px}.motif-numbers .slide.light .hd{padding-inline-end:250px}
.secnum{position:absolute;top:10px;''' + END + r''':50px;font-size:230px;font-weight:800;line-height:1;color:var(--hair);opacity:.7;z-index:0;font-variant-numeric:tabular-nums}
.foot{position:absolute;bottom:44px;right:var(--m);left:var(--m);font-size:19px;line-height:1.35;color:var(--mute);z-index:3}.foot cite{font-style:normal}
.slide.dark .foot{color:#9aa6b2}
.engage{margin-top:28px;padding:28px 32px;border:1.5px solid var(--hair);border-radius:max(10px,var(--r));background:rgba(255,255,255,.75)}
.slide.dark .engage{background:rgba(255,255,255,.06);border-color:rgba(255,255,255,.2)}
.eg-k{font-size:20px;font-weight:800;letter-spacing:.1em;color:var(--accent);margin-bottom:6px}.eg-p{font-size:32px;font-weight:700;color:inherit;margin-bottom:18px;line-height:1.3}
.opts{display:grid;gap:12px}.opt{position:relative;display:flex;justify-content:space-between;align-items:center;gap:20px;font:inherit;font-size:28px;text-align:inherit;padding:16px 24px;border-radius:12px;border:2px solid var(--hair);background:#fff;color:var(--ink);cursor:pointer;overflow:hidden}
.opt:focus-visible{outline:4px solid var(--accent);outline-offset:3px}.opt[aria-checked=true]{border-color:var(--accent)}
.opt.ok{border-color:#1E7A46;background:#EAF6EF}.opt.no{border-color:#B42318;background:#FDECEA}
.opt .bar{position:absolute;inset-block:0;''' + START + r''':0;width:0;background:rgba(44,95,124,.12);transition:width .3s}.opt .ot,.opt .cnt{position:relative}.opt .cnt{font-weight:800;color:var(--accent)}
.eg-fb{min-height:40px;font-size:27px;margin-top:14px;color:inherit}.eg-reveal{margin-top:10px;font:inherit;font-size:22px;font-weight:700;background:none;border:0;color:var(--accent);cursor:pointer;text-decoration:underline;text-underline-offset:5px}
.eg-ans{display:none;font-size:27px;margin-top:12px}.eg-ans.inline{display:block}.eg-note{font-size:20px;color:var(--mute);margin-top:10px}
.eg-img{max-width:100%;max-height:380px;border-radius:10px;border:1px solid var(--hair)}.eg-link{font-size:26px;margin-top:10px}.eg-link a{color:var(--accent)}
.notes{display:none}.ov{display:none}
.slide{transform-origin:50% 50%;backface-visibility:hidden}
body.d3 .stage{perspective:2600px;perspective-origin:50% 50%}body.d3 .world{transform-style:preserve-3d}
.mv{position:absolute;inset:0}
#tl{position:absolute;left:0;top:0;width:1920px;height:1080px;z-index:40;pointer-events:none}#tl:empty{display:none}
#tl>.slide{left:0!important;top:0!important;transform:none!important}#tl .fl{position:absolute;margin:0;z-index:5}
.pts li.strike,.statement p.strike{color:var(--mute)}.st{background:linear-gradient(var(--accent2),var(--accent2)) no-repeat ''' + START + r''' 56%/0 4px;transition:background-size .7s var(--ease) .45s}
.slide.in .strike.x .st{background-size:100% 4px}
.photo.kb{animation:kb 26s ease-in-out infinite alternate}@keyframes kb{from{transform:scale(1) translate(0,0)}to{transform:scale(1.09) translate(-1.5%,-1%)}}
body.rm .photo.kb{animation:none}
.hot{position:absolute;z-index:8;border:3px dashed transparent;border-radius:14px;background:transparent;cursor:pointer;transition:border-color .3s,background .3s}
.hot:hover,.hot:focus-visible{border-color:var(--accent2);background:rgba(255,255,255,.08)}body.ui .slide.in .hot{border-color:rgba(127,140,155,.45)}
.has-lk .bd,.has-lk .stack{bottom:170px}.has-lk .sp-txt{padding-bottom:180px}
.links{position:absolute;bottom:96px;''' + START + r''':var(--m);display:flex;gap:14px;flex-wrap:wrap;z-index:6}
.lk{font:inherit;font-size:22px;font-weight:700;display:flex;align-items:center;gap:10px;padding:10px 20px 10px 12px;border-radius:999px;border:1.5px solid var(--hair);background:rgba(255,255,255,.9);color:var(--ink);cursor:pointer}
.slide.dark .lk{background:rgba(255,255,255,.08);border-color:rgba(255,255,255,.25);color:#fff}.lk:hover,.lk:focus-visible{border-color:var(--accent2)}
.lk-n{display:inline-grid;place-items:center;width:30px;height:30px;border-radius:50%;background:var(--accent);color:#fff;font-size:17px}.lk-back .lk-n{background:var(--mute)}
#blk{position:fixed;inset:0;background:#000;z-index:90;display:none;cursor:none}#blk.on{display:block}
#help{position:fixed;inset:0;z-index:80;display:none;align-items:center;justify-content:center;background:rgba(8,12,18,.72)}#help.on{display:flex}
#help .box{background:#121c27;color:#e8eef3;border-radius:18px;padding:34px 44px;font-size:19px;line-height:1.9;min-width:460px}#help kbd{display:inline-block;min-width:34px;text-align:center;font:700 16px var(--mono);background:#24313f;border-radius:6px;padding:1px 8px;margin-inline-end:12px}
#hb{display:none}#hb.on{display:inline}.mhide{visibility:hidden!important}
body.nocur,body.nocur *{cursor:none!important}
[data-step]{opacity:0;transform:translateY(26px);transition:opacity .6s var(--ease),transform .8s var(--ease)}
.slide.in [data-step].on{opacity:1;transform:none}
body.rm [data-step]{transform:none;transition:opacity .15s linear}body.rm .tile{transition:none}
@media (prefers-reduced-motion: reduce){[data-step]{transform:none;transition:opacity .15s linear}.tile,.opt .bar{transition:none}}
.hud{position:fixed;left:0;right:0;bottom:20px;display:flex;justify-content:center;z-index:50;opacity:0;transition:.4s}body.ui .hud,.hud:focus-within{opacity:1}
.hud .box{background:rgba(14,22,32,.82);backdrop-filter:blur(8px);border-radius:999px;padding:8px 16px;color:#cfd8e2;font-size:16px;font-weight:600;display:flex;gap:14px}
.hud button{background:none;border:0;color:#cfd8e2;font:inherit;cursor:pointer}.hud button:hover{color:#fff}
#notes{position:fixed;left:0;right:0;bottom:0;max-height:34vh;overflow:auto;background:rgba(14,22,32,.95);color:#e8eef3;padding:24px 8vw;font-size:24px;line-height:1.5;transform:translateY(100%);transition:.4s;z-index:60;''' + ('direction:rtl' if RTL else '') + r'''}#notes.open{transform:none}
body.overview .slide{cursor:pointer}body.overview .ov{display:block;position:absolute;''' + END + r''':40px;top:20px;font-size:180px;font-weight:800;color:var(--accent2);z-index:9}
@media print{@page{size:1920px 1080px;margin:0}html,body{height:auto;overflow:visible}.vp{position:static}.stage{position:static;transform:none!important;width:1920px;height:auto}.world{position:static;transform:none!important}
.slide{position:relative!important;left:auto!important;top:auto!important;transform:none!important;break-after:page;box-shadow:none}.hot,#tl,#help,#blk{display:none!important}.photo.kb{animation:none}
.st{background-size:100% 4px!important}[data-step]{opacity:1!important;transform:none!important}.hud,#notes{display:none}
.eg-reveal,.eg-fb,.eg-note,.opt .cnt,.opt .bar{display:none}}
body.pdf [data-step]{opacity:1;transform:none}body.pdf .st{background-size:100% 4px}
</style></head><body class="''' + BODYCLS + (' d3' if DEPTH else '') + r'''">
<div class="vp"><div class="stage" id="stage"><div class="mv" id="mv"><div class="world" id="world">''' + SECTIONS_HTML + r'''</div></div><div id="tl" aria-hidden="true"></div></div></div>
<div class="hud"><div class="box"><span id="count" dir="ltr"></span><button type="button" id="hb" data-a="back">''' + E(S["goBack"]) + r'''</button><button type="button" data-a="map">Map</button><button type="button" data-a="ov">Overview</button><button type="button" data-a="n">Notes</button><button type="button" data-a="rm" aria-pressed="false">Motion</button><button type="button" data-a="f">Full</button></div></div>
<div id="notes" aria-live="off"></div><div id="blk"></div>
<div id="help" role="dialog" aria-label="keys"><div class="box">''' + HELP + r'''</div></div>
<script>
''' + RUNTIME + r'''</script>''' + PG_SCRIPTS + r'''</body></html>'''

with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as f:
    f.write(HTML)
for w in A.warnings: print("warning:", w)
print("saved", os.path.join(OUT, "index.html"), "| slides:", len(slides), "| rtl:", RTL, "| zoom:", ZOOM, "| system:", d.get("system") or SYS)
