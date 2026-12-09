---
name: presentation-engineer
description: "Method for planning a presentation's pedagogical structure — analysing source material and its fact sheet, choosing a scaffold/playbook for the audience, writing a ghost-deck outline of action titles, choosing the right chart or diagram for each claim, attaching citations, and laying out slide roles, exhibits, engagement moments and navigation into blueprint.json. Use when turning notes/docs/data/a brief into a slide plan, or re-planning the same sources for a new audience, before any design or final copy."
---

# presentation-engineer — structure before slides

> **Paths.** This skill ships in the presentation-studio plugin. `shared/…` and `skills/…` paths are under
> `${CLAUDE_PLUGIN_ROOT}/`, the plugin root: the folder that contains `skills/`, `shared/` and `agents/`
> (in a plain checkout of the repo, the repo root). Claude Code sets that variable. **In Codex, Gemini CLI or
> any other host it is not set: substitute the folder yourself** — two levels above this `SKILL.md`
> (follow symlinks), or the absolute path the install step already wrote in. `references/…` is this skill's
> own folder. Write blueprints and builds in the user's project, never inside the plugin folder.

Structure is the deck. Colour and motion amplify a sound structure and can't rescue a broken one.
Produce the structural half of `blueprint.json`.

## References — open when
- `references/structure-frameworks.md` — Step 2, choosing a scaffold.
- `references/deck-playbooks.md` — Step 2, once you know the audience/delivery mode. Read §0 (the
  chooser table) and the live-vs-read rule, then only the matching playbook: executive, investor,
  students, technical, self-read, demo, research, data briefing, marketing/launch, sale,
  architecture, tutorial.
- `references/know-feel-do.md` — always, at Step 1 (objectives) and Step 3b (the arc). Feel and do
  device libraries, arc rules, typical shapes per goal, ethics line.
- `references/pedagogy.md` — Steps 5–6, for teaching decks and engagement placement.
- `references/charts-and-diagrams.md` — Step 5, whenever a slide has numbers, a process, a protocol or a
  timeline; also before using a screenshot as evidence.
- `references/content-sources.md` — only when the brief needs public data or a standard the user didn't
  provide (statistics, ATT&CK techniques, published datasets).

## Step 1 — Absorb the material and the brief
Read everything provided before structuring. From the brief (or by asking): the **one sentence**, the
**audience** (who / expertise / goal), the **ask**, the **time box**, the **source material**, the
**language/RTL**. If the one sentence is still a topic label, stop and route back to grill-me — you
cannot architect an argument that doesn't exist yet.

Inventory the raw material from the fact sheet (presentation-studio/references/source-intake.md): what
claims, data points, figures, screenshots, quotes exist, and which are *fact*, *derived*, *disputed* or
*missing*? Tag each as *evidence* (supports a point) or *context* (sets up a point). Evidence becomes
exhibits; most context becomes one or two setup slides or speaker notes, not slides of its own. Never
plan a slide around a number that isn't in the fact sheet.

Then write `narrative.objectives` (know-feel-do.md §1) from the brief's `objectives`, or draft them
yourself: ≤3 **know**, one **feel** shift (from → to), one observable **do** with *when* and a
*first step*. `narrative.ask` is the `do.action` in one line. If you can't name the feel shift or the
do, say so in the hand-off — the deck will inform but not move anyone.

## Step 2 — Pick ONE scaffold (don't present a menu)
Diagnose from audience + goal, state your pick and why in one line, let the user correct. See
`references/structure-frameworks.md`. Quick map:

| Audience / goal | Scaffold |
|---|---|
| Senior, time-pressured, must decide | **Answer-first** (conclusion, then support) |
| Leadership buy-in on a recommendation | **The Case** (situation → tension → options → recommendation → evidence → risk → cost of inaction → ask) |
| Investors / partners / funding | **The Pitch** |
| Conference / public / shift thinking | **The Keynote** (conventional wisdom → crack → reframe → 3 beats → charge) or **Duarte sparkline** |
| Teaching a skill or framework | **The Workshop** (teach the method once, apply it repeatedly) |
| Progress update | **The Report-out** (headline → scorecard → wins → misses → insight → plan → ask) |
| Persuade to act, emotional | **Monroe's Motivated Sequence** |
| Research / analytical claim | **SCR / SCQA** (situation → complication → [question] → resolution) |
| Seminar, conference, defence | **Research question → evidence** (question → definitions → method → findings → limits → answer) |
| Metrics / analytics read-out | **Report-out** or **Answer-first**, a chart chosen per question |
| Launch, campaign, adopt a change | **Duarte sparkline** (what is ↔ what could be) |
| One buyer, one deal | **Need → proof → next step** (deck-playbooks.md #10) |
| System design / architecture decision | **C4 zoom**: context → parts → the part that changes → interaction → trade-offs → decision |
| Teach a procedure | **Workshop** with steps: goal → prerequisites → action + expected result → check → errors |

Then open the matching playbook in deck-playbooks.md. Its **Live vs. read** line decides what goes on the
slide and what goes in the notes. If the brief asks for both a live and a read version, plan two cuts
from the same sources, not one deck exported twice.

## Step 3 — Write the ghost deck FIRST
Before any slide body, write the ordered list of **action titles** — one full declarative sentence per
slide, each stating that slide's takeaway. Topic labels are forbidden ("Results" → "Effect holds in
all three cohorts"). Then apply the two tests:

- **Ghost-deck test:** read only the action titles, in order. They must tell the whole argument
  start to finish. If a gap appears, the structure is wrong — fix it here, where it's cheap.
- **Flow test:** each title should make the next feel inevitable. A title that could sit anywhere in
  the order, or that you can delete without the argument collapsing, is dead weight — cut it.

Only once the ghost deck passes do you fill in bodies.

## Step 3b — Tag the arc (Know · Feel · Do)
Give every slide `intent: {type, energy, device, serves}` (know-feel-do.md §2). Then run the **arc
test** alongside the ghost-deck test:
- Read only the beat letters in order (`F K K F D …`). It opens on feel, never has more than 4 `K`
  in a row without engagement, gives each section a `F` payoff, and **ends on `D`**.
- The energy curve has peaks and rests — not flat, not all peaks.
- Every `know` objective is served by a slide; every `feel` beat sits next to cited evidence.
```bash
python3 "${CLAUDE_PLUGIN_ROOT}/shared/arc_report.py" blueprint.json --svg arc.svg
```
Fix gaps by re-ordering or turning a slide's job (a dry result becomes a `contrast` or a `surprise`
with a poll) — not by adding decoration. Use the typical shape for the audience goal (§3) as a start.

## Step 4 — Size it to the clock
~1 content slide per minute (fewer for discussion-heavy). 10 min ≈ 8–10 content slides; 20 min ≈
15–18; 45 min ≈ 30–40. Add the fixed slides: cover, (agenda/map if long or zoom-navigated),
section dividers for >15 slides, conclusions, references/appendix. Mark 2–3 slides as "cut if short".

## Step 5 — Fill each slide (one job per slide)
For every slide set: `role`, `kicker`, `actionTitle`, ≤3 `bullets` (orientation cues, telegraphic,
one idea each), and the `exhibit` **plan** — type + which asset + where to draw the eye (`annotate`)
+ `side`. Rules that are non-negotiable (from `references/pedagogy.md` and the spec):
- **One exhibit per slide.** Cover the title — is the exhibit's point obvious? Cover the exhibit —
  does the title still stand? If not, strengthen one.
- **Signal the key point on the exhibit** (annotate), never make the room hunt.
- **≤ ~40 words** of body; split if more. Rebuild figures at presentation scale — don't plan to paste
  a tiny figure from a PDF.
- **Cite with `citations[]`**: every slide that states a fact gets `{sourceId, locator, kind}`. Use
  `kind:"derived"` for your conclusions and `"disputed"` where sources disagree. Builders print the
  footer and generate the sources slides; you don't hand-write a references slide unless the user wants one.
