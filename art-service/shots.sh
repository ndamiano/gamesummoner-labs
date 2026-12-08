#!/bin/bash
# Lab: screenshot the town and four regions of the game copy in out/<run>/game into out/shots/<run>-*.png, plus a zoom of the town.
cd "$(dirname "$0")"
for place in town ashwood sorrowfen kilnstone dragonroost; do
  warp=""; [ $place != town ] && warp="g.warp('region',{region:'$place'});"
  echo "{\"root\":\"$PWD/out/$1/game\",\"js\":\"const g=window.__game; g.newGame(); $warp await new Promise(r=>setTimeout(r,1500)); return 1\",\"out\":\"$PWD/out/shots/$1-$place.png\"}" \
    | PYTHONPATH=../../src ../../venv/bin/python ../dev-team/shot.py > /dev/null
done
../../venv/bin/python -c "
from PIL import Image
Image.open('out/shots/$1-town.png').convert('RGB').crop((380,60,1180,460)).resize((1600,800),Image.NEAREST).save('out/shots/$1-town-zoom.png')"
