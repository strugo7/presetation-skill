#!/usr/bin/env bash
# Build the server-programming lecture (HTML, PPTX, PDF) into examples/server-crud/build/ (git-ignored).
# The code on the slides is read from code/ and syntax-checked by the validator; run the project's tests first.
set -euo pipefail
cd "$(dirname "$0")"
S=../../shared
if [ -d code/node_modules ]; then (cd code && npm test >/dev/null && echo "project tests: ok"); node ../../tests/playground_parity.js code >/dev/null 2>&1 && node ../../tests/playground_parity.js rooms ../../tests/parity/rooms.json >/dev/null 2>&1 && echo "lab = real server: ok"; fi
mkdir -p build
python3 $S/validate_blueprint.py server-crud-he.blueprint.json
python3 $S/render_html.py server-crud-he.blueprint.json build/html .
python3 $S/render_pptx.py server-crud-he.blueprint.json build/server-crud-he.pptx .
python3 $S/render_pdf.py  server-crud-he.blueprint.json build/server-crud-he.pdf . --from=html
