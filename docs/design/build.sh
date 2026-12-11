#!/usr/bin/env bash
# Rebuild the design record: run every calculation script, then typeset every block note.
#   bash docs/design/build.sh            all blocks
#   bash docs/design/build.sh 05         one block (requirements always run first)
# Each calc/bNN_*.py writes calc/out/NN_numbers.tex; each tex/NN_*.tex \inputs it, so a PDF can never show a number
# its script did not produce. PDFs land in docs/design/.
set -u
D="$(cd "$(dirname "$0")" && pwd)"
ONLY="${1:-}"
python -X utf8 "$D/calc/requirements.py" > "$D/calc/out/requirements.log" 2>&1 || { echo "requirements.py failed"; exit 1; }
rc=0
for py in "$D"/calc/b[0-9][0-9]_*.py; do
  [ -e "$py" ] || continue
  n=$(basename "$py" | cut -c2-3)
  [ -n "$ONLY" ] && [ "$n" != "$ONLY" ] && continue
  base=$(basename "$py" .py)
  if ! python -X utf8 "$py" > "$D/calc/out/$base.log" 2>&1; then echo "$base.py failed (see calc/out/$base.log)"; rc=1; continue; fi
  for tex in "$D"/tex/${n}_*.tex; do
    [ -e "$tex" ] || continue
    (cd "$D/tex" && latexmk -pdf -interaction=nonstopmode -halt-on-error -outdir="$D/tex/build" "$(basename "$tex")" \
        > "$D/calc/out/$(basename "$tex" .tex)_latex.log" 2>&1) \
      && cp "$D/tex/build/$(basename "$tex" .tex).pdf" "$D/" && echo "built $(basename "$tex" .tex).pdf" \
      || { echo "latex failed: $(basename "$tex") (see calc/out/$(basename "$tex" .tex)_latex.log)"; rc=1; }
  done
done
exit $rc
