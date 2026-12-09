# -*- coding: utf-8 -*-
"""API playground exhibit: config from the real project folder, build-time run (static versions, checks), CSS.

exhibit.type "playground", exhibit.data:
  "project":  "code"                        folder of the Express project, relative to the blueprint
  "entry":    "app.js"
  "db":       {"module": "util/database.js", "schema": "schema.sql", "seed": "seed.sql"}
  "table":    "products"                    the table shown live under the response
  "files":    [...]                         optional; default: every .js/.sql/.json in the project except node_modules/ and test/
  "presets":  [{"label", "method", "path", "body", "note", "variant"}]   one-click requests
  "variants": [{"id", "label", "files": {"models/product.js": "variants/product-unsafe.js"}, "note", "danger": true}]
  "hint":     "…"                           shown above the trace until a preset with its own note is chosen
  "labels":   {"send", "reset", "trace", "response", "table", "empty"}   UI strings (defaults by deck language)
"""
import json
import os
import shutil
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
SKIP_DIRS = {"node_modules", "test", "tests", ".git"}
LABELS = {
    "he": {"send": "שלח", "reset": "איפוס הטבלה", "trace": "מה קרה בשרת", "response": "התשובה", "table": "הטבלה עכשיו",
           "empty": "(בלי גוף תשובה)"},
    "en": {"send": "Send", "reset": "Reset DB", "trace": "What happened on the server", "response": "Response", "table": "Table now",
           "empty": "(no body)"},
}


def project_files(root, listed=None):
    out = {}
    if listed:
        names = listed
    else:
        names = []
        for d, dirs, fs in os.walk(root):
            dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS and not x.startswith("."))
            for f in sorted(fs):
                if f.endswith((".js", ".sql", ".json")) and f not in ("package-lock.json",):
                    names.append(os.path.relpath(os.path.join(d, f), root).replace(os.sep, "/"))
    for n in names:
        with open(os.path.join(root, n), encoding="utf-8") as f:
            out[n] = f.read()
    return out


def config(data, base_dir, lang="en"):
    root = os.path.join(base_dir, data.get("project", "."))
    files = project_files(root, data.get("files"))
    db = dict({"module": "util/database.js", "schema": "schema.sql", "seed": "seed.sql"}, **(data.get("db") or {}))
    for v in data.get("variants") or []:
        for tgt, src in (v.get("files") or {}).items():
            if src not in files:
                files.update(project_files(root, [src]))
    labels = dict(LABELS.get(lang, LABELS["en"]), **(data.get("labels") or {}))
    return {"root": os.path.abspath(root), "files": files, "entry": data.get("entry", "app.js"), "db": db,
            "table": data.get("table", ""), "presets": data.get("presets") or [], "variants": data.get("variants") or [],
            "labels": labels, "hint": data.get("hint", "")}


def run(cfg, requests=None):
    """Run requests through the same engine with node (state carries over, like clicking the presets in order).
    -> list of {status, type, body, trace}, or None when node is not available."""
    node = shutil.which("node")
    if not node:
        return None
    reqs = requests if requests is not None else [
        {"method": p.get("method", "GET"), "path": p.get("path", "/"), "body": p.get("body"), "variant": p.get("variant")}
        for p in cfg["presets"]]
    payload = dict(cfg, requests=[dict(r, body=(json.dumps(r["body"]) if r.get("body") is not None and not isinstance(r["body"], str) else r.get("body")))
                                  for r in reqs])
    r = subprocess.run([node, os.path.join(HERE, "playground_cli.js")], input=json.dumps(payload), capture_output=True,
                       text=True, timeout=60)
    if r.returncode:
        raise RuntimeError("playground run failed: " + (r.stderr.strip().splitlines() or ["?"])[-1])
    return json.loads(r.stdout)


def check(data, base_dir):
    """-> list of error strings (missing files, JS syntax errors in the project, engine boot / preset run failures)."""
    errs = []
    try:
        cfg = config(data, base_dir)
    except (OSError, ValueError) as e:
        return ["playground: %s" % e]
    if cfg["entry"] not in cfg["files"]:
        errs.append("playground: entry '%s' not found in %s" % (cfg["entry"], data.get("project", ".")))
    for k in ("schema",):
        if cfg["db"].get(k) and cfg["db"][k] not in cfg["files"]:
            errs.append("playground: db.%s '%s' not found" % (k, cfg["db"][k]))
    node = shutil.which("node")
    if node:
        for name, src in cfg["files"].items():
            if name.endswith(".js"):
                r = subprocess.run([node, "--check", os.path.join(cfg["root"], name)], capture_output=True, text=True, timeout=20)
                if r.returncode:
                    msg = next((l for l in r.stderr.splitlines() if "Error" in l), r.stderr.strip()[:160])
                    errs.append("playground: %s does not parse: %s" % (name, msg))
        if not errs:
            try:
                run(cfg)
            except Exception as e:  # noqa: BLE001 - report any engine failure as a build error
                errs.append(str(e))
    return errs


