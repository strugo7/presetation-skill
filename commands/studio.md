---
description: Open Presentation Studio — a local web app to plan a deck with Claude (topic, uploads, chat), build it, then edit slide text, notes and design with a live preview.
---

Launch the local studio. Follow `skills/presentation-studio/references/studio.md`.

1. If the user names a deck (or wants to edit the `blueprint.json` in this project), pass it; otherwise
   start with no argument — the home screen lets them start a new presentation (topic, files, a planning
   chat with Claude, build) or open an earlier one.
2. Run it in the background (it serves until stopped):
   `python3 "${CLAUDE_PLUGIN_ROOT}/shared/studio/server.py" [blueprint.json [assets_dir]]`
   It prints the URL (default http://127.0.0.1:8765/) and opens the browser; pass `--no-browser` on a
   remote machine and give the user the URL instead.
3. Tell the user what they can do there (plan with Claude and build; ask Claude to change a slide or make a
   theme from a description; export PPTX / PDF / HTML; edit kicker / action title / bullets / notes per slide, reorder,
   duplicate or delete slides, pick one of 34+ themes or a system, fonts, palette, background, save their
   own theme) and that every change is saved to the blueprint on disk.
4. When they come back, re-read `blueprint.json` before changing anything: the studio may have edited it.
   Rebuild the formats they want (build-html / build-pptx / build-pdf) from the saved file.

Deck / request:
$ARGUMENTS
