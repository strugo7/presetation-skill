# The Blueprint — the one contract every agent and builder shares

`blueprint.json` is the single source of truth for a deck. It is **format-agnostic**:
the same blueprint renders to HTML, PPTX, PDF, Keynote or Google Slides. Agents fill in
different parts of it; builders only ever read it. If a field is missing, builders fall back
to a sane default — the blueprint is always renderable, even half-filled.

**Who writes what**

| Field group | Owner |
|---|---|
| `meta` (incl. `audience.profile`, `deliveryMode`, `tone`, `accessibility`), `narrative`, `sections`, `sources[]`, each slide's `role` / `section` / `intent` / `links` / `exhibit` (type, data, ref, `bigNumber`) / `engagement` (type, options, `correctOptionId`, `answerPlacement`) / `citations` / draft `speakerNotes` | **presentation-engineer** |
| `design` (system, palette, fonts, motif, `tokens`, `variant`), each slide's `layout` / `background` / `dark`, visual `assets[]` (path, provider, licence, credit, fallbackPath) | **deck-designer** |
| each slide's `animation` (transition, reveals, build, background motion, canvas `place`), deck `navigation` | **deck-animator** |
| final wording of `actionTitle` / `kicker` / `bullets` / `speakerNotes` / `exhibit.caption`, `engagement.prompt` / `feedback` / `presenterCue`, `assets[].alt`, `meta.title` / `subtitle` | **deck-writer** |

Every agent **reads the whole blueprint and writes back only its fields.** Never drop another
agent's fields. When stages run in parallel, the orchestrator combines them with
`blueprint_lib.merge(base, {"designer": bp_d, "writer": bp_w})`, which applies only each stage's own
fields. Validate at every hand-off:

```bash
python shared/validate_blueprint.py blueprint.json [assets_dir]   # schema + cross-references
```
It checks: every `citations[].sourceId` resolves to one `sources[]` entry; every image `exhibit.ref`,
`background.assetRef`, `engagement.assetRef` resolves to `assets[]`; `sections[].slideIds` and
`slide.section` agree; `correctOptionId` is one of the options; chart series match their categories;
`navigation` ids exist; `links[].to` and `animation.place.parent` are slides (no parent cycles); URLs are http(s). Warnings flag missing units/credits and overlong text.

---

## Top-level shape

