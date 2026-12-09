# -*- coding: utf-8 -*-
"""Shared helpers for writing the two React lecture blueprints (scratch tool; the JSON files are the artifacts)."""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # examples/react-lectures

PALETTE = {"bg": "F6F8FB", "bgAlt": "EAF1F6", "ink": "0F1E2C", "mute": "4F6072",
           "accent": "087EA4", "accent2": "E0703A", "hair": "D3DEE8", "dark": "0D1B2A"}


def design():
    return {"system": "classroom-workshop", "palette": PALETTE, "fontPairing": "friendly",
            "fonts": {"mono": "JetBrains Mono"},
            "background": {"light": "dots", "dark": "mesh"},
            "variant": "React-blue accent on a calm classroom grid; dark photo slides open each section; code is the hero"}


def code(src=None, lines=None, steps=(), explain=None, title=None, code_text=None, lang=None, check=None, mark=None, focus=None):
    d = {}
    if src:
        d["src"] = src
    if lines:
        d["lines"] = lines
    if code_text is not None:
        d["code"] = code_text
    if lang:
        d["lang"] = lang
    if check:
        d["check"] = check
    if title:
        d["title"] = title
    if steps:
        d["steps"] = [{"lines": str(l), "note": n} for l, n in steps]
    if explain:
        d["explain"] = explain
    if mark:
        d["mark"] = mark
    if focus:
        d["focus"] = focus
    return {"type": "code", "data": d}


def react(bundle, mount, hint="", height=0, caption=""):
    d = {"bundle": bundle, "mount": mount, "url": "http://localhost:5173/"}
    if hint:
        d["hint"] = hint
    if height:
        d["height"] = height
    ex = {"type": "react", "data": d}
    if caption:
        ex["caption"] = caption
    return ex


def B(*texts, mono=()):
    out = []
    for i, t in enumerate(texts):
        if isinstance(t, tuple):
            lead, text = t
            b = {"lead": lead, "text": text}
        else:
            b = {"text": t}
        if i in mono:
            b["mono"] = True
        out.append(b)
    return out


def quiz(prompt, options, correct, right, wrong, cue=""):
    e = {"type": "quiz", "prompt": prompt,
         "options": [{"id": k, "text": v} for k, v in options],
         "correctOptionId": correct, "answerPlacement": "inline",
         "feedback": {correct: right, "incorrect": wrong}}
    if cue:
        e["presenterCue"] = cue
    return e


def back_to_map(hub="map"):
    return {"to": hub, "label": "חזרה למפה", "kind": "back"}


def slide(id, section, role, title, **kw):
    s = {"id": id, "section": section, "role": role, "actionTitle": title}
    s.update({k: v for k, v in kw.items() if v is not None})
    return s


def photo(asset):
    return {"kind": "photo", "assetRef": asset, "scrim": True}


def sections_from(slides, defs):
    out = []
    for sid, title, summary in defs:
        sec = {"id": sid, "title": title, "slideIds": [s["id"] for s in slides if s["section"] == sid]}
        if summary:
            sec["summary"] = summary
        out.append(sec)
    return out


def assets_for(ids, usage):
    lib = json.load(open(os.path.join(ROOT, "figures", "photo-assets.json")))
    out = []
    for i in ids:
        a = dict(lib[i])
        a["usedIn"] = usage.get(i, [])
        out.append(a)
    return out


def write(bp, path):
    json.dump(bp, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("wrote", path, len(bp["slides"]), "slides")
