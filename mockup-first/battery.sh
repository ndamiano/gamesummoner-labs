#!/usr/bin/env bash
# The chain without compare, one label after another: plan, build, look, picture. A label that
# fails a step is left where it stopped and the next label starts.
# usage: MOCKUP_PRIVATE=0 labs/mockup-first/battery.sh lighthouse lostfound bee goat
set -u
cd "$(dirname "$0")/../.."
LOG=labs/mockup-first/battery.log
for label in "$@"; do
  for step in plan build look picture; do
    echo "== $(date '+%F %T') $label $step" >> "$LOG"
    if ! venv/bin/python labs/mockup-first/build.py "$step" "$label" >> "labs/mockup-first/$label/battery.log" 2>&1; then
      echo "!! $(date '+%F %T') $label $step FAILED" >> "$LOG"
      break
    fi
  done
done
echo "== $(date '+%F %T') battery done" >> "$LOG"
