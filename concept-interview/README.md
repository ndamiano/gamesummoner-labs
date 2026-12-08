# concept-interview — the bible's author is interviewed for the concept, one decision at a time

Status: abandoned 2026-11-15 (plan phase only, four arms on the cats ask; nothing built)
Control: the cats ask on the bible-first chain, `14229225094c` (the same chain with no interview;
Nick: "an actual game from an amateur", 3 towers, 5 levels, no upgrades, towers unexplained,
cluttered), and the same ask on Nick's own concept, `816d5ac86674` (`labs/skeleton-first`; Nick:
"the best version of this game that we've got. By like a lot"). Both Flash-Next on the local card.

Everything below is Claude's draft, written 2026-11-14 before any run, for Nick to reword.

## Purpose

Every high grade of the November design labs has Nick's decisions in it. skeleton-first built
from his concept paragraph. The genre-first cats 8 had his mockup prompt, his pick and his note.
With the model in that seat the same chains gave two games of five (bible-first), a 4
(mockup-first, bakery) and a mean of 5.25 (mockup-first, four asks). The open seat is the one
that decides what the game is.

bible-first put the model in it with two calls: a bible, then `minimum.txt` writes the concept
from the bible alone. On the cats ask the bible has a why (1,040 words) and the concept is
"Slingshot Cat, Spray Bottle Turret, Yarn Cannon": cats operating weapons, where Nick's concept
was a sleepy cat, a pouncer and a swiper. On the bakery ask the bible's own loop (scare, then
steal) is not in the game. The fiction is written and then nobody is asked what of it goes on the
screen; one call decides every slot of the concept at once.

`labs/pitch-interrogate` tried an interview between two roles of the same model and is the only
automated chain Nick said "feels like a game about a frog" of. Its log puts its failures on the
implementation, and the tenth arm written to fix them never ran:

- The interrogator asked the pitcher how decided systems work (10 of 14 questions on the cats
  ask). The pitcher ruled every crate a target and the design had no path.
- Any named thing without a how was a crack, so one sentence of texture became 98 design lines of
  warnings and repairs.
- The sheet dropped 15 of JEV's 23 decided lines.
- Questions came in no order of dependency: what the frog does on the ground was asked in round 5
  of the fifth arm and never in the sixth.

By hand the same interview worked (`pitch-interrogate/zombie`): Nick pitched, Claude asked with a
guess attached, four rounds, and the design built clean through four tiers.

The shape of the fix is the grilling skill's (`mattpocock/skills`, `skills/productivity/grilling`):
the decisions are a tree, a round asks only the questions whose parents are settled, each question
carries a recommended answer, and facts are the interviewer's to know while decisions are the
other party's.

## Hypothesis

**What changes.** One step is added to the bible-first chain, between the bible and the minimum.
The bible's author (the pitcher, holding the bible) is interviewed by a designer (the
interrogator, holding the bible, JEV's decided lines and the shape). The minimum is then written
from the bible and the rulings. JEV, the bible prompt, `plan_process.txt`, the builder, the gates
and the model are bible-first's, unchanged.

The interview differs from pitch-interrogate's in four ways:

1. The questions are the concept's own slots, not cracks in prose: the one place and what is
   where in it; who the player is on the screen; what acts on its own and what it does; the one
   thing the player does and what it produces; the two or three kinds of each thing. Nothing
   else is asked, so a sentence of the bible that fills no slot stays in the bible.
2. A round asks only the slots whose parents are ruled. The verb and what it produces come
   before the kinds; the place comes before what is where.
3. How the shape works is a fact and the interrogator's. It names the shape and what it is made
   of before round one and never asks about it. The pitcher is asked only which of the bible's
   things fills a slot, and why that one.
4. Each question carries the interrogator's own pick from the bible, worded so yes accepts it.
   The pitcher holds a 1,000-word bible, the condition under which pitch-interrogate's pitcher
   overturned 3 of 10 instead of 0 of 15.

**Measured.** One run on "a tower defense game where cats defend a fish market".

