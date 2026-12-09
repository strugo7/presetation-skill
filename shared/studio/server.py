# -*- coding: utf-8 -*-
"""Presentation Studio — a local web shell over the plugin's skills.

Start screen (topic, uploads, a planning chat with Claude, build) and an editor (slide text, notes,
design) over each project's blueprint.json. Planning and building run the plugin's own skills through
the `claude` CLI (agent.py); editing is deterministic (blueprint_lib + render_html.py). Standard
library only; binds 127.0.0.1.

    python3 shared/studio/server.py [blueprint.json [assets_dir]] [--workspace=DIR] [--port=8765] [--no-browser]

With a blueprint, it opens straight into the editor for that file (project id "deck"); without, the
home screen of the workspace (~/PresentationStudio or $PRESENTATION_STUDIO_HOME).

API (JSON; mutating requests need the header X-Studio: 1):
  GET  /api/agent                          is Claude Code installed
  GET  /api/projects | POST /api/projects  list / create (title, topic, audience, duration, formats, language)
  GET|PATCH /api/projects/<id>             meta + status (sources, brief, blueprint, build) + agent state
  POST /api/projects/<id>/sources          raw file body, X-Filename header | DELETE .../sources/<name>
  POST /api/projects/<id>/chat {text}      one grill-me turn (202; 409 while busy; 503 without claude)
  POST /api/projects/<id>/build {formats}  run the pipeline | POST .../stop
  POST /api/projects/<id>/ask {text, slideId?}   Claude edits the blueprint (deck-writer/designer methods)
  POST /api/projects/<id>/new-theme {text}       Claude makes a theme with theme_tool into <project>/themes
  POST /api/projects/<id>/export {format}  html|pptx|pdf with the builders -> build/; GET .../download/<name>
  GET  /api/projects/<id>/events?since=N   Server-Sent Events: start user delta text tool done error ready theme changed
  GET  /api/projects/<id>/chat             transcript
  GET|PUT /api/projects/<id>/deck          blueprint {blueprint, baseVersion} -> 200 / 409 / 422, re-render
  GET  /api/projects/<id>/preview[?wait=1] | /options | POST .../themes
  /preview/<id>/<n>/index.html  rendered deck;  /fonts.css  font pickers
  /api/deck, /api/preview, /api/options, /api/themes = the same for project "deck".
"""
import hashlib
import json
import mimetypes
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
SHARED = os.path.dirname(HERE)
WEB = os.path.join(HERE, "web")
sys.path.insert(0, SHARED)
import blueprint_lib as bl  # noqa: E402
sys.path.insert(0, HERE)
import agent  # noqa: E402
import projects  # noqa: E402
import backgrounds  # noqa: E402

RENDER = os.path.join(SHARED, "render_html.py")
MAX_BODY = 8 * 1024 * 1024
ALLOWED_HOSTS = ("127.0.0.1", "localhost", "[::1]")


def file_version(path):
    try:
        with open(path, "rb") as f:
            return hashlib.sha1(f.read()).hexdigest()[:12]
    except OSError:
        return None


