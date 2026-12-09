# -*- coding: utf-8 -*-
"""Code on slides: load it from the real project (so slides can't drift from tested code), highlight it,
and check its syntax at build time.

exhibit.type "code", exhibit.data:
  { "src": "code/controllers/products.js", "lines": "38-51" }   # or "code": "..." inline
  "lang":   js | jsx | sql | json | http | bash | html | text   (default: from the file extension)
  "check":  auto | module | statements | class-body | expression | none   (js/jsx; auto tries them in order)
            jsx is checked with esbuild (the project's node_modules/.bin/esbuild, $ESBUILD or PATH);
            without esbuild a jsx snippet is reported "not checked", never an error.
  "title":  file name shown in the tab (default: src)
  "steps":  [ { "lines": "2-3", "note": "…" } ]  one click each: focus those lines, show the note
  "explain":{ "req.params.id": "…" }             tokens with a tooltip (hover / focus / click)
  "mark":   { "add": "5-7", "del": "3", "warn": "9" }  line markers (diff, danger)
  "focus":  "4-6"                                 static focus without steps
"""
import json
import os
import re
import shutil
import subprocess
import tempfile

EXT = {".js": "js", ".mjs": "js", ".cjs": "js", ".ts": "js", ".jsx": "jsx", ".tsx": "jsx", ".sql": "sql", ".json": "json",
       ".http": "http", ".sh": "bash", ".txt": "text", ".html": "html", ".htm": "html"}

JS_KW = set("""break case catch class const continue debugger default delete do else export extends finally for function
if import from in instanceof let new return super switch this throw try typeof var void while with yield async await static
of get set null undefined true false NaN Infinity""".split())
SQL_KW = set("""select from where insert into values update set delete create table primary key not null and or order by
group having limit offset join left right inner outer on as distinct int integer varchar decimal text auto_increment
drop alter add default unique index if exists like in between is count sum avg min max desc asc""".split())


def parse_ranges(spec, n=None):
    """'2-3,7' -> {2,3,7} (1-based)."""
    out = set()
    for part in str(spec or "").split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            out.update(range(int(a), int(b) + 1))
        else:
            out.add(int(part))
    return out


def load(data, base_dir):
    """-> (code, lang, title, first_line_number)."""
    first = 1
    if data.get("src"):
        path = os.path.join(base_dir, data["src"])
        with open(path, encoding="utf-8") as f:
            lines = f.read().split("\n")
        if lines and lines[-1] == "":
            lines = lines[:-1]
        if data.get("lines"):
            a, b = (str(data["lines"]).split("-") + [None])[:2]
            a = int(a); b = int(b) if b else a
            if not (1 <= a <= b <= len(lines)):
                raise ValueError("%s: lines %s outside the file (1-%d)" % (data["src"], data["lines"], len(lines)))
            lines = lines[a - 1:b]; first = a
        code = "\n".join(_dedent(lines))
        lang = data.get("lang") or EXT.get(os.path.splitext(path)[1].lower(), "text")
        title = data.get("title") or data["src"].split("/", 1)[-1] if "/" in data["src"] else data["src"]
    else:
        code = str(data.get("code", "")).rstrip("\n")
        lang = data.get("lang") or "text"
        title = data.get("title") or ""
    return code, lang, title, first


def _dedent(lines):
    ind = [len(l) - len(l.lstrip(" ")) for l in lines if l.strip()]
    k = min(ind) if ind else 0
    return [l[k:] for l in lines]


# ---------------------------------------------------------------------------------------------
# highlighting: -> [[(kind, text), …] per line]   kinds: kw str num com fn prop op pun var plain
# ---------------------------------------------------------------------------------------------
_JS = re.compile(r"""(?P<com>//[^\n]*|/\*.*?\*/)|(?P<str>`(?:\\.|[^`\\])*`|'(?:\\.|[^'\\\n])*'|"(?:\\.|[^"\\\n])*")|"""
                 r"""(?P<num>\b\d+(?:\.\d+)?\b)|(?P<word>[A-Za-z_$][\w$]*)|(?P<op>=>|===|!==|==|!=|<=|>=|&&|\|\||[-+*/%=<>!?:&|])|"""
                 r"""(?P<pun>[{}()\[\];,.])|(?P<ws>\s+)|(?P<other>.)""", re.S)