- Nick's grade and words against `14229225094c` and `816d5ac86674`. This is the measure.
- The kinds in the concept: grown from the bible's fiction, as Nick's three cats were, or things
  holding weapons, as the control's were.
- Questions that ask how the shape works: 0 (pitch-interrogate cats: 10 of 14).
- Recommended answers the pitcher changed, out of those offered.
- The concept still fits 150 words and the plan's skin stages still change no rule or number.

**Why it should move.** The control decides every slot in one call with the shape in front of it,
so the shape's stock parts fill the slots and the fiction is left to the names. Asked one slot at
a time, with the bible in hand and a pick to push against, the author has to say which of its own
things is the tower and what that thing does.

**Idea failure looks like.**

- The pitcher says yes to every pick and the concept is the control's: one model designing alone,
  with extra calls.
- The rulings carry rules into the concept (targets, meters, failure states) and the build has
  the ninth arm's junk on screen.
- The concept is the fiction's and Nick grades the game at or under the control: the seat was not
  what the grade turns on.

An interview that does not end, questions outside the slots, or a minimum that ignores the
rulings is an implementation failure: prompt fix and rerun from the interview.

Second arm (A), Claude's draft, written 2026-11-14 before its run, on Nick's "A/B. Worth
iterating a few attempts". The first run's pitcher changed none of six picks; the interrogator
had read the bible and picked from it. What changes (`--blind`): the interrogator has not read
the bible (`opening_blind.txt`), and each question carries its guess at what a game of the shape
ordinarily has in the slot, then asks what the writer's game has there
(`interrogator_blind.txt`); the pitcher is told the guess is the ordinary game and not its own
(`pitcher_blind.txt`). Same bible (`cats-blind/`). Measured: guesses the pitcher replaced, out
of those offered; the tower kinds against the first run's. Idea failure: the pitcher still says
yes, or names the bible's weapon towers again because the bible holds nothing else, in which
case the seat that matters is the bible's.

Third arm (B), same draft: the second arm on a bible written fresh by bible-first's unchanged
`bible.txt` (`cats-fresh/`, decisions reused). Measured: whether a fresh bible's towers are
again cats holding weapons, and the same counts as the second arm. No longer differs from the
control only after the bible.

Fourth arm, same draft, written 2026-11-14 after the second and third ran and before its own
run. Both blind interviews got the writer's own things, and both let things past the slots: the
third asked the kinds of "each thing" and got kinds of spawn points, aisles, the defended point
and coins; RULED pasted the writer's answers whole, so customers ducking, decoy chalkboards and
a customer queue reached the concept. The towers were named for market jobs and are still
shooters. What changes, in the blind prompts in place (each run folder holds the prompts it ran
on): the kinds slot is two slots, the kinds of what the player's action produces and the kinds
of what acts on its own; a RULED line is at most thirty words, the writer's names and what each
thing is seen doing, and what fills no slot is left out; the pitcher answers one sentence per
thing and is told a kind is told apart by what the thing itself does in its world, and that a
thing holding the ordinary game's tool is still the ordinary game. Same reused bible
(`cats-blind2/`). Measured: things in the concept that fill no slot (second arm: customers,
panic; third: decoy chalkboards, customer queue, prize fish, shop money); the tower kinds, a cat
doing what a cat does or a cat with a launcher; rulings over thirty words. Idea failure: the
towers come back as shooters under new names, which puts the weapon in the bible and JEV's
decided lines ("aim", "shoot") and not in the interview.

## Setup

Model: Flash-Next on the local card, every seat. From the repo root, with `venv/bin/python run.py`
up:

    venv/bin/python labs/concept-interview/build.py plan cats    # interview, minimum, stages; stops
    venv/bin/python labs/concept-interview/build.py build cats   # the staged build on cats/run.txt

- `interrogator.txt` is the designer's system prompt and `opening.txt` its first turn (the ask,
  the decisions, the bible). Each round it writes RULED and QUESTIONS; it ends the interview with
  the line INTERVIEW OVER. The script stops with an error after five rounds without it.
