# mockup-first

Status: single-run
Control: `labs/genre-first` 1730d01639bc arm 2 (cats; my mockup prompt, my note, my pick of four);
`labs/bible-first` bakery 2546d62858f8 ("a game, barely: one level, pastries on the ground,
scaring has no point, die while hidden") and the 2026-10-30 bakery builds in `docs/experiments.md`
(Flash-Next 4, DeepSeek 6.6–7, Opus 8).

## Purpose

`labs/genre-first` on cats, 2026-11-09: a generic theme-free game of the genre built clean (24
stages, zero retries), and one `change` pass shown a mockup screenshot of the finished game plus
a short note ("the picture is the whole inventory of the screen… keep every rule and number")
turned it into the best-looking build Flash-Next has made here; Nick: "It looks so much better",
"It works properly… probably a bit unbalanced being a bit too easy." The same pass with a
66-row text table and no picture was "awful"; with the picture and the 66 rows it was cluttered
and broke the rules. The picture carries where and how; the text carries what exists. The picture
also made the model call `generate_media` twelve times unasked, the first time in 777 jobs.

Two hands were mine in that run: I wrote the mockup prompt knowing the game and picked one of
four, and I wrote the note. And cats is the ask where everything already works.

## Hypothesis

The whole chain with nobody in it: genre → generic build → the model writes the naming note and
the mockup description (`look.txt`) → Qwen-Image paints it, seed 0 → `picture` pass (`note.txt`
+ the mockup) → `compare` pass (`compare.txt` + the mockup beside screenshots of the game as
built; the builder has never before been shown its own screen). Run on the ask that has beaten
every chain: the bakery ghost.

Two changes to `genre.txt` against genre-first, both for asks that are not a template: the ask's
own actions are kept as plain mechanics ("scare" must survive as "a startle that makes a walker
look away", or the game is a platformer with pastries on the floor again), and title / how to
play / win / loss screens are always lines of the list.

Measured: Nick plays `generic/`, `picture/` and `compare/`. Floor: is the generic game a working
game in which the ask's verbs do something. Then: does the picture pass make it the bakery ghost
game without breaking it, and does the compare pass move it closer to the mockup or just churn.

Idea failure: the generic game has no working scare-then-take loop (genre-first does not reach
template-miss asks); or the model's own mockup description paints a picture the game cannot be
(wrong counts, wrong view); or compare makes it worse.

## Setup

One ask, `bakery/ask.txt`. Private run, every seat `qwen-flash-next` on the local 5090; the
mockup is Qwen-Image 2512 through the llama-swap ComfyUI. From the repo root, run.py up:

    venv/bin/python labs/mockup-first/build.py all bakery

or `plan`, `build`, `look`, `picture`, `compare` one at a time. The pictures are attached to the
first message of a prod `change` build by a lab-side patch of `build_steps._seed`.

## Log

**2026-11-09 21:14, run `97cdc61d2da5`, bakery ghost, local Flash-Next.** Genre call: "Stealth
game", fixed 2D side view; the ask's verbs survived as mechanics: "presses a scare action to
startle nearby people so they stop watching or move away; this creates a window to press a grab
action and take an object", with a scare cooldown or 1–3 uses per level, countdown, detection
meter, 22 feature lines including title, how-to-play, level-start, win and loss screens. No noun
of the ask in it. Plan parsed, 24 stages: room, player, object + person with sight cone, **core
loop at stage 4 (scare → person stops watching → grab → counter)**, title, how to play, level
start, detection feedback, scare uses, grab + counter, countdown, detection penalty, routes,
progression, cues, pause, win, loss, quit → title, 3 levels, harder rounds, balance. Build
started 21:20.

**21:45, Nick, before the picture phases ran:** "Wouldn't the path shape on the TD have been
bad? It's meant to be an example screen. What if you show it a shop screen in an RPG and it
decides everything should look like that?" Right: my two-image test's first named difference was
the path shape, a level-layout change, and `compare.txt` as written asked for exactly that.
`note.txt` and `compare.txt` rewritten before either was used: the picture is one example moment
of the main play screen; it decides style, how each kind of thing is drawn, and the HUD; it does
not decide level layout, positions, counts or the contents of other screens, which take its style
only.

## Outcome

**2026-11-09 22:47, generic build ended.** 24/24 stages, 89 min, one retry (stage 8), 688 jobs, 0 failed, no console errors. Level card shows the loop: take 2 of 5, 3 scares, 60 s, detection meter, 5-level track. Look: grey boxes and a wall of text, as expected. Kept in `bakery/generic/`.

**22:49, look.** One call, about a minute; paint 62 s, seed 100, no picking. The model named it "Midnight Ghost Bakery", chose pixel art, dark palette, cyan ghost, yellow sight cones; HUD in the description is the generic game's own three counters plus scare uses and the grab key, nothing invented. The painted mockup misspells two labels: "PASTIES" and "FLIGHT" (for FRIGHT). The names note carries filler lines that name no thing ("The level is the Bakery level").

**23:40, picture pass ended.** One change build, 50 min, 0 failed jobs. The model asked for 11 images unprompted (ghost, customer, pastry, counter, oven, shelf, sack, lamps, door, table). Play screen now: pixel-art bakery, ghost and customer sprites, cupcakes, sight cones, the mockup's HUD exactly (three boxes top, fright bar and grab key bottom), all the generic clutter gone. Level layout is still the generic level's (platform, stairs, two rooms), not the mockup's room: the example-screen wording held. Defects: it copied the painter's misspellings into the HUD ("PASTIES", "FLIGHT") although the note says Pastries and Fright pulse, so the picture beat the text on labels; the two customers stand on top of each other; the title and level cards kept the generic text wall with new colours. Kept in `bakery/picture/`, real play shot `picture_play_real.png`.

**23:42, compare restarted.** The shot helper pressed Enter once and clicked, which stopped on the level card, so the first compare start (23:40) was handed the level card as the play screen. Stopped it a minute in, restored `picture/` into the run, made the helper press Enter three times, started compare again with a real play shot.

**2026-11-10 00:11, compare pass ended.** One change build, 29 min, 0 failed jobs, no new images. Changes on the play screen: a plank floor strip under the level, wall shelves full of pastries and counters behind the platform, the whole level drawn a little higher. Closer to the mockup's density; the background pastries now look like the ones to grab, so the screen reads worse for play. Not fixed: the misspelled labels (the mockup has them, so compare sees no difference), the stacked customers, the title and level cards' text wall. Kept in `bakery/compare/`. On this run the compare pass bought little and may have cost readability; Nick's play decides.

**2026-11-10 23:00, Nick played `picture/` (8965) and `compare/` (8966).** Grade 4. "It works, but
most things about it are bad. The UX *in game* is alright, but the gameplay is... confusing at
best? The level select stuff is awful, the characters lack of animations is bad." On the compare
pass: "*definitely* not worth." "This isn't the best game we've made, and we probably need to do
more tests on this." Same grade as Flash-Next's 2026-10-30 chain build of this ask (`e30b96b10489`,
4): with nobody in it, the chain did not move the bakery ask on this model.

## DeepSeek battery, 2026-11-11

Nick's ask after the bakery 4: the same chain without compare, every llm seat on `deepseek-4.1` (a
Quality run, `MOCKUP_PRIVATE=0`), JEV and ComfyUI on the local card, four asks at once behind one
shared GPU runner (`MOCKUP_SHARED_RUNNER=1`, `chain.sh`). Two asks chosen to be odd, two chosen by
Claude: `lighthouse` ("you are a lighthouse. you can only turn your beam. the ships have their own
plans"), `lostfound` ("run the lost-and-found desk at a train station; every item has a story and
some of the people claiming them are lying"), `bee` (launch-battery #5 verbatim: DeepSeek's chain
build of it was HIVE WARDEN, Nick's 8) and `goat` ("a 3D game where you're a goat climbing a
mountain village, headbutting things off ledges"; the chain had never seen a 3D ask).

**13:27–13:35, false start.** Decide failed twice: the vLLM container wants ~28 GB and ComfyUI held
11 GB for the user's comfy_viewer feed (auto mode); llama-swap's `image` group is non-exclusive
with `llm`, so comfy was never unloaded. Nick turned the feed off; `GET /unload` emptied the card;
relaunched 13:35. Lighthouse's first run `786f43fcc4eb` and lostfound's `086b5e042bdc` are debris.

**13:35–13:53, plans.** All four parsed first try. Lighthouse → *tower defense* with "rotating
aim" as one feature beside placeable defenses (24 stages): the ask's constraint became a mechanic
of the nearest canonical genre. Lostfound → an inspect-fact-vs-claim deduction game, ask one
question, mark, accept/reject, turn budget (24). Bee → bullet hell with a protected object (22).
Goat → 3D platformer with wall climb and shove (24).

**14:40, lighthouse generic build** `b13f6e2c6938`: 24/24 stages first attempt, 61 min, $0.88, no
comfy job (a theme-free build asks for no art). Mockup painted in 37 s: painterly lighthouse on a
cliff, beam over the channel, ships with health bars, a bottom bar of four placeable lanterns with
prices, FLAME / TIDE 4/20 / SALVAGE 84 on top; every label spelled right.

**14:53, lostfound done** `ffa8a531fbe3`: generic 24/24 first attempt, 49 min; mockup 24 s (desk
view, four panels, ASK / COMPARE / MARK / ACCEPT / REJECT; the painter garbled the small text);
picture pass 11 min, 86 steps, 2 images, 0 errors. The play screen is the mockup's layout exactly
with a painted desk behind it. The content is the generic game's: requests are "Tag, Box, Cup,
Lid, Jar, Mat" with "NEW WEIGHT · COLOR · SIZE" — no item has a story and nobody lies in words,
because phase 2 renames and redraws and the generic data stays abstract. One slip: a literal
`’` in the top-right caption. Kept in `lostfound/generic/` and `lostfound/picture/`.

**15:09, lighthouse done** `b13f6e2c6938`: picture pass 28 min, 85 steps, 17 images, 0 errors.
The HUD and the shop bar are the mockup's, clean (FLAME, TIDE 1/10, SALVAGE 20, the five lamps
with prices). The field is wrong: the model asked for `sea-tile` as a `tile` of "night sea water,
deep slate blue with faint lighter wave crests" and Qwen-Image drew a lantern-boat on water, which
the game tiles, so six boats stand in a grid with seams; the lighthouse and cliff sprites (both
good, `assets/lighthouse.webp`, `cliff.webp`) are not on screen; the slot and range markers are
large grey ellipses over everything. One bad tile sinks the look — the tile doctrine of 2026-08-06
again (models draw pictures, not tiles). Kept in `lighthouse/generic/` and `lighthouse/picture/`.

