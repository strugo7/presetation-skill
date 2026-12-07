#!/usr/bin/env bash
# Build the component gallery (HTML, PPTX, PDF) into examples/gallery/build/ (git-ignored).
set -euo pipefail
cd "$(dirname "$0")"
S=../../shared
mkdir -p build
python3 $S/validate_blueprint.py gallery-he.blueprint.json
python3 $S/render_html.py gallery-he.blueprint.json build/gallery-he-html .
python3 $S/render_pptx.py gallery-he.blueprint.json build/gallery-he.pptx .
python3 $S/render_pdf.py  gallery-he.blueprint.json build/gallery-he.pdf . --from=html