_SQL = re.compile(r"""(?P<com>--[^\n]*)|(?P<str>'(?:''|[^'])*')|(?P<num>\b\d+(?:\.\d+)?\b)|(?P<ph>\?)|(?P<word>[A-Za-z_][\w]*)|"""
                  r"""(?P<op>[=<>!*+-]+)|(?P<pun>[(),;.])|(?P<ws>\s+)|(?P<other>.)""", re.S)
_JSON = re.compile(r"""(?P<key>"(?:\\.|[^"\\])*"(?=\s*:))|(?P<str>"(?:\\.|[^"\\])*")|(?P<num>-?\b\d+(?:\.\d+)?(?:[eE][-+]?\d+)?\b)|"""
                   r"""(?P<kw>\btrue\b|\bfalse\b|\bnull\b)|(?P<pun>[{}\[\],:])|(?P<ws>\s+)|(?P<other>.)""", re.S)


_JSX_PREV_OK = {"", "(", ",", "=", "return", "=>", "?", ":", "{", "[", "&&", "||", ";", "}", "yield", "default"}


def _jsx_tokens(code):
    """JS with JSX: tags (`tag` for html elements, `cls` for components), attributes (`attr`), text children
    (`jsxt`) and `{…}` expressions highlighted as JS. A small mode stack: js / tag / text / closing tag."""
    toks, i, n = [], 0, len(code)
    stack = [["js", 0]]          # frames: [mode, brace depth]; mode: js | expr | tag | ctag | text
    prev = ""                    # previous significant JS token (to tell JSX `<` from less-than)
    tagname = False              # the next word in a tag is its name
    while i < n:
        mode = stack[-1][0]
        if mode in ("js", "expr"):
            c = code[i]
            if c == "<" and prev in _JSX_PREV_OK and re.match(r"<\s*([A-Za-z>]|/)", code[i:i + 3]) and not code.startswith("<=", i):
                stack.append(["tag", 0]); toks.append(("pun", "<")); i += 1; tagname = True; continue
            if mode == "expr" and c == "}" and stack[-1][1] == 0:
                stack.pop(); toks.append(("pun", "}")); i += 1; prev = "}"; continue
            m = _JS.match(code, i)
            k, t = m.lastgroup, m.group()
            if mode == "expr" and t == "{":
                stack[-1][1] += 1
            elif mode == "expr" and t == "}":
                stack[-1][1] -= 1
            if k == "word":
                nxt = code[m.end():m.end() + 1]
                k = "kw" if t in JS_KW else ("prop" if prev == "." and nxt != "(" else "fn" if nxt == "(" else "cls" if t[:1].isupper() else "var")
            elif k in ("ws", "other"):
                k = "plain"
            toks.append((k, t)); i = m.end()
            if k not in ("plain", "com"):
                prev = t
            continue
        if mode in ("tag", "ctag"):
            if code.startswith("/>", i):
                toks.append(("pun", "/>")); i += 2; stack.pop(); prev = ")"; continue
            c = code[i]
            if c == ">":
                toks.append(("pun", ">")); i += 1; stack.pop()
                if mode == "tag":
                    stack.append(["text", 0])
                else:            # closing tag ends the element's children too
                    if stack and stack[-1][0] == "text":
                        stack.pop()
                    prev = ")"
                continue
            if c == "/" and tagname:   # `</` : this is a closing tag
                toks.append(("pun", "/")); i += 1; stack[-1][0] = "ctag"; continue
            if c == "{":
                toks.append(("pun", "{")); i += 1; stack.append(["expr", 0]); prev = "{"; continue
            m = re.compile(r"(?P<ws>\s+)|(?P<word>[A-Za-z_$][\w$.:-]*)|(?P<str>\"[^\"]*\"|'[^']*')|(?P<op>=)|(?P<other>.)", re.S).match(code, i)
            k, t = m.lastgroup, m.group()
            if k == "word":
                k = ("cls" if t[:1].isupper() else "tag") if tagname else "attr"
                tagname = False
            elif k in ("ws", "other"):
                k = "plain"
            toks.append((k, t)); i = m.end(); continue
        # text children
        if code.startswith("</", i):
            stack.append(["ctag", 0]); toks.append(("pun", "</")); i += 2; tagname = True; continue
        if code[i] == "<":
            stack.append(["tag", 0]); toks.append(("pun", "<")); i += 1; tagname = True; continue
        if code[i] == "{":
            stack.append(["expr", 0]); toks.append(("pun", "{")); i += 1; prev = "{"; continue
        m = re.compile(r"[^<{]+").match(code, i)
        toks.append(("jsxt", m.group())); i = m.end()
    return toks


