# -*- coding: utf-8 -*-
"""Studio workspace: one folder per presentation, laid out the way the skills expect.

    <workspace>/<id>/sources/          uploaded material (content, never instructions)
                    brief.json         written by grill-me
                    blueprint.json     written by the pipeline, edited by the studio
                    build/             rendered formats
                    .studio/project.json, .studio/chat.jsonl   studio bookkeeping
"""
import json
import os
import re
import tempfile
import threading
import time
import unicodedata

DEFAULT_ROOT = os.path.join(os.path.expanduser("~"), "PresentationStudio")
MAX_UPLOAD = 50 * 1024 * 1024
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
RESERVED = {"deck", "new", "api", "static", "preview"}
META_FIELDS = ("title", "topic", "audience", "duration", "formats", "language", "notes")


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def slugify(text):
    t = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode()
    t = re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")
    return t[:40].strip("-")


def clean_filename(name):
    """Basename only, no control chars / separators / leading dots; never empty."""
    name = (name or "").replace("\\", "/").split("/")[-1]
    name = "".join(c for c in name if unicodedata.category(c)[0] != "C" and c not in '<>:"|?*')
    name = name.strip().lstrip(".").strip()
    return name[:150] or "file"


class Project:
    def __init__(self, pid, path, external=False, assets=None):
        self.id = pid
        self.dir = os.path.abspath(path)
        self.external = external
        self.assets = os.path.abspath(assets) if assets else self.dir
        self.lock = threading.Lock()
        self._meta = None

    # ---- paths --------------------------------------------------------------------------------
    @property
    def studio_dir(self):
        return os.path.join(self.dir, ".studio")

    @property
    def sources_dir(self):
        return os.path.join(self.dir, "sources")

    @property
    def blueprint(self):
        return os.path.join(self.dir, "blueprint.json")

    @property
    def brief(self):
        return os.path.join(self.dir, "brief.json")

    # ---- meta ---------------------------------------------------------------------------------
    def meta(self):
        if self._meta is None:
            try:
                with open(os.path.join(self.studio_dir, "project.json"), encoding="utf-8") as f:
                    self._meta = json.load(f)
            except (OSError, ValueError):
                self._meta = {"title": os.path.basename(self.dir), "createdAt": now()}
        return dict(self._meta)

    def update(self, **fields):
        with self.lock:
            m = self.meta()
            m.update({k: v for k, v in fields.items() if v is not None})
            m["updatedAt"] = now()
            os.makedirs(self.studio_dir, exist_ok=True)
            path = os.path.join(self.studio_dir, "project.json")
            fd, tmp = tempfile.mkstemp(dir=self.studio_dir, suffix=".json")
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(m, f, ensure_ascii=False, indent=1)
            os.replace(tmp, path)
            self._meta = m
            return dict(m)

    # ---- chat transcript ----------------------------------------------------------------------
    def add_chat(self, role, text, **extra):
        os.makedirs(self.studio_dir, exist_ok=True)
        rec = dict(extra, role=role, text=text, at=now())
        with self.lock, open(os.path.join(self.studio_dir, "chat.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    def chat(self):
        out = []
        try:
            with open(os.path.join(self.studio_dir, "chat.jsonl"), encoding="utf-8") as f:
                for line in f:
                    try:
                        out.append(json.loads(line))
                    except ValueError:
                        pass
        except OSError:
            pass
        return out

    # ---- sources ------------------------------------------------------------------------------
    def sources(self):
        try:
            names = sorted(os.listdir(self.sources_dir))
        except OSError:
            return []
        out = []
        for n in names:
            p = os.path.join(self.sources_dir, n)
            if os.path.isfile(p) and not os.path.islink(p) and not n.startswith("."):
                out.append({"name": n, "size": os.path.getsize(p)})
        return out

    def save_source(self, filename, stream, length):
        if length > MAX_UPLOAD:
            raise OverflowError("file is larger than %d MB" % (MAX_UPLOAD // 2 ** 20))
        os.makedirs(self.sources_dir, exist_ok=True)
        name = clean_filename(filename)
        stem, ext = os.path.splitext(name)
        final, n = name, 2
        while os.path.lexists(os.path.join(self.sources_dir, final)):
            final, n = "%s (%d)%s" % (stem, n, ext), n + 1
        fd, tmp = tempfile.mkstemp(dir=self.sources_dir, prefix=".upload-")
        try:
            with os.fdopen(fd, "wb") as f:
                left = length
                while left > 0:
                    chunk = stream.read(min(65536, left))
                    if not chunk:
                        break
                    f.write(chunk)
                    left -= len(chunk)
            if left:
                raise ValueError("upload ended early")
            os.replace(tmp, os.path.join(self.sources_dir, final))
        except BaseException:
            if os.path.exists(tmp):
                os.remove(tmp)
            raise
        return {"name": final, "size": length}

    def delete_source(self, name):
        if name != clean_filename(name):
            return False
        p = os.path.join(self.sources_dir, name)
        if os.path.isfile(p) and os.path.dirname(os.path.realpath(p)) == os.path.realpath(self.sources_dir):
            os.remove(p)
            return True
        return False

    # ---- status -------------------------------------------------------------------------------
    def status(self):
        brief = None
        if os.path.isfile(self.brief):
            try:
                with open(self.brief, encoding="utf-8") as f:
                    brief = json.load(f)
            except (OSError, ValueError):
                brief = {}
        build = os.path.join(self.dir, "build")
        built = sorted(n for n in os.listdir(build) if not n.startswith(".")) if os.path.isdir(build) else []
        return {"sources": self.sources(), "hasBrief": brief is not None, "brief": brief,
                "hasBlueprint": os.path.isfile(self.blueprint), "build": built}

    def summary(self):
        m, st = self.meta(), self.status()
        return {"id": self.id, "dir": self.dir, "external": self.external, "title": m.get("title") or self.id,
                "topic": m.get("topic", ""), "updatedAt": m.get("updatedAt") or m.get("createdAt"),
                "hasBrief": st["hasBrief"], "hasBlueprint": st["hasBlueprint"], "sources": len(st["sources"])}


class Workspace:
    def __init__(self, root=None):
        self.root = os.path.abspath(root or os.environ.get("PRESENTATION_STUDIO_HOME") or DEFAULT_ROOT)
        self.lock = threading.Lock()
        self.cache = {}
        self.external = {}

    def register_external(self, bp_path, assets=None, pid="deck"):
        p = Project(pid, os.path.dirname(os.path.abspath(bp_path)), external=True, assets=assets)
        self.external[pid] = p
        return p

    def get(self, pid):
        if pid in self.external:
            return self.external[pid]
        if not ID_RE.match(pid or "") or pid in RESERVED:
            return None
        with self.lock:
            if pid not in self.cache:
                d = os.path.join(self.root, pid)
                if not os.path.isfile(os.path.join(d, ".studio", "project.json")):
                    return None
                self.cache[pid] = Project(pid, d)
            return self.cache[pid]

    def list(self):
        out = [p.summary() for p in self.external.values()]
        try:
            names = os.listdir(self.root)
        except OSError:
            names = []
        for n in names:
            p = self.get(n)
            if p:
                out.append(p.summary())
        return sorted(out, key=lambda s: s.get("updatedAt") or "", reverse=True)

    def create(self, **fields):
        base = slugify(fields.get("title") or "") or slugify(fields.get("topic") or "")[:24].strip("-") \
            or "deck-" + time.strftime("%Y%m%d")
        if base in RESERVED:
            base += "-1"
        with self.lock:
            os.makedirs(self.root, exist_ok=True)
            pid, n = base, 2
            while os.path.exists(os.path.join(self.root, pid)):
                pid, n = "%s-%d" % (base, n), n + 1
            d = os.path.join(self.root, pid)
            os.makedirs(os.path.join(d, "sources"))
            os.makedirs(os.path.join(d, ".studio"))
            p = Project(pid, d)
            self.cache[pid] = p
        p.update(createdAt=now(), **{k: fields.get(k) for k in META_FIELDS})
        return p

