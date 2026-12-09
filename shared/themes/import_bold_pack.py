# -*- coding: utf-8 -*-
"""Maintainer tool: convert the Bold Template Pack design systems into presentation-studio themes.

Source: zarazhangrui/frontend-slides -> bold-template-pack/ (MIT), itself drawn from
zarazhangrui/beautiful-html-templates (MIT). See shared/themes/NOTICE.md.

Each template's design.md front matter (colors, typography, radii) and its selection-index.json
metadata become one theme in shared/themes/catalog.json. A theme only carries what our renderers
can express: an 8-key palette, a display/body/mono trio (with Hebrew counterparts), a background
kind and composition tokens. The original swatches and fonts are kept for reference.

    python3 shared/themes/import_bold_pack.py /path/to/frontend-slides
"""
import colorsys, json, os, re, sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "catalog.json")
SRC_REPO = "https://github.com/zarazhangrui/beautiful-html-templates"

# original family -> family shipped in shared/fonts/catalog.json
FONT_MAP = {"Fredoka One": "Fredoka", "Segoe UI": "Inter", "MS Sans Serif": "Inter", "Noto Sans JP": "Inter",
            "Bricolage": "Bricolage Grotesque"}
MONO = {"JetBrains Mono", "IBM Plex Mono", "DM Mono", "Space Mono", "VT323", "Courier Prime"}
# Hebrew counterpart for a Latin display face (by character), used when the deck is Hebrew
HE_DISPLAY = {
    "Cormorant Garamond": "Bellefair", "Bodoni Moda": "Frank Ruhl Libre", "Newsreader": "Frank Ruhl Libre",
    "Source Serif 4": "Frank Ruhl Libre", "Lora": "Frank Ruhl Libre", "Libre Baskerville": "David Libre",
    "Playfair Display": "Frank Ruhl Libre", "DM Serif Display": "Frank Ruhl Libre", "Instrument Serif": "Frank Ruhl Libre",
    "Fraunces": "Frank Ruhl Libre", "Zilla Slab": "Suez One",
    "Archivo Black": "Secular One", "Bowlby One": "Secular One", "Shrikhand": "Secular One",
    "Stardos Stencil": "Secular One", "Alfa Slab One": "Suez One",
    "Bebas Neue": "Karantina", "Big Shoulders Display": "Karantina", "Barlow Condensed": "Karantina",
    "Archivo Narrow": "Karantina",
    "Caveat": "Playpen Sans Hebrew", "Caveat Brush": "Playpen Sans Hebrew",
    "Fredoka": "Fredoka", "Quicksand": "Varela Round",
    "Syne": "Rubik", "Bricolage Grotesque": "Rubik",
    "Press Start 2P": "IBM Plex Sans Hebrew", "VT323": "IBM Plex Sans Hebrew", "Chakra Petch": "IBM Plex Sans Hebrew",
    "Tektur": "IBM Plex Sans Hebrew",
}
HE_BODY = {"Quicksand": "Rubik", "Fredoka": "Rubik", "Work Sans": "Assistant", "Jost": "Assistant",
           "Lora": "Assistant", "Source Serif 4": "Assistant", "Inter": "Heebo", "Space Grotesk": "Heebo"}

# background kind per template (shared/backgrounds.py KINDS); default solid
BACKGROUND = {"cobalt-grid": "grid", "neo-grid-bold": "grid", "raw-grid": "grid", "8-bit-orbit": "grid",
              "soft-editorial": "paper", "pin-and-paper": "paper", "retro-zine": "paper", "stencil-tablet": "paper",
              "long-table": "paper", "monochrome": "paper", "scatterbrain": "dots", "daisy-days": "dots",
              "biennale-yellow": "spotlight", "capsule": "gradient", "pink-script": "spotlight", "vellum": "solid"}
CENTER = {"vellum", "emerald-editorial", "8-bit-orbit", "capsule", "daisy-days", "scatterbrain", "retro-zine",
          "retro-windows", "monochrome"}