class Deck:
    """One blueprint on disk + a background renderer that keeps the newest preview."""

    def __init__(self, path, assets_dir=None, preview_root=None, url_prefix="/preview/deck/"):
        self.path = os.path.abspath(path)
        self.dir = os.path.dirname(self.path)
        self.assets = os.path.abspath(assets_dir) if assets_dir else self.dir
        self.preview_root = preview_root or tempfile.mkdtemp(prefix="studio-preview-")
        self.url_prefix = url_prefix
        self.lock = threading.Lock()
        self.cond = threading.Condition()
        self.seq = 0               # render requests
        self.done = 0              # newest finished render
        self.done_version = None   # file version that render shows
        self.rendering = False
        self.error = None
        self._stop = False
        self.backup = self.path[:-5] + ".bak.json" if self.path.endswith(".json") else self.path + ".bak"
        self.worker = threading.Thread(target=self._loop, daemon=True)
        self.worker.start()
        self.request_render()

    # ---- blueprint IO -------------------------------------------------------------------------
    def read(self):
        with open(self.path, encoding="utf-8") as f:
            raw = f.read()
        return json.loads(raw), hashlib.sha1(raw.encode("utf-8")).hexdigest()[:12]

    def check(self, bp):
        return bl.validate(bl.normalise(bp, base_dir=self.dir), self.assets)

    def save(self, bp, base_version):
        """-> (status, payload). 409 when the file changed on disk since base_version."""
        if not isinstance(bp, dict):
            return 400, {"error": "blueprint must be a JSON object"}
        with self.lock:
            current = file_version(self.path)
            if base_version and current and base_version != current:
                cur_bp, _ = self.read()
                return 409, {"error": "the file changed on disk (another editor or Claude)",
                             "version": current, "blueprint": cur_bp}
            errors, warnings = self.check(bp)
            if errors:
                return 422, {"errors": errors, "warnings": warnings}
            if not os.path.exists(self.backup) and os.path.exists(self.path):
                shutil.copy2(self.path, self.backup)
            text = json.dumps(bp, ensure_ascii=False, indent=2) + "\n"
            fd, tmp = tempfile.mkstemp(dir=self.dir, prefix=".studio-", suffix=".json")
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(text)
            os.replace(tmp, self.path)
            version = hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]
        self.request_render()
        return 200, {"version": version, "warnings": warnings}

    # ---- rendering ----------------------------------------------------------------------------
    def request_render(self):
        with self.cond:
            self.seq += 1
            self.cond.notify()

    def _loop(self):
        while True:
            with self.cond:
                while self.seq == self.done and not self._stop:
                    self.cond.wait()
                if self._stop:
                    return
                target = self.seq
                self.rendering = True
            version = file_version(self.path)
            out = os.path.join(self.preview_root, str(target))
            r = subprocess.run([sys.executable, RENDER, self.path, out, self.assets],
                               capture_output=True, text=True)
            with self.cond:
                self.rendering = False
                if r.returncode == 0:
                    old = self.done
                    self.done, self.done_version, self.error = target, version, None
                    for n in os.listdir(self.preview_root):   # keep this one and the one before it
                        if n.isdigit() and int(n) < old:
                            shutil.rmtree(os.path.join(self.preview_root, n), ignore_errors=True)
                else:
                    self.done = target
                    self.error = (r.stderr or r.stdout).strip().splitlines()[-1:] or ["render failed"]
                    self.error = self.error[0]
                self.cond.notify_all()

    def preview_state(self):
        with self.cond:
            n = self.done if self.done_version else 0
            return {"version": file_version(self.path), "previewVersion": self.done_version,
                    "previewUrl": "%s%d/index.html" % (self.url_prefix, n) if n else None,
                    "rendering": self.rendering or self.seq != self.done, "error": self.error}

    def refresh(self):
        """Re-render if the file changed outside the studio (e.g. Claude rewrote it)."""
        with self.cond:
            stale = not self.rendering and self.seq == self.done and file_version(self.path) != self.done_version
        if stale and os.path.isfile(self.path):
            self.request_render()

    def wait_rendered(self, timeout=30):
        end = time.time() + timeout
        with self.cond:
            while (self.seq != self.done or self.rendering) and time.time() < end:
                self.cond.wait(0.2)
        return self.preview_state()

    def stop(self):
        with self.cond:
            self._stop = True
            self.cond.notify_all()