- `pitcher.txt` is the writer's system prompt. Its history opens with bible-first's `bible.txt`
  as the request and the bible as its own reply, so it answers as the bible's author.
- `minimum.txt` is bible-first's with the rulings added (the interrogator's last RULED list,
  `rulings.md`) and "as the writer ruled it" in the concept's instruction.
- `bible.txt`, `plan_process.txt` and the build are read from `labs/bible-first`, unchanged.
- `cats/ask.txt`, `decisions.txt` and `bible.md` are copied from `labs/bible-first/cats`, and
  `build.py` keeps a label's decisions and bible when they are already there, so this run differs
  from `14229225094c` only after the bible. That bible already has weapon towers in it ("a cat
  with a slingshot, spray bottle turret, tuna lure, yarn cannon, or stink bomb launcher"), so
  the kinds measure is taken on a bible that leans the control's way.

- `--blind` swaps in `opening_blind.txt`, `interrogator_blind.txt` and `pitcher_blind.txt`. The
  blind prompts are edited in place between attempts; each label's folder holds a copy of the
  prompts its run used. `cats-blind/` and `cats-blind2/` reuse the bible-first bible;
  `cats-fresh/` has no `bible.md` going in, so the run writes one.

Written per label: `interview.md`, `rulings.md`, `minimum.md`, `design.md`, `stages.json`,
`run.txt`.

## Log

**2026-11-14, 21:02, plan phase once: `build.py plan cats`, run `74da29f8719f`, not built.**
Decisions and bible reused from `labs/bible-first/cats`. Three rounds of questions (3, 2, 1) and
the interrogator ended the interview itself in round 4. The order held: the action, the actors
and the place in round 1, the kinds of towers and of nuisances in round 2, where things are in
round 3. The shape was named before round 1 and no question asked how it works (0 of 6;
pitch-interrogate cats 10 of 14). No ruling carries a number, a meter or a failure state.

The pitcher changed none of the six picks. Every answer opens "Yes" and adds what the thing
looks like (an apron and a fish-shaped slingshot, paw-shaped puddles, pot lids and crate
shields). The towers are the slingshot cat, the spray bottle cat and the stink bomb cat; the
control's were Slingshot Cat, Spray Bottle Turret and Yarn Cannon. All three are cats now and
each is still a cat holding a weapon, as the bible has them. The plan is 23 stages in
skeleton-first's order (1–10 framework, 11–15 replacements, 16–18 UI, 19–23 the game).

Read: the first idea failure as written, one model designing alone with extra calls. Two causes
the run cannot separate. The interrogator read the same bible the pitcher wrote and was told to
pick from it, so a pick could not miss; pitch-interrogate's 3 of 10 came when the interrogator
had not seen the page. And the reused bible has only weapon towers in it, so there was no other
thing of the writer's to name. What the interview did deliver is the ordering and the
fact/decision split, both clean on the first try. Verdict: idea failure on recommended picks
from a shared bible; the concept is the control's with better descriptions, so a build would
measure little. Not built, pending Nick.

**2026-11-14, 21:26, second arm, plan phase once: `build.py plan cats-blind --blind`, run
`d21ec7252c29`, not built.** Same bible. Two rounds of questions (3, 3), over in round 3. No
question on how the shape works (0 of 6). The pitcher took none of the six guesses: no answer
opens "yes" (first arm: six of six). Against a guessed street with a stall at the end it put the
Market Heart, a communal fish crate at the centre; against click-to-place, paw-stamping cats
from a Market Hand; and the towers are Fishmonger Cat (fish-bone pellets, bonks stolen fish back
into a crate), Frost-Counter Cat (icy brine, the aisle goes slippery and pests slide into
crates) and Tuna-Lure Cat (pests chase the lure away from the Heart). First arm: slingshot cat,
spray bottle cat, stink bomb cat. The round-2 guess for the towers was built from the pitcher's
own round-1 words, so that one guess was not blind. Concept 145 words, 24 stages in
skeleton-first's order.

What went past the slots: the answers run three sentences and RULED in round 3 is the answers
pasted whole, so the concept has gulls that "panic customers" and raccoons that "stop to eat,
and knock crates toward it". The how-built paragraph still says each thing replaces a
placeholder only, and stages 10 to 16 are replacements that keep behaviour.

Read: the rubber stamp was the shared bible. With the designer blind, the writer names its own
thing every time, on the same bible that gave weapon-cats to the first arm. The kinds moved from
a cat with a weapon to a cat with a market job, and each still shoots. Not an idea failure; two
implementation gaps (long rulings, texture in the concept).

**2026-11-14, 21:32, third arm, plan phase once: `build.py plan cats-fresh --blind`, run
`b1719f75c686`, not built.** Decisions reused, bible written fresh (1,042 words). The fresh
bible's cats are Sardine Sniper, Tuna Cannon, Catnip Bard, Litterbox Tank and Catapult Cat: the
unchanged bible prompt writes role-and-weapon towers again. Two rounds of questions (3, 2), over
in round 3, none on how the shape works. The pitcher took none of the five guesses, and its
towers are not the bible's: Crate Cat (leaps on a crate, thwacks, knocks back), Tuna Cat (perches
on a scale, arcing tins that splash an aisle), Chalk Cat (a sign-painter whose price tags
confuse). The action is a fish-shaped rubber stamp that hires a cat from the nearest stall.
Concept 131 words, 24 stages.

