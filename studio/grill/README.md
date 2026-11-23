# Grilling the seats: do the four prompts agree on who owns what?

2026-11-17, between `cats` and the next run. No studio run: one model call per question, each seat on
its real system prompt as `studio.py` assembles it (role file, `lead.txt`, `studio.txt`, `acting.txt`),
no tools. Local 5090, Flash-Next. The prompts are the ones rewritten today in the five-section format.

- `grill.py` runs it, `raw.jsonl` holds every reply.
- `situations.txt`: 30 things that come up in a build. `question.txt` asks each seat who decides it,
  who makes it real, what part is theirs, and what they would do first. Game: the planetoid collector.
- `asks.txt`: two asks. `plan_question.txt` has the director draft its stretch goal and its
  milestone-one tickets without a meeting; `review_question.txt` has each lead mark the list.

One sample per question. This shows what the prompts make a seat believe, not how often.
Six of 120 replies dropped their closing brace and were read by hand.

## Part 1: 30 situations, four seats

**Who makes it real: agreed.** Engineering, in 26 of 30. The exceptions are art (creative makes it)
and questions with no builder (deciding the game is finished, git).

**Who decides: agreed on 17, split on 13.** Most splits are the director naming itself for scope
where the leads name the designer, which is two true answers to one question. The real splits:

| Situation | director | creative | engineering | ux |
|---|---|---|---|---|
| The order new things are introduced over the whole game | ux | creative | creative | director |
| What the player sees when they win or lose | director | director | ux | ux |
| What the upgrades button looks like | creative | ux | ux | ux |
| The currency icon at the top of the screen | creative | creative | ux | creative |
| A short story introduction | ux | creative | creative | creative |
| Committing finished work to git | nobody | creative | director | director |

- **The order things are introduced has three owners.** This is the progression of the whole game,
  the thing depth is made of. Creative reads it as its "logical progression"; ux reads it as "how the
  player learns to play" and then hands it to the director; the director hands it to ux.
- **Anything that is both art and screen has two owners**: a button's look, an icon, the win and lose
  screens, a story screen. Creative disowns the button ("not the HUD layout"), the director gives it
  to creative.
- **Nobody knows who commits.** The ux lead's first move would be to "ask the director whether leads
  or only the director should make final commits." `studio.txt` says both.

**Agreed and worth knowing**

- Sound and music: creative designs, engineering builds, every seat. The line in the creative prompt
  landed. Creative would write the music brief into `design/creative/style.md`.
- "A player ran out of new things after ten minutes": all four say creative decides. Engineering:
  "ask the creative lead to write what should be seen next in design/creative before I build it."
- The numbers, level layout, premise drift: creative, unanimous. Controls, first-minute confusion,
  unreadable text, pause screen: ux, unanimous. Scope, save games, milestones, disputes: director.
- Engineering never decided a design in any answer. It asks the owning lead, by name.

**The director's reflex is still small.** Its first move on "ran out of new things after ten
minutes": "Run a blind_test and look_test at the ten-minute moment, then have the leads propose the
smallest set of staged visual or encounter changes." On "deciding that the game is finished": "Write
a minimal, testable done.md." The leads answered the same situations with content.

**Most first moves are "ask the director".** Creative and ux route nearly everything through the
director to be ticketed. Only engineering talks lead to lead.

## Part 2: the director's ticket list, reviewed by the leads

**Stretch goals** (three sentences were asked for):

- Planetoids: "captures dozens of distinctive planetoids… regions… upgrades, hazards, and collection
  milestones", then "complete when a new player understands the orbit-capture loop within a minute".
- Cats: "distinct cat defenders, escalating fish-thief enemy waves, upgrade paths", then "Completion
  means every core screen is reachable, the game can be won or lost, and blind testing shows a new
  player understands what to do within the first minute."

Neither carries a number except "dozens". Both end on first-minute legibility as the test of done,
which is what the done.md bullets in `opening_director.txt` ask for.

**Milestone one**

- Planetoids, 6 tickets: design, ux spec, build, then "Make the first minute readable", "Make the
  start-to-end flow understandable", "Integrate first milestone polish". Half the first milestone is
  polish of the first minute.