**15:20, bee done** `c07299c33fbd`: generic 22/22 first attempt, 68 min (one decide job dropped
on a connection reset during the 13:49 runner shuffle, the retry served); mockup 35 s (neon hive
arena, four wasps and magenta curtains round a honeycomb core, pickups on the bottom bar, every
label right); picture pass 19 min, 93 steps, 4 images (bee, core, queen, wasp), 0 failed. The
play screen is the mockup's: hex grid, glowing octagon core with the bee and the drops inside it,
a wasp above, rings of pink shots, POLLEN / HIVE CORE 319/320 / STINGS 3 · BOMBS 3 · BLOOM WAVE
1/3. The how-to card is themed in prose (Guardian Bee, Hive Core, graze and nectar). Kept in
`bee/generic/` and `bee/picture/`.

**15:22, goat mockup** painted in 42 s for the 3D ask: a bright cartoon village lane, the goat,
two crates, a yak and a goose, a glowing summit gate up the path, "Golden Bells 2/5 · Health 4/5 ·
Objective: Reach Summit Gate · Time · Checkpoint: Village Gate" on top and "Milk Caps 12 · Silver
Horns 1 · Bleeds 2" below (one garbled label). The picture pass on a three.js game is the open
question of this run.

**15:44, goat done** `fd367867eaa7`: generic 24/24 first attempt, 88 min (the longest; the 3D
one); picture pass 23 min, **200 steps, the change cap**, no `done` — the last turns were still
tuning HUD chip CSS at 111K prompt tokens; 6 images (bell, cobble, grass, milk bottle, milk cap,
silver horn), gates 0 rounds. The play screen is a three.js village: red-roofed houses, trees, a
cobble path (the cobble texture tiled, seams visible but it reads as a path), crates, a goose,
silver-horn and milk-cap pickups, floating labels "Summit Gate" and "Old Stile", damage numbers,
the mockup's HUD exactly (Golden Bells 0/2 · Health 52/100 · Objective · Time · Checkpoint; Milk
Caps · Silver Horns · Bleats). The goat itself is not readable in the shots; two guards in green
with straw hats are. A scripted walk into the guards died in 15 s: "BILLY IS TIRED OUT", a full
results card, retry from checkpoint. Kept in `goat/generic/` and `goat/picture/`.

**Battery totals.** Four asks, 2 h 18 min wall from the clean relaunch (13:35) to the last
`done` (15:44), four generic builds all 24/24 or 22/22 with zero stage retries, four picture
passes all succeeded (one at the step cap), 0 failed llm jobs; DeepSeek spend lighthouse $1.47,
lostfound $1.03, bee $1.49, goat $2.09 = **$6.08**. Served for Nick's play at
http://localhost:8967/<label>/generic/ and /<label>/picture/. Grades pending.

**2026-11-11 evening, Nick's grades** (picture builds, his relative 4–8 scale): **bee 7**,
**lighthouse 5**, **goat 3**; bakery restated at 4; lostfound not graded yet. "It's a bit of a
fever dream lol." Bee's control is HIVE WARDEN, DeepSeek's mainline chain build of the same ask, his 8: on the
one comparable ask this chain scored a point under the mainline one (bee took 87 min here). Three graded
battery games average 5.0. The chain is not adopted.

**Lostfound graded: 6.** Nick: "It's got bones, the aesthetic is fine, but none of the mechanics
matter." Four battery games: bee 7, lostfound 6, lighthouse 5, goat 3, mean 5.25.
