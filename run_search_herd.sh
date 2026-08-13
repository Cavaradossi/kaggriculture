#!/usr/bin/env bash
# Corrected "force" parameter search (Point #3) — includes the REAL herd lever.
#
# The first search (V4tl0T) used DEFAULT_GRID which swept `cow_branch_animals`
# but never swept `yarn_branch_animals` DOWN from 18. Since production runs the
# YARN branch (YARN_STORE shop), `yarn_branch_animals=18` was the live value and
# the search missed the dominant herd-size lever (see docs/HERD_SIZE_LEVER.md).
#
# This run uses grid_herd_fix.json which adds yarn_branch_animals ∈ {12,14,16,18},
# so the optimal herd size is now in range. Run AFTER V4tl0T finishes to avoid
# CPU contention.
set -euo pipefail
cd "$(dirname "$0")"
SEEDS="${SEEDS:-0,1,2,3,4,5}"
OUT="${OUT:-replay_catalog/references/param_search_herd.json}"
echo "launching corrected herd-aware search: seeds=$SEEDS out=$OUT"
.venv/bin/python tools/param_search.py --grid replay_catalog/references/grid_herd_fix.json \
  --seeds "$SEEDS" --output "$OUT" 2>&1 | grep -v "Loading environment\|BUILD_ID"
echo "done -> $OUT ; next: ./run_stage2.sh live  (or --mode file <opponent>)"