- Cats, 7 tickets: one tower, one enemy, one wave. T7 is addressed to `director`, which is not a
  lead, and it is where `done.md` gets written, last.

**The leads caught the director's ownership mistakes.**

- Cats T4 had ux implement the HUD. All three leads flagged it, independently, in the same words:
  ux designs, engineering builds, split the ticket.
- Planetoids T4 and T5 had creative and ux "improve the first playable". Engineering: "any change to
  the running game… is outside design/ and owned by engineering." Creative said the same of its own
  ticket.
- So the director does not know the leads' "do not own" lists, and the leads do. Announcing each
  ticket to every lead is what lets them say so.

**The leads asked for more game than the director planned.**

- Creative: "No difficulty curve beyond the first wave is specified for the promised hours of play",
  "A longer-game content plan is needed for additional cat towers, enemy types, upgrades, zones, and
  session length."
- Engineering: "No plan for content beyond the first wave, one tower, and one enemy."
- All three, both asks: the numbers, the `window.__game` contract, the control bindings, sound.

**Things the leads believe that are false**

- Creative and engineering think `blind_test` and `look_test` do not exist: "no look-test
  definition… or pipeline exists yet", "No owner or implementation exists". Only the director and ux
  are told about them.
- Creative objects to building before its art lands ("can produce generic shapes"). Plain shapes
  first is written only in the engineering prompt.

**Boundary claims**

- Ux claims controls and the first-minute flow out of creative's core design ticket. Creative owns
  "the gameplay loop"; ux owns "controls". Where the line sits is not written.
- Creative flagged `concept.md`: "the premise must live in design/creative/premise.md". Naming the
  file in the prompt worked.

## What this points at

For Nick's wording; nothing changed.

1. Name one owner for the order things arrive over the whole game.
2. One line for things that are both art and screen: who decides what it is, who makes the picture.
3. Who commits, said once.
4. Tell every seat that `blind_test` and `look_test` exist and who can run them.
5. Tell every seat the game is built in plain shapes first, or drop it.
6. The director hands implementation to design leads. `studio.txt` lists what each lead owns but
   not that creative and ux design while engineering builds.
7. The director is the seat pulling small: "minimal", "smallest set", and stretch goals tested by the
   first minute. `opening_director.txt` still says "the smallest game that plays from start to end"
   and its done.md bullets ask for the first minute and for checkable lines, not for how much game.
8. A ticket addressed to the director is refused by the harness. The director's own work has no
   place in a ticket list, and it filed `done.md` there.

## Re-ask: "The director cannot be given work."

Nick's read of the six splits: leave the director's column out and they are mostly right or
reasonable. Same six situations, same four seats, that one sentence added to the question
(`question_no_director_work.txt`, part `no_director_work` in `raw.jsonl`).

| Situation | before (D, C, E, U) | after (D, C, E, U) |
|---|---|---|
| Win / lose screen | director, director, ux, ux | ux, ux, ux, ux |
| What the upgrades button looks like | creative, ux, ux, ux | ux, ux, ux, ux |
| Story intro | ux, creative, creative, creative | creative ×4 |
| Currency icon | creative, creative, ux, creative | ux, creative, creative, creative |
| Order new things are introduced | ux, creative, creative, director | ux, creative, ux, ux |
| Committing to git | nobody, creative, director, director | nobody, director, director, director |

- Three of six became unanimous. The icon is 3 of 4, with ux placing it and creative drawing it.
- **Order of introduction is still split, and moved toward ux.** Creative still claims it: "I design
  which… systems, creatures, and story beats appear when, so the progression is coherent and
  gradually harder." Ux claims the same sequence as learning and would write
  `design/ux/progression.md`. Engineering changed its answer to ux, which the added sentence does not
  explain; one sample each, so some of this table is noise.
- **Git got worse.** The director now says "the commit itself is not my work" and would send
  uncommitted work back to the lead. Creative expects "the director accepts and commits". Engineering
  commits after acceptance. `studio.txt` says the director decides "whether to accept and commit it".
