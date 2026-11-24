# Bell & Bramble — a potion shop game

## The premise

You inherit **Bell & Bramble**, a soot-stained potion shop on the edge of the town of
Hollowmere, from your grandmother Morwen. She is not dead. She is *missing*, and the only thing
she left behind is a ledger full of half-written recipes, a cauldron that still smells of mint,
and a note: *"Mind the shop. The forest knows what I owe."*

The town is full of people who need things that no one else will make for them: a fisherman who
needs to apologise to a gull, a magistrate who wants to forget every Tuesday, a girl who would
very much like her shadow to stop following her. You gather what the forest grows, you brew
what the town needs, and you try to earn enough coin, Renown and half-recipes to keep the shop
alive — and to find out where Morwen went.

**Tone:** warm, funny, a little bit haunted. Cosy shopkeeping with a curious forest underneath it.
No grimdark, no combat. The tension is time, money and knowing what the customer actually meant.

**Player goal (short):** survive the month, restore the shop's Renown, learn Morwen's recipes,
and reach the Grand Hollowmere Market Fair with something worth selling.

## What the player actually does

A run is a **day**. Each day has three phases, and the player is always doing one of:

1. **Forage** — walk a small forest clearing with WASD/arrows and pick ingredients before the
   light runs out. Movement, route choice, and the basket limit are the whole game here.
2. **Brew** — combine ingredients at the cauldron, then work the brew: keep the heat in the band,
   stir when it foams, take it off before it turns. A short, tactile timing challenge, never a
   long one.
3. **Sell** — customers queue at the counter with a request written on a card. Read what they
   want, pick a bottle off the shelf (or brew on the spot, at the risk of making them wait),
   and name a price.

Then the day closes, the ledger balances, and the player spends coin on upgrades and sleeps into
the next day with a new set of customers.

## Why the player keeps playing

- **One more day.** A day is a clean, short unit (roughly three to five minutes) with a visible
  result: coin, Renown, one more recipe in the ledger.
- **The customer is the joke and the puzzle.** Every request is odd and specific, and half the
  fun is working out what "something to make my sister's dog respect me" actually needs. Getting
  a strange request exactly right is the game's best moment.
- **Collection.** Ingredients, recipes and customer stories all fill pages of Morwen's ledger.
  Discovering a recipe nobody told you about feels like finding a secret.
- **The ladder.** Tools, cauldron tiers, shop fittings and new forest zones unlock on a schedule
  the player can see coming, and each one visibly changes how a day plays.
- **A story that drip-feeds.** Morwen's half-recipes point at places in the forest. Each new zone
  reveals a little more of what she was doing out there.
- **A grade at the end.** The Fair marks the end of the story and scores the shop on Renown,
  recipes and coin, so a second run has something to beat.

## The loop in detail

```
        ┌──────────────────────────── SLEEP / SPEND ────────────────────────────┐
        │                                                                       │
  FORAGE (day, light-limited)                                        SELL (afternoon)
   pick 1 clearing, walk it,                                          customers queue,
   fill basket, watch the sun                                          read cards, quote,
        │                                                              hand over / turn away
        ▼                                                                     ▲
   BREW (any time, costs time)  ── known recipes, guessed recipes, ──────────┘
        │                          failed sludge, quality tiers
        └── better potion = better answer to tomorrow's requests
```

- **Foraging is the constraint.** The basket holds only so much, ingredients have quality
  (a perfect moonpetal vs. a wilted one), and some zones are only worth entering with the right
  tool or light. Choosing *which* clearing today is the day's first real decision.
- **Brewing is the investment.** Ingredients are consumed whether the brew works or not. Known
  recipes are reliable; guessing is how you learn, and how you occasionally strike gold.
- **Selling is the payoff and the read.** Customers pay for fit, not just for potion: the right
  effect, the right strength, and the quirks on the card (colour, temperature, smell, size of
  bottle). Overcharging a rich customer is fine; overcharging a poor one costs Renown.
- **Night is the review.** Coin in, Renown up or down, ledger updated, upgrades bought.

## Major systems

### Ingredients
Every ingredient is a plant, fungus, mineral or creature-part with **four numeric essences**
(the shared axis set the whole game is built on — e.g. warmth, memory, sleep, wildness) and a
**quality** from poor to perfect. Essences combine additively; quality multiplies potency.
Ingredients also carry tags used by customer quirks (smells of mint, glows, is bitter, is
illegal-ish). Ingredients are gathered fresh and **wilt over days** unless kept in a better
shelf or jar, which is what most shop fittings are really for.

