# presentation-studio

A reusable Claude Code plugin (also installable in OpenAI Codex) that turns source material into a finished presentation — **HTML, PPTX,
PDF, Keynote, or Google Slides** — through a small team of specialist agents that collaborate over one
shared `blueprint.json`.

It is opinionated about the thing that actually makes a deck good: **structure and pedagogy first**,
design and motion second. A Socratic skill (`grill-me`) makes sure the idea is sharp before a single
slide exists.

```
 topic / source material
        │
   grill-me ............ sharpen the one message, the audience, the ask,
                         and what they should Know · Feel · Do  → brief.json
        │
   presentation-engineer  pedagogy + narrative scaffold → ghost-deck of action titles
                          + Know/Feel/Do arc and energy curve → structure
        │
   deck-designer  ┐ (parallel)   deck-writer
   (visual system)│               (on-slide copy + speaker notes)
        └─────────┴──► deck-animator  (reveals, build-up, region zoom, transitions, hub / canvas)
                           │
                   builders ──► HTML · PPTX · PDF · Keynote · Google Slides
```

Everything flows through **one contract**, `shared/blueprint-spec.md` + `blueprint.schema.json`, so a
blueprint renders to every format and any stage can be re-run without redoing the others.

## Install (Claude Code)
![Install in three steps: add the marketplace, install the plugin, start a deck](docs/img/install.svg)

**For you, in every project on your computer (user scope).** Inside Claude Code type:
```
/plugin marketplace add strugo7/presetation-skill
```
```
/plugin install presentation-studio@presentation-studio
```
Choose **Install for you (user scope)**, then restart Claude Code or run `/reload-plugins`.
(The repository is `presetation-skill`; the marketplace and the plugin inside it are both named
`presentation-studio`, hence `presentation-studio@presentation-studio`.)

From a terminal instead:
```bash
claude plugin marketplace add strugo7/presetation-skill
```
```bash
claude plugin install presentation-studio@presentation-studio --scope user
```

![What you type in Claude Code](docs/img/terminal.svg)

- **Updates:** `/plugin marketplace update presentation-studio`, then update the plugin from `/plugin` →
  Installed (or turn on auto-update in `/plugin` → Marketplaces). Run `/reload-plugins` or start a new
  session afterwards.
- **Requirements:** HTML needs only `python3`. PPTX needs `python3 -m pip install python-pptx Pillow`;
  PDF also needs Chrome or Chromium.
- **Invoking:** commands and skills are namespaced: `/presentation-studio:new-deck`,
  `/presentation-studio:grill-me` (the bare `/new-deck` also works when nothing else uses the name).
- **Claude Code on the web (cloud sessions)** doesn't load plugins installed on your computer or in user
  settings. There, copy `skills/`, `agents/`, `commands/` and `shared/` into the repo you're working on, or
  have an organization Owner enable the plugin in managed settings.

