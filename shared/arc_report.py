# -*- coding: utf-8 -*-
"""Know / Feel / Do arc report: the deck's beats and energy curve, before anything is built.

Usage:  python shared/arc_report.py blueprint.json [--svg arc.svg]
Prints one row per slide (K/F/D, energy, device), a one-line arc, and the kfd warnings.
With --svg, also writes a small line chart of the energy curve (points labelled K/F/D).
Show it to the user with the outline; it is the cheapest moment to fix a flat or info-only deck.
"""
import html
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blueprint_lib as bl  # noqa: E402

LETTER = {"know": "K", "feel": "F", "do": "D", None: "·"}
# dataviz reference palette, categorical slots 1-3 (validated all-pairs, light surface)
COLOR = {"know": "#257de0", "feel": "#f47230", "do": "#00b894", None: "#9c9c9c"}
BARS = " ▁▂▃▄▅▆▇█"


def text_report(bp):
    arc = bl.kfd_arc(bp)
    obj = (bp.get("narrative") or {}).get("objectives") or {}
    lines = []
    if obj:
        lines.append("KNOW: " + " | ".join(obj.get("know") or []) or "—")
        f = obj.get("feel") or {}
        lines.append("FEEL: %s → %s" % (f.get("from", "?"), f.get("to", "?")))
        d = obj.get("do") or {}
        lines.append("DO:   %s  (when: %s; first step: %s)" % (d.get("action", "?"), d.get("when", "?"),
                                                              d.get("firstStep", "?")))
        lines.append("")
    lines.append("%3s  %-22s %-5s %-7s %s" % ("#", "slide", "beat", "energy", "device"))
    for i, sid, t, e, dev in arc:
        bar = (BARS[min(8, e * 2 - 1)] * 1 + " %d" % e) if e else "  -"
        lines.append("%3d  %-22s %-5s %-7s %s" % (i, (sid or "")[:22], t or "-", bar, dev or ""))
    lines.append("")
    lines.append("arc:    " + "".join(LETTER.get(t, "?") for _, _, t, _, _ in arc))
    lines.append("energy: " + "".join(BARS[min(8, e * 2 - 1)] if e else " " for _, _, _, e, _ in arc))
    counts = {t: sum(1 for x in arc if x[2] == t) for t in bl.KFD_TYPES}
    lines.append("know %(know)d · feel %(feel)d · do %(do)d" % counts
                 + " · untagged %d" % sum(1 for x in arc if not x[2]))
    ws = bl.kfd_warnings(bp)
    lines.append("")
    lines.extend(("warning  " + w) for w in ws) if ws else lines.append("arc: no warnings")
    return "\n".join(lines)


def svg_report(bp, rtl=False):
    arc = [a for a in bl.kfd_arc(bp) if a[3]]
    W, H, L, R, T, B = 720, 260, 44, 16, 40, 34
    n = max(1, len(arc) - 1)
    xs = [L + (W - L - R) * k / n for k in range(len(arc))]
    if rtl:
        xs = [W - R - (x - L) for x in xs]
    y = lambda e: T + (H - T - B) * (5 - e) / 4  # noqa: E731
    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" font-family="system-ui,sans-serif" '
         'font-size="12" role="img" aria-label="Energy curve by slide, labelled Know / Feel / Do">' % (W, H),
         '<rect width="100%" height="100%" fill="#ffffff"/>',
         '<text x="%d" y="18" fill="#191919" font-weight="600">Energy curve (1 calm … 5 peak)</text>' % L]
    for e in range(1, 6):
        o.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="#e7e7e7" stroke-width="1"/>' % (L, W - R, y(e), y(e)))
        o.append('<text x="%d" y="%.1f" fill="#666666" text-anchor="end" dy="4">%d</text>' % (L - 8, y(e), e))
    if len(arc) > 1:
        pts = " ".join("%.1f,%.1f" % (xs[k], y(a[3])) for k, a in enumerate(arc))
        o.append('<polyline points="%s" fill="none" stroke="#666666" stroke-width="2" stroke-linejoin="round"/>' % pts)
    for k, (i, sid, t, e, dev) in enumerate(arc):
        tip = html.escape("#%d %s — %s, energy %d%s" % (i, sid, t or "untagged", e, (", " + dev) if dev else ""))
        o.append('<g><title>%s</title><circle cx="%.1f" cy="%.1f" r="10" fill="transparent"/>'
                 '<circle cx="%.1f" cy="%.1f" r="5" fill="%s" stroke="#ffffff" stroke-width="2"/>'
                 '<text x="%.1f" y="%.1f" text-anchor="middle" fill="#191919" font-size="11">%s</text></g>'
                 % (tip, xs[k], y(e), xs[k], y(e), COLOR.get(t, "#9c9c9c"), xs[k], y(e) - 11, LETTER.get(t, "?")))
        o.append('<text x="%.1f" y="%d" text-anchor="middle" fill="#666666" font-size="10">%d</text>' % (xs[k], H - 16, i))
    lx = L
    for t, label in (("know", "K = know"), ("feel", "F = feel"), ("do", "D = do")):
        o.append('<circle cx="%d" cy="%d" r="5" fill="%s"/><text x="%d" y="%d" fill="#191919" dy="4">%s</text>'
                 % (lx + 300, 18, COLOR[t], lx + 309, 18, label))
        lx += 80
    o.append("</svg>")
    return "\n".join(o)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        raise SystemExit(__doc__)
    bp = bl.load(args[0])
    print(text_report(bp))
    if "--svg" in sys.argv:
        i = sys.argv.index("--svg")
        out = sys.argv[i + 1] if i + 1 < len(sys.argv) else "arc.svg"
        with open(out, "w", encoding="utf-8") as f:
            f.write(svg_report(bp, rtl=bool((bp.get("meta") or {}).get("rtl"))))
        print("wrote", out)
