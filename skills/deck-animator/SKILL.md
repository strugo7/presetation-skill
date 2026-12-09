---
name: deck-animator
description: "Method for planning presentation motion and interaction — staged reveals, build-up diagrams, region zoom, transitions (morph/fade/push), hub and Prezi-style canvas navigation with links and nested details, and how quizzes, polls, activities and demos behave in each format (with static fallbacks and reduced motion) — as format-agnostic intent in blueprint.json. Use after structure and design are set. Pairs with references/techniques.md and references/interaction-patterns.md."
---

# deck-animator — motion that serves the argument

> **Paths.** This skill ships in the presentation-studio plugin. `shared/…` and `skills/…` paths are under
> `${CLAUDE_PLUGIN_ROOT}/`, the plugin root: the folder that contains `skills/`, `shared/` and `agents/`
> (in a plain checkout of the repo, the repo root). Claude Code sets that variable. **In Codex, Gemini CLI or
> any other host it is not set: substitute the folder yourself** — two levels above this `SKILL.md`
> (follow symlinks), or the absolute path the install step already wrote in. `references/…` is this skill's
> own folder. Write blueprints and builds in the user's project, never inside the plugin folder.

Motion has two legitimate jobs: **segmenting** (reveal one idea at a time so the room isn't reading
ahead) and **continuity** (carry the eye between related moments). Anything else is distraction. You
write `animation` per slide and `navigation` for the deck, and check each `engagement` has a working path
in every requested format.

## References — open when
- `references/techniques.md` — for reveals, Morph, region zoom, build-up, canvas layouts, living
  backgrounds (the recipes).
- `references/interaction-patterns.md` — whenever a slide has `engagement` or `links`, the deck has a
  hub or a canvas, or the brief mentions accessibility / reduced motion; read only the sections you need.
- `references/reference-decks.md` — when choosing *how* a deck should move or be explored: what three
  studied talks do with motion and why (build-up diagrams, scenes with beats, presenter toolkit).

## 1. Reveals (every content slide with >1 idea)
Stage the slide so bullets/exhibit appear in step order via `animation.reveals`. One idea per click.
Pose-then-reveal: show the question/exhibit, let it land, then reveal the interpretation. Use reveal
tokens from the spec (`bullet:N`, `exhibit`, `title`, `block:ID`). HTML and PPTX both build them click by
click (PPTX: fade entrances, bullets by paragraph); PDF prints the final state.

Three more tools for one slide:
- **Build-up** — `build:"steps"` on a diagram: each chain node, timeline event or sequence message
  is its own click, after the reveals. The presenter narrates one part at a time (HTML; PPTX shows
  the diagram at once).
- **Region zoom** — `reveals[k].zoom: {x,y,w,h}` (fractions of the exhibit): on that click the camera
  moves into that part, and out on the next. Use it for "this bar", "this line of the email", "this
  step". A step may carry only `zoom` (and a `note`), so you can zoom after a build. HTML only; in PPTX
  and PDF the whole exhibit stays, so the title or caption must name the detail too.
- **Strike-through reframe** — `bullets[i].strike:true`: the wrong belief appears, the next click
  strikes it, the correction arrives. One slide carries a `surprise` feel beat.

Write a presenter cue per click in `reveals[k].note` when timing matters ("Say it flatly. Wait.").
It shows in the presenter window (`P`) on that click.

## 2. Transitions (continuity between slides)
Give every motion a job:
- **Reveal** sets the order in which things appear.
- **Morph** shows a change in an object the audience already recognises.
- **Zoom** orients: it moves between the whole and a part.
- **Push** says "next in a series" (step 2 of 3, the next case).