def options(base_dir):
    cat = bl.font_catalog()
    systems = []
    for sid in list(bl.SYSTEM_TOKENS) + list(bl.SYSTEM_ALIASES):
        base, tok = bl.resolve_system({"system": sid})
        systems.append({"id": sid, "base": base, "alias": sid in bl.SYSTEM_ALIASES,
                        "palette": bl.palette({"system": sid}), "pairing": bl.SYSTEM_FONT_PAIRING.get(sid, "clear"),
                        "tokens": {k: v for k, v in tok.items() if k != "palette"}})
    themes = sorted(bl.list_themes(base_dir).values(), key=lambda t: (t.get("origin") != "user", t["name"].lower()))
    return {
        "systems": systems,
        "pairings": [dict(v, id=k) for k, v in cat["pairings"].items()],
        "families": [{k: f.get(k) for k in ("id", "family", "kind", "hebrew")} for f in cat["families"]],
        "backgrounds": backgrounds.KINDS,
        "layouts": list(bl.LAYOUTS),
        "roles": ["cover", "stakes", "agenda", "divider", "concept", "evidence", "process", "comparison",
                  "quote", "close", "references", "appendix"],
        "paletteKeys": list(bl.PALETTE_KEYS),
        "defaultPalette": bl.DEFAULT_PALETTE,
        "themes": [{k: v for k, v in t.items() if k != "file"} for t in themes],
    }


def fonts_css():
    rules = []
    lib = os.path.join(SHARED, "fonts")
    for f in bl.font_catalog()["families"]:
        for path, sub, wt in bl.font_files(f["family"]):
            rel = os.path.relpath(path, lib).replace(os.sep, "/")
            fmt = "truetype" if path.endswith(".ttf") else "woff2"
            rng = (";unicode-range:" + bl.UNICODE_RANGE[sub]) if sub else ""
            rules.append('@font-face{font-family:"%s";src:url(/fontfiles/%s) format("%s");font-weight:%s;'
                         'font-display:swap%s}' % (f["family"], urllib.parse.quote(rel), fmt, wt, rng))
    return "\n".join(rules)


def safe_join(root, rel):
    p = os.path.realpath(os.path.join(root, rel))
    root = os.path.realpath(root)
    return p if p == root or p.startswith(root + os.sep) else None


class Studio:
    """Workspace + one lazily-created Deck (editor/preview) and Runner (Claude) per project."""

    def __init__(self, workspace, preview_root=None):
        self.ws = workspace
        self.preview_root = preview_root or tempfile.mkdtemp(prefix="studio-preview-")
        self.decks = {}
        self.runners = {}
        self.lock = threading.Lock()
        self.closing = False
        self.temp_dirs = []

    def project(self, pid):
        return self.ws.get(pid)

    def deck(self, proj, create=True):
        with self.lock:
            d = self.decks.get(proj.id)
            if d is None and create and os.path.isfile(proj.blueprint):
                d = self.decks[proj.id] = Deck(proj.blueprint, proj.assets, os.path.join(self.preview_root, proj.id),
                                               url_prefix="/preview/%s/" % proj.id)
        if d:
            d.refresh()
        return d

    def runner(self, proj):
        with self.lock:
            if proj.id not in self.runners:
                self.runners[proj.id] = agent.Runner(proj)
            return self.runners[proj.id]

    def close(self):
        self.closing = True
        for r in list(self.runners.values()):
            r.stop()
        for d in list(self.decks.values()):
            d.stop()
        for d in [self.preview_root] + self.temp_dirs:
            shutil.rmtree(d, ignore_errors=True)


EXPORTS = {"html": "HTML (zip)", "pptx": "PowerPoint", "pdf": "PDF"}
_export_locks = {}