```jsonc
{
  "meta": {
    "title": "string",            // the deck's claim or question, not a topic label
    "subtitle": "string",
    "authors": ["string"],
    "event": "string",            // course / conference / meeting
    "date": "YYYY-MM-DD",
    "language": "he" | "en" | "...",
    "rtl": true,                  // right-to-left layout
    "aspect": "16:9" | "4:3",
    "durationMinutes": 20,
    "audience": { "who": "string", "expertise": "expert|informed|lay", "goal": "decide|learn|buy-in|inspire",
                  // optional, free text (older blueprints without these keep working; profile defaults to who)
                  "profile": "string", "priorKnowledge": "string", "motivation": "string", "convincingEvidence": "string" },
    "deliveryMode": "live-talk|pitch|demo|workshop|exec-briefing|research|self-read",   // optional
    "tone": "string",                                                                   // optional, free text
    "accessibility": { "reducedMotion": false, "highContrast": false, "minFontPt": 20 }, // optional
    "autoSources": true,          // append generated "Sources & credits" slides (default true)
    "sourcesPerSlide": 7          // split long source lists across slides
  },

  "narrative": {
    "scaffold": "workshop|pitch|case|keynote|report|close|SCR|funnel|answer-first|sparkline|monroe",
    "throughline": "one sentence the whole deck proves",
    "ask": "the single action/belief the audience should leave with",
    "objectives": {               // optional: Know · Feel · Do (skills/presentation-engineer/references/know-feel-do.md)
      "know": ["≤3 things they must understand"],
      "feel": { "from": "how they arrive", "to": "how they should leave" },
      "do":   { "action": "observable action", "when": "trigger / deadline", "firstStep": "doable within 24h" }
    }
  },

  "design": {
    "theme": "soft-editorial",   // optional: a shipped or user theme (shared/themes); explicit fields below win
    "system": "signal|cobalt-grid|swiss|editorial|mono|custom",   // see deck-designer
    "palette": { "bg":"FFFFFF","bgAlt":"F6F7F9","ink":"1A2230","mute":"5B6472",
                 "accent":"2C5F7C","accent2":"B4722E","hair":"E2E5EA","dark":"1C2A3A" },
    "fonts":   { "display":"Assistant","body":"Assistant","mono":"JetBrains Mono" },
    "motif":   "faint graph grid + big section numbers",
    "gridBackground": true,
    "variant": "free text: how this deck departs from its preset",       // optional
    "tokens":  { "titleScale": 1.1, "motif": "rule" }                     // optional per-deck overrides
  },

  "sources": [                    // optional: everything the deck's claims rest on
    { "id": "rfc8446", "title": "RFC 8446 …", "shortTitle": "RFC 8446",
      "kind": "text|markdown|pdf|docx|pptx|sheet|csv|image|web|transcript|dataset|other",
      "url": "https://…",  "file": { "name": "latency.csv", "path": "sources/latency.csv" },
      "creator": "IETF", "publishedAt": "2018-08", "accessedAt": "2026-11-16",
      "license": "…", "licenseUrl": "https://…", "notes": "" }
  ],

  "sections": [
    { "id": "s_intro", "title": "פתיח", "slideIds": ["cover","stakes","method"],
      "summary": "one line under the agenda tile",   // optional
      "hub": true }                                  // false: no tile on the agenda/hub slide
  ],

  "slides": [ /* see below */ ],

  "navigation": { "mode": "linear|zoom|canvas", "hubSlideId": "map", "zoomTargets": ["vnc_open","smb_open"],
                  "canvas": { "layout": "auto|manual", "depth": false, "spacing": 0.35 },   // canvas mode only
                  "startSlideId": "cover" },

  "assets": [ { "id":"scan1", "path":"assets/scan.png", "kind":"screenshot", "credit":"",
                // optional provenance (designer fills these when sourcing an image)
                "provider":"unsplash|pexels|wikimedia|openverse|smithsonian|nasa|user|original|…",
                "sourceUrl":"https://…", "creator":"…", "license":"…", "licenseUrl":"https://…",
                "alt":"what the image shows, for screen readers", "fallbackPath":"assets/scan.png",
                "usedIn":["slide ids"] } ]
}
```

## A slide

