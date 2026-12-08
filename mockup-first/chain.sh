#!/usr/bin/env bash
# One label through the given steps, stopping at the first failure. Logs to <label>/battery.log and
# the shared battery.log, like battery.sh, so one watcher covers both.
# usage: MOCKUP_PRIVATE=0 MOCKUP_SHARED_RUNNER=1 labs/mockup-first/chain.sh <label> plan build look picture
set -u
cd "$(dirname "$0")/../.."
label=$1; shift
LOG=labs/mockup-first/battery.log
for step in "$@"; do
  echo "== $(date '+%F %T') $label $step" >> "$LOG"
  if ! venv/bin/python labs/mockup-first/build.py "$step" "$label" >> "labs/mockup-first/$label/battery.log" 2>&1; then
    echo "!! $(date '+%F %T') $label $step FAILED" >> "$LOG"
    exit 1
  fi
done
echo "== $(date '+%F %T') $label done" >> "$LOG"
