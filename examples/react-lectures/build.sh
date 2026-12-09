#!/usr/bin/env bash
# Build both React lectures (HTML) into examples/react-lectures/build/ (git-ignored).
# The code on the slides is read from code/stages and syntax-checked by the validator.
# With node_modules present, the stages are tested and the live-demo bundles are rebuilt first;
# without it the committed bundles in code/bundles are used, so the HTML builds with python3 only.
set -euo pipefail
cd "$(dirname "$0")"
S=../../shared
if [ -d code/node_modules ]; then
  (cd code && npm test && npm run bundle >/dev/null && echo "bundles: ok")
fi
mkdir -p build
for n in 7 8; do
  python3 generators/bp_l$n.py >/dev/null            # the blueprints are generated; edit the generators
  python3 $S/validate_blueprint.py lecture$n-he.blueprint.json
  python3 $S/render_html.py lecture$n-he.blueprint.json build/lecture$n .
done
