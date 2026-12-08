# art-service

Status: single-run
Control: `labs/studio` run `dragon-rpg-ds` (2026-11-19), its 70 image requests and the art it shipped
with; the hand repair of that art the same day (`labs/studio/dragon-rpg-ds/tiles/`).

## Purpose

The studio's creative lead asked for 70 images and the game shipped with what came back. Nick, on
playing it: "tiles look like absolute butt" and "The art style clash is pretty noticeable". Repaired
by hand the same day, with the same two graphs and the creative's own prompts, the art was fine. The
repair needed three things the image path does not have: rules about how a request becomes a prompt,
the size the picture is drawn at, and eyes. With eyes I caught a coin pickup that was a book, a
fisher that was a fish-man, coins that came out as wooden barrels, and five subjects sliced off at
the bottom of the frame. Nick: "what if the artist actually got good art?" and, of the image path,
"we probably need a better one". The August tile rounds reached the same place: "unattended runs
need a subject-match QC (cheap VLM check) per render".

## Hypothesis

Draft, mine, for Nick to reword. An image path that looks at each render beside its request, and
draws again when the two disagree, hands back the art the hand repair did, with nobody watching.

What is measured, in order:

1. Whether the eyes work. Flash-Next is shown 57 pictures whose verdict is already known, each
   beside its request: the 37 sprites the game shipped with and the 20 renders of the hand repair.
   Nine are wrong (list below, written before the run). The number is how many of the nine it
   rejects and how many of the other 48 it rejects.
2. Whether the loop works. The same 70 requests go through render, judge, and draw again, unattended,
   and the art is installed in a copy of the game. The number is how many requests end accepted and
   in how many renders; the read is Nick looking at the game.

Known wrong, before the run:

| Picture | What is wrong |
|---|---|
| orig/brass | a book with coins beside it, asked for three coins |
| orig/villager-fisher | a fish-headed creature, asked for a fisher |
| orig/orla | cut off at the thighs |
| orig/anvil | cut off at the bottom |
| orig/lantern-post | cut off at the bottom |
| orig/banner | cut off at the bottom |
| orig/tree-ash | cut off at the bottom |
| r1/brass.41 | a stack of wooden barrel lids, asked for brass coins |
| r1/brass.42 | the same |

An idea failure is eyes that cannot tell: fewer than six of the nine rejected, or more than ten of
the 48 good ones rejected, with the question reworded once. A loop built on those eyes would either
pass the fish-man or redraw forever.

## Setup

Local 5090. Eyes: Flash-Next on Basalt through llama-swap (`:5001`), one picture per call, the
question in `prompts/judge.txt` (a draft, mine). Renders: the product graphs on local ComfyUI,
started under `labs/rig-lab/safe`. One model on the card at a time.

    venv/bin/python labs/art-service/judge.py labs/art-service/out/known.json labs/art-service/out/known.jsonl

## Log

2026-11-19, eyes, question 1 (`out/judge-q1.txt`, rows `out/known-q1.jsonl`, 4m50s for 57). Rejected 9 of
the 9 known wrong and 35 of the 48 others. The descriptions in "shows" were accurate; the question
let "match" mean every clause of the request (view angle, "simple flat shapes", counts, small
details), so nearly everything failed on something. Over the line of ten; reworded once.

2026-11-19, eyes, question 2 (`out/judge-q2.txt`, rows `out/known-q2.jsonl`; "match" is only what
kind of thing it is). Rejected 8 of the 9 known wrong and 6 of the 48 others: inside both lines, the
eyes pass. Scored with `score.py` against the table above, unchanged. Looked at by eye afterwards:

| Picture | Verdict | By eye |
|---|---|---|
| r1/brass.42 | passed, known wrong | a miss: barrel lids read as "copper-colored coins" |
| orig/boss-gate | "a book instead of a door" | right: a door slab with a page block down one side; I missed it |
| orig/bell-furnace | chimney sliced at the top | right; I missed it |
| orig/sky-arch | not whole | cut flat at the right and bottom edges, so right, though the reason it gave (arch not bent) is not a cut |
| r1/banner.41, r1/banner.42 | pole sliced at the bottom | the pole does run flat off the bottom; the hand repair shipped .41, anchored at the feet |
| r1/brass.44 | "five coins" | wrong: three coins, fanned not stacked |