# hand corrections where the heuristic below picks the wrong role for a colour
OVERRIDES = {
    "neo-grid-bold": {"accent": "0A0A0A", "accent2": "E6FF3D"},
    "studio": {"accent": "F5D200", "accent2": "F5D200"},
    "editorial-forest": {"dark": "2E4A2A", "accent": "2E4A2A", "accent2": "E89CB1"},
    "emerald-editorial": {"bg": "F4EFE3", "bgAlt": "E9E2D0", "dark": "0F1A5C", "accent": "0F1A5C", "accent2": "3CD896"},
    "grove": {"bg": "E8E4D6", "bgAlt": "DEDAD0", "ink": "192B1B", "dark": "192B1B"},
    "mat": {"bg": "EDE6D0", "bgAlt": "E4DAC4", "ink": "1E2820", "dark": "232E26"},
    "signal": {"bg": "F0ECE3", "bgAlt": "E6E0D4", "ink": "1C2644", "dark": "1C2644"},
    "coral": {"bg": "F5F0E8", "bgAlt": "E8E0D4", "ink": "1A1A1A", "dark": "1A1A1A", "accent": "D44A4A", "accent2": "E85D5D"},
    "editorial-tri-tone": {"bg": "F2B6C6", "bgAlt": "F2D86A", "ink": "7A1F35", "dark": "7A1F35", "accent": "7A1F35",
                           "accent2": "F2D86A", "mute": "5E2A37", "hair": "D99AAB"},
    "long-table": {"ink": "3A1A12", "accent": "B53D2A", "accent2": "8E2D1F"},
    "cobalt-grid": {"ink": "1F2BE0", "accent": "1F2BE0", "accent2": "5560E5", "dark": "141C8C"},
    "biennale-yellow": {"ink": "1B2566", "accent": "1B2566", "accent2": "F1EE2E", "dark": "1B2566"},
    "pin-and-paper": {"accent": "1E3A8A", "dark": "1E3A8A"},
    "playful": {"ink": "1A1A1A", "dark": "1A1A1A", "accent": "1A1A1A", "accent2": "E8B88E"},
    "retro-windows": {"bg": "D4D0C8", "bgAlt": "C0C0C0", "dark": "000080", "accent": "000080"},
    # pastel/neon signature colours are too light to read as text: ink carries text, the colour fills
    "block-frame": {"accent": "000000", "accent2": "FE90E8"},
    "scatterbrain": {"accent": "2D2A26", "accent2": "FFD43B"},
    "soft-editorial": {"accent": "5C5345", "accent2": "E1A4C2"},
    "retro-zine": {"accent": "1A1A1A", "accent2": "008F4D"},
    "cartesian": {"accent2": "8A8178"},
    "raw-grid": {"accent2": "F2D4CF"},
    "vellum": {"accent": "F5E168", "accent2": "3A7878"},
    "daisy-days": {"accent": "2D2D2D", "accent2": "F8635F"},
}


def hexify(v):
    m = re.fullmatch(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})", str(v).strip())
    if not m:
        return None
    h = m.group(1)
    return (h if len(h) == 6 else "".join(c * 2 for c in h)).upper()


def rgb(h):
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def lum(h):
    def ch(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(c) for c in rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def chroma(h):
    r, g, b = rgb(h)
    return max(r, g, b) - min(r, g, b)


def sat(h):
    return colorsys.rgb_to_hls(*rgb(h))[2]


def mix(a, b, t):
    return "".join("%02X" % round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t) for i in (0, 2, 4))


def front_matter(path):
    txt = open(path, encoding="utf-8").read()
    parts = txt.split("---", 2)
    try:
        return yaml.safe_load(parts[1]) or {}
    except yaml.YAMLError:
        return {}


def family(v, typo):
    v = str(v or "")
    ref = re.fullmatch(r"\{typography\.([\w-]+)\.fontFamily\}", v.strip())
    if ref:
        v = str((typo.get(ref.group(1)) or {}).get("fontFamily") or "")
    name = v.split(",")[0].strip().strip("'\"")
    return FONT_MAP.get(name, name) if name else None


def pick_fonts(typo):
    def fam_of(keys):
        for k in keys:
            if isinstance(typo.get(k), dict) and typo[k].get("fontFamily"):
                f = family(typo[k]["fontFamily"], typo)
                if f:
                    return f, typo[k].get("fontWeight")
        return None, None
    disp, w = fam_of(["display", "title", "cover-title", "h1", "headline", "hero", "page-headline", "section-title"])
    count = {}
    for k, v in typo.items():
        if isinstance(v, dict) and v.get("fontFamily"):
            f = family(v["fontFamily"], typo)
            if f:
                count.setdefault(f, []).append(k)
    if not disp:
        disp = next((f for f, ks in count.items() if any(re.search("title|head|display", k) for k in ks)), None)
    body, _ = fam_of(["body", "body-lg", "body-md", "paragraph", "text", "lede", "body-text"])
    if not body:
        body = next((f for f in count if f not in MONO and f != disp), disp)
    mono = next((f for f in count if f in MONO), "JetBrains Mono")
    if body in MONO:
        body = next((f for f in count if f not in MONO and f != disp), disp)
    try:
        w = int(w)
    except (TypeError, ValueError):
        w = 700
    return disp or "Inter", body or "Inter", mono, w


