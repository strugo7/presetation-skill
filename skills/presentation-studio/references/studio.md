# Presentation Studio (local web editor)

A shell over the same `blueprint.json` the agents write. It never re-implements a skill: text and
design edits are written straight into the blueprint and previewed with `render_html.py`.

```bash
python3 shared/studio/server.py path/to/blueprint.json [assets_dir] [--port=8765] [--no-browser]
```

- Standard library only; binds `127.0.0.1`, answers only to `localhost` hosts, and mutating requests
  need the `X-Studio: 1` header (blocks cross-site posts). Stop with Ctrl+C.
- **Slide tab:** slide list, live 16:9 preview (the real HTML build; follows the selected slide),
  speaker-notes strip, and fields: role, layout, dark, kicker, action title (word count), up to 4
  bullets, exhibit caption, speaker notes (words + speaking time). Move / duplicate / delete slides
  (`sections[].slideIds` kept in step). Undo/redo (Ctrl+Z outside text fields).
- **Design tab:** theme gallery (shipped + user themes; filters light/dark/mine, search), design
  system, font pairing, per-role font overrides (Hebrew-capable fonts marked), the 8 palette roles,
  background kind, and **save as my theme** (checked with `theme_errors`, written to
  `~/.presentation-studio/themes/` or the deck's `themes/`). Picking a theme clears explicit
  palette / fonts / pairing / background / tokens so the theme applies whole; edits after that are
  explicit overrides on top of it.
- **Saving:** every change is debounced (0.6 s), validated with `blueprint_lib.validate` (refused
  edits show the errors and leave the file untouched), written atomically, and the first save keeps
  `blueprint.bak.json`. If the file changed on disk meanwhile (e.g. Claude edited it), the studio
  asks before loading the new version — nothing is overwritten silently.

## Working with Claude alongside it
- The studio and the agents share the file. Before changing a deck the user has been editing in the
  studio, re-read `blueprint.json`; write whole valid JSON (the studio reloads on conflict).
- New themes from a description: use the deck-designer method and `shared/themes/theme_tool.py new …`;
  they appear in the studio's gallery on reload.
- Exports are the normal builders (`build-html`, `build-pptx`, `build-pdf`) run on the saved file.

## API (for scripting / tests)
`GET /api/deck` · `PUT /api/deck {blueprint, baseVersion}` (200 · 409 conflict · 422 invalid) ·
`GET /api/preview[?wait=1]` · `GET /api/options` · `POST /api/themes {theme, scope}` ·
`/preview/<n>/index.html` · `/fonts.css`.
