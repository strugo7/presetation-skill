# Component gallery

One Hebrew deck ("from curiosity to routine: how a team adopts an AI tool", sample content) that shows
the visual library side by side, so a designer can point at a look instead of describing it:

- **Diagram looks** — steps as `chevrons`, `stairs`, `path`, `numbered`, `arrows`, `circles`, `cards`;
  and `cycle`, `hub`, `pyramid`, `funnel`, `matrix`, `venn`, `layers`, `stats`, `compare`, `iceberg`.
  Every one builds item by item (`animation.build:"steps"`), with the same number of clicks in HTML and PPTX.
- **Backgrounds** — a deck default (`design.background`: gradient on light slides, mesh on dark) and
  per-slide overrides (dots, topo, paper, spotlight, waves, blueprint, grid), with `generative` aurora
  on the cover and particles on the close.
- **Fonts** — `design.fontPairing: "friendly"` (Rubik). Change it to `poster`, `editorial`, `playful`…
  and rebuild to compare.

```bash
./build.sh        # -> build/gallery-he-html/index.html, build/gallery-he.pptx, build/gallery-he.pdf
```