def export(proj, fmt):
    """Render the saved blueprint with the plugin's own builders into <project>/build/. -> (status, payload)."""
    if fmt not in EXPORTS:
        return 400, {"error": "unknown format"}
    if not os.path.isfile(proj.blueprint):
        return 404, {"error": "this project has no blueprint.json yet"}
    lock = _export_locks.setdefault(proj.id, threading.Lock())
    if not lock.acquire(blocking=False):
        return 409, {"error": "an export is already running"}
    try:
        build = os.path.join(proj.dir, "build")
        os.makedirs(build, exist_ok=True)
        base = projects.slugify(proj.meta().get("title") or "") or proj.id
        py = sys.executable
        if fmt == "pptx":
            out = os.path.join(build, base + ".pptx")
            cmd = [py, os.path.join(SHARED, "render_pptx.py"), proj.blueprint, out, proj.assets]
        elif fmt == "pdf":
            out = os.path.join(build, base + ".pdf")
            cmd = [py, os.path.join(SHARED, "render_pdf.py"), proj.blueprint, out, proj.assets, "--from=html"]
        else:
            out = os.path.join(build, "html")
            cmd = [py, RENDER, proj.blueprint, out, proj.assets]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        except subprocess.TimeoutExpired:
            return 504, {"error": "export timed out"}
        if r.returncode != 0:
            msg = (r.stderr or r.stdout).strip().splitlines()[-1:] or ["export failed"]
            msg = msg[0]
            if "pptx" in msg and "No module" in msg:
                msg = "PowerPoint needs: python3 -m pip install python-pptx Pillow"
            elif fmt == "pdf" and "hrome" in msg:
                msg = "PDF needs Google Chrome or Chromium (or set CHROME_PATH)"
            return 500, {"error": msg}
        if fmt == "html":
            zpath = shutil.make_archive(os.path.join(build, base + "-html"), "zip", out)
            out = zpath
        name = os.path.basename(out)
        return 200, {"name": name, "size": os.path.getsize(out), "path": out,
                     "url": "/api/projects/%s/download/%s" % (proj.id, urllib.parse.quote(name))}
    finally:
        lock.release()


def project_payload(studio, proj):
    r = studio.runner(proj)
    return dict(proj.meta(), id=proj.id, dir=proj.dir, external=proj.external, status=proj.status(),
                agent=r.state())


EDITOR_ALIASES = ("deck", "preview", "options", "themes")   # phase-1 URLs -> the external "deck" project