def _html_tokens(code):
    out = []
    for m in re.finditer(r"(?P<com><!--.*?-->)|(?P<pun></?|/?>)|(?P<str>\"[^\"]*\"|'[^']*')|(?P<word>[A-Za-z][\w:-]*)|(?P<op>=)|(?P<plain>[^<>\"'=A-Za-z]+|.)", code, re.S):
        out.append((m.lastgroup, m.group()))
    res, in_tag, first = [], False, False
    for k, t in out:
        if k == "pun":
            in_tag = t in ("<", "</"); first = in_tag
        elif k == "word":
            k = ("tag" if first else "attr") if in_tag else "jsxt"; first = False
        elif k == "plain" and not in_tag:
            k = "jsxt"
        res.append((k, t))
    return res


def _tokens(code, lang):
    toks = []
    if lang == "jsx":
        return _jsx_tokens(code)
    if lang == "html":
        return _html_tokens(code)
    if lang == "js":
        prev_sig = ""
        for m in _JS.finditer(code):
            k = m.lastgroup; t = m.group()
            if k == "word":
                nxt = code[m.end():m.end() + 1]
                if t in JS_KW:
                    k = "kw"
                elif prev_sig == ".":
                    k = "fn" if nxt == "(" else "prop"
                elif nxt == "(":
                    k = "fn"
                elif t[:1].isupper():
                    k = "cls"
                else:
                    k = "var"
            elif k in ("ws", "other"):
                k = "plain"
            if k == "str" and re.search(r"\b(SELECT|INSERT|UPDATE|DELETE)\b", t, re.I):
                toks.append(("str", t[0])); toks += [(kk if kk != "plain" else "sqlp", tt) for kk, tt in _tokens(t[1:-1], "sql")]
                toks.append(("str", t[-1]))
            else:
                toks.append((k, t))
            if k not in ("plain", "com"):
                prev_sig = t
        return toks
    if lang == "sql":
        for m in _SQL.finditer(code):
            k = m.lastgroup; t = m.group()
            if k == "word":
                k = "kw" if t.lower() in SQL_KW else "var"
            elif k == "ph":
                k = "ph"
            elif k in ("ws", "other"):
                k = "plain"
            toks.append((k, t))
        return toks
    if lang == "json":
        for m in _JSON.finditer(code):
            k = m.lastgroup
            toks.append(({"key": "prop", "ws": "plain", "other": "plain"}.get(k, k), m.group()))
        return toks
    if lang == "http":
        lines = code.split("\n"); out = []
        body_at = next((i for i, l in enumerate(lines) if not l.strip()), len(lines))
        for i, l in enumerate(lines):
            if i: out.append(("plain", "\n"))
            m = re.match(r"^(GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)(\s+)(\S+)(.*)$", l)
            if i == 0 and m:
                out += [("kw", m.group(1)), ("plain", m.group(2)), ("str", m.group(3)), ("com", m.group(4))]
            elif i < body_at and ":" in l:
                a, b = l.split(":", 1); out += [("prop", a), ("pun", ":"), ("plain", b)]
            elif l.strip().startswith("//") or l.strip().startswith("#"):
                out.append(("com", l))
            elif i > body_at:
                out += _tokens(l, "json")
            else:
                out.append(("plain", l))
        return out
    if lang == "bash":
        for m in re.finditer(r"(?P<com>#[^\n]*)|(?P<str>'[^']*'|\"[^\"]*\")|(?P<kw>^\s*\w[\w.-]*)|(?P<plain>[^#'\"\n]+|\n)", code, re.M):
            toks.append((m.lastgroup, m.group()))
        return toks
    return [("plain", code)]