def pick_palette(colors, scheme):
    named = {k: hexify(v) for k, v in colors.items() if hexify(v)}
    vals = list(dict.fromkeys(named.values()))
    if not vals:
        return None, named

    def by_name(*pats, pool=None):
        for p in pats:
            for k, v in named.items():
                if re.search(p, k) and (pool is None or v in pool):
                    return v
        return None

    light = sorted([v for v in vals if lum(v) > 0.45], key=lambda v: (chroma(v) > 0.35, -lum(v)))
    darks = sorted([v for v in vals if lum(v) < 0.12], key=lum)
    if scheme == "dark":
        bg = by_name(r"^(bg|background|dark-void|near-black|ink-deep|navy|ink-black)$", pool=darks) or (darks[0] if darks else "111111")
        ink = by_name(r"^(fg|text|cream|paper|white|yellow|paper-blush)") or max(vals, key=lum)
        bg_alt = by_name(r"(bg-alt|navy-alt|near-black-alt|ink-violet|black-alt|deep-navy)") or mix(bg, ink, 0.06)
        dark = mix(bg, "000000", 0.35)
    else:
        bg = by_name(r"^(paper|bg|background|cream|bone|offwhite|cream-paper|bg-primary|paper-1)$", pool=light) or (light[0] if light else "FFFFFF")
        ink = by_name(r"^(ink|text|text-primary|black|ink-black|dark)$", pool=[v for v in vals if lum(v) < 0.2]) or (darks[0] if darks else min(vals, key=lum))
        bg_alt = by_name(r"^(paper-2|bg-alt|bg-secondary|cream-2|paper-d|bg-dark|cream-dark|bg-2|light)$") or mix(bg, ink, 0.05)
        chromatic_dark = [v for v in darks if chroma(v) > 0.12 and v != ink]
        dark = chromatic_dark[0] if chromatic_dark else ink
    cands = sorted([v for v in vals if v not in (bg, ink, bg_alt)], key=chroma, reverse=True)
    readable = [v for v in cands if contrast(v, bg) >= 3 and chroma(v) > 0.15]
    accent = readable[0] if readable else (cands[0] if cands and chroma(cands[0]) > 0.15 else ink)
    rest = [v for v in cands if v != accent and chroma(v) > 0.15]
    accent2 = rest[0] if rest else accent
    mute = by_name(r"(ink-soft|text-secondary|text-muted|muted|gray|grey|graphite|ink-2|soft)$")
    if not mute or contrast(mute, bg) < 3:
        mute = mix(ink, bg, 0.38)
    hair = by_name(r"(rule|line|hair|border)$")
    if not hair or hair in (ink, accent):
        hair = mix(bg, ink, 0.16)
    pal = {"bg": bg, "bgAlt": bg_alt, "ink": ink, "mute": mute, "accent": accent, "accent2": accent2,
           "hair": hair, "dark": dark}
    return pal, named


def radius(fm):
    txt = json.dumps(fm.get("radii") or fm.get("components") or {})
    m = re.findall(r"(?:radius|rounded)[^0-9]{0,12}(\d+)px", txt)
    return min(int(m[0]), 32) if m else 0


def build(repo):
    pack = os.path.join(repo, "bold-template-pack")
    index = json.load(open(os.path.join(pack, "selection-index.json"), encoding="utf-8"))
    themes = []
    for t in index["templates"]:
        slug = t["slug"]
        fm = front_matter(os.path.join(pack, "templates", slug, "design.md"))
        scheme = t.get("scheme", "light")
        pal, named = pick_palette(fm.get("colors") or {}, scheme)
        if not pal:
            print("!! no colours for", slug)
            continue
        pal.update(OVERRIDES.get(slug, {}))
        disp, body, mono, w = pick_fonts(fm.get("typography") or {})
        r = radius(fm)
        tokens = {"titleWeight": max(400, min(w, 800)), "coverAlign": "center" if slug in CENTER else "start",
                  "radius": r, "frame": "card" if r >= 12 else "hairline",
                  "motif": "grid" if BACKGROUND.get(slug) == "grid" else "rule" if mono in MONO and r < 12 else "none",
                  "kicker": "caps", "lightBg": "bg"}
        themes.append({
            "id": slug, "name": t["name"], "tagline": t.get("tagline", ""), "scheme": scheme,
            "mood": t.get("mood", []), "tone": t.get("tone", []), "formality": t.get("formality"),
            "density": t.get("density"), "bestFor": t.get("best_for", ""), "avoidFor": t.get("avoid_for", ""),
            "base": "custom", "palette": pal,
            "fonts": {"display": disp, "body": body, "mono": mono},
            "fontsHe": {"display": HE_DISPLAY.get(disp, "Heebo"), "body": HE_BODY.get(body, "Heebo"), "mono": mono},
            "background": BACKGROUND.get(slug, "solid"), "tokens": tokens,
            "swatches": list(dict.fromkeys(named.values()))[:12],
            "source": {"pack": "Bold Template Pack", "repo": SRC_REPO, "path": f"templates/{slug}", "license": "MIT"},
        })
    return themes


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    themes = build(sys.argv[1])
    data = {"note": "Themes: a named palette + font trio + background + tokens, applied with design.theme. "
                    "'bold' themes are adapted from the Bold Template Pack (MIT, see NOTICE.md). "
                    "Regenerate with import_bold_pack.py; edit OVERRIDES there, not this file.",
            "themes": themes}
    lines = ['{', ' "note": ' + json.dumps(data["note"]) + ',', ' "themes": [']
    lines.append(",\n".join("  " + json.dumps(th, ensure_ascii=False) for th in themes))
    lines += [' ]', '}']
    open(OUT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print(len(themes), "themes ->", OUT)