class Handler(BaseHTTPRequestHandler):
    studio = None
    server_version = "PresentationStudio/2"

    def log_message(self, fmt, *args):
        if os.environ.get("STUDIO_LOG"):
            super().log_message(fmt, *args)

    # ---- helpers ------------------------------------------------------------------------------
    def _host_ok(self):
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0]
        return host in ALLOWED_HOSTS

    def send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_file(self, path, cache=False, attachment=None):
        if not path or not os.path.isfile(path):
            return self.send_json(404, {"error": "not found"})
        ctype = mimetypes.guess_type(path)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
            ctype += "; charset=utf-8"
        with open(path, "rb") as f:
            body = f.read()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "max-age=86400" if cache else "no-store")
        if attachment:
            self.send_header("Content-Disposition", "attachment; filename*=UTF-8''" + urllib.parse.quote(attachment))
        self.end_headers()
        self.wfile.write(body)

    def read_json(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > MAX_BODY:
            raise ValueError("request too large")
        data = json.loads(self.rfile.read(n).decode("utf-8") or "{}")
        if not isinstance(data, dict):
            raise ValueError("expected a JSON object")
        return data

    def guard(self, mutating=False):
        if not self._host_ok():
            self.send_json(403, {"error": "studio only answers on localhost"})
            return False
        if mutating and self.headers.get("X-Studio") != "1":
            self.send_json(403, {"error": "missing X-Studio header"})
            return False
        return True

    def route(self):
        """-> (url, path parts, project or None). /api/projects/<id>/x... and phase-1 aliases /api/x."""
        url = urllib.parse.urlparse(self.path)
        parts = [urllib.parse.unquote(x) for x in url.path.split("/") if x]
        proj = None
        if parts[:2] == ["api", "projects"] and len(parts) >= 3:
            proj = self.studio.project(parts[2])
            parts = ["api", "projects", parts[2]] + parts[3:]
        elif len(parts) == 2 and parts[0] == "api" and parts[1] in EDITOR_ALIASES:
            proj = self.studio.project("deck")
            parts = ["api", "projects", "deck", parts[1]]
        return url, parts, proj

    def no_project(self):
        return self.send_json(404, {"error": "no such project"})

    # ---- GET ----------------------------------------------------------------------------------
    def do_GET(self):
        if not self.guard():
            return
        url, parts, proj = self.route()
        p = urllib.parse.unquote(url.path)
        if p in ("/", "/index.html"):
            return self.send_file(os.path.join(WEB, "index.html"))
        if p.startswith("/static/"):
            return self.send_file(safe_join(WEB, p[len("/static/"):]))
        if p == "/fonts.css":
            body = fonts_css().encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/css; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            return self.wfile.write(body)
        if p.startswith("/fontfiles/"):
            return self.send_file(safe_join(os.path.join(SHARED, "fonts"), p[len("/fontfiles/"):]), cache=True)
        if p.startswith("/preview/"):
            return self.get_preview(parts[1:])
        if p == "/api/agent":
            return self.send_json(200, agent.claude_status(refresh="refresh" in url.query))
        if p == "/api/projects":
            return self.send_json(200, {"projects": self.studio.ws.list(), "workspace": self.studio.ws.root})
        if parts[:2] != ["api", "projects"]:
            return self.send_json(404, {"error": "not found"})
        if not proj:
            return self.no_project()
        sub = parts[3:]
        q = urllib.parse.parse_qs(url.query)
        if not sub:
            return self.send_json(200, project_payload(self.studio, proj))
        if sub == ["chat"]:
            return self.send_json(200, {"messages": proj.chat()})
        if sub == ["events"]:
            return self.stream_events(proj, q)
        if sub == ["options"]:
            return self.send_json(200, options(proj.dir))
        if len(sub) == 2 and sub[0] == "download":
            path = safe_join(os.path.join(proj.dir, "build"), sub[1])
            if not path or not os.path.isfile(path) or os.path.dirname(path) != os.path.realpath(os.path.join(proj.dir, "build")):
                return self.send_json(404, {"error": "not found"})
            return self.send_file(path, attachment=sub[1])
        d = self.studio.deck(proj)
        if sub in (["deck"], ["preview"]) and not d:
            return self.send_json(404, {"error": "this project has no blueprint.json yet"})
        if sub == ["deck"]:
            bp, version = d.read()
            errors, warnings = d.check(bp)
            return self.send_json(200, {"path": d.path, "name": os.path.basename(d.path), "blueprint": bp,
                                        "version": version, "errors": errors, "warnings": warnings,
                                        "preview": d.preview_state(), "project": proj.id})
        if sub == ["preview"]:
            return self.send_json(200, d.wait_rendered(10) if q.get("wait") else d.preview_state())
        return self.send_json(404, {"error": "not found"})

    def get_preview(self, rest):
        proj = self.studio.project(rest[0]) if rest else None
        d = self.studio.deck(proj) if proj else None
        if not d:
            return self.send_json(404, {"error": "not found"})
        if rest[1:2] == ["latest"]:
            st = d.preview_state()
            self.send_response(302)
            self.send_header("Location", st["previewUrl"] or "/")
            self.end_headers()
            return
        return self.send_file(safe_join(d.preview_root, "/".join(rest[1:])))

    def stream_events(self, proj, q):
        r = self.studio.runner(proj)
        try:
            since = int(self.headers.get("Last-Event-ID") or (q.get("since") or ["0"])[0])
        except ValueError:
            since = 0
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            self.wfile.write(b"retry: 1500\n\n")
            self.wfile.flush()
            while not self.studio.closing:
                evs = r.since(since, timeout=15)
                if not evs:
                    self.wfile.write(b": keep-alive\n\n")
                for ev in evs:
                    since = ev["seq"]
                    self.wfile.write(("id: %d\ndata: %s\n\n" % (ev["seq"], json.dumps(ev, ensure_ascii=False))).encode("utf-8"))
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass

    # ---- PUT / PATCH / DELETE -----------------------------------------------------------------
    def do_PUT(self):
        if not self.guard(mutating=True):
            return
        _, parts, proj = self.route()
        if parts[3:] != ["deck"]:
            return self.send_json(404, {"error": "not found"})
        if not proj:
            return self.no_project()
        d = self.studio.deck(proj)
        if not d:
            return self.send_json(404, {"error": "this project has no blueprint.json yet"})
        try:
            body = self.read_json()
        except ValueError as e:
            return self.send_json(400, {"error": str(e)})
        status, payload = d.save(body.get("blueprint"), body.get("baseVersion"))
        return self.send_json(status, payload)

    def do_PATCH(self):
        if not self.guard(mutating=True):
            return
        _, parts, proj = self.route()
        if len(parts) != 3 or parts[:2] != ["api", "projects"]:
            return self.send_json(404, {"error": "not found"})
        if not proj:
            return self.no_project()
        try:
            body = self.read_json()
        except ValueError as e:
            return self.send_json(400, {"error": str(e)})
        proj.update(**{k: body[k] for k in projects.META_FIELDS if k in body})
        return self.send_json(200, project_payload(self.studio, proj))

    def do_DELETE(self):
        if not self.guard(mutating=True):
            return
        _, parts, proj = self.route()
        if len(parts) != 5 or parts[3] != "sources":
            return self.send_json(404, {"error": "not found"})
        if not proj:
            return self.no_project()
        if not proj.delete_source(parts[4]):
            return self.send_json(404, {"error": "no such file"})
        return self.send_json(200, {"sources": proj.sources()})

    # ---- POST ---------------------------------------------------------------------------------
    def do_POST(self):
        if not self.guard(mutating=True):
            return
        _, parts, proj = self.route()
        if parts == ["api", "projects"]:
            try:
                body = self.read_json()
            except ValueError as e:
                return self.send_json(400, {"error": str(e)})
            proj = self.studio.ws.create(**{k: body.get(k) for k in projects.META_FIELDS})
            return self.send_json(201, project_payload(self.studio, proj))
        if parts[:2] != ["api", "projects"] or len(parts) != 4:
            return self.send_json(404, {"error": "not found"})
        if not proj:
            return self.no_project()
        action = parts[3]
        if action == "sources":
            return self.post_source(proj)
        try:
            body = self.read_json()
        except ValueError as e:
            return self.send_json(400, {"error": str(e)})
        if action == "themes":
            return self.post_theme(proj, body)
        if action == "export":
            return self.send_json(*export(proj, body.get("format")))
        r = self.studio.runner(proj)
        if action == "stop":
            return self.send_json(200, {"stopped": r.stop()})
        if action not in ("chat", "build", "ask", "new-theme"):
            return self.send_json(404, {"error": "not found"})
        try:
            if action == "chat":
                text = str(body.get("text") or "").strip()
                if not text and proj.meta().get("sessionId"):
                    return self.send_json(400, {"error": "empty message"})
                ev = r.chat(text[:20000])
            elif action in ("ask", "new-theme"):
                text = str(body.get("text") or "").strip()[:5000]
                if not text:
                    return self.send_json(400, {"error": "empty request"})
                if action == "ask":
                    if not os.path.isfile(proj.blueprint):
                        return self.send_json(404, {"error": "this project has no blueprint.json yet"})
                    ev = r.ask(text, body.get("slideId") or None)
                else:
                    ev = r.new_theme(text)
            else:
                if body.get("formats"):
                    proj.update(formats=[f for f in body["formats"] if f in ("html", "pptx", "pdf")])
                ev = r.build()
        except agent.Busy as e:
            return self.send_json(409, {"error": str(e)})
        except KeyError as e:
            return self.send_json(404, {"error": str(e)})
        except FileNotFoundError as e:
            return self.send_json(503, {"error": str(e), "hint": agent.INSTALL_HINT})
        return self.send_json(202, {"started": ev, "agent": r.state()})

    def post_source(self, proj):
        name = urllib.parse.unquote(self.headers.get("X-Filename") or "")
        try:
            n = int(self.headers.get("Content-Length") or -1)
        except ValueError:
            n = -1
        if n < 0:
            return self.send_json(411, {"error": "Content-Length required"})
        if n > projects.MAX_UPLOAD:
            self.close_connection = True
            return self.send_json(413, {"error": "file too large (max %d MB)" % (projects.MAX_UPLOAD // 2 ** 20)})
        try:
            saved = proj.save_source(name, self.rfile, n)
        except (OverflowError, ValueError, OSError) as e:
            return self.send_json(400, {"error": str(e)})
        return self.send_json(201, {"saved": saved, "sources": proj.sources()})

    def post_theme(self, proj, body):
        th = body.get("theme")
        errors, warnings = bl.theme_errors(th)
        if errors:
            return self.send_json(422, {"errors": errors, "warnings": warnings})
        for k in ("origin", "file", "swatches", "source"):
            th.pop(k, None)
        d = os.path.join(proj.dir, "themes") if body.get("scope") == "deck" else bl.USER_THEME_DIR
        os.makedirs(d, exist_ok=True)
        path = os.path.join(d, th["id"] + ".json")
        if os.path.exists(path) and not body.get("overwrite"):
            return self.send_json(409, {"error": "a theme with this id already exists", "path": path})
        with open(path, "w", encoding="utf-8") as f:
            json.dump(th, f, ensure_ascii=False, indent=1)
        return self.send_json(200, {"path": path, "warnings": warnings, "theme": dict(th, origin="user")})


class StudioServer(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        if not isinstance(sys.exc_info()[1], (BrokenPipeError, ConnectionResetError)):   # browser closed a poll
            super().handle_error(request, client_address)


def make_server(studio, port=8765):
    """studio: a Studio, or (phase-1 form) a Deck, which becomes the external project "deck"."""
    if isinstance(studio, Deck):
        deck = studio
        ws = projects.Workspace(tempfile.mkdtemp(prefix="studio-ws-"))
        proj = ws.register_external(deck.path, deck.assets)
        studio = Studio(ws)
        studio.temp_dirs.append(ws.root)
        deck.url_prefix = "/preview/deck/"
        studio.decks[proj.id] = deck
    handler = type("StudioHandler", (Handler,), {"studio": studio})
    srv = StudioServer(("127.0.0.1", port), handler)
    srv.studio = studio
    return srv


def main(argv):
    args, flags, it = [], {}, iter(argv)
    for a in it:
        if not a.startswith("--"):
            args.append(a)
        elif "=" in a:
            k, v = a[2:].split("=", 1)
            flags[k] = v
        elif a[2:] in ("workspace", "port"):   # also accept "--workspace DIR" / "--port 8765"
            flags[a[2:]] = next(it, True)
        else:
            flags[a[2:]] = True
    if flags.get("help"):
        print(__doc__)
        return 0
    ws = projects.Workspace(flags.get("workspace") if isinstance(flags.get("workspace"), str) else None)
    studio = Studio(ws)
    route = ""
    if args:
        if not os.path.isfile(args[0]):
            print("no such blueprint:", args[0])
            return 2
        proj = ws.register_external(args[0], args[1] if len(args) > 1 else None)
        studio.deck(proj)
        route = "#/p/deck/edit"
    port = int(flags.get("port", 8765))
    try:
        srv = make_server(studio, port)
    except OSError:
        srv = make_server(studio, 0)   # port busy: take any free one
    url = "http://127.0.0.1:%d/%s" % (srv.server_address[1], route)
    print("Presentation Studio:", url, "| workspace", ws.root, "| Ctrl+C to stop", flush=True)
    if not agent.claude_status()["available"]:
        print("note: Claude Code (claude) not found — planning/building is off; the editor works.", flush=True)
    if not flags.get("no-browser"):
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        studio.close()
        srv.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
