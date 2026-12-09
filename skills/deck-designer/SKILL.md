---
name: deck-designer
description: "Method for choosing a presentation's visual direction — a design system whose tokens change composition, typography and rhythm, a per-slide layout (statement, split, full-exhibit, big-number), a dark/light rhythm, and licensed, credited images/icons — and writing it into blueprint.json. Use after structure is set, to make a deck read as one designed system instead of a template, or to restyle an existing deck. Pairs with references/design-systems.md."
---

# deck-designer — one system, committed

> **Paths.** This skill ships in the presentation-studio plugin. `shared/…` and `skills/…` paths are under
> `${CLAUDE_PLUGIN_ROOT}/` (in a plain checkout of the repo, the repo root); `references/…` is this skill's own
> folder. Where `${CLAUDE_PLUGIN_ROOT}` is not filled in for you (OpenAI Codex, plain checkouts), it means the
> plugin root: the folder two levels above this `SKILL.md`, the one that holds `shared/` and `agents/`. Write blueprints and builds in the user's project, never inside the plugin folder.

You own `design`, each slide's `layout`/`background`/`dark`, and the visual `assets[]` (with provider,
licence, credit). Method below.

## References — open when
- `references/design-systems.md` — step 1 (systems, directions, tokens), step 1b (direction previews,
  lineage of the presets) and step 2 (Hebrew typography).
- `references/themes.md` — step 1 when a theme fits, the user names one, asks for "something like
  <template>", or asks for a new look of their own (choosing, previewing and creating themes).
- `references/layout-patterns.md` — step 3, choosing a layout per slide; read only the patterns you use.
- `references/design-gallery.md` — when composing a custom direction, preparing direction previews, or when
  the user asks for "something like X". Start from its quick map (reference → preset → layout), find entries
  by tag (audience, slide role, format), and borrow the principle, never the asset.
- `references/asset-sources.md` — step 5, before adding any image or icon you didn't get from the user;
  §5b before any device mockup.

## 1. Read the topic, pick a direction
Design for *this* content and audience. Security report ≠ a wellness workshop ≠ an investor pitch. Pick
a preset (`signal`, `cobalt-grid`, `swiss`, `editorial`, `mono`) or a direction built on one
(`editorial-report`, `product-demo`, `executive-data-briefing`, `classroom-workshop`, `keynote`,
`technical-case`), or compose `custom` + `design.tokens`. The system sets type scale, alignment, motif,
exhibit frame and margins in both renderers. Or pick a **theme** (`design.theme`): a committed look —
palette, font trio with Hebrew counterparts, background, tokens — from 34 shipped themes or the user's
own; or make a new one for this deck (references/themes.md). Commit to a thesis: a dominant colour (60–70% of the visual weight), 1–2
supporting tones, one sharp accent for emphasis, and a second warm accent reserved for the single
"payoff" moment per section.

## 1b. Optional: let the user choose by seeing (direction previews)
Use this path **only** when:
- the user asks to see directions or options; or
- the brief leaves open a visual decision that changes the result: two plausible directions that differ
  in composition, not just colour, with no brand guidelines to settle it.

Otherwise commit to one direction (step 1) and move on.

1. Pick 2–3 directions that differ in at least `titleScale`/`titleWeight`, `coverAlign` or `motif`, and
   `frame` (design-systems.md, "Direction previews", for default trios by deck type).
2. Pick the slides that show the difference: the cover plus one typical slide, the kind this deck has
   most (a chart, a process, a product screen). Use the slide ids from the blueprint.
