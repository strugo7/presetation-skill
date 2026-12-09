# Themes — choose, preview, create

A theme (`design.theme`) is a whole look in one id: an 8-key palette, a display/body/mono trio,
Hebrew counterparts for Hebrew decks (`fontsHe`), a background kind and composition tokens. It is
applied by `blueprint_lib.normalise`, so every renderer (HTML, PPTX, PDF) gets it with no other
change. Anything written explicitly in `design` (palette keys, fonts, background, tokens) wins.

A theme is palette + type + background + tokens. It does **not** bring the source template's
illustrations, stickers or bespoke layouts; our layouts (statement, split, full-exhibit, big-number)
draw the slides. Say so when a user picks a theme for a signature graphic (pins, ribbons, daisies).

## Choosing
1. Shortlist from metadata, not by reading every theme:
   `python3 "${CLAUDE_PLUGIN_ROOT}/shared/themes/theme_tool.py" list [--scheme=dark] [--mood=editorial]`
   (`--json` adds tagline, mood, tone, formality, bestFor, avoidFor).
2. Match formality and audience first, mood second. Board / legal / healthcare: calm, high-formality
   themes (`signal`, `cartesian`, `editorial-forest`, `monochrome`, `blue-professional`). Students and
   workshops: `soft-editorial`, `creative-mode`, `daisy-days`, `capsule`. Launch / keynote: `pink-script`,
   `neo-grid-bold`, `bold-poster`, `studio`, `emerald-editorial`. Tech talks: `8-bit-orbit`, `cobalt-grid`,
   `broadside`, `raw-grid`.
3. Hebrew decks: every theme has `fontsHe`; check the cover title reads well (condensed or pixel faces
   map to Karantina / IBM Plex Sans Hebrew, serif to Frank Ruhl Libre / Bellefair).
4. Write `"design": {"theme": "<id>"}` and remove `system`/`fonts`/`fontPairing`/`palette` you don't
   mean to override.

## Previewing on the user's own slides
```bash
python3 "${CLAUDE_PLUGIN_ROOT}/shared/preview_directions.py" blueprint.json previews/ --themes=a,b,c --png
```
Up to 12 themes (a gallery) or mix with `--systems=`. Same rules as direction previews: real content,
every reveal shown, names only on the comparison page.

## Creating a new theme (the user's own look)
Make one when no shipped theme fits the brand or the user asks for "our own design".
1. Decide the thesis in one line (e.g. "chalk green on recycled paper, friendly slab titles").
2. Start from the nearest theme and override, or start neutral:
   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/shared/themes/theme_tool.py" new campus-green --name="Campus Green" \
     --from=soft-editorial --palette=accent=1F6F5C,accent2=D9822B,dark=17322B \
     --fonts=display=Zilla Slab,body=Work Sans --fonts-he=display=Suez One,body=Assistant \
     --background=paper --tokens=radius=18,titleWeight=700
   ```
   Saved to `~/.presentation-studio/themes/<id>.json` (or `--dir=<deck>/themes` to keep it with the
   deck). Fonts must come from `shared/fonts/catalog.json` to embed offline.
3. Palette roles: `bg` light canvas (for dark-scheme themes the dark canvas), `bgAlt` panels,
   `ink` text, `mute` secondary text, `accent` text-safe accent (≥ 3:1 on `bg`), `accent2` the loud
   fill colour (may be pastel or neon), `hair` rules, `dark` the ground of dark slides (white text on
   it ≥ 4.5:1). `theme_tool.py check <file>` reports contrast and unknown fonts.
4. Preview it with `--themes=<id>` next to its parent, then set `design.theme`.

## Shipped themes
| id | scheme | display font → Hebrew | mood |
|---|---|---|---|
| `8-bit-orbit` | dark | Tektur → he: IBM Plex Sans Hebrew | retro-tech, playful, cyberpunk |
| `biennale-yellow` | light | Instrument Serif → he: Frank Ruhl Libre | editorial, atmospheric, warm |
| `block-frame` | light | Inter → he: Heebo | bold, playful, graphic |
| `blue-professional` | light | Space Grotesk → he: Heebo | professional, modern, calm |
| `bold-poster` | light | Shrikhand → he: Secular One | bold, editorial, loud |
| `broadside` | dark | Barlow → he: Heebo | editorial, dramatic, loud |
| `capsule` | light | Bodoni Moda → he: Frank Ruhl Libre | playful, modern, warm |
| `cartesian` | light | Playfair Display → he: Frank Ruhl Libre | quiet, considered, elegant |
| `cobalt-grid` | light | Newsreader → he: Frank Ruhl Libre | editorial, design-research, studious |
| `coral` | mixed | Bebas Neue → he: Karantina | bold, warm, modern |
| `creative-mode` | light | Archivo Black → he: Secular One | creative, confident, playful |
| `daisy-days` | light | Fredoka → he: Fredoka | cheerful, playful, warm |
| `editorial-forest` | mixed | Source Serif 4 → he: Frank Ruhl Libre | editorial, quiet, considered |
| `editorial-tri-tone` | mixed | Bricolage Grotesque → he: Rubik | editorial, warm, intentional |
| `emerald-editorial` | mixed | Bodoni Moda → he: Frank Ruhl Libre | editorial, considered, confident |
| `grove` | mixed | Playfair Display → he: Frank Ruhl Libre | organic, considered, warm |
| `long-table` | light | Bricolage Grotesque → he: Rubik | warm, intimate, modern |
| `mat` | mixed | Bricolage Grotesque → he: Rubik | warm-modern, considered, tactile |
| `monochrome` | light | Jost → he: Heebo | restrained, literary, archival |
| `neo-grid-bold` | light | Space Grotesk → he: Heebo | confident, punchy, editorial |
| `peoples-platform` | light | Alfa Slab One → he: Suez One | activist, loud, graphic |
| `pin-and-paper` | light | Space Grotesk → he: Heebo | crafted, handmade, warm |
| `pink-script` | dark | DM Serif Display → he: Frank Ruhl Libre | nocturnal, moody, intentional |
| `playful` | light | Syne → he: Rubik | warm, approachable, indie |
| `raw-grid` | light | Inter → he: Heebo | raw, punchy, energetic |
| `retro-windows` | light | Inter → he: Heebo | nostalgic, retro, geeky |
| `retro-zine` | light | Bebas Neue → he: Karantina | crafted, lo-fi, underground |
| `sakura-chroma` | light | Big Shoulders Display → he: Karantina | retro, playful, kawaii-tech |
| `scatterbrain` | light | Shrikhand → he: Secular One | playful, creative, warm |
| `signal` | mixed | Source Serif 4 → he: Frank Ruhl Libre | institutional, trustworthy, considered |
| `soft-editorial` | light | Cormorant Garamond → he: Bellefair | literary, elegant, quiet |
| `stencil-tablet` | light | Stardos Stencil → he: Secular One | archival, earthy, tactile |
| `studio` | dark | Barlow → he: Heebo | electric, bold, graphic |
| `vellum` | dark | Cormorant Garamond → he: Bellefair | scholarly, literary, considered |