What went past the slots: round 2 asked "the two or three kinds of each thing" as one question
over six things and got kinds of spawn points, of trouble, and of coins; the concept carries
decoy chalkboards, a customer queue, coin crumbs, fish tokens and "golden prize fish flash for
shop money". That is the second idea failure's material (a shop, a second currency) arriving
through a slot worded too wide, so it is logged as an implementation gap.

Read: the weapon towers are the bible prompt's habit, not one bible's accident, and the blind
interview does not repeat them; it gets the writer to say something the bible did not. Whether
that is better is Nick's grade and nothing here measures it. Verdict for both: the blind
interview works as an interview; the slots and the rulings need tightening before a build.

**2026-11-14, 21:40, fourth arm, plan phase once: `build.py plan cats-blind2 --blind`, run
`c0ec17c036bc`, not built.** Reused bible, tightened blind prompts. Two rounds of questions
(3, 3), over in round 3, none on how the shape works. The kinds were asked as two questions, of
the cats and of the nuisances, and of nothing else. The rulings are one line a slot, about
thirty words at most. The concept is 128 words and holds nothing that fills no slot: no
customers, no shop, no second currency. One rule did come through a kind, "crab thieves that
shrug direct shots and slide off puddles", and the round-2 answer's raccoons that are
"targetable only when a spotlight catches them" were cut down to "bicker behind ice tubs" by the
thirty words. 23 stages in skeleton-first's order.

The towers are the spray-bottle cat, the tuna-lure cat and the yarn-cannon cat: three of the
five weapons in the bible's own list, and two of the control's three. The pitcher took none of
the six guesses again, and what it put against "a basic shooter, a long-range sniper, and a
splash defense" was its bible. What each does is not damage (a puddle that slides, a lure that
pulls into a circle, yarn that knots a crowd), and the thing is still a cat holding a tool. The
line added to the pitcher for exactly this did nothing.

Read: the implementation gaps closed (slots, ruling length, texture). The idea failure as
written for this arm: the weapon towers came back. Across three blind runs the kinds were market
jobs, new cats the bible did not have, and the bible's weapons, one run each, so the kinds are
noise between draws and the prompt line is not what moved them. The writer answers from its
bible, and the bible prompt writes weapon towers both times it was run; the interview can keep
junk out of the concept and cannot put in a fiction the bible does not hold. The next lever is
the bible, which is bible-first's and not this lab's to change without Nick. Not built, pending
Nick.

## Outcome

Closed by Nick, 2026-11-15, without a build. The four arms tuned which towers go in a slot,
which is none of the five things Nick names as what makes our games bad. The question moved
to `labs/dev-team`: a team of seats that own the premise, what done is and the running game.
