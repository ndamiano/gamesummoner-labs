"""Lab: score a judge run against the pictures known wrong before the run."""
import json, sys

WRONG = {"orig/brass", "orig/villager-fisher", "orig/orla", "orig/anvil", "orig/lantern-post", "orig/banner", "orig/tree-ash",
         "r1/brass.41", "r1/brass.42"}
rows = [json.loads(line) for line in open(sys.argv[1], encoding="utf-8")]
rejected = [r for r in rows if not (r.get("match") is True and r.get("whole") is True)]
caught = [r["name"] for r in rejected if r["name"] in WRONG]
print("rows", len(rows), "| wrong caught", len(caught), "of", len(WRONG & {r["name"] for r in rows}),
      "| good rejected", len(rejected) - len(caught), "of", len([r for r in rows if r["name"] not in WRONG]))
print("missed:", sorted(WRONG & {r["name"] for r in rows} - set(caught)))
for r in rejected:
    if r["name"] not in WRONG:
        print(" ", r["name"], "| match", r.get("match"), "whole", r.get("whole"), "|", r.get("problem", r.get("unparsed", ""))[:150])