- **Choose the exhibit by relationship** (charts-and-diagrams.md): line for time, column/bar for
  categories, big number for one decisive figure, table for exact values, sequence/chain/timeline for
  processes; and the diagram library for other relationships — `cycle` (a loop), `hub` (one thing
  serving many), `pyramid`/`layers` (hierarchy, stack), `funnel` (drop-off), `matrix` (2x2 decision),
  `venn` (overlap), `compare` (two options), `stats` (2–4 KPIs), `iceberg` (visible vs hidden). Give charts a `unit`, and a `highlight` for the point the title makes. Keep documentary
  screenshots and explanatory diagrams apart.
- **Teaching code?** Put the code in a small runnable project next to the blueprint (with tests), and
  point `code` exhibits at it by `src` + `lines`: one concept per slide, `steps` for the walkthrough
  (one click = one idea), `explain` for the 2–3 tokens learners trip on, `mark` for before/after. Add a
  `playground` slide where learners send requests to the same code (presets in teaching order, a
  `variants` toggle for a deliberately broken version, e.g. SQL injection). See `examples/server-crud/`.
- **Exhibit role, not look.** You set `exhibit.type`, data and what it must show; the designer chooses
  `layout` and frame.
- **Several screens on one slide** (iOS + Android, desktop + phone, the same conversation on both
  sides): list them in `exhibit.devices` (`device`, `ref`, `label`) and say why they belong together;
  the designer picks single-screen frames (`exhibit.device`). See deck-playbooks.md #6 and #9.

## Step 6 — Place engagement deliberately
From `references/pedagogy.md`: pick 1–3 engagement moments and attach them to specific slides via
`engagement` — a posed question at the hook, a poll/show-of-hands at a pivot, a short activity or live
demo where attention would otherwise dip (roughly every 8–10 minutes). Don't scatter; place with
intent. For a quiz define `options` (ids `a`, `b`, `c`…), `correctOptionId`, draft `feedback` per option
(the writer polishes), `presenterCue`, and `answerPlacement` (`next-slide` for live decks, `inline` for
`self-read`). A demo carries a screenshot (`assetRef`) and/or a `url` so it survives a dead network.
A poll in HTML is local to one device; if the room needs a real multi-device poll, say so in
`presenterCue` (an external tool is required).

## Step 7 — Navigation
Default `navigation.mode:"linear"`. Choose `"zoom"` when the deck has 3+ parallel modules or sections
the audience should be able to jump between — then set a `hubSlideId` (an `agenda`/map slide) and list
`zoomTargets` (each section's opening slide). The animator and builders turn this into real
Zoom/Morph navigation.

Choose `"canvas"` when the talk is **explored, not read in order**: the room picks the branch, a
detail sits behind a claim, a system's parts live inside it. Then you also plan `slide.links` — the
jumps the presenter may take on a question (`branch`, `detail`, `back`; a `region` when the thing to
click is on the slide, like the email or a matrix cell). Keep a linear spine that tells the whole
argument with → alone; links are for the questions. A detail that answers "why?" becomes its own slide
that the animator nests inside its parent (`animation.place.parent`). Every branch has a way back.
See deck-animator/references/interaction-patterns.md §5b and the example
`examples/mixed-sources/explore-he.blueprint.json`.

## Step 8 — Draft speaker notes & validate
Draft natural 2–4 sentence `speakerNotes` per slide (the writer will polish). Copy `sources[]` into the
blueprint. Validate: `python3 "${CLAUDE_PLUGIN_ROOT}/shared/validate_blueprint.py" blueprint.json` (schema + every citation,
asset, section and quiz answer resolves; `kfd:` warnings flag arc problems). Hand off with: the chosen
scaffold/playbook, the ghost-deck title list with each slide's K/F/D letter, the objectives, the slide
count vs. time budget, open `missing` facts, and any gaps you had to assume. Do
not touch `design`/`layout`/`animation`/final prose.

## Re-planning for a new audience
Keep `sources[]` and the fact sheet. Pick the new playbook, rewrite the ghost deck, re-choose evidence
type and depth (worked example vs. decisive number vs. mechanism + measurement), move detail to or from
the appendix, and change the ask. No new results; any number on a slide still has its citation.
