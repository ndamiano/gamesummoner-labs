# dev-team — a game is made by a team of agents that own things and talk, not by one thread

Status: single-run (cats, 2026-11-15, ended by product at 5.41 hours; Nick: 7.5); run two paused as cats2 at 0.91 hours (local VRAM lend fault), restarted as cats3, stopped by Nick at 5.24 hours
Control: "a tower defense game where cats defend a fish market" on Flash-Next through the
single-thread chains: `14229225094c` (bible-first, nobody in it; Nick: "an actual game from an
amateur", 3 towers, 5 levels, no upgrades, towers unexplained, cluttered), `d2321b3512ff`
(mechanics-curation control, "functions, and is fine. It's not good, it's not bad"), and the two
with Nick in a seat: `816d5ac86674` (his concept, "the best version of this game that we've
got") and the genre-first note-plus-mockup arm in `labs/mockup-first` (his mockup prompt, pick
and note; 8). The automatic ones are the bar to beat; the two with Nick are what good looks like.

Everything below is Claude's draft from the 2026-11-15 conversation, for Nick to reword. The
problems are in Nick's words; the team's shape is undecided where it says so.

## Purpose

Nick, 2026-11-15, on what makes our games bad:

1. No direction at the start. "It's not an issue that there's a lot going on. It's an issue
   that there's immediately a lot going on." Bloons has three towers in level 1 and sixteen by
   level 20. A game that is not a standard format has to teach the player from 0 to 1.
2. No reason to play. "Now that I know what's going on, I don't know why I'm doing it." A tower
   defense or an FPS brings its objective with it; in the record every "the mechanics don't
   matter" verdict is on an ask that does not (bakery, lost-and-found, the bonk game).
3. Not what was asked. Not fixable where the ask is vague. Fixable where the world makes no
   sense (customers carry bread into the bakery).
4. The least interesting game that fits the ask. "I can imagine a million games that fit that
   and the least interesting is 'shoot people in the subway.'" Each better premise he named
   carries its own objective (clean it, cross it, contain them).
5. Incoherent graphics. "Not necessarily high resolution, but coherent."

Today one thread makes the whole game in sequence: decide, write a bible, write a concept, plan
stages, build them in order. Work only flows downhill, so a weak concept is built faithfully;
nobody owns the premise, the objective, the order the player meets things in, or the look, and
nobody who did not write a thing ever judges it. The good games of November each had Nick in
one of those seats (his concept in `816d5ac86674`, his mockup prompt, pick and note in the cats
8). `labs/concept-interview` tried to fill one seat with an interview and ended up tuning which
towers go in a slot, which is none of the five.

Nick: "we're currently looking at this from a single threaded point of view. We have zero
parallelization, and a single 'thread' builds everything. What would it look like to make a
team?" The goal is quality only: "If we can get a legitimately good game out of a team across
19 hours on my 5090, we can work on getting it out of 12 hours on a 5090, then out of 7." It
has to be automatic: "I cannot be product for customer 37's build."

What the record says about teams:

- 2026-09-14, a sequential design team (gameplay, visual, engineering, integrator) writing a
  spec to disk: "Blown away … all really good" against one-shot builds of the same asks. Four
  designers in a row beat one.
- `labs/content-ownership`, a content-designer leg added to that team: worked as designed, did
  not buy quality, not adopted. Every defect came from the layer after the design.
- 2026-07-27, naked beat decomposition: handoffs through contracts lost to one thread.
- Feeding a grade back as a fix note did not make a game better.

All of those are one-way handoffs. None had members that persist, own a thing through the
build, work at the same time, or answer back.

## Hypothesis

**What changes.** The game is made by three seats, each a long-lived Flash-Next agent (or
several) with its own context, its own notes, and the right to refuse work that breaks what it
owns. They work at the same time and can message each other.

| Seat | Owns | Produces | Refuses |
|---|---|---|---|
| Creative | what the game is and how it looks | several premises each with its objective, the pick, pillars, one style sheet, every asset | anything off-premise or off-style |
| Product | what done is, what is built in what order, and whether it is met | first, what "done" is for this game; then the objective in one sentence, milestones, the order the player meets things in, tickets | work outside the milestone; a milestone whose done-line is not met |
| Engineering | the running game | code against tickets, grey boxes first | a design that cannot be built as written |

Product's first task is to write what done is for this game, and from then on it pushes the
team toward that. Product breaks ties between seats, and product ends the run.

A game goes: kickoff together (creative pitches, creative and product pick, product writes what
done is and milestone 1 as the smallest playable loop); then in parallel engineering builds the loop in
placeholder shapes, creative makes the style sheet and the assets against the list of
placeholders, product writes what the player meets in level 1, 2, 3; then assets replace
placeholders and the next milestone opens. The placeholder-then-replace seam is
skeleton-first's, which is the best build order we have measured.

Out of scope, by Nick: QA and playtest. No agent plays the game in this lab. Product accepts a
milestone on what the ticket's done-line, the gates and the stage checks already show. Whether
an agent can judge a build by playing it is its own lab, later.

**Measured.** One run, one ask.

- Nick's grade and words against the controls. This is the measure.
- Problem 1: the things available in the first level against the last; whether anything
  teaches the first action.
- Problem 2: one objective, written by product before any code, and present in the game.
- Problem 4: how many premises were pitched, which was picked, and whether the picked one's
  objective is the game's.
- Problem 5: one style sheet, and the assets on screen that came from it against those that
  did not.
- What product wrote as done before the build, against what the game is when product ends the
  run.
- Messages that went upstream (a refusal, a question, a sent-back ticket), and how many changed
  what was built. Zero means it was a pipeline with more calls.
- Hours on the card, recorded and not judged. Nick: "We might find it takes 7 hours, or it
  might not finish in 48 hours. We will have to see."

**Why it should move.** Each of problems 1, 2, 4 and 5 gets one owner who holds only that
concern in its context and can stop work that breaks it. The single thread holds premise,
rules, art and code in one window and the most recent wins.

**Idea failure looks like.**

- The seats agree with each other every time (the first concept-interview arm's rubber stamp,
  six picks of six accepted), and the game is the single thread's with more talk.
- Product writes a done it cannot check, or ends the run on a game that does not meet its own
  done.
- Product has nothing to judge with once playtest is out of scope, accepts everything the gates
  pass, and problems 1 and 2 come through untouched. That would say the team cannot be had
  without the playtest lab first.
- The talk eats the build: contexts fill with messages, engineering stalls on answers, and the
  game is less finished than the control at any number of hours.
- The game is coherent and directed and Nick grades it at or under the controls.

Agents colliding in the same files, a seat that never reads its inbox, or a run that never
closes a milestone is an implementation failure: fix and rerun.

## Setup

Known:

- Model and card: Flash-Next on the local 5090, every seat, through the prod path. Two LLM
  slots is the measured sweet spot on one card; image and mesh generation are separate queues,
  so creative's assets run beside code for real.
- Ask for the first run: "a tower defense game where cats defend a fish market". Nick,
  2026-11-15: a tower defense is "far easier to script", and "I'd rather see the potential on an
  average request"; most people will not ask for a ghost in a bakery. It stacks the deck: the
  genre brings its objective, so problem 2 is mostly free here and the run says little about
  it. Problems 1, 4 and 5 are where this ask can show a difference. The bakery ghost ask
  (controls `e30b96b10489`, 4; the mockup-first picture pass, 4; `2546d62858f8`, "a game,
  barely") is the second, for problem 2.
- Being scriptable is what lets product check its own done without a playtester: a done-line
  can be a script that places towers and runs the waves, through the play probe the builder
  already has.
- Engineering has the prod builder's python tool and its file, syntax, play and compose_world
  calls. Different from prod: `generate_media` is creative's alone, there is no `done` or
  `check_off` (product ends the run), and no gate runs after a seat stops; what product checks is
  the gate.
- Decided by Nick, 2026-11-15, for the first run: one builder in the engineering seat; product
  breaks ties; product ends the run; a 48-hour budget, after which the run is stopped where it
  stands. The run takes the whole machine for as long as it goes.
- The harness for this lives in this folder: an agent loop per seat, a `send_message` tool and
  an inbox read between turns, a notes file per seat that survives compaction, and the shared
  files (premise, objective, milestones, style sheet, tickets). Every prompt in its own text
  file.

- Also decided by Nick, 2026-11-15: creative and product are one agent each; the seats message
  each other freely and the shared files are the record of what was decided; product sees
  screenshots of the build as well as gate output and its own scripted checks.

The harness, as built:

- `team.py` is the driver: a thread per seat, each with its own context kept by the prod
  builder's compaction, after which the seat is shown `design/<seat>/notes.md` again. One tool
  call a reply. `python` is prod's. Beside it: `send_message` and `wait` for every seat,
  `screenshot` for product and creative, `view_image` for creative, `end_run` for product
  (`tools.json`). Engineering sees no pictures, as in prod.
- Ownership is by folder in the game: `design/creative/` and `design/product/` are those
  seats', everything else is engineering's. A write to another seat's file is refused with a
  line saying whose it is.
- Creative starts; product and engineering start waiting and open on their first message. A
  `wait` ends on mail or after 30 minutes. Creative is told when each piece of art lands. When
  every seat is waiting with nothing on its way, product is told so.
- `prompts/`: `creative.txt`, `product.txt`, `engineering.txt` are the seats; `team.txt` and
  `acting.txt` are shared; the rest is each thing the harness says.
- A label's folder (`cats/`) holds `ask.txt`, then `run.json`, `state/` (resume), `turns/`
  (every seat's transcript), `messages.jsonl`, `shots/`, `outcome.json`. The game is kept in
  `~/output/dev-team/<label>` and snapshotted every hour.
- `test_team.py` drives the loop with a scripted model: no GPU, no run.

Not yet known: whether Flash-Next takes a picture and tool schemas in the same call through
the local path (the play gate and builder-eyes sent pictures without this tool set). The local
entry has one LLM slot, so three seats take turns on the card; two is the measured sweet spot
and is a settings change this lab has not made.

Command: `venv/bin/python labs/dev-team/team.py start cats`, with `run.py` up; `resume cats`
after a stop.

## Log

**2026-11-15, run one, `cats`, run `ce2c2bc1b589`.** Started 04:00, product called `end_run` at
09:25: 5.41 hours on the card against a 48-hour budget. Turns: engineering 389, product 151,
creative 117. 45 messages between seats, 21 art-landed notices. Game kept in
`~/output/dev-team/cats`; every screenshot a seat took is in `cats/shots/index.html`.

- Premises: creative pitched four, product picked A with B's economy folded in ("Last Load
  In": fish is the currency, a raider that reaches the ice cellar takes a crate and fish).
- Done: product wrote `done.md` and 11 check scripts before any code existed, and ended on 23
  lines (D1 to D23), each marked met by its own runs. Lines were added from screenshots as the
  build went.
- Art: one style phrase, 21 pieces landed, none left as a placeholder. Creative rejected two of
  its own HUD renders and parked them.
- Upstream messages that changed what was built: creative told engineering not to use two
  renders; engineering pushed back on the price board's size and creative changed `style.md`;
  engineering found a product check that could never pass (D22); product ruled on a prop's
  scope; product retracted its own "invisible number" finding after a closer crop.
- Faults: the control plane died at 04:46 and the harness restarted it; 9 turns went to
  calling a file tool as a native tool instead of inside `python`; nobody watched the run
  from outside for the first five hours. No runner restart, no failed turn.
- Seen in the screenshots, not yet played by anyone: product's balance bot places almost only
  Angler cats; the deck and lane are dark and low in contrast; enemies are small on screen.
- Not graded. Nick's grade against the controls is the measure.

**2026-11-15, Nick's grade for run one: 7.5.** "It functions, there are some minor functional
issues (right click immediately selling a tower isn't good), the graphics are coherent, but it
doesn't do a good job of tutorializing and certain things are just completely unexplained.
There is only one map, there are only 3 towers. The UX is a bit cluttered. Overall, pretty
good! I think some iterations on the actual process could make it better." Against the
controls: above both automatic chains (`14229225094c` "an actual game from an amateur",
`d2321b3512ff` "it's not good, it's not bad"), under the 8 with Nick's mockup prompt, pick and
note. Three towers, things unexplained and clutter are the same words as on `14229225094c`.

**2026-11-15, blind probe on run one's game.** Outside the harness and the queue: two fresh
screenshots of the final build (title, then the board at wave 1) sent to local Flash-Next in one
conversation with no system prompt, each with Nick's question "What can the player do on this
page?". Files in `cats/cold/`. One sample.

- Title: found the start button and ENTER. Read the live HUD behind the title as usable (PAUSE,
  1x, 2x "control the intro playback") and read the lane arrows showing through the overlay as
  paging buttons.
- Board: found pick a cat, click a lit plot, call the wave, and that two cats are locked until
  waves 2 and 3. Did not list the lampwright (clickable, sells light) or selling. Read crates as
  a placement cost; they are lives.
- Nick: "this was *very* similar to my perspective"; he did not learn he could buy light until
  wave 5 or 6, "and I only found that because I clicked a bunch to try things".

**2026-11-15, more from Nick on run one.** "The graphics were coherent, but there were zero
animations. the game was pretty much still", and "code drawn and animated is better than this".
On generated art: renders are not a cost problem in prod, "the issue is entirely that the
renders aren't good"; the same will hold in 3D with the TRELLIS pipeline alone. Generated art
stays for run two.

**2026-11-15, run two (`cats2`), written before the run.** Same ask, same seats, generated
art unchanged. Two changes, both from run one's grade:

- The team is told its hours. `team.txt` says the team has 48 hours and that they are there to
  be used; `product.txt` no longer says to end when every done line is met, and says a done.md
  met with hours left was too small and the next milestone opens; product gets a message as each
  hour passes (`clock.txt`). Run one's product never knew the budget, cut two premises as "build
  cost too high" at minute 4 and ended with 42 hours unspent.
- `blind_test(js, new_player)` for product: the harness screenshots the state js asks for and
  asks a fresh Flash-Next conversation, with no system prompt and no design, "What can the player
  do on this page?". One conversation per player, so it carries the earlier pages; `blind.json`
  holds it, `blind.jsonl` every call. `product.txt` says what the tool is and that it can be
  pointed at any moment of the game, and gives no rule for what to do with the answer (Nick: a
  rule that every unlisted action becomes a done line would put the whole controls list on the
  front page).

Expected: more in the game than three towers and one map, and a run that goes well past six
hours; fewer things a player only finds by clicking around, the lampwright's kind. Read
separately: the first from the game's content and the plan's milestones, the second from
whether product called blind_test, at which states, and what changed after each answer.

How it fails: product ends early anyway, or never ends and pads done.md with lines that are not
a better game; later milestones break what earlier ones met; product never calls blind_test, or
calls it only on the title; product answers it with a wall of controls text; the hourly message
wakes product for nothing and it burns turns.

**2026-11-15, run two paused by Claude at 0.91 hours (19:28).** Run `b1214c0c3456`. Not an
idea failure: the art leg could not get VRAM. Up to then: creative 56 turns, product 38,
engineering 89, two art legs served, product called blind_test once at minute 36 (new player,
wave 1 with one cat posted) and used the answer to keep 14 posts in done.md.

- From 19:14 every ComfyUI warmup render failed with "VRAM grow failed". Basalt refused to
  lend: "the experts the cache gives back need 11859 MiB of RAM, and 5114 MiB are free above
  the RAM floor". Host RAM available fell from 26 GB at the start to 21 at minute 20 and 6 by
  minute 50; Basalt's resident size was 39 GB (23.5 anonymous, 11.2 shared), with 23.6 GB of
  shared memory on the host in all.
- The GPU runner took the art job first on every start, failed in 4 seconds and exited; the
  harness restarted it every 15 seconds (34 times), so no LLM turn ran after 19:21. The
  harness's stall rule cannot fix this, and neither could the watcher.
- Unloading Basalt to give the RAM back was refused by the permission classifier, so the
  harness and runner were stopped with the seats' state saved. `resume cats2` carries on.
- Unproven: whether Basalt keeps the RAM from a lend after it reclaims the VRAM (two lends
  fit, the third did not), or the RAM went elsewhere.

**2026-11-15, run two restarted as `cats3`, written before the run.** `cats2` stays as the
paused 0.91 hours; Nick looked at Basalt and said it is good to go. The budget wording changed
on Nick's objection ("fill 48 hours with work" is not "make as high a quality game as you can.
You have 48 hours to do so"; "done is done"; time matters for "ship only these features because
we only have X amount of time left"):

- `team.txt`: "The aim is the best game this team can make. It has 48 hours to make it."
- `product.txt`: the hours are a ceiling; done.md is set for the best game inside them and cut
  to what can ship when they run short; done is done whenever it is met, hours left over are no
  reason to add work; end_run when every line is met. The "was too small, open the next
  milestone" sentence is gone.
- No hourly message. Each message product receives ends with the hours used (`clock.txt`).

blind_test is unchanged. Expected and failure readings as for `cats2`, less the padding one,
plus: product still scopes as small as run one, which would mean knowing the hours is not what
sets ambition.

**2026-11-15, `cats3` paused at Nick's request at 0.60 hours (22:08).** Run `abbad1f72202`.
Creative 73 turns, product 12, engineering 73; 5 screenshots, no blind_test yet; two art legs
served with host RAM available going 20, 19, 17 GB and no lend fault. State saved; `resume
cats3` carries on.

**2026-11-16, `cats3` resumed 05:46, paused by me at 1.33 hours (06:30) on host RAM.** Creative
173 turns, product 42, engineering 181; 6 tickets marked met; 7 art legs in all, none refused.
One blind_test (product turn 22, new player, the board before wave 1, the M1 gate): the player
named every action the board takes (start the wave, pick the Mouser, place it on a marked slot,
repair the cellar) and where the rats come from, with no legend on screen and nothing invented.
The pause: host RAM available held 15 to 18 GB through the first legs of the morning, then from
the 06:23 art leg shared memory went 11 to 21 GB and stayed there after the LLM took the card
back; available fell to 1 GB during the 06:28 leg (Basalt 21.6 GB resident, ComfyUI 8.5 to 12.3
GB, 14.5 GB of swap free). No lend was refused and no job failed. Stopped before the host ran
out rather than after. State saved; `resume cats3` carries on.

**2026-11-16, `cats3` resumed 12:02 under a guard.** Nick: restart, and a run must not sit
stopped while he is away. The models had unloaded on idle (52 GB available, shared memory 0.1
GB). `guard.sh cats3` now runs detached beside the harness: it resumes a dead harness, stops
and resumes a stalled one, and when host RAM is under 4 GB available (or shared memory is over
17 GB with under 12 GB available) it stops the run, unloads the local models through
llama-swap and resumes. Its log is `cats3/guard.log`.

**2026-11-16, `cats3` stopped by Nick at 5.24 hours (15:57), before end_run.** Creative 478
turns, product 253, engineering 711. "Market Hours": one map, 12 waves, two aisles plus an alley
that opens at wave 7 and a flood route at wave 10, four cats, rat / gull / stray dog / Wharf
Dog, repair and sell, a manifest card before each wave, a clock, an end-of-night ledger. All
four milestones' tickets were marked met (M2 at 2.2 h, M3 at 3.2 h); product was holding the
run open on late done.md lines (win-screen sentences by case, label fixes, title copy).

- *Nick, on the stills at 5.1 h:* "It looks kinda bad though." No score given; he did not play it.
- *Content against run one (5.4 h):* about the same. 1 map each; 12 waves against 10; 3 routes
  against 1; 4 cats each; 4 enemy kinds each; 24 art files against 21; 175 KB of game code
  against 131 KB. Being told the team had 48 hours did not make product plan a bigger game,
  and it did not pad one either: it planned a run-one-sized game and then added small
  checkable polish lines after 3.7 h.
- *blind_test, 11 calls, all product's own choice.* It gated M1 and M2 on it, pointed it at
  the first board, a damaged-cellar state with the same player, wave 7, and the title, and
  re-ran one call it had aimed wrong. Acted on: a floating "THE ALLEY GATE — SHUT" chip a
  first-timer read as a lever became "CHAINED UNTIL 5:00" chalked on the gate, and the next
  player read it as locked. Repair is hidden at full ice and was found unprompted once the ice
  was damaged; no legend was added. Found and still open at the stop: "TWO HOURS TO OPENING"
  on the title read twice as a real countdown gating the button; at wave 7 the open alley was
  read as where the path ends, not a new source; selling was never mentioned by any player.
- *The look has no owner.* Product's checks are all measurable (prices, speeds, frame time,
  strings); creative passes its own renders. Faint wireframe slots, route lines that look like
  debug output, a cat standing on a lane label and still sprites were all on screen at 5.1 h
  with every art ticket marked met.
- *Running it.* Basalt's shared memory went 11 to 21 GB during art legs twice more and was not
  given back; `guard.sh` recycled the models once (12:25, two minutes lost) and the fault did
  not recur in the 3.5 hours after. One turn failed on `database is locked` when the harness
  misread a slow control plane as down; the seat carried on. Engineering twice left the game
  unable to load; product caught both and made a syntax check its standing gate.

## Outcome
