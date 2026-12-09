# -*- coding: utf-8 -*-
"""Draws the README figures (install.svg, workflow.svg, terminal.svg). Run: python3 docs/img/make_figures.py"""
import os
from html import escape as E

OUT = os.path.dirname(os.path.abspath(__file__))
INK, MUTE, ACC, ACC2, HAIR, BG, DARK = "#0F1E2C", "#4F6072", "#087EA4", "#E0703A", "#D3DEE8", "#F6F8FB", "#0F1522"
FONT = "font-family='Segoe UI, Helvetica, Arial, sans-serif'"
MONO = "font-family='JetBrains Mono, Consolas, Menlo, monospace'"


def card(x, y, w, h, n, title, lines, code=None, note=None, code_size=15):
    o = [f"<rect x='{x}' y='{y}' width='{w}' height='{h}' rx='18' fill='#fff' stroke='{HAIR}' stroke-width='2'/>",
         f"<circle cx='{x+42}' cy='{y+44}' r='22' fill='{ACC}'/>",
         f"<text x='{x+42}' y='{y+52}' text-anchor='middle' {FONT} font-size='22' font-weight='700' fill='#fff'>{n}</text>",
         f"<text x='{x+78}' y='{y+52}' {FONT} font-size='24' font-weight='700' fill='{INK}'>{E(title)}</text>"]
    yy = y + 92
    for line in lines:
        o.append(f"<text x='{x+28}' y='{yy}' {FONT} font-size='17' fill='{MUTE}'>{E(line)}</text>")
        yy += 26
    if code:
        o.append(f"<rect x='{x+20}' y='{yy-4}' width='{w-40}' height='{26*len(code)+22}' rx='10' fill='{DARK}'/>")
        cy = yy + 22
        for c in code:
            o.append(f"<text x='{x+34}' y='{cy}' {MONO} font-size='{code_size}' fill='#7ee0c8'>{E(c)}</text>")
            cy += 26
    if note:
        o.append(f"<text x='{x+28}' y='{y+h-22}' {FONT} font-size='16' font-style='italic' fill='{ACC2}'>{E(note)}</text>")
    return "".join(o)


def svg(w, h, body, title):
    return (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {w} {h}' width='{w}' height='{h}' role='img' aria-label='{E(title)}'>"
            f"<defs><marker id='a' viewBox='0 0 10 10' refX='8' refY='5' markerWidth='5' markerHeight='5' orient='auto'>"
            f"<path d='M0 0L10 5L0 10z' fill='{ACC}'/></marker></defs>"
            f"<rect width='{w}' height='{h}' rx='24' fill='{BG}'/>"
            f"<text x='40' y='56' {FONT} font-size='30' font-weight='800' fill='{INK}'>{E(title)}</text>{body}</svg>")


def arrow(x, y, n=22):
    return f"<path d='M{x} {y} l{n} 0' stroke='{ACC}' stroke-width='4' marker-end='url(#a)'/>"


# ---- install: three steps + requirements
W, cw, gap, y, h = 1320, 390, 45, 90, 300
b = card(40, y, cw, h, 1, "Add the marketplace", ["In Claude Code, type (one line):"],
         ["/plugin marketplace add", "strugo7/presetation-skill"], "once per computer")
b += arrow(40 + cw + 10, y + h / 2)
b += card(40 + cw + gap, y, cw, h, 2, "Install the plugin", ["Then (one line):"],
          ["/plugin install", "presentation-studio@", "presentation-studio"], "choose: Install for you (user scope)")
b += arrow(40 + 2 * cw + gap + 10, y + h / 2)
b += card(40 + 2 * (cw + gap), y, cw, h, 3, "Start a deck", ["Open a folder with your material", "and type:"],
          ["/presentation-studio:new-deck"], "or just ask in words")
ry = y + h + 28
b += (f"<rect x='40' y='{ry}' width='{W-80}' height='84' rx='14' fill='#fff' stroke='{HAIR}' stroke-width='2'/>"
      f"<text x='64' y='{ry+34}' {FONT} font-size='18' fill='{INK}'><tspan font-weight='700'>Needs:</tspan> "
      f"Claude Code · python3 (HTML) · pip install python-pptx Pillow (PPTX) · Chrome or Chromium (PDF)</text>"
      f"<text x='64' y='{ry+62}' {FONT} font-size='16' fill='{MUTE}'>Node.js only for live React demos built from your own code. "
      f"After installing: restart Claude Code or run /reload-plugins.</text>")
open(os.path.join(OUT, "install.svg"), "w").write(svg(W, ry + 110, b, "Install presentation-studio in 3 steps"))

# ---- workflow: five steps
W, cw, gap, y, h = 1320, 224, 30, 90, 330
steps = [("Ask", ["Say what you need and", "point to your files"], ["/presentation-", "studio:new-deck", "lecture from l9.pdf"], "one sentence is enough"),
         ("Answer", ["A few sharp questions:", "message, audience,", "what they should do"], None, "grill-me"),
         ("Approve", ["Read the outline:", "one action title", "per slide. Say yes", "or change it"], None, "structure first"),
         ("Get the deck", ["HTML · PPTX · PDF", "code walkthroughs,", "quizzes, live demos,", "sources & credits"], None, "build + self-check"),
         ("Refine", ["\"Make slide 6 a quiz\"", "\"Cut it for 20 min\"", "\"Try a darker look\""], None, "only that stage re-runs")]
b = ""
for i, (t, lines, code, note) in enumerate(steps):
    x = 40 + i * (cw + gap)
    b += card(x, y, cw, h, i + 1, t, lines, code, note, code_size=14)
    if i < len(steps) - 1:
        b += arrow(x + cw + 3, y + h / 2, 20)
open(os.path.join(OUT, "workflow.svg"), "w").write(svg(W, y + h + 40, b, "How you work with it"))

# ---- terminal illustration (commands only; no invented output)
lines = [("$", "claude", "#e8edf5"),
         (">", "/plugin marketplace add strugo7/presetation-skill", "#7ee0c8"),
         (">", "/plugin install presentation-studio@presentation-studio", "#7ee0c8"),
         ("#", "pick “Install for you (user scope)”, then restart or /reload-plugins", "#6e7c93"),
         (">", "/presentation-studio:new-deck Hebrew lecture 9 from lecture9.pdf,", "#7ee0c8"),
         (" ", "keep my code exactly, explain it line by line, add a quiz per section", "#7ee0c8")]
W, H = 1320, 110 + len(lines) * 40 + 30
b = (f"<rect x='0' y='0' width='{W}' height='{H}' rx='20' fill='{DARK}'/>"
     f"<circle cx='34' cy='32' r='8' fill='#ff6b6b'/><circle cx='60' cy='32' r='8' fill='#ffc65c'/><circle cx='86' cy='32' r='8' fill='#5fd38d'/>"
     f"<text x='120' y='38' {MONO} font-size='16' fill='#8b98ad'>Claude Code (illustration: what you type)</text>")
yy = 100
for p, t, c in lines:
    b += (f"<text x='34' y='{yy}' {MONO} font-size='19' fill='#6cc6ff'>{E(p)}</text>"
          f"<text x='64' y='{yy}' {MONO} font-size='19' fill='{c}'>{E(t)}</text>")
    yy += 40
open(os.path.join(OUT, "terminal.svg"), "w").write(
    f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {W} {H}' width='{W}' height='{H}' role='img' "
    f"aria-label='Commands typed in Claude Code to install and use the plugin'>{b}</svg>")
print("wrote install.svg, workflow.svg, terminal.svg")
