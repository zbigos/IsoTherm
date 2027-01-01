#!/bin/bash
# Regenerate the schematic into hw/, then ERC, netlist, PDF, the drawing rules and the template overlap checker.
# Needs KICAD_TEMPLATE_TOOLS (a kicad-template-tools checkout) and kicad-cli (override with KICAD_CLI).
set -e
cd "$(dirname "$0")"
HW=$(realpath ..); CLI=${KICAD_CLI:-kicad-cli}
python3 build.py
$CLI sch erc --severity-all --format json $HW/IsoTherm.kicad_sch -o $HW/gen/erc.json >/dev/null
$CLI sch export pdf $HW/IsoTherm.kicad_sch -o $HW/IsoTherm.pdf >/dev/null
python3 rules.py $HW/*.kicad_sch
for f in $HW/hv.kicad_sch $HW/lv_*.kicad_sch; do
  echo "== overlap $(basename $f): $(python3 "$KICAD_TEMPLATE_TOOLS/tests/overlap.py" "$(realpath $f)" 2>&1 | grep -c touches || true)"
done
