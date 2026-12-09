# -*- coding: utf-8 -*-
"""Presentation Studio — a local web editor over a deck's blueprint.json.

The studio is a shell: it edits blueprint.json and previews it with the same renderer the skills use
(render_html.py). It never re-implements a skill. Standard library only; binds 127.0.0.1.

    python3 shared/studio/server.py path/to/blueprint.json [assets_dir] [--port=8765] [--no-browser]

API (JSON):
  GET  /api/deck              blueprint (as written on disk), version, validation, preview state
  PUT  /api/deck              {blueprint, baseVersion} -> validate, write atomically, re-render
  GET  /api/preview           {version, previewVersion, previewUrl, rendering, error}
  GET  /api/options           design systems, pairings, fonts, backgrounds, layouts, themes
  POST /api/themes            {theme, scope: "user"|"deck"} -> save a user theme (checked first)
  GET  /preview/<n>/...       the rendered deck n;  /preview/latest/ redirects to the newest
  GET  /fonts.css             @font-face rules for every shipped family (font pickers)
Mutating requests must carry the header X-Studio: 1 (blocks cross-site form posts).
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
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
SHARED = os.path.dirname(HERE)
WEB = os.path.join(HERE, "web")
sys.path.insert(0, SHARED)
import blueprint_lib as bl  # noqa: E402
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

    def __init__(self, path, assets_dir=None, preview_root=None):
        self.path = os.path.abspath(path)
        self.dir = os.path.dirname(self.path)
        self.assets = os.path.abspath(assets_dir) if assets_dir else self.dir
        self.preview_root = preview_root or tempfile.mkdtemp(prefix="studio-preview-")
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
                    "previewUrl": "/preview/%d/index.html" % n if n else None,
                    "rendering": self.rendering or self.seq != self.done, "error": self.error}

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


def options(deck):
    cat = bl.font_catalog()
    systems = []
    for sid in list(bl.SYSTEM_TOKENS) + list(bl.SYSTEM_ALIASES):
        base, tok = bl.resolve_system({"system": sid})
        systems.append({"id": sid, "base": base, "alias": sid in bl.SYSTEM_ALIASES,
                        "palette": bl.palette({"system": sid}), "pairing": bl.SYSTEM_FONT_PAIRING.get(sid, "clear"),
                        "tokens": {k: v for k, v in tok.items() if k != "palette"}})
    themes = sorted(bl.list_themes(deck.dir).values(), key=lambda t: (t.get("origin") != "user", t["name"].lower()))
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


class Handler(BaseHTTPRequestHandler):
    deck = None
    server_version = "PresentationStudio/1"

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

    def send_file(self, path, cache=False):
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
        self.end_headers()
        self.wfile.write(body)

    def read_json(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > MAX_BODY:
            raise ValueError("request too large")
        return json.loads(self.rfile.read(n).decode("utf-8") or "{}")

    def guard(self, mutating=False):
        if not self._host_ok():
            self.send_json(403, {"error": "studio only answers on localhost"})
            return False
        if mutating and self.headers.get("X-Studio") != "1":
            self.send_json(403, {"error": "missing X-Studio header"})
            return False
        return True

    # ---- routes -------------------------------------------------------------------------------
    def do_GET(self):
        if not self.guard():
            return
        url = urllib.parse.urlparse(self.path)
        p = urllib.parse.unquote(url.path)
        d = self.deck
        if p in ("/", "/index.html"):
            return self.send_file(os.path.join(WEB, "index.html"))
        if p.startswith("/static/"):
            return self.send_file(safe_join(WEB, p[len("/static/"):]))
        if p == "/api/deck":
            bp, version = d.read()
            errors, warnings = d.check(bp)
            return self.send_json(200, {"path": d.path, "name": os.path.basename(d.path), "blueprint": bp,
                                        "version": version, "errors": errors, "warnings": warnings,
                                        "preview": d.preview_state()})
        if p == "/api/preview":
            q = urllib.parse.parse_qs(url.query)
            st = d.wait_rendered(10) if q.get("wait") else d.preview_state()
            return self.send_json(200, st)
        if p == "/api/options":
            return self.send_json(200, options(d))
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
            rest = p[len("/preview/"):]
            if rest.split("/")[0] == "latest":
                st = d.preview_state()
                self.send_response(302)
                self.send_header("Location", st["previewUrl"] or "/")
                self.end_headers()
                return
            return self.send_file(safe_join(d.preview_root, rest))
        return self.send_json(404, {"error": "not found"})

    def do_PUT(self):
        if not self.guard(mutating=True):
            return
        if urllib.parse.urlparse(self.path).path != "/api/deck":
            return self.send_json(404, {"error": "not found"})
        try:
            body = self.read_json()
        except ValueError as e:
            return self.send_json(400, {"error": str(e)})
        status, payload = self.deck.save(body.get("blueprint"), body.get("baseVersion"))
        return self.send_json(status, payload)

    def do_POST(self):
        if not self.guard(mutating=True):
            return
        if urllib.parse.urlparse(self.path).path != "/api/themes":
            return self.send_json(404, {"error": "not found"})
        try:
            body = self.read_json()
        except ValueError as e:
            return self.send_json(400, {"error": str(e)})
        th = body.get("theme")
        errors, warnings = bl.theme_errors(th)
        if errors:
            return self.send_json(422, {"errors": errors, "warnings": warnings})
        for k in ("origin", "file", "swatches", "source"):
            th.pop(k, None)
        d = os.path.join(self.deck.dir, "themes") if body.get("scope") == "deck" else bl.USER_THEME_DIR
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


def make_server(deck, port=8765):
    handler = type("StudioHandler", (Handler,), {"deck": deck})
    return StudioServer(("127.0.0.1", port), handler)


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    flags = {a[2:].split("=", 1)[0]: (a.split("=", 1)[1] if "=" in a else True) for a in argv if a.startswith("--")}
    if not args:
        print(__doc__)
        return 2
    if not os.path.isfile(args[0]):
        print("no such blueprint:", args[0])
        return 2
    deck = Deck(args[0], args[1] if len(args) > 1 else None)
    port = int(flags.get("port", 8765))
    try:
        srv = make_server(deck, port)
    except OSError:
        srv = make_server(deck, 0)   # port busy: take any free one
    url = "http://127.0.0.1:%d/" % srv.server_address[1]
    print("Presentation Studio:", url, "| editing", deck.path, "| Ctrl+C to stop", flush=True)
    if not flags.get("no-browser"):
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        deck.stop()
        srv.server_close()
        shutil.rmtree(deck.preview_root, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