```jsonc
{
  "id": "vnc_identify",
  "section": "s_vnc",
  "role": "cover|stakes|agenda|divider|concept|evidence|process|comparison|quote|close|references|appendix",
  "dark": false,                         // dark background slide (dividers, cover, close, stakes)
  "layout": "statement|split|full-exhibit|big-number",   // optional composition; absent = by role (below)
  "intent": { "type": "know|feel|do",    // optional: the slide's main job on the arc (engineer)
              "energy": 3,               // target audience energy 1 (calm) .. 5 (peak)
              "device": "story",         // feel: story|human|surprise|contrast|stakes|vision|silence|humor
                                         // do: first-step|commitment|checklist|demo-to-try|choice|deadline
              "serves": ["know:0"] },    // which objectives it advances: know:N | feel | do

  "kicker": "VNC · זיהוי",               // small eyebrow label
  "actionTitle": "פורט 5900 פתוח, פרוטוקול 3.3",   // a full sentence stating the takeaway (NOT a topic label)
  "bullets": [                            // max 3; each is { text, lead?, mono?, warm? }
    { "text": "nmap נתן את הגרסה המדויקת", "lead": "הגרסה היא החוט" }
  ],

  "exhibit": {                            // at most ONE per slide
    "type": "screenshot|image|chart|diagram|table|code|playground|react",
    "ref": "scan1",                       // assets[].id, or inline data for chart/table
    "caption": "nmap -p 5900 · VNC protocol 3.3",
    "annotate": "highlight the 'protocol 3.3' line",   // where to draw the eye
    "side": "left",                       // figure side; text goes opposite
    "alt": "text alternative",            // optional; else assets[].alt
    "assetRefs": ["iconA"],               // optional: assets embedded inside a diagram (credit still tracked)
    "device": "laptop|phone|tablet|browser|none",   // optional: generic device frame around the screenshot (designer)
    "devices": [ { "device": "phone", "ref": "ios", "label": "iOS" },
                 { "device": "phone", "ref": "android", "label": "Android" } ],   // optional: ≤ 3 screens, each framed
    "arrangement": "row|overlap",         // devices side by side, or the 2nd over the 1st's front start corner
    "loupe": { "x": 0.6, "y": 0.1, "w": 0.2, "h": 0.15 },   // optional: round magnifier over a region (fractions)
    "url": "app.example.com",             // optional: text in a browser frame's address bar (display only)
    "bigNumber": { "value": "−46.5%", "unit": "", "context": "what, where, when" }   // for layout big-number
  },

  "citations": [                          // optional: which sources back this slide
    { "sourceId": "rfc8446", "locator": "§2, Figure 1 | p.4 | slide 7 | Sheet1!A1:C9 | 12:40",
      "claim": "optional: the specific claim", "kind": "fact|derived|disputed" }
  ],

  "background": { "kind": "grid|solid|navy|photo", "photo": "assets/door.jpg", "assetRef": "door", "scrim": true },

  "engagement": { "type": "none|question|poll|activity|demo|quiz", "prompt": "",
                  "options": [ { "id": "a", "text": "…" } ],     // optional
                  "correctOptionId": "a",                         // quiz with a right answer
                  "feedback": { "a": "why a is right", "b": "why not b", "correct": "…", "incorrect": "…" },
                  "presenterCue": "what the presenter does here", // appended to speaker notes
                  "answerPlacement": "next-slide|appendix|inline", // static formats (PPTX/PDF)
                  "url": "https://… (demo)", "assetRef": "screenshot id (demo)" },

  "links": [                              // engineer: non-linear jumps from this slide (keys 1-9)
    { "to": "detail_id", "label": "Why this one?", "kind": "branch|detail|back",
      "region": { "x": 0.05, "y": 0.3, "w": 0.4, "h": 0.45 } }   // optional hotspot, fractions of the slide as seen
  ],

  "animation": {
    "transition": "none|fade|morph|push|zoom",     // how you ARRIVE here; zoom/unset = camera flight (HTML)
    "reveals": [ { "step": 1, "show": ["bullet:0"], "note": "presenter cue for this click" },
                 { "step": 2, "show": ["exhibit"], "zoom": { "x": 0.5, "y": 0, "w": 0.25, "h": 1 } } ],
    "build": "none|steps",                         // diagram nodes / events / messages one per click
    "background": "none|kenburns",                 // slow drift on a photo background (HTML only)
    "place": { "x": 2, "y": -1, "scale": 1, "rotate": 0,          // canvas mode: where the slide sits
               "parent": "slide_id", "tiltX": 0, "tiltY": 0, "z": 0 },
    "notes": "morph the kicker+title from the divider; stagger bullets"
  },

  "speakerNotes": "what the presenter actually says, 2-4 natural sentences"
}
```

### Reveal tokens (used by `animation.reveals[].show`)
`bullet:N` · `exhibit` · `title` · `kicker` · `block:ID` (any element given an id).

**Motion fields, and what each builder does with them**
| Field | HTML | PPTX | PDF / reduced motion |
|---|---|---|---|
| `transition` | `zoom`/unset: camera flight · `fade` · `push` (mirrored in RTL) · `morph`: title, kicker, big number, diagram nodes and bullets with the same text, images with the same source fly to their new place; the rest cross-fades · `none` | `morph` → Morph (fade fallback) · `fade` · `push` (dir by RTL) · zoom-mode decks get Morph | static |
| `reveals[].show` | one click per step | one click per step, fade entrance; bullets by paragraph | everything shown |
| `reveals[].zoom` `{x,y,w,h}` | the camera zooms into that part of the exhibit on that step, back out on the next | not mapped (use a cropped slide) | full exhibit |
| `reveals[].note` | shown in the presenter window (P) and the notes panel for that click | — (put it in `speakerNotes`) | — |
| `build:"steps"` | each chain node / timeline event / sequence message is a click, after the reveals that show something (a zoom/note-only step may sit on a build step) | the diagram appears at once | all shown |
| `bullets[].strike` | the belief appears, the next click strikes it | struck text | struck |
| `background:"kenburns"` | slow drift | still | still |
| `links` | hotspot or numbered buttons; 1-9 follow; `U`/`back` returns to the exact slide and step | hyperlinks; `back` = last slide viewed | buttons printed as text |
| `place` + `navigation.mode:"canvas"` | Prezi-style space: slides placed (auto ring around the opening or manual), the camera flies, rotates and zooms; `parent` nests a detail inside a slide; `depth` allows 3D tilt | Sections + linked agenda tiles, fade between slides | flat pages in reading order |