### Recipes & the ledger
A recipe is a named potion with a required essence profile, a potency band, and a shape (how
many ingredients, whether it needs heat held high, whether it must be stirred). Recipes are
**known** (bought, gifted, found), **discovered** (you brewed the profile by accident and the
ledger recognised it), or **unknown** (Morwen's torn pages show part of the formula). The ledger
is the player's collection screen and the game's memory of what they've learned.

### The cauldron
Brewing is real-time and short. The player adds ingredients into the cauldron (a slot-based
combine, not free text), then tends it: heat rises and falls with a bellows/stoke control,
foam appears and must be stirred, and the brew "peaks" — a window in which bottling gives the
best quality. Letting it boil over wastes ingredients and time. Higher-tier cauldrons widen the
window, allow more ingredients, and let you brew several batches at once.

### Customers
Customers arrive on a schedule, each with a request card: a **need** in plain (funny) language,
the essence profile that satisfies it, a tolerance for potency, one or two **quirks**, a budget,
and **patience** (a visible timer). Archetypes give the town a face: the fisherman, the
schoolteacher, the night watchman, the fussy noble, the apprentice who wants to impress, the
regular who always orders the same thing. Later customers are stranger and less forgiving, and
some are recurring characters with their own small stories. Serving a customer well builds
Renown; a wrong potion or an empty counter costs it. Some customers ask for things you cannot
yet make — the game tells you so, and that is the hook for tomorrow.

### The shop
Upgrades are bought between days and are all **visible in the shop** as you buy them: a bigger
cauldron, more shelf space (and slower wilting), a bell over the door (more customers), better
scales (higher prices), a stove (brew faster), a cat (patience, and it is a cat). Each upgrade
changes how a day plays rather than just adding a number.

### Progression & Renown
Renown is the shop's standing, and it gates the good stuff: new zones, new recipe sources,
better customers, and the story beats. Days are numbered, and the calendar shows what is coming
— a Guild inspection, a festival, a storm that ruins foraging. The five forest zones unlock in
order and each has its own ingredient pool, hazards (brambles, fog, dark), and one Morwen clue.
The final beat is the **Grand Hollowmere Market Fair**, where the shop is graded.

### Failure
There is no death. Running out of coin means a bad week, not a game over: the shop limps on with
fewer customers and cheaper ingredients, and Renown is what actually kills a run if it collapses
completely (the Guild closes the shop — an ending, not a crash). This keeps the game forgiving
enough for a cosy loop while still giving the player something to protect.

### Saving
The game saves the day state automatically at each sleep, so a session can be one day or ten.

## The space

**The shop** is a single room the player sees from the side/three-quarter, with the cauldron,
the counter, the shelves and the door always in the same place — a place the player learns.
It is where the player brews, serves, upgrades, and reads the ledger. Its layout grows as
fittings are bought.

**The forest** is five clearings the player walks in from above, one per outing, each a small
enclosed area with a gate, ingredient spawns, and something to avoid or to find:

- **Forest Edge** — gentle, plentiful, safe. Teaches picking, basket, and wilting.
- **Bramble Hollow** — dense and thorny; good essences, but scratches cost time and spill basket
  space. Teaches route choice.
- **Moonfen** — wet, misty, slow to cross; night-blooming ingredient quality is high but the
  light fades fast here. Teaches the lantern.
- **Cinder Ridge** — hot, sparse, dangerous footing; the only source of fire-essence minerals.
  Teaches the cooling pouch.
- **Starfall Glade** — the deepest, darkest, richest place; open only late, and where Morwen's
  trail ends.

Each zone is written as numbers the game loads (size, spawn points, hazards, exits) so art,
engineering and the game's content all agree on one layout.

## Look and feel

- A warm, dim shop at golden hour versus a green, cool, dappled forest: the two places should be
  instantly tellable apart at a glance.
- Bottles are the stars: every potion has a visible colour and shape so the player can read a
  shelf at a glance. Potion colour is derived from essences, so the shelf becomes a colour chart
  of what the player has made.
- The customer queue, the request cards, the cauldron and the ledger are all in-world objects;
  the shop should feel full of *stuff* the player made.
- Animation: walking and bobbing in the forest, ingredients gently swaying, a cauldron that
  bubbles, steams, foams and flashes on the peak, bottles that tip and pour, customers who
  enter, wait, fidget, and storm out, a shop that visibly gains fittings.
- Sound: soft forest ambience (wind, birds, wet steps), a bubbling cauldron whose pitch rises
  with heat, a pleasant chime when an essence profile clicks into a recipe, coins, a door bell,
  a cat. Music is a small, warm, looping theme per place, fading between shop and forest.

## What this is not (v1 scope)

- No combat, no character stats, no free-text ingredient mixing.
- No multiplayer, no real-time calendar.
- The town is characters who come to the counter; the player does not walk around town.
- Content target: five zones, a roster of ingredients and recipes large enough to fill the
  ledger across the story, roughly a month of in-game days with a scored ending and an endless
  post-game. All of those counts and values live in `data/` as the game's single source of truth.