def vendor_js():
    with open(os.path.join(HERE, "vendor", "alasql.min.js"), encoding="utf-8") as f:
        alasql = f.read()
    with open(os.path.join(HERE, "playground.js"), encoding="utf-8") as f:
        pg = f.read()
    return alasql.replace("</script", "<\\/script"), pg.replace("</script", "<\\/script")


CSS = r'''
.pg{direction:ltr;unicode-bidi:isolate;text-align:left;background:#0f1522;color:#e8edf5;border-radius:calc(var(--r) + 4px);padding:20px 24px;
  font:500 20px/1.4 var(--body);display:flex;flex-direction:column;gap:12px;height:100%;min-height:0;box-shadow:0 18px 50px rgba(8,12,24,.28);transition:box-shadow .3s}
.pg.unsafe{box-shadow:0 0 0 4px #ff6b6b,0 18px 50px rgba(8,12,24,.28)}
.pg button,.pg input,.pg select,.pg textarea{font:inherit;color:inherit}
.pg-top{display:flex;gap:16px;align-items:flex-start;justify-content:space-between}
.pg-presets{display:flex;flex-wrap:wrap;gap:8px}
.pg-chip{display:inline-flex;gap:8px;align-items:center;background:#18223a;border:1px solid #2a3858;border-radius:999px;padding:5px 14px 5px 6px;cursor:pointer;font-size:18px;direction:rtl}
.pg-chip:hover,.pg-chip:focus-visible{border-color:#6cc6ff;background:#1d2a47}
.pg-chip b,.pg-m{font:700 14px var(--mono);border-radius:999px;padding:3px 9px;background:#2a3858;direction:ltr}
.pg-chip b.m-get{background:#1f5f8b}.pg-chip b.m-post{background:#1f7a4a}.pg-chip b.m-put{background:#8a6a12}.pg-chip b.m-delete{background:#8b2f3a}
.pg-tools{display:flex;gap:8px;flex-shrink:0}
.pg-var,.pg-reset{background:#18223a;border:1px solid #2a3858;border-radius:10px;padding:6px 12px;cursor:pointer;font-size:17px;display:inline-flex;align-items:center;gap:8px;direction:rtl}
.pg-var:hover,.pg-reset:hover{border-color:#6cc6ff}
.pg-sw{width:34px;height:18px;border-radius:99px;background:#33405a;position:relative;flex-shrink:0}.pg-sw::after{content:"";position:absolute;top:2px;left:2px;width:14px;height:14px;border-radius:50%;background:#cfd8e2;transition:.2s}
.pg-var[aria-pressed=true]{border-color:#ff6b6b}.pg-var[aria-pressed=true] .pg-sw{background:#ff6b6b}.pg-var[aria-pressed=true] .pg-sw::after{left:18px}
.pg-req{display:flex;flex-direction:column;gap:8px}
.pg-line{display:flex;gap:8px}
.pg-line select{background:#18223a;border:1px solid #2a3858;border-radius:10px;padding:6px 10px;font:700 20px var(--mono)}
.pg-url{flex:1;background:#0a0f1a;border:1px solid #2a3858;border-radius:10px;padding:8px 14px;font:500 21px var(--mono)}
.pg-body{background:#0a0f1a;border:1px solid #2a3858;border-radius:10px;padding:8px 14px;font:500 19px var(--mono);resize:none;height:54px}
.pg-url:focus,.pg-body:focus,.pg-line select:focus{outline:2px solid #6cc6ff;outline-offset:1px}
.pg-send{background:#6cc6ff;color:#06131f!important;border:0;border-radius:10px;padding:0 22px;font-weight:800!important;cursor:pointer}.pg-send:disabled{opacity:.6}
.pg-note{display:none;direction:rtl;text-align:right;background:#2a2410;border:1px solid #6b5a1c;color:#ffe9a8;border-radius:10px;padding:8px 14px;font-size:19px}.pg-note.on{display:block}
.pg-cols{display:grid;grid-template-columns:1.15fr 1fr;gap:18px;flex:1;min-height:0}
.pg-col{display:flex;flex-direction:column;gap:6px;min-height:0;overflow:auto}
.pg-h{font:700 15px var(--body);letter-spacing:.06em;color:#7f8ea3;direction:rtl;text-align:right}
.pg-trace{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:6px;counter-reset:t}
.pg-trace li{display:grid;grid-template-columns:118px 1fr;column-gap:12px;align-items:baseline;background:#141d31;border-left:4px solid #2a3858;border-radius:8px;padding:6px 12px;
  animation:pgIn .35s var(--ease) both}
@keyframes pgIn{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
body.rm .pg-trace li{animation:none}
.pg-k{font:700 14px var(--mono);color:#8b98ad;text-transform:uppercase;letter-spacing:.06em}
.pg-v{font:500 18px var(--mono);color:#e8edf5;word-break:break-word}
.pg-s{grid-column:2;font:400 15px var(--mono);color:#8b98ad;word-break:break-word}
.pg-trace .k-route{border-left-color:#b38cff}.pg-trace .k-ctl{border-left-color:#6cc6ff}.pg-trace .k-model{border-left-color:#ffcf6b}
.pg-trace .k-sql{border-left-color:#5fd38d}.pg-trace .k-sql .pg-v{color:#c9f0a8}.pg-trace .k-err{border-left-color:#ff6b6b}.pg-trace .k-err .pg-v{color:#ffb3b3}
.pg-trace .k-log{border-left-color:#6e7c93}.pg-trace .k-log .pg-v{color:#aab6c9}
.pg-trace .k-ok{border-left-color:#5fd38d;background:#123222}.pg-trace .k-bad{border-left-color:#ff6b6b;background:#3a1a20}
.pg-st{display:inline-block;font:800 22px var(--mono);border-radius:8px;padding:2px 12px}.pg-st.ok{background:#1f7a4a}.pg-st.bad{background:#8b2f3a}
.pg-json{margin:6px 0 0;background:#0a0f1a;border-radius:8px;padding:10px 14px;font:500 17px/1.45 var(--mono);color:#c9f0a8;max-height:190px;overflow:auto;white-space:pre-wrap}
.pg-table table{border-collapse:collapse;width:100%;font:500 17px var(--mono)}
.pg-table th{color:#7f8ea3;text-align:left;font-weight:700;border-bottom:1px solid #2a3858;padding:4px 8px}
.pg-table td{padding:4px 8px;border-bottom:1px solid #1a2438}
.pg-table tr.new td{background:rgba(95,211,141,.2)}.pg-table tr.chg td{background:rgba(255,198,92,.2)}.pg-table tr.gone td{background:rgba(255,107,107,.18);text-decoration:line-through;color:#ff9e9e}
.pg-err{color:#ffb3b3;font-family:var(--mono)}
.pgs{direction:ltr;text-align:left;width:100%;border-collapse:collapse;font:500 19px var(--mono);background:#0f1522;color:#e8edf5;border-radius:12px;overflow:hidden}
.pgs th{background:#18223a;color:#8b98ad;text-align:left;padding:8px 12px;font-size:16px}.pgs td{padding:8px 12px;border-top:1px solid #1f2a3c;vertical-align:top}
.pgs td.lb{direction:rtl;text-align:right;font-family:var(--body)}.pgs .ok{color:#5fd38d;font-weight:800}.pgs .bad{color:#ff8a8a;font-weight:800}
'''


def static_rows(cfg, results):
    """[(label, request line, status, short body)] for the PPTX / PDF version."""
    rows = []
    for p, r in zip(cfg["presets"], results or [None] * len(cfg["presets"])):
        req = "%s %s" % (p.get("method", "GET"), p.get("path", "/"))
        if p.get("body") is not None:
            b = p["body"] if isinstance(p["body"], str) else json.dumps(p["body"], ensure_ascii=False)
            req += "  " + b
        if r is None:
            rows.append((p.get("label", ""), req, "", ""))
            continue
        body = r.get("body")
        short = json.dumps(body, ensure_ascii=False) if r.get("type") == "json" else ("" if body in (None, "") else str(body).split("\n")[0])
        if len(short) > 90:
            short = short[:87] + "…"
        rows.append((p.get("label", ""), req, str(r["status"]), short))
    return rows
