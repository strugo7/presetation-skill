---
description: Open Presentation Studio — a local web editor to edit slide text and speaker notes and pick a theme, fonts and colours, with a live preview.
---

Launch the local studio for the deck the user names (or the `blueprint.json` in the current project;
if there are several, ask which). Follow `skills/presentation-studio/references/studio.md`.

1. Find the blueprint. If none exists yet, offer to build one first with the presentation-studio pipeline.
2. Run it in the background (it serves until stopped):
   `python3 "${CLAUDE_PLUGIN_ROOT}/shared/studio/server.py" <blueprint.json> [assets_dir]`
   It prints the URL (default http://127.0.0.1:8765/) and opens the browser; pass `--no-browser` on a
   remote machine and give the user the URL instead.
3. Tell the user what they can do there (edit kicker / action title / bullets / notes per slide, reorder,
   duplicate or delete slides, pick one of 34+ themes or a system, fonts, palette, background, save their
   own theme) and that every change is saved to the blueprint on disk.
4. When they come back, re-read `blueprint.json` before changing anything: the studio may have edited it.
   Rebuild the formats they want (build-html / build-pptx / build-pdf) from the saved file.

Deck / request:
$ARGUMENTS