## Install (OpenAI Codex)
The same repository is also a Codex plugin marketplace: Codex reads the `.claude-plugin/` manifests, so
nothing extra is needed. In a terminal, with the [Codex CLI](https://github.com/openai/codex) installed
(`npm i -g @openai/codex`):
```bash
codex plugin marketplace add strugo7/presetation-skill
```
```bash
codex plugin add presentation-studio@presentation-studio
```
Start a new Codex session afterwards. The Codex IDE extension reads the same `~/.codex` settings, so the
plugin is there too.

- **Use it:** ask in plain words ("build a Hebrew HTML deck from lecture9.pdf"), or name the skill with `$`:
  `$presentation-studio:presentation-studio build a 45-minute HTML lecture from lecture9.pdf`. All eleven skills
  load (`$presentation-studio:grill-me`, `$presentation-studio:build-html`, …). The Claude Code slash
  commands (`/new-deck`) are not used in Codex; the `presentation-studio` skill does the same job.
- **Agents:** Codex has no named plugin agents, so the conductor runs each stage (engineer, designer,
  writer, animator) itself from `agents/*.md`. The result is the same blueprint and the same deck.
- **Updates:** `codex plugin marketplace upgrade presentation-studio`, then
  `codex plugin add presentation-studio@presentation-studio` again.
- **Check:** `codex plugin list` shows `presentation-studio@presentation-studio  installed`.
- **Requirements** are the same as above: `python3` for HTML, `python-pptx Pillow` for PPTX, Chrome for PDF.

## How you work with it
![Ask, answer a few questions, approve the outline, get the deck, refine](docs/img/workflow.svg)

1. **Ask.** Open the folder that holds your material (PDF, notes, code, data) and describe the deck in one
   sentence: `/presentation-studio:new-deck 45-minute Hebrew lecture from lecture9.pdf, keep my code exactly`.
2. **Answer.** If the message, audience or goal is unclear, it asks a few short questions (grill-me).
3. **Approve.** For longer decks you see the outline (one action title per slide) before anything is built.
4. **Get the deck.** HTML (opens in any browser, works offline), PPTX or PDF, with sources and credits.
5. **Refine** in plain words: "make slide 6 a quiz", "cut it to 20 minutes", "try a darker look". Only the
   affected stage runs again.

What a finished deck looks like (`examples/react-lectures`):

| Map of the lesson: jump to any station | Code walkthrough: one click per step |
|---|---|
| ![Lesson map with five stations](docs/img/deck-map.jpg) | ![Code slide with highlighted line and explanation](docs/img/deck-code-step.jpg) |
| **Live demo: the lecturer's React code runs on the slide** | **Quiz with answer reveal** |
| ![Browser frame running a React counter](docs/img/deck-live-react.jpg) | ![Quiz slide](docs/img/deck-quiz.jpg) |

In the browser: arrows / space to move, `M` back to the map, `O` overview of all slides, `P` presenter
window with speaker notes.

### התחלה מהירה (עברית)
<div dir="rtl">

1. **התקנה** (פעם אחת במחשב): בתוך Claude Code מקלידים `/plugin marketplace add strugo7/presetation-skill`
   ואחר כך `/plugin install presentation-studio@presentation-studio`, ובוחרים *Install for you (user scope)*.
   אחרי ההתקנה מפעילים מחדש את Claude Code (או `/reload-plugins`).
2. **מה צריך במחשב:** ‏Claude Code ו-python3 (בשביל HTML). בשביל PowerPoint: ‏`pip install python-pptx Pillow`.
   בשביל PDF: גם Chrome.
3. **עבודה:** פותחים את התיקייה עם החומרים (PDF של ההרצאה, קוד, הערות) וכותבים, למשל:
   `/presentation-studio:new-deck מצגת HTML בעברית להרצאה 9 מתוך lecture9.pdf, לשמור על הקוד בדיוק, הסבר שורה אחרי שורה וחידון בכל פרק`.
4. עונים על כמה שאלות קצרות, מאשרים את רשימת השקפים, ומקבלים מצגת שנפתחת בכל דפדפן.
5. **תיקונים** כותבים במילים רגילות: "תהפוך את שקף 6 לחידון", "תקצר ל-20 דקות", "עיצוב כהה יותר".
6. **ב-Codex של OpenAI** (במקום Claude Code): בטרמינל מריצים
   `codex plugin marketplace add strugo7/presetation-skill` ואחר כך
   `codex plugin add presentation-studio@presentation-studio`, ופותחים שיחה חדשה ב-Codex.
   מבקשים במילים רגילות, או כותבים `$presentation-studio:presentation-studio` ואחריו את הבקשה.

</div>

## Use
- `/new-deck <what you want + point me at the source files>` — runs the whole pipeline.
- `/grill-me <your rough topic>` — just sharpen the idea first.
- `/studio [blueprint.json]` — open **Presentation Studio**, a local web app: start from a topic and your
  files, plan in a chat with Claude (grill-me), build, then edit each slide's text and speaker notes and
  pick a theme / fonts / colours while the real HTML build updates live; ask Claude to rewrite a slide or invent a
  theme from a description; export PowerPoint / PDF / HTML. Claude runs through your own
  Claude Code login (`claude` CLI, headless) with this plugin's skills — no API key
  (`python3 shared/studio/server.py`, standard library only; see `skills/presentation-studio/references/studio.md`).
- Or say it in words. The **presentation-studio** skill orchestrates; it calls the agents and builders.

### Examples
**Mixed input** — notes, a spreadsheet, a screenshot and a web page, one deck:
```
/new-deck 15-minute Hebrew talk for first-year students on phishing awareness.
Sources: notes.md, results.csv (sheet = campaign results), dashboard.png, https://attack.mitre.org/techniques/T1566/
```
Every source becomes a `sources[]` record; every number on a slide carries a citation (`Sheet!A1:C9`,
page, timestamp), and the deck ends with generated **Sources & credits** slides.

**Same sources, new audience** — the facts stay, the sequence, depth, evidence and ask change:
```
Now cut the same material for management: decision first, one number, options and risks, 6 slides.
```

**Choose a visual direction** — composition, type and rhythm change, not just colours:
```
Show me two directions for this deck, then build the executive-data-briefing one.
(other directions: editorial-report, product-demo, classroom-workshop, keynote, technical-case)
```

**More looks, not one template** — fonts, backgrounds and diagram shapes vary per deck:
```
Use the playful font pairing, paper backgrounds with an aurora cover, and show the adoption stages as stairs.
Find a free photo of a workshop for the cover (Openverse / Wikimedia, or Unsplash if I set a key).
```
`examples/gallery/` shows every diagram look, background kind and a font pairing in one Hebrew deck.

**Teach code without breaking it** — snippets come from a real, tested project; the deck can run it:
```
Build a Hebrew lecture from lecture7.pdf. Put the code in a working Express project with tests,
walk through each controller line by line, and add a live playground with an SQL-injection toggle.
```
`examples/server-crud/` does exactly this: every snippet is checked at build time (`node --check`,
SQL / JSON / HTTP), and the in-slide playground answers exactly like the real server.

**React lectures, code that runs on the slide** — the lecturer's components in a tested Vite project:
```
Build two Hebrew HTML decks from lecture7.pdf and lecture8.pdf. Keep her code exactly, explain it line by
line, run the components live on the slides, and make the lessons non-linear with a map.
```
`examples/react-lectures/` does this: JSX is highlighted and checked with esbuild, each stage is rendered in
tests, and `exhibit.type: "react"` mounts the real component in a browser frame on the slide.

**Export to two formats**:
```
Build it as HTML (with the quiz live) and PPTX; also give me a PDF handout.
```

## Know · Feel · Do
Every deck plans three objectives (`narrative.objectives`) — what the audience should **know**
(≤3), how they should **feel** (a shift, from → to), and what they will **do** (observable, with a
first step) — and tags each slide with its job on that arc (`slide.intent`: type, energy 1–5,
device). The validator warns when a deck has no feel beat, runs more than 4 know-only slides, or
doesn't end on a do. See the arc before building:
```bash
python3 shared/arc_report.py examples/mixed-sources/students-he.blueprint.json --svg arc.svg
```

## Run a builder directly (no agents, just render a blueprint)
```bash
python shared/render_html.py blueprint.json out_html   --font=/path/Assistant.ttf
python shared/render_pptx.py blueprint.json out.pptx
python shared/render_pdf.py  blueprint.json out.pdf     --from=html   # or --from=pptx
```
Try it on the included examples:
```bash
python shared/validate_blueprint.py examples/features-blueprint.json          # schema + cross-references
python shared/render_pptx.py examples/sample-blueprint.json /tmp/demo.pptx examples
python shared/render_html.py examples/sample-blueprint.json /tmp/demo_html examples
python shared/render_html.py examples/features-blueprint.json /tmp/feat_html examples   # Hebrew, every new field
python shared/render_pdf.py  examples/features-blueprint.json /tmp/feat.pdf examples
```
`examples/mixed-sources/` holds Hebrew decks built from one mixed source set (students vs.
management, plus `explore-he`: the same lesson as a **non-linear canvas** with a map, branches, a
nested detail, links and a presenter window) — see its README. `examples/product-demo/` is a Hebrew launch/demo deck with generic device
frames (laptop, phone, iOS/Android pair, laptop + phone overlap, browser, loupe): `examples/product-demo/build.sh`.

See 2–3 visual directions of the same content side by side before building the whole deck:
```bash
python shared/preview_directions.py examples/mixed-sources/exec-he.blueprint.json /tmp/directions \
       --systems=executive-data-briefing,swiss,editorial-report --png    # open /tmp/directions/index.html
```

## What each format gives you
| Format | Native? | Interaction & motion | Best for |
|---|---|---|---|
| **HTML** | yes (self-contained, offline) | camera-flight navigation incl. a Prezi-style canvas with nested details and links, fade/push/morph transitions, reveals, build-up, region zoom, presenter window, live quiz feedback, local poll, reduced motion | browser-presented talks, sharing a link |
| **PPTX** | yes (editable, native charts) | Morph / fade / push; click-stepped reveals; links + linked agenda tiles; quiz → linked answer slides; Zoom = 2-click manual finish | PowerPoint users, editing, projector |
| **PDF** | yes (static, fonts embedded) | every reveal + answers printed | email / print / submission |
| **Keynote** | via PPTX import | Morph→Magic Move (imperfect); no Zoom | Mac/Keynote users |
| **Google Slides** | via PPTX upload-and-convert | fades only | collaborative editing |

The full, maintained capability matrix (layouts, charts, quizzes, polls, sources, fonts, RTL, fallbacks)
is **`skills/presentation-studio/references/format-capabilities.md`**.

RTL / Hebrew is first-class: the renderers set the complex-script font + language on every run (the fix
for the "boxes" bug), embed an OFL Hebrew font (bundled in `shared/fonts/`), keep numbers and units in
order, and lay out right-to-left.

## The pieces
- `skills/presentation-studio` — the conductor (`references/source-intake.md`,
  `references/format-capabilities.md`).
- `shared/studio/` — Presentation Studio: `server.py` (local server, editor + live preview), `projects.py`
  (workspace, uploads), `agent.py` (runs the skills via the `claude` CLI, streams events) and `web/` (the UI).
- `skills/grill-me` — Socratic topic sharpening → `brief.json` (`references/brief-and-audience.md`).
- `agents/presentation-engineer` + `skills/presentation-engineer` — structure, pedagogy, evidence
  (`know-feel-do.md`, `structure-frameworks.md`, `deck-playbooks.md`, `pedagogy.md`, `charts-and-diagrams.md`,
  `content-sources.md`).
- `agents/deck-designer` + `skills/deck-designer` — visual direction, layouts, assets
  (`design-systems.md`, `layout-patterns.md`, `design-gallery.md`, `asset-sources.md`).
- `agents/deck-writer` + `skills/deck-writer` — copy (`writing-rules.md`, `audience-voice-and-citations.md`).
- `agents/deck-animator` + `skills/deck-animator` — motion & interaction (`techniques.md`,
  `interaction-patterns.md`).
- `skills/build-*` — one builder per format.
- `shared/` — the blueprint contract (`blueprint-spec.md`, `blueprint.schema.json`), the shared library
  (`blueprint_lib.py`: validation, assets, sources, tokens, charts, merge), `validate_blueprint.py`, the
  renderers (`render_html.py`, `render_pptx.py`, `render_pdf.py`, `pptx_to_html.py`,
  `pptx_to_keynote.applescript`), `preview_directions.py` (side-by-side direction previews) `fonts/`
  (64 OFL families + `catalog.json` pairings), `backgrounds.py` (13 background kinds, one recipe for
  CSS and PNG), `diagrams.py` (the diagram library: one layout → SVG and native PPTX shapes) and
  `find_images.py` (free-image search + download with credits), `codeblock.py` (code exhibits: load from
  the project, highlight, syntax-check) and `playground.py` / `playground.js` (the live API playground;
  AlaSQL vendored in `shared/vendor/`).
- `examples/sample-blueprint.json` — the original 6-slide deck (kept working unchanged).
- `examples/features-blueprint.json` — a Hebrew fixture exercising every newer field.
- `examples/mixed-sources/` — one mixed source set → two decks for two audiences, and a non-linear canvas cut.
- `examples/product-demo/` — a product demo with device frames (original sample screenshots).
- `examples/gallery/` — every diagram look, background kind and a font pairing in one Hebrew deck.
- `examples/server-crud/` — a server-programming lecture (Express + MySQL CRUD) with code walkthroughs
  and a live playground, built from a tested project in `code/`.

## Tests
```bash
python -m unittest discover tests -v
```
Contract (schema, back-compat, cross-references, asset names, merge, charts) and renderer tests (HTML,
PPTX, chart parity, no text overlaps). If `node` + Playwright are present, a headless check drives the
quiz with the keyboard, the local poll, reduced motion and offline loading; if Chrome + `pdftotext` are
present, the PDF is checked for reveal text, answers and sources. With `node` and `npm install` in
`examples/server-crud/code`, the project's API tests run and the playground is compared request by request
with the real Express server (`TEST_DB=mysql DB_PASSWORD=… node tests/playground_parity.js examples/server-crud/code`
does the same against MySQL). Missing tools skip those tests.

## Dependencies
`python-pptx`, `Pillow` (PPTX); Google Chrome/Chromium (PDF; optional LibreOffice for the pptx→pdf
route); `jsonschema` (optional, schema validation). The font library ships in `shared/fonts/lib/` and is
embedded in HTML automatically; install the deck's fonts on machines that open the PPTX.
Node + Playwright are only used by the optional interaction test and the `--png` option of `preview_directions.py`. See `requirements.txt`.

## Credits & sources
Structure/pedagogy synthesised from Figma's *60 presentation ideas*, NIU's *Effective Presentation
Skills Tutorial*, the Minto Pyramid/SCQA, Duarte (audience-first writing, Slidedocs, the sparkline), Storytelling
with Data, C4, Google Technical Writing, Sequoia and YC pitch guidance, Monroe's Motivated Sequence,
assertion-evidence (Alley), and Mayer/Gagné multimedia-learning research. Animation technique library
distilled from **One Skill PPT** (youtube.com/@oneskill_ppt). Design references draw on
`zarazhangrui/frontend-slides` (its show-don't-tell style selection inspired the direction previews),
`zarazhangrui/beautiful-html-templates` (MIT; single slides viewed and described, not copied) and the
curated skill list at tosea.ai; writing rules adapt the
`Gabberflast/academic-pptx-skill`. Chart choice follows the FT Visual Vocabulary and Datawrapper's
guidance; design references are catalogued with links (not copies) in
`skills/deck-designer/references/design-gallery.md` (each entry opened and checked; unreachable items listed separately). Each reference file names its sources. Font:
Assistant, © The Assistant Project Authors, SIL Open Font License 1.1 (`shared/fonts/OFL.txt`).

MIT licensed.