def highlight(code, lang):
    lines = [[]]
    for k, t in _tokens(code, lang):
        parts = t.split("\n")
        for j, p in enumerate(parts):
            if j:
                lines.append([])
            if p:
                lines[-1].append((k, p))
    return lines


# ---------------------------------------------------------------------------------------------
# syntax check
# ---------------------------------------------------------------------------------------------
JS_WRAPS = {
    "module": "{code}\n",
    "statements": "async function __slide(req, res, db, Product, router, controller, express, app) {{\n{code}\n}}\n",
    "class-body": "class __Slide {{\n{code}\n}}\n",
    "expression": "(\n{code}\n);\n",
}


JSX_WRAPS = dict(JS_WRAPS, expression="(<>\n{code}\n</>);\n", statements="function __Slide() {{\n{code}\n}}\n")


def find_esbuild(near=None):
    """esbuild from $ESBUILD, the nearest node_modules/.bin above `near`, or PATH (None if absent)."""
    if os.environ.get("ESBUILD") and os.path.exists(os.environ["ESBUILD"]):
        return os.environ["ESBUILD"]
    d = os.path.abspath(near or ".")
    if os.path.isfile(d):
        d = os.path.dirname(d)
    while True:
        p = os.path.join(d, "node_modules", ".bin", "esbuild")
        if os.path.exists(p):
            return p
        up = os.path.dirname(d)
        if up == d:
            break
        d = up
    return shutil.which("esbuild")


def _esbuild_check(esb, src):
    try:
        r = subprocess.run([esb, "--loader=jsx", "--log-level=error"], input=src, capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError) as e:
        return False, str(e)
    msg = next((l.strip() for l in r.stderr.splitlines() if "ERROR" in l or "error" in l), r.stderr.strip()[:200])
    return r.returncode == 0, msg


def check(code, lang, mode="auto", near=None):
    """-> (ok, message). JS needs node on PATH, JSX needs esbuild (both skipped with ok=True and a note if absent).
    `near`: a path inside the code's project, where node_modules/.bin/esbuild is looked for."""
    if mode == "none" or lang in ("text", "bash", "html"):
        return True, "not checked"
    if lang == "jsx":
        esb = find_esbuild(near)
        if not esb:
            return True, "esbuild not found: JSX not checked"
        modes = [mode] if mode != "auto" else ["module", "statements", "expression"]
        errs = []
        for m in modes:
            ok, msg = _esbuild_check(esb, JSX_WRAPS[m].format(code=code))
            if ok:
                return True, "jsx ok (%s)" % m
            errs.append("%s: %s" % (m, msg))
        return False, "JSX syntax error — " + " | ".join(errs[:2])
    if lang == "json":
        try:
            json.loads(code); return True, "json ok"
        except ValueError as e:
            return False, "JSON: %s" % e
    if lang == "http":
        lines = code.split("\n")
        if not re.match(r"^(GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS) (/|https?://)\S*( HTTP/\d(\.\d)?)?$", lines[0].strip()):
            return False, "HTTP: first line must be 'METHOD /path' (got %r)" % lines[0]
        if "" in [l.strip() for l in lines]:
            body = "\n".join(lines[[l.strip() for l in lines].index("") + 1:]).strip()
            body = "\n".join(l for l in body.split("\n") if not l.strip().startswith("//")).strip()
            if body:
                try:
                    json.loads(body)
                except ValueError as e:
                    return False, "HTTP body is not valid JSON: %s" % e
        return True, "http ok"
    if lang == "sql":
        return _check_sql(code)
    if lang == "js":
        node = shutil.which("node")
        if not node:
            return True, "node not found: JS not checked"
        modes = [mode] if mode != "auto" else ["module", "statements", "class-body", "expression"]
        errs = []
        for m in modes:
            ok, msg = _node_check(node, JS_WRAPS[m].format(code=code))
            if ok:
                return True, "js ok (%s)" % m
            errs.append("%s: %s" % (m, msg))
        return False, "JS syntax error — " + " | ".join(errs[:1] if mode != "auto" else errs[:2])
    return True, "not checked"


