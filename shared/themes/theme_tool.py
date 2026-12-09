# -*- coding: utf-8 -*-
"""List, inspect, check and create presentation themes.

A theme is one JSON object: id, name, tagline, scheme, palette (8 keys), fonts {display, body, mono},
fontsHe (Hebrew counterparts), background, tokens. Shipped themes: shared/themes/catalog.json.
Your own themes are single files in ~/.presentation-studio/themes/ (default), <deck>/themes/ or any
directory in $PRESENTATION_THEMES. A deck uses one with  "design": {"theme": "<id>"}.

  python3 theme_tool.py list [--json] [--scheme=light|dark|mixed] [--mood=word]
  python3 theme_tool.py show <id>
  python3 theme_tool.py check <file.json>
  python3 theme_tool.py new <id> --name="My Theme" [--from=<theme id>] [--tagline=".."]
        [--palette=bg=F4EFE3,accent=1F6F5C,...] [--fonts=display=Fraunces,body=Assistant]
        [--fonts-he=display=Frank Ruhl Libre,body=Assistant] [--background=paper]
        [--tokens=radius=16,titleWeight=700] [--scheme=light] [--dir=DIR] [--force]

`new` starts from --from (or a neutral base), applies the overrides, checks the result and writes
DIR/<id>.json. It refuses to overwrite without --force.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import blueprint_lib as bl  # noqa: E402

NEUTRAL = {"scheme": "light", "palette": dict(bl.DEFAULT_PALETTE),
           "fonts": {"display": "Heebo", "body": "Heebo", "mono": "JetBrains Mono"},
           "fontsHe": {"display": "Heebo", "body": "Heebo", "mono": "JetBrains Mono"},
           "background": "solid", "tokens": {"titleWeight": 800, "radius": 12, "frame": "card"}, "base": "custom"}


def kv(s):
    out = {}
    for part in (s or "").split(","):
        if "=" in part:
            k, v = part.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def num(v):
    try:
        return int(v)
    except ValueError:
        try:
            return float(v)
        except ValueError:
            return v


def make(theme_id, name, base=None, **opt):
    th = json.loads(json.dumps(base or NEUTRAL))
    for k in ("origin", "file", "source", "swatches"):
        th.pop(k, None)
    th.update(id=theme_id, name=name)
    if opt.get("tagline"):
        th["tagline"] = opt["tagline"]
    if opt.get("scheme"):
        th["scheme"] = opt["scheme"]
    th["palette"] = {**th.get("palette", {}), **{k: v.lstrip("#").upper() for k, v in kv(opt.get("palette")).items()}}
    th["fonts"] = {**th.get("fonts", {}), **kv(opt.get("fonts"))}
    he = {**(th.get("fontsHe") or th["fonts"]), **kv(opt.get("fonts_he"))}
    th["fontsHe"] = he
    if opt.get("background"):
        th["background"] = opt["background"]
    th["tokens"] = {**th.get("tokens", {}), **{k: num(v) for k, v in kv(opt.get("tokens")).items()}}
    if base:
        th["derivedFrom"] = base["id"]
    return th


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    flags = {a[2:].split("=", 1)[0]: (a.split("=", 1)[1] if "=" in a else True) for a in argv if a.startswith("--")}
    if not args:
        print(__doc__)
        return 2
    cmd = args[0]
    themes = bl.list_themes(os.getcwd())
    if cmd == "list":
        rows = [t for t in themes.values()
                if (not flags.get("scheme") or t.get("scheme") == flags["scheme"])
                and (not flags.get("mood") or flags["mood"] in " ".join(t.get("mood", []) + t.get("tone", [])))]
        if flags.get("json"):
            print(json.dumps(rows, ensure_ascii=False, indent=1))
        else:
            for t in rows:
                print("%-20s %-6s %-5s %s" % (t["id"], t.get("scheme", ""), t["origin"], t.get("tagline", "")))
            print(len(rows), "themes")
        return 0
    if cmd == "show" and len(args) > 1:
        t = themes.get(args[1])
        if not t:
            print("unknown theme:", args[1])
            return 1
        print(json.dumps(t, ensure_ascii=False, indent=1))
        return 0
    if cmd == "check" and len(args) > 1:
        with open(args[1], encoding="utf-8") as f:
            th = json.load(f)
        errors, warnings = bl.theme_errors(th)
        for e in errors:
            print("error:", e)
        for w in warnings:
            print("warning:", w)
        print("ok" if not errors else "%d error(s)" % len(errors))
        return 1 if errors else 0
    if cmd == "new" and len(args) > 1:
        tid = args[1]
        base = None
        if flags.get("from"):
            base = themes.get(flags["from"])
            if not base:
                print("unknown --from theme:", flags["from"])
                return 1
        th = make(tid, flags.get("name") or tid.replace("-", " ").title(), base,
                  tagline=flags.get("tagline"), scheme=flags.get("scheme"), palette=flags.get("palette"),
                  fonts=flags.get("fonts"), fonts_he=flags.get("fonts-he"), background=flags.get("background"),
                  tokens=flags.get("tokens"))
        errors, warnings = bl.theme_errors(th)
        for w in warnings:
            print("warning:", w)
        if errors:
            for e in errors:
                print("error:", e)
            return 1
        d = flags.get("dir") if isinstance(flags.get("dir"), str) else bl.USER_THEME_DIR
        os.makedirs(d, exist_ok=True)
        path = os.path.join(d, tid + ".json")
        if os.path.exists(path) and not flags.get("force"):
            print("exists:", path, "(use --force to replace)")
            return 1
        with open(path, "w", encoding="utf-8") as f:
            json.dump(th, f, ensure_ascii=False, indent=1)
        print("saved", path)
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
