#!/bin/bash
# Waits up to ten minutes for the run to end, a milestone to close beyond the count given, or a harness error, then prints where the run stands.
cd /home/nick/Documents/ai-agent-test/labs/studio/potion-shop-5
n=${1:-0}
closed() { python3 -c "import json; print(len(json.load(open('book.json')).get('closed') or []))" 2>/dev/null || echo 0; }
for i in $(seq 115); do
  [ -e outcome.json ] && break
  [ "$(closed)" -gt "$n" ] && break
  grep -aq "the turn raised" studio.log && break
  sleep 5
done
grep -a "milestone .* clos\|the turn raised" studio.log | tail -3 | cut -c1-300
cut -c60-150 run.json
python3 -c "
import json,collections
b=json.load(open('book.json')); print(collections.Counter(t['status'] for t in b['tickets']), 'closed', b.get('closed'), 'closing', bool(b.get('closing')))"
[ -e outcome.json ] && tr '\n' ' ' < outcome.json