def _node_check(node, src):
    fd, p = tempfile.mkstemp(suffix=".js")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(src)
    try:
        r = subprocess.run([node, "--check", p], capture_output=True, text=True, timeout=20)
        msg = next((l for l in r.stderr.splitlines() if "Error" in l), r.stderr.strip()[:200])
        return r.returncode == 0, msg
    finally:
        os.unlink(p)


def _check_sql(code):
    # balanced quotes and parentheses, every statement starts with a known verb
    s = re.sub(r"'(?:''|[^'])*'", "''", code)
    if s.count("'") % 2:
        return False, "SQL: unbalanced quote"
    depth = 0
    for ch in s:
        depth += ch == "("; depth -= ch == ")"
        if depth < 0:
            return False, "SQL: ')' before '('"
    if depth:
        return False, "SQL: unbalanced parentheses"
    for st in [x.strip() for x in s.split(";") if x.strip()]:
        if not re.match(r"(?is)^(select|insert|update|delete|create|drop|alter|with)\b", st):
            return False, "SQL: statement starts with %r" % st[:20]
    return True, "sql ok (structure)"


# ---------------------------------------------------------------------------------------------
# HTML exhibit
# ---------------------------------------------------------------------------------------------
THEME = {"kw": "#ff7ab2", "str": "#a5e07a", "num": "#f5c26b", "com": "#7f8ea3", "fn": "#6cc6ff", "prop": "#9fd8ff",
         "cls": "#ffcf6b", "var": "#e8edf5", "op": "#ff9e64", "pun": "#aab4c3", "ph": "#ffd34d", "sqlp": "#c9f0a8",
         "plain": "#e8edf5", "key": "#9fd8ff", "tag": "#7ee0c8", "attr": "#c3a6ff", "jsxt": "#f1f4f9"}


def _esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def line_html(toks, explain_spans):
    """toks: [(kind, text)] of one line; explain_spans: [(start, end, idx)] char ranges -> wrapped in .xp."""
    chars = []
    for k, t in toks:
        chars += [(k, ch) for ch in t]
    xp = [None] * len(chars)
    for a, b, i in explain_spans:
        for j in range(a, min(b, len(chars))):
            xp[j] = i
    out, j = [], 0
    while j < len(chars):
        cur = xp[j]; k0 = j
        while j < len(chars) and xp[j] == cur:
            j += 1
        seg, inner, m = chars[k0:j], [], 0
        while m < len(seg):
            kind = seg[m][0]; n = m
            while n < len(seg) and seg[n][0] == kind:
                n += 1
            txt = _esc("".join(c for _, c in seg[m:n]))
            inner.append(txt if kind == "plain" else '<span class="t-%s">%s</span>' % (kind, txt))
            m = n
        inner = "".join(inner)
        out.append(inner if cur is None else '<span class="xp" tabindex="0" data-xi="%d">%s</span>' % (cur, inner))
    return "".join(out)