([BrightCarbon on Morph](https://www.brightcarbon.com/blog/using-powerpoint-morph/); Apple HIG motion
and Material motion as principles for keeping context.)

Set `animation.transition` per slide (how you arrive *at* it; going back plays the same one reversed).
| `transition` | HTML | PPTX | PDF |
|---|---|---|---|
| `zoom` / absent | camera flight through the deck's space | none (zoom/canvas decks: Morph / fade) | static |
| `morph` | shared elements fly to their new place (title, kicker, big number, diagram nodes and bullets with the same text, the same image), the rest cross-fades | real Morph (2019/365), fade fallback | static |
| `fade` | cross-fade | fade | static |
| `push` | the new slide pushes the old one out (mirrored in RTL) | push | static |
| `none` | cut | none | static |

`morph` needs shared objects: keep the title, the number or the diagram the same on both slides and
change one thing. In PPTX the kicker, title, big number and section numeral carry the same names
(`!!title`, `!!kicker`, `!!bignum`, `!!secnum`) so they match.

**Morph has a static twin.** A morph carries meaning ("the number moved into the corner because it's
now context"). In PDF and under reduced motion it doesn't play, so put the same change into words on
the slide: a kicker or caption like "Same chart, June only", or the persisted title.

## 3. Non-linear decks: hub, links, canvas
Three levels, pick the lightest that serves the talk:
1. **Hub** (`navigation.mode:"zoom"`): a map slide with a tile per section; `M` returns to it.
2. **Links** (`slide.links`, the engineer plans them, you check them): jumps the presenter can take
   on a question from the room: a branch, a detail, back. Keys `1–9`, or a `region` hotspot over the
   thing itself (the email, the matrix cell). `U` or a `back` link returns to the exact slide and
   step. PPTX: hyperlinks, `back` = last slide viewed.
3. **Canvas** (`navigation.mode:"canvas"`): Prezi-style. Every slide has a place in one space; the
   overview *is* the map. `canvas.layout:"auto"` puts the opening slides in the centre, each section
   as a row on a ring around them, the close underneath. Override any slide with
   `animation.place` (`x`,`y` in slide widths/heights, `scale`, `rotate`). `place.parent` nests a
   **detail inside a slide**: `scale` 0.12–0.25, placed in an empty corner of the parent. The
   audience sees it small on the parent, and the camera dives into it when a link is followed.
   `canvas.depth:true` allows `tiltX/tiltY/z`. Use it only where depth means something (layers of
   a system); never for decoration.

Rules for space: position means something (near = related, inside = detail of, rotated = a side
path). Keep rotations small (≤ 8°) and few. Every branch has a way back. A canvas deck still has a
linear spine, so → plays it in order and the talk works without a single jump. In PDF and PPTX
the canvas flattens to pages in reading order.

## 4. Payoff motion — follow the energy curve
Each section usually has one "payoff" slide (the result/root/ask). Give it a touch more — a morph in,
a warm-accent reveal — so the rhythm has peaks. Don't animate everything equally; uneven is good.

When slides carry `intent` (skills/presentation-engineer/references/know-feel-do.md §4), let it set the
motion instead of guessing:
- **`know`** — segmenting: one reveal per idea (bullet, then exhibit, then interpretation); quiet `fade`.
- **`feel`** — fewer, slower moves: a `morph` in where objects are shared, then a single reveal of the
  key line after a beat. No stagger cascades; stillness is part of the effect. Note `[pause]` in
  `animation.notes` so the writer and presenter keep it.
- **`do`** — one clean reveal of the action (or show it at once); nothing else moves on that slide.
- **Energy:** richest motion on `energy` 4–5 peaks; almost none on 1–2 rests. Check with
  `shared/arc_report.py`.
Honour format reality (§5): region zoom, build-up and canvas flights are HTML-only; in PPTX the
know/feel difference lives in the reveals and the transition.

## 5. Format reality (write it into your hand-off)
Checked against `${CLAUDE_PLUGIN_ROOT}/shared/render_html.py` and `${CLAUDE_PLUGIN_ROOT}/shared/render_pptx.py`. The single source is
presentation-studio/references/format-capabilities.md.
- **HTML engine:** camera flights (grid, hub or canvas), per-slide transitions (fade, push, morph,
  none), click-stepped reveals, build-up, region zoom, strike-through, Ken Burns photo backgrounds,
  links with a back stack, presenter window (`P`: current, cue for this click, notes, next, timer),
  `B` black screen, `?` keys, `#slide/step` deep links, key-repeat guard, pressing during a motion
  speeds it up instead of skipping.
- **PPTX:** Morph / fade / push transitions; reveals as click-stepped fade entrances (bullets by
  paragraph); links and agenda tiles as hyperlinks; Sections for zoom and canvas decks. Not built:
  region zoom, diagram build-up, Ken Burns. Morph + Section/Slide Zoom need PowerPoint 2019 /
  Microsoft 365; Zoom *objects* can't be created by script (2-click manual step, instructions left).
- **PDF:** static — every reveal shown, motion flattened to each slide's final state.
- **Keynote / Google Slides:** come from the PPTX; Morph→"Magic Move"/transitions survive import
  imperfectly; Zoom does not. Note this.

Keep reduced motion sane: never rely on motion to convey meaning that isn't also in the static slide
([MDN, prefers-reduced-motion](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/At-rules/@media/prefers-reduced-motion)).
The HTML engine honours `prefers-reduced-motion` and `meta.accessibility.reducedMotion`: no camera
flight or transition (instant), and reveals fade only. PPTX with `reducedMotion` gets no click builds. `R` or the Motion button toggles it. Set
`meta.accessibility.reducedMotion:true` when the brief asks. When motion carries a change (a morph, a
zoom into a part), add a label or cue that says the same thing, so a still slide or a PDF page
communicates it too.

## 6. Interaction behaviour (interaction-patterns.md)
- Quiz: confirm `answerPlacement` per format (live → `next-slide`, `self-read` → `inline`); add a reveal
  step so the question lands before the options.
- Poll: HTML tallies locally on one device; a real class poll needs an external tool — say so.
- Demo: a screenshot fallback always; a link if live.
- Flag anything a target format can't do so the orchestrator can tell the user.
