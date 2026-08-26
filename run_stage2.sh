#!/usr/bin/env bash
# Stage-2 verification driver for param_search survivors (Point #3 follow-up).
# Cross-platform callers should invoke `python tools/run_stage2.py`; this shell
# wrapper remains a thin POSIX convenience layer.
#
# Prereq: V4tl0T (tools/param_search.py) has finished and written
#   replay_catalog/references/param_search.json
#
# Usage:
#   ./run_stage2.sh            # canonical frozen-pool gate on top-8 survivors
#   ./run_stage2.sh live       # expanded top-live replay pool (wider CI)
#   ./run_stage2.sh file /path/to/opponent_main.py   # strong file opponent
#   TOPK=12 ./run_stage2.sh    # verify more survivors
#
# Outputs:
#   replay_catalog/references/stage2_report.json   (ranked verdicts)
#   replay_catalog/references/stage2_best.json      (single best combo, if any)
set -euo pipefail
cd "$(dirname "$0")"

SEARCH_JSON="${SEARCH_JSON:-replay_catalog/references/param_search.json}"
if [ ! -f "$SEARCH_JSON" ]; then
  echo "ERROR: $SEARCH_JSON missing -- run param_search.py (V4tl0T) first." >&2
  exit 1
fi

TOPK="${TOPK:-8}"
MODE="${1:-pool}"
FILE_OPP="${2:-}"
OUT="replay_catalog/references/stage2_report.json"
BEST="replay_catalog/references/stage2_best.json"

case "$MODE" in
  pool) EXTRA="" ;;
  live) EXTRA="--max-live 12" ;;
  file)
    if [ -z "$FILE_OPP" ]; then echo "ERROR: file mode needs an opponent path" >&2; exit 1; fi
    EXTRA="--file-opponent $FILE_OPP" ;;
  *) echo "ERROR: unknown mode $MODE" >&2; exit 1 ;;
esac

echo "=== Stage-2: mode=$MODE top-k=$TOPK opponents-from=$SEARCH_JSON ==="
.venv/bin/python tools/stage2_verify.py \
  --search-json "$SEARCH_JSON" \
  --top-k "$TOPK" \
  --mode "$MODE" $EXTRA \
  --output "$OUT" \
  --best-json "$BEST"

echo "=== Stage-2 done. Report: $OUT ==="