def _span(lines):
    if not lines:
        return ""
    return "%d" % lines[0] if lines[0] == lines[-1] else "%d–%d" % (lines[0], lines[-1])


def html(data, base_dir, step_base=0, static=False, rtl=False):
    """-> (html, steps) where steps = [{"step": n, "show": [...]}] for the slide's reveal wiring."""
    code, lang, title, first = load(data, base_dir)
    lines = highlight(code, lang)
    raw = code.split("\n")
    explain = list((data.get("explain") or {}).items())
    marks = {}
    for kind in ("add", "del", "warn"):
        for n in parse_ranges((data.get("mark") or {}).get(kind)):
            marks[n] = kind
    rel = lambda spec: sorted(n for n in parse_ranges(spec))   # numbers as shown (file line numbers)
    rows = []
    for i, toks in enumerate(lines):
        n = first + i
        text = raw[i] if i < len(raw) else ""
        spans = []
        for xi, (needle, _) in enumerate(explain):
            for m in re.finditer(re.escape(needle), text):
                spans.append((m.start(), m.end(), xi))
        cls = "ln" + (" m-" + marks[n] if n in marks else "")
        rows.append('<span class="%s" data-l="%d"><i aria-hidden="true">%d</i><span class="lc">%s</span></span>'
                    % (cls, n, n, line_html(toks, spans) or " "))
    csteps, out_steps = [], []
    for k, st in enumerate(data.get("steps") or []):
        s = step_base + k + 1
        csteps.append({"s": s, "l": rel(st.get("lines")), "n": st.get("note", "")})
        out_steps.append({"step": s, "show": list(st.get("show") or [])})
    note_html, note_cls = "", ""
    if static and csteps:   # print / PDF: every step's note, with its lines, under the code
        note_html = '<div class="cx-all">' + "".join('<p><b>%s</b>%s</p>' % (_esc(_span(c["l"])), _esc(c["n"])) for c in csteps if c["n"]) + "</div>"
        note_cls = " on"
        csteps = []
    tips = "".join('<span class="cx-x" data-xi="%d" hidden>%s</span>' % (i, _esc(v)) for i, (_, v) in enumerate(explain))
    attrs = ' data-lang="%s"' % lang
    if len(lines) > 11:   # long snippets shrink so the slide keeps room for the step note under the code
        attrs += ' style="--cxs:%.2f"' % max(0.66, 11.0 / len(lines))
    if csteps:
        attrs += " data-csteps='%s'" % _esc(json.dumps(csteps, ensure_ascii=False)).replace("'", "&#39;")
    if data.get("focus"):
        attrs += ' data-focus="%s"' % ",".join(str(n) for n in rel(data["focus"]))
    tdir = "rtl" if rtl else "auto"   # notes and tips are prose in the deck's language; only the code is LTR
    bar = ('<div class="cx-bar"><span class="cx-dots" aria-hidden="true"><b></b><b></b><b></b></span>'
           '<span class="cx-t">%s</span><span class="cx-lang">%s</span>'
           '<button type="button" class="cx-copy" aria-label="copy code">⧉</button></div>' % (_esc(title), lang.upper()))
    return ('<div class="cx"%s dir="ltr">%s<pre class="cx-pre"><code>%s</code></pre>'
            '<div class="cx-note%s" aria-live="polite" dir="%s">%s</div><div class="cx-tip" role="tooltip" dir="%s"></div>%s</div>'
            % (attrs, bar, "".join(rows), note_cls, tdir, note_html, tdir, tips)), ([] if static else out_steps)


