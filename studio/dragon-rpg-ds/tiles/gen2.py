import json, sys
from gen import render, material, NEG
P = json.load(open('prompts.json'))
NEG3 = NEG + ", leaves, leaf, flowers, plants, objects, thick outlines, shadow, photo, 3d render, glossy"
def pos(s): return f"hand-painted top-down game ground texture, {material(s)}, soft mottled brushwork with gentle tonal variation, muted storybook palette, filling the whole frame edge to edge"
for k, e in P.items():
    for s in (21, 22):
        render(pos(e["subject"]), NEG3, s).save(f"raw/{k}.mid{s}.png")
    print(k, material(e["subject"]), flush=True)
