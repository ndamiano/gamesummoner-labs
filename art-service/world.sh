#!/bin/bash
# Lab: run every step of world.py on one run dir and lay each room's concept beside the room built from the asset set, into out/shots/<name>-*.png.
cd "$(dirname "$0")"
V=../../venv/bin/python
for step in plan concept read asks; do $V world.py out/$1 $step || exit 1; done
$V asset.py out/$1/requests.json out/$1/art | tail -4
$V world.py out/$1 ground && $V world.py out/$1 build && $V - <<P
import json
from PIL import Image
run="out/$1"; rooms=json.load(open(run+"/rooms.json")); s=json.load(open(run+"/art/state.json"))
for r in rooms:
    ims=[Image.open(f"{run}/{r['id']}.concept.{r['concept']}.png"), Image.open(f"{run}/{r['id']}.built.png"), Image.open(f"{run}/{r['id']}.unlit.png")]
    ims=[x.resize((round(x.width*600/x.height),600)) for x in ims]
    sh=Image.new("RGB",(sum(i.width for i in ims)+20,600),(20,20,20)); x=0
    for i in ims: sh.paste(i,(x,0)); x+=i.width+10
    sh.save(f"out/shots/$1-{r['id']}.png")
sh=Image.new("RGB",(6*210,((len(s)+5)//6)*210),(128,128,128))
for i,k in enumerate(s):
    im=Image.open(s[k]["asset"]).convert("RGBA"); im.thumbnail((200,200)); sh.paste(im,(i%6*210+5,i//6*210+5),im)
sh.save("out/shots/$1-set.png")
P