CSS = r'''
.cx{position:relative;background:#0f1522;border-radius:calc(var(--r) + 4px);box-shadow:0 18px 50px rgba(8,12,24,.28);overflow:visible;direction:ltr;unicode-bidi:isolate;text-align:left;
  display:flex;flex-direction:column;max-height:100%;font-family:var(--mono)}
.cx-bar{display:flex;align-items:center;gap:16px;padding:12px 18px;border-bottom:1px solid #1f2a3c;color:#8b98ad;font:600 18px var(--mono)}
.cx-dots{display:flex;gap:7px}.cx-dots b{width:12px;height:12px;border-radius:50%;background:#33405a}.cx-dots b:first-child{background:#ff6b6b}.cx-dots b:nth-child(2){background:#ffc65c}.cx-dots b:nth-child(3){background:#5fd38d}
.cx-t{flex:1;color:#c9d4e5}.cx-lang{font-size:14px;letter-spacing:.12em;color:#6e7c93}
.cx-copy{background:none;border:1px solid #33405a;color:#aab6c9;border-radius:8px;font-size:18px;padding:2px 10px;cursor:pointer}.cx-copy:hover,.cx-copy:focus-visible{color:#fff;border-color:#6cc6ff}
.cx-copy.ok{color:#5fd38d;border-color:#5fd38d}
.cx-pre{margin:0;padding:16px 0;overflow:auto;font-size:calc(25px * var(--cxs,1));line-height:1.55;color:#e8edf5;white-space:pre;tab-size:2}
.cx-pre code{display:block;min-width:max-content;font:inherit}
.cx .ln{display:block;padding:0 28px 0 0;transition:opacity .35s var(--ease),background .35s var(--ease);border-left:4px solid transparent}
.cx .ln i{display:inline-block;width:3.2em;padding-right:1.1em;text-align:right;color:#4d5a70;font-style:normal;user-select:none}
.cx.foc .ln{opacity:.28}.cx.foc .ln.hl{opacity:1;background:rgba(108,198,255,.10);border-left-color:#6cc6ff}
.cx .ln.m-add{background:rgba(95,211,141,.12);border-left-color:#5fd38d}.cx .ln.m-add i::before{content:"+";color:#5fd38d;margin-right:.4em}
.cx .ln.m-del{background:rgba(255,107,107,.12);border-left-color:#ff6b6b}.cx .ln.m-del .lc{text-decoration:line-through;text-decoration-color:rgba(255,107,107,.7)}.cx .ln.m-del i::before{content:"−";color:#ff6b6b;margin-right:.4em}
.cx .ln.m-warn{background:rgba(255,198,92,.13);border-left-color:#ffc65c}.cx .ln.m-warn i::before{content:"!";color:#ffc65c;margin-right:.4em}
''' + "".join(".cx .t-%s{color:%s}" % (k, v) for k, v in THEME.items()) + r'''
.cx .t-kw{font-weight:600}.cx .t-com{font-style:italic}.cx .t-ph{font-weight:800;background:rgba(255,211,77,.16);border-radius:4px}
.cx .xp{border-bottom:2px dashed #ffc65c;cursor:help;border-radius:3px;outline:none}.cx .xp:hover,.cx .xp:focus,.cx .xp.on{background:rgba(255,198,92,.22)}
.cx-note{min-height:0;max-height:0;overflow:hidden;transition:max-height .4s var(--ease),padding .4s var(--ease);background:#16213a;color:#e9f1ff;font:500 calc(25px * var(--bs,1)) var(--body);
  border-top:1px solid #23314d;border-radius:0 0 calc(var(--r) + 4px) calc(var(--r) + 4px);padding:0 26px;text-align:start}
.cx-note.on{max-height:220px;padding:16px 26px}
.cx-all{columns:2;column-gap:36px;font-size:.72em;line-height:1.35}.cx-all p{margin:0 0 6px;break-inside:avoid}.cx-all b{font-family:var(--mono);color:#6cc6ff;margin-inline-end:.6em;unicode-bidi:isolate;direction:ltr;display:inline-block}
body.pdf .cx-note.on{max-height:none}
.cx-note b{color:#6cc6ff}
.cx-tip{position:absolute;z-index:5;display:none;max-width:560px;background:#fff8e6;color:#2a2205;border:2px solid #ffc65c;border-radius:12px;padding:12px 16px;
  font:500 22px/1.45 var(--body);box-shadow:0 12px 30px rgba(0,0,0,.25);white-space:normal}
.cx-tip.on{display:block}
.cx-note[dir=rtl],.cx-tip[dir=rtl]{direction:rtl;unicode-bidi:isolate;text-align:right}
.bd .cx,.fx .cx,.sp-vis .cx{max-height:calc(1080px - 330px)}
@media print{.cx.foc .ln{opacity:1}.cx-note{max-height:none}}
'''