So of the six, three are defects the table did not have, two are a strict reading of a cut, and one
is a miscount. Question 1 also said ashshade has feet, widow has a face and the hero holds a
pickaxe; all three are true of the pictures and question 2 lets them through as small details.

2026-11-19, loop, run 1 started (`loop.py`, state `out/run1/state.json`, log `out/run1.log`). All 70
requests. Sprites: the creative's prompt plus a framing line by body (`prompts/frame-*.txt`), on a
canvas shaped like the box the game draws it in. Tiles: Flash-Next names the material
(`prompts/tile-material.txt`), which goes into `prompts/tile.txt`; the render is cut to one 32 px
tile with the same settings for every tile and judged as a field of repeats
(`prompts/judge-tile.txt`). The tile question has not been checked against known verdicts; only the
sprite question has. Up to three renders a request: seed 41, seed 42, then a prompt rewritten from
what the judge saw (`prompts/redraw.txt`). Every prompt file here is a draft, mine.

2026-11-20, eyes rescored against Nick. The known-wrong table was Claude's, and the other 48 were
"good" only by default. Nick labelled all 57 blind on his phone (`label.py`, `out/labels.json`): 10
not good. His labels and the table disagree on 11. He passed banner, lantern-post, tree-ash (cut at
the bottom) and both barrel-lid coin stacks; he failed boss-gate, cinderbat, hearth, hero-actor-2,
keeper and mill-wheel. Against his labels question 1 rejects 10 of 10 bad and 34 of 47 good;
question 2 rejects 5 of 10 bad and 9 of 47 good, missing cinderbat, hearth, hero-actor-2, keeper and
mill-wheel. So question 2 passed against Claude's labels and fails against Nick's. Question 1 named
the fault in four of the five misses (wrong prop, an added bonfire, wrong view, wheel not broken),
which question 2 was told to ignore. Nick, on the set: "for the most part, these are (mostly) all
good. The issue comes from their intended purpose. They're not good *as a game asset*". Nothing in
the path checks that: each picture is drawn alone at 1024 px with no reference to the others and
judged alone at 768 px, and the game draws it at 20 to 56 px. Run 1 was already going on question 2
and was left to finish.

2026-11-20, loop, run 1 finished: 47 of 70 accepted in 140 renders, 46 minutes (question 2 eyes).
Actors 22 of 22 (17 first render, 5 second). Sprites 16 of 18 (11, 3, 2); boss-gate and lorestone
never. Tiles 9 of 30; 21 never. Installed in `out/run1/game`; shipped art restored in
`out/before/game`; pairs in `out/shots/pair-*.png`.

- Tiles failed in the packing, not the render. The 1024 px renders are soft even ground; cut to 32
  px with one setting for every tile they show seams when repeated, the judge said "repeats in a
  grid" each time, and a new seed or prompt cannot fix a packing fault. The 21 fell back to the
  shipped tiles, so the ground in the screenshots is mostly unchanged.
- Books. boss-gate, lorestone and brass each came back as or with a book in every first and second
  render. The style line on every prompt is "chunky storybook cartoon style". The rewrite put "No
  book, no pages" at the front of the prompt and got a book again for boss-gate and lorestone. This
  is a guess at the cause, not tested.
- The second redraw (rewritten prompt) was used 4 times and ended accepted twice (brass, sky-arch),
  and both of those still carry a complaint in "problem" (four coins; arch intact).
- Accepted with the fault named: widow (face, lantern in hand), hero-actor-2 (pickaxe), ashshade
  (feet). Question 2 lets these through, and Nick's labels say hero-actor-2 at least is not good.
- In the game the two screenshots are hard to tell apart at a glance: sprites are 20 to 56 px and
  the ground did not change.

2026-11-20, camera. Nick, after the pairs: "the issue to me is almost entirely on framing. Where the
camera is compared to the object", and "I'm not sure". Flash-Next was asked only where the camera is
in each of the 57 (`prompts/camera.txt`, a draft, mine; `camera.py`, rows `out/camera.jsonl`). It
said "high" for 43 and "level" for 14. Of Nick's 10 not good, 8 were "high" and 2 "level"; of his 47
good, 35 and 12. The camera answer does not separate his labels. Either the model reads the camera
poorly (it called the seated keeper "high") or his good and not good were about something else; his
labels were not taken on the camera question, so this run cannot say which.