Legacy: a string `zoom` (e.g. `"annotate"`) is accepted and ignored.

### Chart and diagram data (`exhibit.data`)
```jsonc
// chart — one spec, rendered identically by HTML (SVG) and PPTX (native, editable chart)
{ "kind": "column|bar|line|scatter", "categories": ["W1","W2"],
  "series": [ { "name": "TLS 1.3", "values": [121.4, 104.2] } ],     // scatter: "points": [[x,y,"label?"], …]
  "unit": "ms", "decimals": 1, "yLabel": "milliseconds", "xLabel": "", "title": "",
  "highlight": 1,          // index or category name: the one bar/point to draw the eye to
  "yMin": null }           // line only; bars/columns always start at zero
// any other kind (pie, area, …) renders as a table so no format shows a wrong chart
// diagram
{ "kind": "chain", "steps": ["A","B","C"] }
{ "kind": "timeline", "events": [ { "when": "2017", "label": "…" } ] }
{ "kind": "sequence", "actors": ["Client","Server"],
  "messages": [ { "from": "Client", "to": "Server", "label": "ClientHello", "emphasis": false } ] }
// diagram library (shared/diagrams.py): one layout -> SVG in HTML, native editable shapes in PPTX.
// items are strings or {title, text, value}; "highlight": index to emphasise (accent2)
{ "kind": "steps", "style": "cards|chevrons|stairs|path|numbered|arrows|circles", "items": [...] }
{ "kind": "chain", "style": "chevrons", "steps": [...] }      // chain + a style = steps; chain alone = classic
{ "kind": "cycle", "center": "…", "items": [...] }            // loop with arrows
{ "kind": "hub", "center": "…", "items": [...] }              // centre + spokes
{ "kind": "pyramid", "items": [...] }                         // top = first item
{ "kind": "funnel", "items": [ { "value": "100", "title": "…", "text": "…" } ] }
{ "kind": "matrix", "x": {"label","low","high"}, "y": {...}, "items": [TL, TR, BL, BR] }
{ "kind": "venn", "items": [2-3 sets], "center": "overlap label" }
{ "kind": "layers", "items": [...] }                          // stack, top = first
{ "kind": "stats", "items": [ { "value": "-40%", "title": "…", "text": "…" } ] }
{ "kind": "compare", "left": {"title","items":[],"tone":"bad"}, "right": {...,"tone":"good"}, "vs": "מול" }
{ "kind": "iceberg", "above": [...], "below": [...], "aboveLabel": "…", "belowLabel": "…" }
// with animation.build:"steps" every item is one click (the first arrives with the diagram), same count in HTML and PPTX
```