3. Hand the orchestrator the systems and slide ids. It renders them from the same blueprint:
   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/shared/preview_directions.py" blueprint.json previews/ --systems=a,b,c --slides=id1 --png
   ```
   The renders use the user's real content, with every reveal shown. Direction names appear only on the
   comparison page, never on a slide.
4. The user compares composition, density and title size side by side, and picks one (or "A's cover with
   B's frame" → `custom` + `design.tokens`).
5. Write the chosen `design.system` (+ any tokens) into the blueprint and continue with step 2.

No blueprint field changes for this path. Old blueprints are untouched, because the script only sets
`design.system` on temporary copies.

## 2. Typography
Don't default to the same face every time. Pick a **pairing** from `shared/fonts/catalog.json` that
matches the deck's voice and write `design.fontPairing` (or `design.fonts.display/body/mono` by catalog
id/family for a custom pair):

| Voice | Pairing (display / body) |
|---|---|
| Calm, institutional, default | `clear` (Assistant), `institutional` (Noto Serif / Noto Sans Hebrew) |
| Product, modern, crisp | `modern` (Heebo), `geometric` (Miriam Libre / Heebo), `grotesk` (Space Grotesk / Heebo) |
| Workshop, students, warm | `friendly` (Rubik), `playful` (Fredoka / Rubik), `handmade` (Playpen Sans Hebrew / Assistant) |
| Keynote, campaign, bold | `poster` (Secular One / Heebo), `condensed` (Karantina / Heebo), `magazine` (Suez One / Assistant) |
| Report, essay, culture | `editorial` (Frank Ruhl Libre / Assistant), `academic` (David Libre / Noto Sans Hebrew), `elegant` (Bellefair / Assistant) |
| Engineering, data | `technical` (IBM Plex Sans Hebrew + Plex Mono) |
| Latin-led, characterful | `serif-latin` (Fraunces), `quirky` (Bricolage Grotesque) — Hebrew falls back to Assistant |

Every family has Hebrew + Latin subsets (except the Latin-only ones, marked `hebrew:false`); all are
OFL and embedded in the HTML. Use size and weight for hierarchy, two families at most; a monospace only
for code. Single-weight display faces (Secular One, Suez One, Karantina, Bellefair) are never faux-bolded:
the builders cap the title weight. Vary pairings across decks, not within one.

## 3. The motif (pick ONE, repeat it)
A faint graph grid; big section numbers (01/02/03); framed screenshot cards; a consistent photo
treatment. Repeat it on every slide. **Not** an accent stripe/bar and **not** a line under the title —
those read as AI filler. Record it in `design.motif`.

## 3b. Layout per slide (composition)
Set `slide.layout` where the content job calls for it (layout-patterns.md): `big-number` for one
decisive figure, `full-exhibit` for an exhibit that must be read, `split` for a product screen or photo
plus meaning, `statement` for a single sentence or question. Leave it empty to use the role default.
Vary the rhythm deliberately; repeat a layout when the job repeats. One content job per slide.

## 3b2. Diagram look (napkin-style variety)
The engineer chooses the diagram's *relationship* (sequence, cycle, hierarchy, comparison…); you choose
its *look* in `exhibit.data.style` / `kind` (spec: blueprint-spec.md, "diagram library"). Don't repeat
one look across a deck: steps can be `chevrons`, `stairs` (growth), `path` (a roadmap over time),
`numbered` (rules, checklists), `arrows` (input → output), `circles` (capabilities), `cards` (rich text).
Other shapes: `cycle`, `hub`, `pyramid`, `funnel`, `matrix`, `venn`, `layers`, `stats`, `compare`,
`iceberg`. Set `highlight` on the one item the title is about. See examples/gallery for every look.

## 3c. Device frames (product, demo, launch decks)
For a screenshot of software, choose `exhibit.device` (`phone` / `laptop` / `tablet` / `browser`),
following layout-patterns.md §11. You own that field. The engineer owns `exhibit.devices` (which
screens appear together). `arrangement` and `loupe` are set together with the engineer, because they
change what the slide proves.

Frames are the built-in generic drawings: no brand bezels, no logos, never mirrored. See
asset-sources.md §5b for why, and for the narrow case where Apple's official bezels are allowed.

## 4. Dark/light rhythm + backgrounds
Default sandwich: **dark** cover, section dividers, stakes, close; **light** content. Not every deck is
white with a grey grid: set a deck default in `design.background` (`"dots"`, or
`{"light": "paper", "dark": "mesh"}`) and override per slide with `background.kind`:
- quiet texture for content: `solid`, `grid`, `dots`, `paper` (warm grain), `diagonal`, `blueprint`.
- atmosphere for covers, dividers, feel beats: `gradient`, `mesh` (blurred colour fields), `spotlight`,
  `topo` (contour lines), `waves`, `halftone`.
- `generative` + `preset` (`aurora`, `particles`, `flow`, `waves`): animated in HTML on the active slide
  only, a still in PPTX/PDF. Use on 1–3 slides (cover, a divider, close) — never behind dense content.
- `intensity` (0.2–2) tunes how visible a texture is; keep content slides ≤ 1.
- `navy`/`solid` — dark statement slides.
- `photo` — a dark slide with an atmospheric image behind a navy scrim (set `background.assetRef` to
  an `assets[]` id — or legacy `background.photo` path — and `background.scrim:true`). Use photos only
  when they add depth and never as filler on content slides. Builders crop to fill and apply the scrim,
  and print the credit on that slide and on the sources page.

## 5. Assets
Follow asset-sources.md: user material first; then a provider whose licence you record.
`shared/find_images.py` searches Openverse and Wikimedia (no key) and Unsplash / Pexels / Pixabay /
Freepik (key in an environment variable), downloads the chosen image and writes its `assets[]` entry
with credit and licence (and can set it as a slide's background). Photos add emotion on covers, story
moments and dividers; open the source page to confirm the licence before publishing. Every image gets
an `assets[]` entry with `provider`, `sourceUrl`, `creator`, `license`, `licenseUrl`, `credit`, `alt`, and
a PNG `fallbackPath` for any SVG (PPTX can't place SVG). One icon family per deck (Tabler by default).
Keep files local with stable names so the deck works offline.

## 5b. Design to the slide's `intent`
When slides carry `intent` (skills/presentation-engineer/references/know-feel-do.md §4), it decides
the layout before taste does:
- **`feel`** — `statement` or `big-number`; few words; generous space. Dark (or a photo behind a scrim)
  when the role is a dark role — `stakes`, `quote`, `divider`, `cover`, `close`; otherwise a light statement.
  A human photo only if it is real, licensed and relevant (never a generic stock emotion).
- **`know`** — calm and light: `split` or `full-exhibit`, the exhibit leads, the motif carries.
- **`do`** — the action is the largest element on the slide; a numbered first step, checklist or QR;
  spend the warm accent (`accent2`) here and on each section's payoff, nowhere else.
Keep the dark/light sandwich: `feel` beats are natural dark slides, `know` runs stay light.

## 6. Hand off
Write back `design` + per-slide `layout`/`background`/`dark` + `assets[]`. State your system/direction,
palette hexes, fonts, motif, and the layout rhythm in one short summary. Don't change titles, bullets,
exhibit data, citations or animation. If the user gave brand guidelines or a font, apply them exactly
and skip the defaults. When only the style changes, you re-run alone (then animator and builders).