2026-11-20, camera, Nick's labels. Same 57, same page, asked "Is the camera in the right place for
this game?" (`out/labels-camera.json`): 50 no, 7 yes. The seven: cinderstag, ember-shard, hearth,
lantern-post.41 and three coin renders. Nick: "barely any are fine. The ones that are are ones that
aren't 'in the world'". Flash-Next had called 37 of his 50 "high", so its camera answer under
`prompts/camera.txt` is no use as eyes. The fault is in the drawing, on nearly every picture, and
neither question 1 nor 2 nor a redraw addresses it: the prompts already ask for "a high
three-quarter top-down view" and Qwen-Image does not give one.

2026-11-20, trial, mesh view. If the words cannot place the camera, a mesh can: the product already
lifts a picture to a mesh (`src/config/workflows/img2mesh.json`), and a mesh can be rendered from
any camera, the same one for every asset. One trial, a few of run 1's accepted pictures, each lifted
and rendered at four heights, for Nick to say which height (if any) is the game's camera.

2026-11-20, trial, mesh view, result. Six of run 1's pictures (hero-actor-2, keeper, ashwolf, anvil,
chest, tree-ash) lifted with the TRELLIS.2 graph (`mesh.py`, 6 to 19 s each) and rendered in Blender
with one orthographic camera at 0, 30, 45, 60 and 90 degrees above level (`view.py`, flat shading).
Sheet: `out/shots/mesh-views.png`. The camera is now ours: every asset at a given height shares it,
and the hero and keeper at 45 to 60 read as seen from above. What it costs, by eye: the wolf and the
chest came out turned end-on to the camera, so which way a mesh faces is not known; colours are
darker and muddier than the drawing and the dark outline is gone; the anvil lost its texture to flat
grey; the tree is a thin card. Not judged by Nick yet.

2026-11-20, mesh view in the game. Nick picked "the second one" from the sheet, read as 30 degrees
(the second mesh column; 0 degrees was installed too in case he meant the second column overall).
`meshin.py` put the six renders over run 1's copy: `out/mesh30/game`, `out/mesh0/game`, screenshots
`out/shots/mesh30-town.png`, `mesh30-ashwood.png`, pairs `meshpair-*.png`. Only six assets changed,
so the mesh hero and keeper stand beside drawn Orla and lamps; they are darker and have no outline.

2026-11-20, time. Nick, on the 30 degree mesh sprites in the game: "the camera looks much better
here. The issue here is going to be time." Measured locally, warm: prompt to picture 25.7 s mean
(Qwen-Image, 56 renders in run 1), picture to mesh 6 to 13 s (19 s the first), mesh to picture 1.3 s
in Blender on the CPU. About 40 s an asset; model swaps between the two graphs not timed.

2026-11-20, trial, MOSS-Image turbo (Nick's ask; `moss.py`, the workflows in
`~/comfy/mess-with-comfy/user/default/workflows/moss-turbo-*.json`, 4 steps, BiRefNet matte added).
Same six assets, three uses, sheet `out/shots/moss.png`. 2 to 3 s a picture warm, 19 s the first.
By eye, not yet Nick's:

- Draw from the creative's prompt: clean flat cartoon, bolder and simpler than Qwen's. The camera is
  no better: level or slightly raised, as Qwen's.
- Re-camera, the run 1 drawing edited with `prompts/moss-recamera.txt`: all six came back as the
  drawing, unchanged. The instruction did nothing.
- Restyle, the 30 degree mesh render redrawn with the drawing as a second reference
  (`prompts/moss-restyle.txt`): hero and keeper keep the mesh's raised camera and get the outline
  and colour back. The other four are wrong: the wolf and chest are the two pictures laid over each
  other, the anvil is the drawing over a grey ghost, and the tree has a person in it. Those are the
  four whose mesh render and drawing do not agree on which way the thing faces.
Both prompt files are drafts, mine.