### Code, live API and live React exhibits (`exhibit.type` "code" / "playground" / "react")
Code on a slide is **loaded from a real project file**, never retyped, so it can't drift from code that
runs and is tested. The validator checks that every snippet parses (JS with `node --check`, wrapping a
fragment as module / statements / class body / expression; JSX with the project's esbuild; SQL structure;
JSON; HTTP request + JSON body)
and that steps and explain tokens point inside the shown lines: a broken or RTL-flipped snippet is a
build **error**.
```jsonc
// code (shared/codeblock.py): data as an object; a plain string still renders as before
{ "src": "code/controllers/products.js", "lines": "40-53",   // or "code": "...", "lang": "js|jsx|sql|json|http|bash|html|text"
  "check": "auto",                 // module | statements | class-body | expression | none
  "title": "controllers/products.js",
  "steps": [ { "lines": "41", "note": "…", "show": ["bullet:0"] } ],   // one click each: focus + note (after the slide's reveals)
  "explain": { "req.params.id": "…" },                                   // dashed tokens with a tooltip (hover / focus)
  "mark": { "add": "5", "del": "2", "warn": "9" },                       // diff / danger markers
  "focus": "6-7" }                                                       // static focus, no clicks
// playground (shared/playground.py + playground.js): the project's own files run in the page
{ "project": "code", "entry": "app.js", "table": "products",
  "db": { "module": "util/database.js", "schema": "schema.sql", "seed": "seed.sql" },
  "hint": "…",
  "presets":  [ { "label": "…", "method": "PUT", "path": "/api/products/5", "body": {…}, "note": "…" } ],
  "variants": [ { "id": "unsafe", "label": "…", "files": { "models/product.js": "variants/product-unsafe.js" }, "danger": true, "note": "…" } ] }
// react: a component from a real React project runs in a browser frame on the slide
{ "bundle": "code/bundles/lecture8.js",   // IIFE built from the project (esbuild); defines window.ReactDeck.mount(el)
  "mount": "l8-3",                         // which component: <div data-rx-mount="l8-3">
  "url": "http://localhost:5173/", "hint": "…", "height": 520 }   // ↻ remounts it (fresh state)
```
JSX: a `.jsx`/`.tsx` file or `"lang": "jsx"` is highlighted (tags, components, attributes, `{expressions}`)
and checked with esbuild (`$ESBUILD`, the nearest `node_modules/.bin`, or PATH; without it the snippet is
reported "not checked", never an error). React exhibits: the validator checks that the bundle exists and
exposes `mount`; the HTML embeds it once per deck. See `examples/react-lectures` for a project whose stages
are tested with `renderToStaticMarkup` and bundled for the deck.
HTML: code is always LTR (also in RTL decks), highlighted, with line numbers from the file, a copy button,
and one click per step; notes and tips stay in the deck's direction. The playground runs the real files
with a small Express 4 shim and an in-memory SQL database (AlaSQL, vendored, embedded only when used)
behind mysql2's `db.execute` contract (`[rows, fields]` / `{insertId, affectedRows}`, DECIMAL as a string),
and shows the trace route → controller → model call → SQL + params → status, plus the table after each
request. `tests/playground_parity.js` proves it answers exactly like the real server (also against MySQL).
PPTX / PDF: highlighted native text (step notes go to the speaker notes); the playground becomes a table
of its presets with the real responses, computed at build time by the same engine; a react exhibit becomes
a placeholder naming the demo (open the HTML deck to run it).

### Layouts (`slide.layout`, optional; implemented in HTML and PPTX)
- `statement` — one sentence carries the slide (light or dark); bullets become supporting lines.
- `split` — half the slide is the exhibit (a photo bleeds and crops; screenshots/charts sit whole on
  a tinted panel); the other half holds kicker, title, bullets, engagement. `exhibit.side` picks the half.
- `full-exhibit` — small header, the exhibit takes the full width; bullets collapse to one line under it.
- `big-number` — `exhibit.bigNumber` huge, its context line, then the title as the claim.

### Design-system tokens (`design.system`)
`blueprint_lib.SYSTEM_TOKENS` turns a system into composition, not only colour: title scale and
weight, cover alignment, background motif (`grid` · `none` · `rule` running head · `numbers`
section numerals), exhibit frame (`card` · `hairline` · `bleed`), margins, kicker style. Presets:
`signal`, `cobalt-grid`, `swiss`, `editorial`, `mono` (+ `custom`). Directions layered on them:
`editorial-report`, `product-demo`, `executive-data-briefing`, `classroom-workshop`, `keynote`,
`technical-case` (see deck-designer/references/design-systems.md). `design.tokens` overrides any token.

### Themes (`design.theme`)
A theme is a named look in one id: an 8-key palette, a display/body/mono trio with Hebrew
counterparts (`fontsHe`, used when `meta.language` is `he`), a background kind and composition
tokens. 34 shipped themes (`shared/themes/catalog.json`, adapted from the MIT Bold Template Pack, see
`shared/themes/NOTICE.md`) — e.g. `soft-editorial`, `editorial-forest`, `vellum`, `neo-grid-bold`,
`pink-script`, `peoples-platform`, `sakura-chroma`. User themes are single JSON files of the same
shape in `<deck>/themes/`, `~/.presentation-studio/themes/` or `$PRESENTATION_THEMES`; make one with
`shared/themes/theme_tool.py new`. The theme fills `design.system` (`custom` base), `palette`,
`fonts`, `background` and `tokens`; every field written explicitly in `design` wins over it, so
`{"theme": "vellum", "palette": {"accent": "3A7878"}}` is vellum with a teal accent. A theme carries
palette, type, background and tokens — not a template's illustrations or bespoke layouts.

