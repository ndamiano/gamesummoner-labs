from gen import render, NEG
N = NEG + ", leaves, leaf, plants, objects, thick outlines, photo, 3d render, glossy, pebbles, stones, rocks"
B = "hand-painted top-down game ground texture, {}, soft mottled brushwork with gentle tonal variation, muted storybook palette, filling the whole frame edge to edge"
for k, m in {"tile-void-2": "flat near-black shadowed rock face, almost featureless, smooth dark slate",
             "tile-lava-2": "cooling dark lava crust, near-black, a fine network of thin dull orange glowing veins",
             "tile-roost-3": "smooth charcoal volcanic stone, fine dark grey grain with faint dull orange specks",
             "tile-wall-stone": "plain grey stone masonry wall top, a regular grid of large square flat blocks with thin dark joints",
             "tile-plank-2": "weathered grey-brown timber floor, broad flat horizontal planks with soft grain and thin dark gaps"}.items():
    for s in (31, 32): render(B.format(m), N, s).save(f"raw/{k}.fix{s}.png")