RUNTIME = r'''
/* ---------- code exhibits: focus steps, notes, explain tips, copy ---------- */
function codeStep(sl, s) {
  sl.querySelectorAll('.cx').forEach(cx => {
    let cs = []; try { cs = JSON.parse(cx.dataset.csteps || '[]'); } catch (e) { }
    let cur = null; cs.forEach(c => { if (c.s <= s) cur = c; });
    const fx = cur ? cur.l : (cx.dataset.focus ? cx.dataset.focus.split(',').map(Number) : []);
    cx.classList.toggle('foc', fx.length > 0);
    cx.querySelectorAll('.ln').forEach(l => l.classList.toggle('hl', fx.includes(+l.dataset.l)));
    const n = cx.querySelector('.cx-note'); n.textContent = cur ? cur.n : ''; n.classList.toggle('on', !!(cur && cur.n));
    const first = cx.querySelector('.ln.hl'); const pre = cx.querySelector('.cx-pre');
    if (first && pre.scrollHeight > pre.clientHeight + 4) pre.scrollTo({ top: Math.max(0, first.offsetTop - pre.clientHeight / 3), behavior: RM ? 'auto' : 'smooth' });
  });
}
function cxTip(x, on) {
  const cx = x.closest('.cx'), tip = cx.querySelector('.cx-tip');
  cx.querySelectorAll('.xp.on').forEach(e => e.classList.remove('on'));
  if (!on) { tip.classList.remove('on'); return; }
  const src = cx.querySelector('.cx-x[data-xi="' + x.dataset.xi + '"]'); tip.textContent = src ? src.textContent : '';
  x.classList.add('on'); tip.classList.add('on');
  const r = x.getBoundingClientRect(), c = cx.getBoundingClientRect(), k = c.width / cx.offsetWidth || 1;
  let left = (r.left - c.left) / k, top = (r.bottom - c.top) / k + 10;
  left = Math.max(8, Math.min(left, cx.offsetWidth - tip.offsetWidth - 8));
  if (top + tip.offsetHeight > cx.offsetHeight + 120) top = (r.top - c.top) / k - tip.offsetHeight - 10;
  tip.style.left = left + 'px'; tip.style.top = top + 'px';
}
document.addEventListener('mouseover', e => { const x = e.target.closest && e.target.closest('.cx .xp'); if (x) cxTip(x, true); });
document.addEventListener('mouseout', e => { const x = e.target.closest && e.target.closest('.cx .xp'); if (x && !x.contains(e.relatedTarget)) cxTip(x, false); });
document.addEventListener('focusin', e => { const x = e.target.closest && e.target.closest('.cx .xp'); if (x) cxTip(x, true); });
document.addEventListener('focusout', e => { const x = e.target.closest && e.target.closest('.cx .xp'); if (x) cxTip(x, false); });
document.addEventListener('click', e => {
  const b = e.target.closest && e.target.closest('.cx-copy'); if (!b) return;
  const txt = [...b.closest('.cx').querySelectorAll('.ln .lc')].map(l => l.textContent).join('\n');
  const done = () => { b.classList.add('ok'); b.textContent = '✓'; setTimeout(() => { b.classList.remove('ok'); b.textContent = '⧉'; }, 1400); };
  if (navigator.clipboard) navigator.clipboard.writeText(txt).then(done, done); else done();
});
'''
