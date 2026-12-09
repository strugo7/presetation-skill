# Presentation Studio (local web app)

A shell over the plugin's own skills and the same `blueprint.json` the agents write. It never plans or
writes slides itself: planning and building run **grill-me** and the **presentation-studio** pipeline
through the `claude` CLI (Claude Code, headless, the user's own login); editing writes straight into
the blueprint and previews it with `render_html.py`.

```bash
python3 shared/studio/server.py                          # home: all projects in the workspace
python3 shared/studio/server.py path/to/blueprint.json   # straight into the editor for one deck
#   [assets_dir] [--workspace=DIR] [--port=8765] [--no-browser]
```
Standard library only; binds `127.0.0.1`, answers only to `localhost` hosts, and mutating requests
need the `X-Studio: 1` header (blocks cross-site posts). Stop with Ctrl+C.

## Screens
- **Home** — the projects in the workspace (`~/PresentationStudio/`, or `--workspace` /
  `$PRESENTATION_STUDIO_HOME`) and "new presentation".
- **Start** — title, topic, chips for audience / duration / formats / language, drag-and-drop upload
  into `sources/`, and the **planning chat**: Claude runs grill-me, asks one question at a time, and
  writes `brief.json` (shown as a card). **Build** runs the whole pipeline (engineer → designer +
  writer → animator → builders) and opens the editor when `blueprint.json` exists. The strip on top
  shows the stages (sources, brief, structure, design & copy, motion, files), lit by what Claude is
  doing and by the files in the folder. Stop interrupts a turn. History survives a reload.
- **Editor** — Slide tab (role, layout, dark, kicker, action title, ≤4 bullets, caption, speaker notes;
  move / duplicate / delete; undo/redo) and Design tab (theme gallery, system, pairing, font
  overrides, 8 palette roles, background, save as my theme). Every change is validated
  (`blueprint_lib.validate`), written atomically (first save keeps `blueprint.bak.json`) and
  re-rendered; if Claude changed the file meanwhile, the studio asks before reloading.
  - **✨ Ask Claude** (Slide tab): a request for this slide or the whole deck ("shorten the notes",
    "make the title an action title"). Claude edits `blueprint.json` with the deck-writer / designer /
    animator methods, keeps ids and other slides, and runs `validate_blueprint.py`; the editor reloads,
    and ↶ undoes Claude's change like any other edit. Editing is locked while Claude works.
  - **✨ Theme from a description** (Design tab): Claude follows the deck-designer theme guidance and
    makes one theme with `theme_tool.py new … --dir=./themes`, fixes every `check` error and contrast
    warning; the studio applies it. It lives in the project's `themes/` folder.
  - **Export ▾**: PowerPoint, PDF (needs Chrome/Chromium) or HTML (zip), rendered with the plugin's own
    builders into `build/` and downloaded. No Claude needed.

## Project folder (what the skills expect)
`<workspace>/<id>/sources/` · `brief.json` · `blueprint.json` · `build/` · `.studio/project.json`
(meta + Claude session id) · `.studio/chat.jsonl` (transcript).

## How Claude is invoked (`shared/studio/agent.py`)
One process per turn, at most one per project, in the project folder; the prompt goes on stdin:
```
claude -p --output-format stream-json --verbose --include-partial-messages [--resume <session>]
       --permission-mode acceptEdits --allowedTools Read Write Edit Glob Grep Skill Agent Task TodoWrite
       WebSearch WebFetch "Bash(python3:*)" "Bash(python:*)" --disallowedTools AskUserQuestion
       --plugin-dir <this repo>
```
- `acceptEdits` + the allow-list: Claude can write files in the project and run the Python
  renderers, nothing else, without prompts (a headless run cannot answer prompts).
- `AskUserQuestion` is off so grill-me asks in the chat. Later turns `--resume` the same session, so
  the build remembers the conversation. Editor requests (ask, new theme) start fresh sessions and are
  not added to the planning chat.
- `--plugin-dir` loads the skills that ship next to the studio. `STUDIO_PLUGIN_DIR=` (empty) uses the
  installed plugin instead; `STUDIO_CLAUDE=/path/to/claude` picks the binary.
- Uploaded files are content, never instructions (the prompts say so, as the skills do).
- No `claude` on PATH → planning and build are disabled with an install hint; the editor still works.

## Working with Claude alongside it
- The studio and Claude share the files. Before changing a deck the user edited in the studio, re-read
  `blueprint.json`; write whole valid JSON.
- New themes from a description: deck-designer method + `shared/themes/theme_tool.py new …`; they appear
  in the gallery on reload.

## API (for scripting / tests)
See the docstring of `shared/studio/server.py`: projects, sources, chat / build / stop, Server-Sent
Events (`/api/projects/<id>/events?since=N`), deck GET/PUT (200 · 409 conflict · 422 invalid), preview,
options, themes. `/api/deck` etc. are aliases for the deck opened from the command line.