2026-11-20, MOSS, camera in words, ten seeds (Nick's ask). The hero prompt with both "three-quarter
top-down" phrases replaced by "camera 30 degrees above eye level" (`prompts/hero-30deg.txt`),
MOSS-Image turbo, seeds 41 to 50 (`seeds.py`, sheet `out/shots/seeds-hero-30deg.png`), 1.0 s each
warm. By eye all ten are drawn from eye level: no top of the cap, no ground plane, feet level. Ten
of ten also put a face on the cap and a sword in the hand, both from the creative's wording.

2026-11-20, MOSS, camera in words, rewritten (Nick: "Make this character using whatever words you
need, with the proper camera angle. It may also need a higher camera angle"). Four prompts, five
seeds each, MOSS-Image turbo, 1 s a picture (`prompts/hero-a.txt` to `hero-d.txt`, drafts, mine;
sheets `out/shots/hero-abc.png`, `seeds-hero-d.png`). Each opens with the camera and then says what
that camera shows (top of the cap, tops of the shoulders, head nearest and largest, body
foreshortened), and drops "standing upright", "full body from head to feet" and the creative's
"three-quarter top-down view". By eye, all 20 are drawn from above, where the ten with "camera 30
degrees above eye level" in the old prompt were all level:

- a, "tilted down at 45 degrees": clearly from above, 5 of 5; he looks up at the camera.
- b, "bird's-eye, 60 degrees": steep, the cap covers most of him, 5 of 5; pail and scarf fly out.
- c, "top-down adventure game sprite" projection named, no angle: mildly raised, 5 of 5.
- d, "35 degrees, looks straight ahead": between c and a, 5 of 5.

The face on the cap and the sword are gone with the creative's wording for them reworded; the poker
is drawn as a spear or shovel in most. One of each installed as the hero in copies of run 1's game
(`out/hero-a/game` and so on), zoomed screenshot `out/shots/hero-in-game.png`. So words can place
the camera on this model when they describe what the camera sees; one character, not yet tried on
props, creatures or Qwen-Image.

2026-11-20, MOSS, gaze. Nick picked d, and saw that "He looks straight ahead, not up at the camera"
had him look up at the camera in 5 of 5. Two rewordings with no negation, five seeds each (sheet
`out/shots/hero-def.png`): e says where the gaze goes and what that does to the face (brim shades
the brow, chin tucked); f gives him something to do ("walking forward and watching the path ahead")
and says the face is partly hidden under the brim. By eye: e lowers the head and the brim comes down
over the brow, but the eyes still meet the camera in about 4 of 5; f has the brim over the brow in 5
of 5 and the eyes off the camera in about 3 of 5, and he is mid-stride. Naming the thing not wanted
drew it; neither rewording fully stops the look.

2026-11-20, MOSS, gaze, last two tries (Nick: liked e seed 41 best, walking "is not viable for idle",
"give it two more tries, then I'll pick"). Eight seeds each, sheet `out/shots/hero-gh.png`. g: e plus
"stands still at rest with both feet planted ... his eyes lowered to the glowing lantern in his
hand". h: e plus the eyes described as seen from above, "two small dark half-ovals under the brim".
By eye: g has the eyes down and off the camera in 8 of 8, standing, brim over the brow; it also
lowers the brows, and seeds 44, 45, 47, 48 look stern. h has the head level and the brim low in 8 of
8, the gaze forward not up, a blanker doll face; seed 48 lost the eyes' whites. Both stand still.

2026-11-20, MOSS, whole game, run 1 (`regen.py`, `out/moss1/`). Nick picked g seed 46 for the hero.
Flash-Next rewrote each of the other 36 sprite and actor requests the game draws into the same form
(`prompts/camera-rewrite.txt`, a draft, mine, with the hero's prompt as its one example; results in
`out/moss1/prompts.json`), MOSS-Image turbo drew each once at seed 46 on a canvas shaped like its
draw box, and they were installed over a copy of the shipped game. No judge, no redraw. 70 s for the
36 pictures; the rewrites took about 5 minutes on Flash-Next. Sheets `out/shots/moss1-sprites.png`,
`moss1-town-zoom.png`, `moss1-pair-*.png`. Tiles are the shipped ones.

By eye, not yet Nick's: nearly all 37 are drawn from above and share one look. Faults seen: "eyes
lowered" closed the eyes on orla, wick and the miller and showed the keeper's bald crown; lantern-post
and banner are still near level; tree-ash is thin and faint; skysunder is small and pale; fenwisp is
not a wisp; mill-wheel is half a wheel lying flat.

2026-11-20, MOSS, whole game, run 2 (`out/moss2/`; Nick: "Fix eyes and let's try that again"). One
change, in `prompts/camera-rewrite.txt`: a living thing now has "its head level, so its face shows
under any hat or hair, and its eyes are open and bright, looking at something in the scene in front
of it at its own height", and the example's gaze sentence was changed to match (so the example is
no longer word for word the hero's own prompt). Same seed 46, same hero picture, 70 s. Sheets
`out/shots/moss2-sprites.png`, `moss2-town-zoom.png`.

By eye, not yet Nick's: eyes are open on every person (orla, wick, keeper, miller, pell, fisher) and
the keeper's face shows. The camera held on the people and props. It is lower than run 1 on some
creatures: ashwolf is now seen from the side and wyrmling from the front. Still weak, as run 1:
lantern-post and banner near level, tree-ash thin and faint, skysunder small and pale, fenwisp a
ball of yarn, mill-wheel half a wheel. Widow now has a lantern for a head with a face on the glass.

2026-11-20, the brief changed. Nick, after MOSS run 2: "What I'd like is a workflow that sits behind
the tool call, and makes a proper game asset out of it. You can do anything you want in this
workflow, but if you need an LLM it cannot be part of comfy. I would also like really like for it to
take <10 seconds per asset, but I'd settle for under 20 if we have to." Seven hours of the card.
What follows is that workflow: `asset.py`, described in the section below the log.

2026-11-20, step times, local 5090, warm. MOSS-Image turbo with the BiRefNet cut: one 1024 px picture
1.3 s, four in a batch 3.5 s; at 768 px one 0.5 s, four 2.0 s. MOSS holds about 16 GB of the card.
Flash-Next with thinking on: a rewrite 7.5 s (1220 tokens out, most of it thought), a look at one
picture 3.8 s. With thinking off (`chat_template_kwargs: {"enable_thinking": false}`): rewrite 1.3 s,
look 1.0 s. The trailing "/no_think" did nothing. MOSS and Flash-Next do not fit on the card
together, so every run here does all rewrites, then all draws, then all looks; the seconds reported
for an asset are the sum of its own steps, with no model swap in them.

2026-11-20, camera eyes, checked (`eyes_eval.py`, `prompts/eyes-top.txt`, a draft, mine). The question
asks which surfaces show (top: none, sliver, clear; front: full, shortened) and calls the camera
"above" only for clear and shortened. Against pictures whose camera is known: the 23 MOSS heroes
drawn from above, 23 of 23 called above (21 with thinking on); the ten MOSS heroes drawn level, 10 of
10 called level; Nick's 50 "no" Qwen drawings, 29 called above with thinking off and 22 with it on.
So it tells level from clearly above and cannot tell Qwen's mild three-quarter view from the camera
Nick wants. A second question that showed a level hero and a raised hero as references
(`prompts/eyes-ref.txt`) did no better (26 of 59). On the two MOSS game runs it called level the
ones I had seen slip (wyrmling and mudling in run 2, lantern-post in run 1, cinderbat, tree-ash,
ashshade) and missed run 2's side-on ashwolf. Used from here as a picker among candidates, thinking
off, not as proof.

2026-11-20, asset workflow, runs 1 to 3 on this game (`asset.py`, requests `out/requests-dragon.json`
from `game_requests.py`: the 37 sprites and 11 tiles the game draws; `out/asset1`, `asset2`,
`asset3`). Run 1: sprites 8.1 s mean, 28 of 37 passed the eyes; all four candidates were looked at
every time (4.2 s of the 8.1), and the tiles were nearly flat colour with seams, because the game
mirrors each tile at random (`drawArt` in its `art.js`) and a tile that only wraps does not survive
that. Changes for run 2: look at candidates one at a time and stop at the first pass; count pieces
on a softer mask so a tree's loose leaves are not a second object; word the camera steeper for the
second batch (`prompts/steeper.txt`); in the rewrite, say how a face looks from above; tiles as
described below. Run 3 is run 2 with the tile look changed to the raw render and one prompt file
renamed. Run 3, the numbers:

| | Sprites (37) | Tiles (11) |
|---|---|---|
| Seconds, mean / median / max | 6.5 / 4.5 / 16.5 | 1.7 / 1.7 / 1.8 |
| Under 10 s / under 20 s | 29 / 37 | 11 / 11 |
| Done in one batch | 28 | n/a |
| Passed the eyes | 30 | 10 |
| Mean seconds a step | rewrite 1.1, draw 2.7, eyes 2.6, rest 0.1 | name 0.4, draw 0.6, eyes 0.7 |

The first candidate was the one used for 25 of 37; the eyes moved the choice to a later one for 12
(4 of them from the second batch). Not passed: ashshade, widow, tree-ash, lorestone (tall upright
things, which show little of their top from 35 degrees, so the question as written cannot pass
them), mudling (drawn front-on in all eight), fenwisp (an orb; "match" false), burr, and tile-roost-3.
Each of those still got its best candidate installed. In the game (`out/asset3/game`,
`out/shots/asset3-pair-*.png`, sheet `out/shots/asset3.png`), by eye and not yet Nick's: the ground
reads as ground, people and props are seen from above and share a look. The hero has a sword again:
that is the creative's "poker like a sword", and the eyes pass it as the right kind of thing.

2026-11-20, asset workflow, another game's shape (`out/requests-side.json`, written by me: eight
sprites and two tiles for a side-view game in "flat vector cartoon style, bright candy palette, thin
dark outlines"; `prompts/rewrite-side.txt`, a draft, mine; `out/side1` to `side3`). Sprites 4.1 s
mean, 8 of 8 passed, all in one batch, in all three runs. The knight, boar, bat and slime were in
profile every run. The first two wordings said to see every subject from the side, and the door came
back edge-on both times and the coin edge-on once; the third says a person or creature is in
profile and an object shows its broadest face, and the door, coin and crate came back flat-on.
Sheet `out/shots/side3.png`. One game of each view is all that has been tried.

2026-11-20, content eyes, tried and left off (`prompts/eyes-content.txt`, a draft, mine). The question
picks up to three things from the request a player would notice (kind, what it holds, its state) and
says whether each is there. Against Nick's good and not good on the 57: 5 of his 10 caught with
thinking off, 6 with it on, and 10 of his 47 good rejected either way. The misses were the two cut
off at the bottom (which the arithmetic now catches), keeper (camera), cinderbat (reason unknown)
and, with thinking off, the fish-man. Put behind the camera look in the workflow (`asset.py ...
content`, `out/asset4`): sprites 8.9 s mean, 22.2 s at worst, 23 of 37 under 10 s, 25 passed. It was
right about the hero (seven of eight candidates held a sword, asked "a small iron poker like a
sword") and about the hearth's sockets, and it also failed coins for not looking like brass and a
candle for not looking dying. Drawing again did not mend what it found, since the same prompt draws
the same sword. So it is off by default: what it finds is the rewrite's to fix, or the caller's to
be told.

2026-11-20, comparisons. The sword came from the creative's "poker like a sword"; the rewrite kept the
simile and MOSS drew the thing compared to. One line added to both rewrite prompts ("Say what each
thing is, never what it is like or is used as"). On four assets with the content look (`out/four1`)
the hero's prompt became "holding a small iron poker" and the picture has a poker.

2026-11-20, asset workflow, run 5 on this game: the default (no content look) with the comparison line
(`out/asset5`, sheet `out/shots/asset5.png`, game `out/asset5/game`, pairs
`out/shots/asset5-pair-*.png`). These are the numbers for the workflow as the files now stand.

| | Sprites (37) | Tiles (11) |
|---|---|---|
| Seconds, mean / median / max | 6.5 / 4.3 / 13.2 | 1.7 / 1.7 / 1.8 |
| Under 10 s / under 20 s | 28 / 37 | 11 / 11 |
| Done in one batch | 26 | n/a |
| Passed the eyes | 31 | 10 |
| Mean seconds a step | rewrite 1.1, draw 2.8, eyes 2.6, rest 0.1 | name 0.4, draw 0.6, eyes 0.7 |

The nine over 10 s are the ones that needed the second batch. Not passed: ashshade, tree-ash,
lorestone (tall upright things), mudling, fenwisp, hearth, tile-roost-3.

2026-11-20, the contract. Nick: "Spend as much time as you need making and improving it. Make sure it
works on a large variety of concepts. We can even use an LLM to pick 'which' asset workflow to use if
we need different workflows. The contract should not change though." Runs 1 to 5 took a view and a
draw box that the tool call does not carry. The call is `generate_media(id, kind, subject, style,
details)` with kind one of sprite, actor, tile, scene, mesh and details an optional {body, view}
(`src/maestro/codegen/assets.py`, `runtime/vendor/docs/generate_media.md`). From here `asset.py` takes
exactly those fields plus which game the call belongs to, and hands back what the product does: a
sprite cropped to its subject, a 384 px tile, a full-frame scene. Mesh and anim are not handled.

2026-11-20, what builders ask for. `~/output/runs` holds 202 games with a manifest, 2,233 image
calls: 1,404 sprite, 354 tile, 258 actor, 192 scene. 1,543 of them carry no view in details, 1,133
of those sprites. So the camera has to come from the words of the call, or from the game's other
calls. `battery.py` draws up to eight calls from each of 32 of those games, one game a style
(`out/battery.json`, 251 calls), and a second set from 11 games not in the first
(`out/battery-b.json`, 82). `out/battery-c.json` is 84 calls I wrote for eight kinds of game the
corpus is thin on (tower defence, farm, fighting, space, cards, deep sea, isometric city, oddments).

2026-11-20, routing. One Flash-Next call (`prompts/route.txt`, a draft, mine, 0.5 s) reads the tool
call and answers: the view its words ask for (overhead, three-quarter, side, front, or unstated),
the view its style phrase names, what sort of thing it is (being, object, flat, effect, surface),
whether it fills its frame, and whether it is tall, wide or square. "top-down" is taken as straight
overhead and "3/4 top-down" as the slanted camera, as the tool's own doc lists them apart. A call
that states no view takes the one most of its game's sprite and actor calls stated, then the one
its style names, then front. On the 32 games the words gave a view for 151 of 176 sprites, against
the minority that carry one in details.

2026-11-20, battery, first pass (`out/bat1`, sheets `out/shots/bat1-*.png`). 179 sprites 5.8 s mean,
151 passed; 46 tiles; 26 scenes. Looked at all 251 by eye. Across views and styles the pictures
were the right kind of thing from the right side. What was wrong came in classes, each from real
calls:

- kind "tile" used for a thing in a grid square (a crate, a door, a machine): flattened into a
  texture. Now painted once, edge to edge, as the thing ("cell").
- A sprite the call says must fill its whole frame (a wall with a doorway): the cut-out left
  nothing. Now also a cell.
- Light and vapour (a cone of torchlight): the cut-out finds no outline. Now painted on black, and
  brightness becomes transparency ("effect").
- The eyes failed coins, icons, flowers and saw blades on camera, where a camera means nothing,
  and each failure cost a second batch. Now the camera is checked for every solid thing seen from
  above, only for beings when seen from the side or front, and never for flat things.
- A hanging lamp's cord and a rat's tail touching the frame counted as cut off. The edge allowance
  went from 2% to 8% of the border.
- A second batch now words the camera harder for every view (`prompts/steeper-*.txt`).

2026-11-20, batteries, with those changes. Every number is the sum of an asset's own steps, local
5090, warm, thinking off. Sheets: `out/shots/bat2-*.png`, `batc1-1.png`, `batb1-*.png`, `asset6-1.png`.

| Run | Sprites | Passed | Mean s | Max s | Over 10 s |
|---|---|---|---|---|---|
| `bat2`, 32 real games | 176 | 164 | 5.5 | 14.0 | 17 |
| `batc1`, 8 games I wrote | 60 | 53 | 5.5 | 13.2 | 6 |
| `batb1`, 11 real games not seen while fixing | 53 | 46 | 6.2 | 15.1 | 10 |
| `asset6`, the dragon game | 37 | 29 | 7.3 | 17.4 | 10 |
| All | 326 | 292 | 5.8 | 17.4 | 43 |

None over 20 s. 272 of 326 were done in one batch; the 43 over 10 s are second batches. The other
ways, all runs together: 71 tiles 2.6 s mean (4.2 max), 64 passed; 39 scenes 3.1 s, 36 passed; 19
cells 2.6 s, 18 passed; 10 effects 2.6 s, 9 passed.

By eye, mine: overhead people, cars, ships and animals are seen from straight above; side-view
beings are in profile; isometric buildings, playing cards, lettering ("KO", "GAME OVER"), fighters,
sea creatures, food and interface parts came out as asked. What still goes wrong: a being that
has no clear side (a round drone, a blob) is drawn facing us in a side-view game; a sitting cat and
an ink blob stayed front-on under the slanted camera; round pods cannot be told from above; kelp
and a rain cloud were routed as effects and a campfire once (one line added to the route prompt
for the campfire, not rerun). The dragon game, with no box given, passed 29 of 37 against run 5's
31, and its town reads the same (`out/shots/asset6-pair-*.png`, game `out/asset6/game`;
`install_assets.py` pads each sprite to this game's box and lays each tile the way this game
samples it).

## The workflow (as of 2026-11-20, a lab prototype)

`asset.py` is what would sit behind `generate_media`. Nothing in `src/` was changed, and the tool
call is unchanged: it reads `kind`, `subject`, `style` and `details`, and which game the call
belongs to. The LLM is Flash-Next over HTTP, outside ComfyUI, with thinking off.

1. Route (Flash-Next, 0.5 s, `prompts/route.txt`): the view the call's words ask for, what sort of
   thing it is, whether it fills its frame, its shape. No stated view: the game's most stated one,
   then the style's, then front.
2. One of five ways, by kind and route:

| Way | When | Steps | Mean s |
|---|---|---|---|
| sprite | sprite or actor, a solid thing cut out | rewrite to a camera-first prompt for its view (`rewrite-overhead`, `-three-quarter`, `-side`, `-front`); four candidates in one batch, cut out in the graph; arithmetic (whole, one piece); eyes one at a time, first pass wins; if none, one more batch worded harder; crop to subject | 5.8 |
| effect | sprite made of light or vapour | rewrite; painted once on black; brightness becomes transparency | 2.6 |
| cell | a tile that is a thing, or a sprite that fills its frame | rewrite; painted once edge to edge; eyes | 2.6 |
| tile | a surface | name the material and whether it is laid; painted once; made to wrap (or mirrored if laid), tone flattened, contrast capped, grain faded at the border; eyes | 2.6 |
| scene | scene | rewrite; painted once at 1024; eyes | 3.1 |

The camera prompts all follow what Nick's hero picks showed: open with the camera, then say what
that camera sees of this subject; never name a thing to exclude it; never say what a thing is like.

Known about it, to weigh before anything is built on it:

- Every prompt file is a draft of mine. The slanted camera's form came from Nick's picks (hero d,
  then g 46); the overhead, side, front, cell, effect and scene forms he has not seen.
- All "by eye" in the log from the battery on is my eye. Nick has judged none of it.
- The seconds are sums of steps on a warm local 5090 with MOSS and Flash-Next taking turns. With
  the LLM on its own card, as in production, the steps would run back to back; that has not been run.
- MOSS-Image is not in `docs/models.md`. Its licence has not been read by me, and nothing here
  should reach production until an engineer has.
- The eyes are a picker, not a judge. They tell level from clearly above; they pass Qwen's mild
  view about half the time; tall upright things rarely pass from above. "Passed" in the tables
  means the picker was satisfied, and about one sprite in ten is handed back unsatisfied.
- "match" is the kind of thing only. A look for props and state exists (`asset.py ... content`) and
  is off: about 2.4 s more, fails sound pictures on fine print, and a redraw does not mend what it
  finds.
- The game's view is worked out from all of a game's calls at once here. In the product calls
  arrive one at a time, so an early call with no view would be routed before its game's view is
  known, unless routing waits for the batch.
- Sprites come back at up to 768 px, cropped; the product's are 1024. Tiles are plain.
- kind mesh and anim are passed over. `prompts/` also holds the files of the earlier steps in
  the log; the ones the workflow reads are route, rewrite-*, steeper-*, camera-words, eyes,
  eyes-content, eyes-full, eyes-tile, tile-material, tile-draw-*.

## Outcome