### Fonts (`design.fontPairing`, `design.fonts`)
A library of 64 open-licence families (OFL, `shared/fonts/catalog.json`, files in `shared/fonts/lib/`,
Hebrew + Latin subsets). `design.fontPairing` picks a pairing (`clear`, `modern`, `friendly`, `playful`,
`handmade`, `poster`, `condensed`, `magazine`, `editorial`, `academic`, `elegant`, `technical`,
`geometric`, `institutional`, `grotesk`, `serif-latin`, `quirky`); `design.fonts.display/body/mono`
(catalog id or family name) override it. With neither, each system has a default pairing. HTML embeds
the files (offline); PPTX names the fonts, so install them (or embed in PowerPoint) on the presenting
machine. A Latin-only display face gets Assistant as Hebrew fallback automatically.

### Backgrounds (`design.background`, `slide.background`)
Kinds: `solid` `grid` `dots` `paper` `gradient` `mesh` `spotlight` `diagonal` `topo` `waves` `halftone`
`blueprint` `generative` (+ `photo` with `assetRef`). Order: `slide.background.kind` >
`design.background` (a kind, or `{light, dark, preset, intensity}`) > the system's default.
`generative` takes `preset`: `aurora` `particles` `flow` `waves` — animated on the active slide in HTML,
a still of the same look in PPTX/PDF and under reduced motion. `intensity` 0.2–2 (default 1).
Every kind is drawn from one recipe (`shared/backgrounds.py`): CSS/SVG in HTML, a PNG in PPTX.

### Generated slides
Builders add, without touching the blueprint: a **Sources & credits** section built from `sources[]`
and credited `assets[]` (numbered by first citation; duplicate credits merged with the slide numbers
that use them; split across slides), and — in PPTX/PDF, where live feedback is impossible — an
**answer slide** for each quiz per `answerPlacement` (`self-read` decks default to `inline`).
Hand-written `references` slides are kept as they are.

### Roles → default layout (builders map these)
- `cover` / `close` / `divider` / `stakes` / `quote` → dark, centered statement, optional photo.
- `agenda` → the navigation map (zoom hub when `navigation.mode=zoom`).
- `concept` → text-led, optional small figure.
- `evidence` → one exhibit on `side`, interpretation opposite (figure-left by default).
- `process` → numbered steps / chain.
- `comparison` → table or side-by-side.
- `references` / `appendix` → list; appendix clearly labeled.

---

## Hard rules builders and agents both honor
1. **One exhibit per slide.** Two exhibits → split into two slides.
2. **Action titles, not topic labels.** "Results" → "Treatment effect holds across all cohorts".
3. **≤ 3 bullets**, ≤ ~40 words of body text per content slide. Overflow → split.
4. **Body ≥ 20pt** (PPTX) / ≥ 28px at 1920 (HTML). If it doesn't fit, cut words — never shrink below the floor.
5. **Dark slides** for cover, dividers, stakes, close only; light for content ("sandwich").
6. **End on conclusions**, never on "Thank You" / blank. Cited material is listed: through `sources[]`
   + `citations[]` (preferred; builders generate the sources slides) or a hand-written `references` slide.
7. **Language + RTL** come from `meta`; every text run is tagged with the language so renderers pick a script-correct font.
8. **Facts are traceable.** A number, quote or result on a slide has a `citations[]` entry; a derived
   figure says `"kind": "derived"`; contested material says `"disputed"` and the copy says so.
9. **Same data, same picture.** HTML and PPTX read one chart spec (`blueprint_lib.chart_spec`), so
   values, units, categories and series names match across formats.
10. **Know · Feel · Do.** When `narrative.objectives` or any `intent` is present, the arc should open
   on feel, have no more than 4 know-only slides in a row, give each section a feel beat, and end on a
   `do`. `validate_blueprint.py` reports the checkable breaks (all but the opening) as `kfd:` warnings; `shared/arc_report.py` prints the
   arc and draws the energy curve. Designer, writer and animator read `intent` (know-feel-do.md §4).
