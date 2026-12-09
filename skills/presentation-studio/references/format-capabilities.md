# Format capabilities — the single matrix every builder points to

What each output does with the same `blueprint.json`. "Local" = works with this repo's renderers and
no network. "Conversion" = needs another app. "User action" = a step the user must take. Update this
file (and only this file) when a renderer gains or loses a capability.

Verified in this repo's tests: HTML, PPTX (structure via python-pptx, visuals via LibreOffice), PDF (both
routes). Keynote and Google Slides are **not** verifiable here: they depend on the user's Mac or Google
account and must be checked in the target environment.

Motion rows were re-checked against the renderer code (and in Chromium) on 2026-12-07. "Not built" means the blueprint
field is accepted and validated but no builder acts on it yet. Don't promise it to the user.

## Matrix

| Capability | HTML (`render_html.py`) | PowerPoint (`render_pptx.py`) | PDF (`render_pdf.py`) | Keynote / Google Slides (via PPTX) |
|---|---|---|---|---|
| **Layouts** (`statement`, `split`, `full-exhibit`, `big-number`) + design tokens | Local | Local | Local (both routes) | Survive import as static shapes |
| **Charts** column / bar / line / scatter | Local inline SVG | Local native, editable chart (same values, units, series names) | html route: SVG; pptx route: LibreOffice renders the native chart (the `pptx_to_html` fallback drops charts) | Keynote re-renders native charts; Slides may turn them into images |
| Unsupported chart kind | Table + note | Table | Table | Table |
| **Diagrams** chain / timeline / sequence | Local SVG/HTML | Local shapes + connectors | Local | Shapes survive; check arrowheads |
| **Code** (`exhibit.type` "code", from a project file) | Local: highlighted, LTR, line numbers, one click per step (focus + note), explain tooltips, copy | Highlighted native text, LTR; step notes go to the speaker notes | Static: every step note listed under the code | Text survives; colours kept |
| **API playground** (`exhibit.type` "playground") | Local: the project's own files run in the page (Express shim + in-memory SQL), trace + live table, variant toggle | Table of presets with real responses (computed at build time by the same engine; needs `node`) | Same table | Table survives |
| **Navigation** | Camera flight (grid, hub or **canvas**: slides placed in one space, rotated/scaled, details nested inside slides, optional 3D tilt); map (`M`), overview (`O`); hub tiles and `links` are buttons; `1–9` follow a link, `U` returns to the same slide and step; `#slide/step` deep links; `Home`/`End` | Linear; Sections + map slide when `navigation.mode` is `zoom` or `canvas`; agenda tiles and `links` are hyperlinks (`back` = last slide viewed). **User action:** Insert → Zoom → Section Zoom (2 clicks) for a real zoom | Logical reading order, one page per slide | Morph → Magic Move (imperfect) in Keynote, fade in Slides; Zoom does not import. **User action:** check every link after import |
| **Quiz** (`correctOptionId`) | Radio buttons with local feedback, "reveal answer", focus kept on the control; Enter/Space/arrows inside the quiz never move the deck | Options are shapes hyperlinked to a generated **answer slide** (`answerPlacement`: next-slide / appendix / inline); presenter cue in notes | Question page, then answer page per `answerPlacement` (`self-read` defaults to inline) | Links usually survive in Keynote; Slides keeps internal links in most cases. Verify |
| **Poll** | Local single-device tally, labelled "local poll". A multi-device class poll needs a real collection service (not built in) | Static options + presenter cue (show of hands / external tool) | Static options | Static |
| **Question / activity** | Prompt card | Prompt card | Prompt card | Prompt card |
| **Demo** | Screenshot (`assetRef`) and/or safe link (`url`) | Screenshot + hyperlink run | Screenshot + printed link | Screenshot; link usually kept |
| **Transitions** (`animation.transition`) | `zoom`/unset → camera flight; `fade`; `push` (mirrored in RTL); `morph` → shared title/kicker/number/nodes/bullets/images fly (FLIP), rest cross-fades; `none`. Back plays the arriving transition reversed | `morph` → Morph (`p159:morph`, fade fallback); `fade`; `push` (`dir` by RTL); zoom mode → Morph, canvas mode → fade on every slide after the first. Kicker/title/big number/section numeral share names across slides so they match | n/a | Morph → Magic Move (imperfect) / fade |
| **Reveals** (`animation.reveals`) | Click-stepped; `build:"steps"` adds one click per diagram node/event/message/library part; `strike` bullets are struck on the next click | Click-stepped fade entrances (`p:timing`), bullets by paragraph; struck text; diagram-library parts build one per click (same count as HTML). **Not built:** classic chain/timeline/sequence build-up | Everything shown (print forces final state), struck text struck | Keynote keeps most builds; Slides drops them |
| **Region zoom** (reveal `zoom` `{x,y,w,h}`) | Camera zooms into that part of the exhibit for that click | **Not built** (manual crop or morph) | Full exhibit | — |
| **Presenter tools** | `P` presenter window (slide, cue for this click from `reveals[].note`, notes, next, timer, clock; keys drive the deck), `N` notes, `B`/`.` black, `?` keys, key-repeat ignored, a press during motion speeds it up | Presenter view (notes); step cues only if written into `speakerNotes` | — | Presenter notes |
| **Exhibit emphasis** | `highlight` bar/point in `accent2`; `annotate` is not drawn (planning note) | Same: `highlight` point coloured; `annotate` not drawn | Same as source route | Kept as chart formatting |
| **Reduced motion** | `prefers-reduced-motion` + `meta.accessibility.reducedMotion` + `R`/Motion toggle: no camera flight or transition, reveals fade only, no Ken Burns | `meta.accessibility.reducedMotion` → no click builds (transitions kept) | n/a | n/a |
| **Sources & credits** | Footer citation per slide + generated sources page with readable links (`rel="noopener"`) | Footer citation + sources slide with hyperlinks | Printed, links clickable on the html route | Kept as text; links usually kept |
| **Alt text** | `alt` on images, `aria-label` on charts | `descr` on pictures | Tagged-PDF quality depends on Chrome | Usually kept |
| **Fonts** | Library of 31 OFL families (`design.fontPairing` / `design.fonts`), Hebrew + Latin subsets embedded (no CDN; opens offline) | Fonts *named*; install them from `shared/fonts/lib/` (woff2 → convert, or the family's Google Fonts download) or embed via File → Options → Save → Embed fonts; otherwise PowerPoint substitutes | Embedded | Install the font, or Keynote/Slides substitute; choose a Google Font for Slides |
| **RTL** | `dir="rtl"`; charts keep LTR axes with RTL labels; tables mirror column order | `rtl` + `cs` font + `lang` on every run; tables mirror | Same as the source route | Keynote good; Slides: check alignment of mixed Hebrew/English lines |
| **Speaker notes** | `N` key panel | Notes pane | Not printed | Kept |
| **Device frames** (`exhibit.device`, `devices`, `arrangement`, `loupe`) | Inline SVG: generic phone/tablet/laptop/browser, screenshot uncropped inside; row or overlap; round loupe | Editable shapes + picture (rounded screen corners); loupe = elliptical cropped picture | Same as source route | Shapes survive; check the screen corners |
| **Backgrounds** (`design.background`, `background.kind`) | 13 kinds as CSS/SVG (dots, paper, gradient, mesh, spotlight, topo, waves, halftone, blueprint…); `generative` presets animate on the active slide (canvas), still under reduced motion | Same look as a picture behind the slide (PNG from the same recipe); generative = still | Still | Picture background survives import |
| **Diagram library** (`exhibit.data.kind` / `style`) | SVG with wrapped, RTL text | Native editable shapes (freeforms, ovals, text boxes) | Static, final state | Shapes survive import; Slides may reflow text |
| **Photo / living background** | Photo behind a scrim; `background:"kenburns"` = slow drift (off under reduced motion); no video | Photo + scrim, still; video: insert manually | Still frame | — |
| **3D / WebGL scenes** | **Not built.** Canvas `depth` gives CSS 3D tilt with real text; a Three.js `scene3d` exhibit is a possible future type | — | — | — |

## Which export loses the least

- **Interactive talk, kiosk, async link, non-linear talk:** HTML (only format with live quiz feedback, camera/canvas navigation, region zoom and the presenter window).
- **Editable, corporate, projector:** PPTX.
- **Hand-in, email, print:** PDF from the **html route** (keeps charts, all reveal steps, answers,
  sources). Use the **pptx route** only when the PDF must mirror the PowerPoint, and prefer it with
  LibreOffice installed (the Chrome fallback drops native charts).
- **Keynote / Google Slides:** always from the PPTX; tell the user what degrades (row above).

## Fallback rules builders follow

1. Never show something wrong: an unsupported chart becomes a table, a missing image becomes a labelled
   placeholder with the alt text, an SVG with no raster `fallbackPath` becomes a placeholder in PPTX
   with a warning.
2. Meaning never lives only in motion or interaction: every quiz has a static answer path, every reveal
   is printed in PDF. A morph or zoom that shows a change has a label or kicker saying the same thing.
3. Report what was replaced in the hand-off message (the builders print warnings).
