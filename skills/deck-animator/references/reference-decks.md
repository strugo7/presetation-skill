# Reference decks — what motion and interaction actually do for the presenter

Studied December 2026 by running each deck and reading its code. Use this when deciding *how*
something should move or be explored; the recipes live in `techniques.md`, the fields in
`shared/blueprint-spec.md`.

## 1. "Reliability: Manual → Autopilot" (ai-sre-talk.vercel.app) — Slidev (Vue), 19 slides, ~60 clicks
A talk where **every diagram is built in front of the room, click by click**, and the hard idea is
something the audience can *play with*.
| Technique | What it does for understanding | Our field |
|---|---|---|
| **Build-up diagram** — inputs → agent → tools → outputs appear one group per click, the closing line last | The presenter narrates one part at a time; the room never reads ahead (Mayer segmenting) | `animation.build:"steps"` on a diagram; `reveals` |
| **Strike-through reframe** — "SRE = incident response" struck out, "a whole discipline" appears | The wrong belief is shown, then corrected — a feel beat (`surprise`) with no extra slide | `bullets[].strike` + reveals |
| **Ladder with labelled arcs** — L0…L5, each click adds an arc "+ Code", "+ a trigger", "+ an if" | Shows *what moves you up a level*, not just the levels | diagram `chain` + `build:"steps"` |
| **Two-column fill** — "Not AI" / "AI" lists fill alternately | Classification made visible; the audience predicts the next item | `comparison` + reveals |
| **Clickable matrix** — Levels × Domains; click a cell → a detail panel; the dashed box marks where the market's claim sits | Non-linear *inside* a slide: the presenter answers the room's question by clicking, not by hunting slides | `slide.links` with a `region` hotspot → a detail slide (nested with `place.parent` in canvas mode) |
| **Simulator** — "Scaling a service": Start L0…L5, live latency / dropped / wasted counters | The audience *sees* the difference between levels instead of being told | `engagement.type:"demo"` with an embedded widget (future) |
| **"Choose your player"** — Human / LLM, then drive the road | A choice at the hook commits the room before the reveal | `engagement.type:"poll"` + `links` to two branches |
| **A persistent object crossing slides** — the van drives off one slide and arrives in the next | Continuity: the eye knows this is the same story | `transition:"morph"` (same title / number / node text / image = same object) |
| **Divider = progress** — "Part two" with the L0…L5 chips under it | Orientation: where we are on the map | `divider` + agenda chips |
| **URL per click** (`/7?clicks=3`), presenter view, overview, drawing layer | The presenter can restart at any step, see notes and next, annotate live | deep links `#slide/step`, presenter window `P`, overview `O` (no drawing layer) |
Weak spots: needs a dev build (Vue + Vite), no offline single file, reduced motion not handled.

## 2. "The Last Boring Slide" (uploaded file) — custom engine on Three.js (WebGL 2), 13 scenes
A talk **designed as scenes, not slides**: each scene has 2–3 *beats*, and each beat is a timed
animation (duration, hold, delay), not an element appearing. It opens with a deliberately boring
agenda in Arial — and then breaks it.
| Technique | What it does | Our field |
|---|---|---|
| **Scenes with beats** `{dur, hold, delay, page}` | A click starts a choreographed movement; the presenter talks over it | `reveals[]` steps (one click each; timings are the engine's, not per beat) |
| **A chosen entrance per scene** (`enterWith`): fade, portal-in/out, fold, wash, flaps, slam, daybreak, line, tear | The transition *means* something — "portal-in" dives into "you are here" | `animation.transition` (fade, push, morph, zoom) |
| **The counter is content** — the corner number shows 433,494,437 → 7,778,742,049 per beat | Even the chrome carries the argument | (idea) `reveals[].counter` |
| **Stage directions in the notes, per beat** — "(Say it flatly. Let the slide be boring. Wait.)" | Coaching the delivery, not just the words — the feel beat depends on timing | `reveals[].note` + `[pause]` |
| **Reversible motion** — going back plays the beat backwards at 2.4× | Back never jumps; the presenter can re-explain | engine behaviour: back plays the arriving transition reversed |
| **Advance during a transition speeds it up 3.5×; key-repeat ignored** | The presenter never waits and never skips two by accident | engine behaviour (same 3.5×) |
| Keys: → next, ← back, Home/End, F full screen, **A play by itself**, M sound, **N notes, P notes in a second window**, O overview, ? help, **B black screen**, `#scene-beat` deep link, cursor hides when idle, warm-up loading bar | A complete presenter toolkit | `P`, `N`, `O`, `?`, `B`/`.`, Home/End, deep links, idle cursor hides (no autoplay, no sound) |
| Only the current and next scenes stay on the GPU ("parking") | Smooth on a laptop | (WebGL only) |
| Fallback message when WebGL 2 is missing | Fails honestly | — |
Weak spots: 5 MB, text is drawn into WebGL (not selectable, not readable by screen readers, no RTL),
every scene is hand-coded — it can't be generated from a blueprint.

## 3. kareimgazer.github.io — a personal portfolio, not a talk
Only a scrolling logo strip and a sliding nav drawer. Nothing to copy for decks beyond restraint:
a few short transforms (300 ms, `cubic-bezier(.5,0,.5,1)`).

## What we take, and why not the libraries themselves
- **impress.js / Prezi** → our *canvas mode*: slides placed in one space (x, y, scale, rotate,
  optional 3D tilt), the camera flies between them, the overview *is* the map. Built natively on CSS
  transforms so text stays real text: selectable, accessible, RTL, crisp at any zoom, offline.
- **reveal.js** → fragments (our reveals), auto-animate (our `morph`, FLIP on shared ids), speaker
  view (our presenter window), 2D navigation (our `links` + history).
- **Three.js** → the right tool for a hand-made scene (deck #2). It cannot be generated from a
  blueprint and costs readability, so it is *not* our base layer. Reserved for a future
  `exhibit.type:"scene3d"` with a few presets, each with a still fallback for PDF/PPTX.
- **Slidev** → build-up diagrams, interactive widgets, URL per click, presenter view.

Rules these decks share, which the animator applies:
1. Motion explains: it builds, compares, continues, or zooms to a detail. Never decoration.
2. The presenter controls the pace (click to start each beat; no auto-advance unless asked).
3. Back is always safe; nothing is skipped by a double press.
4. The static version (PDF, reduced motion) still carries every point.
