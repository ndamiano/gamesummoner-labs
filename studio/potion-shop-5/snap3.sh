#!/bin/bash
# Copies the build and the ticket book the first time the run's spend passes $3, without stopping the run.
D=/home/nick/Documents/ai-agent-test/labs/studio/potion-shop-5
until [ -e $D/outcome.json ]; do
  if python3 -c "import json,sys; sys.exit(0 if json.load(open('$D/run.json'))['usd']>=3 else 1)" 2>/dev/null; then
    cp -r ~/output/studio/potion-shop-5 ~/output/studio/potion-shop-5-usd3; cp $D/book.json $D/book-usd3.json; cp $D/run.json $D/run-usd3.json
    echo "[$(date +%T)] snapshot at \$3"; exit 0
  fi
  sleep 20
done
