# presentation-studio

A reusable Claude Code plugin that turns source material into a finished presentation — **HTML, PPTX,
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
**For you, in every project on your computer (user scope):**
```
/plugin install presentation-studio --marketplace strugo7/presentation-studio
```
On Claude Code older than 2.1.275, use two steps:
```
/plugin marketplace add strugo7/presentation-studio
/plugin install presentation-studio@presentation-studio      # choose "Install for you (user scope)"
```
From a terminal instead: `claude plugin marketplace add strugo7/presentation-studio` then
`claude plugin install presentation-studio@presentation-studio --scope user`.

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

## Install (Codex, Gemini CLI, ChatGPT)
You need `python3` and `git`. Pick **one** line for your tool.

**Gemini CLI** — installs the extension (commands `/new-deck`, `/grill-me`), then restart the CLI:
```
gemini extensions install https://github.com/strugo7/presetation-skill
```
Update later with `gemini extensions update presentation-studio`.

**Codex (CLI, IDE extension, or the Codex app signed in with ChatGPT)** — the reliable way, one script that
copies the skills to `~/.agents/skills` and fills in the paths:
```
git clone https://github.com/strugo7/presetation-skill && python3 presetation-skill/install.py
```
Restart Codex, then write `$presentation-studio build me a 10-slide deck about …` (or `$grill-me <topic>`).
Update: `git pull` in the clone and run `install.py` again. Remove: `python3 install.py --uninstall`.

**Codex plugin marketplace** (alternative, not yet tested end to end; don't combine with `install.py`):
```
codex plugin marketplace add strugo7/presetation-skill
codex plugin add presentation-studio@presentation-studio
```

**ChatGPT (chat in the browser/app)** has no way to install from GitHub, so it cannot run this toolkit. Use Codex,
which comes with your ChatGPT plan and runs the same skills.

Codex and Gemini have no named sub-agents, so they run the planning stages one after another themselves. The
output is the same files. Details for the agent are in [AGENTS.md](AGENTS.md).

## Use
- `/new-deck <what you want + point me at the source files>` — runs the whole pipeline.
- `/grill-me <your rough topic>` — just sharpen the idea first.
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
  (31 OFL families + `catalog.json` pairings), `backgrounds.py` (13 background kinds, one recipe for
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
