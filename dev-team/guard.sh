#!/bin/bash
# Keeps a dev-team run alive unattended: resumes a dead harness, and when Basalt's shared memory has grown and host RAM is short, stops the run, unloads the local models and resumes.
label=$1
cd /home/nick/Documents/ai-agent-test
D=labs/dev-team/$label; L=$D/team.log
say() { echo "[$(date +%T)] $*"; }
alive() { ps -eo args | grep -q "^[v]env/bin/python labs/dev-team/team.py \(start\|resume\) $label"; }
gb() { awk -v k="$1" '$1==k":"{print int($2/1048576)}' /proc/meminfo; }
ram() { echo "avail $(gb MemAvailable)G shmem $(gb Shmem)G"; }
resume() { (setsid nohup venv/bin/python labs/dev-team/team.py resume $label >> $L 2>&1 < /dev/null &); }
stop() {
  for p in $(ps -eo pid,args | awk -v l="$label" '$2=="venv/bin/python" && $3=="labs/dev-team/team.py" && $5==l{print $1}'); do kill -TERM $p; done
  sleep 5
  for p in $(ps -eo pid,args | grep "[s]cripts/local_gpu.py auto" | awk '{print $1}'); do kill -TERM $p; done
  for i in $(seq 60); do ps -eo args | grep -q "[s]cripts/local_gpu.py auto" || break; sleep 2; done
}
dead=0; beat=0
while true; do
  if [ -f $D/outcome.json ]; then say "RUN OVER: $(tr '\n' ' ' < $D/outcome.json | cut -c1-400)"; exit 0; fi
  if ! alive; then
    dead=$((dead+1))
    if [ $dead -gt 5 ]; then say "DEAD: harness gone, 5 resumes used, giving up"; exit 1; fi
    say "DEAD: harness gone with no outcome, resuming ($dead/5): $(tail -n 2 $L | cut -c1-200)"
    resume; sleep 90; continue
  fi
  if [ $(gb MemAvailable) -lt 4 ] || { [ $(gb Shmem) -gt 17 ] && [ $(gb MemAvailable) -lt 12 ]; }; then
    say "RECYCLE: $(ram); stopping the run and unloading the models"
    stop
    curl -s -m 60 -X POST localhost:5001/api/models/unload > /dev/null; curl -s -m 60 localhost:5001/unload > /dev/null
    for i in $(seq 60); do [ $(gb MemAvailable) -gt 30 ] && break; sleep 2; done
    say "RECYCLE: after unload $(ram); resuming"
    resume; sleep 90; continue
  fi
  age=$(( $(date +%s) - $(stat -c %Y $L) ))
  if [ $age -gt 900 ]; then
    say "STALL: team.log silent ${age}s; $(ram); stopping and resuming; last: $(tail -n 1 $L | cut -c1-160)"
    stop; resume; sleep 90; continue
  fi
  beat=$((beat+1))
  if [ $((beat % 40)) -eq 0 ]; then
    say "beat: $(grep -c ' turn ' $L) turns, $(grep -c '\[met\]' ~/output/runs/$(python3 -c "import json;print(json.load(open('$D/run.json'))['run'])" 2>/dev/null)/game/design/product/plan.md 2>/dev/null) met, $(grep -c . $D/blind.jsonl 2>/dev/null) blind, $(ram)"
  fi
  sleep 30
done
