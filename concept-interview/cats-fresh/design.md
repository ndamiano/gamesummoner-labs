# 0. CONCEPT
A hand-built top-down Night Shift fish market fills the screen: stalls around edges, wet, scuffed, decorated aisles run from leaking fish bins, slamming delivery doors, and flapping gull nets to a far cooler defended by a pulsing Freshness Seal, decoy chalkboards, and a customer queue. A chalkboard coin counter sits top-left. The player is a fish cursor stamp. Stamping an empty crate tile beside aisles spends coins and hires a cat from the nearest stall: it leaps onto the crate and shoots: Crate Cat thwacks nearby thieves, Tuna Cat splashes arcing tins, Chalk Cat tags confuse foes into dropping coin crumbs. Gulls glide at the Seal, raccoons push carts along lanes stealing crumbs, mice skitter under crates gnawing it. Defeated trouble pop fish tokens; golden prize fish flash for shop money.

# 1. DECISIONS

Game prompt: a tower defense game where cats defend a fish market
dimension: 2d
camera: top-down
time model: real-time
movement model: no movement, cursor only
session shape: a sequence of levels
failure: restart the level
tone: silly
size: a handful of levels, under 30 minutes
win/lose: none
core mechanics: enemies, defend a point, place, spawn points, placement, aim, waves, shoot, objectives, currency
supporting mechanics: prices, difficulty ramp, unlocks, rewards, buildable pieces, score, shops
extra mechanics: armour / defence, bosses, hints, merge, damage types, consumables, hand, decoration, medals / ranks, cutscenes
art style: flat vector: clean flat shapes, solid colours, crisp edges
palette: saturated: bright, strong colours
typography: hand-lettered: drawn, irregular letters
music: chiptune: retro console bleeps
sound effects style: retro bleeps: synthesized chip sounds
screens: title, pause, settings, game over, level select
hud: health, score, wave number, currency
effects: particles, hit flash
accessibility: colour-blind safe palette, reduced motion, difficulty options

# 2. HOW IT IS BUILT

Build it as a plain top-down tower-defense loop first: a 12x8 tile grid, 3 square spawn markers, square path cells, 5 timed waves, round enemy squares, a red target square with dummy props, gray turret squares, and a fake coin counter, wired until enemies follow fixed lanes, attack the target, die, and fail the level if the target is touched. Then replace placeholders one at a time with the ruled screen things only: spawn squares become leaking fish bins, delivery doors, and gull nets; path cells become wet, scuffed, decorated aisles; the target and dummy props become the Freshness Seal, decoy chalkboards, and customer queue; turret squares become crate tiles where the fish stamp cursor hires Crate, Tuna, or Chalk cats; enemy squares become gulls, raccoons, and mice; coins become crumbs, tokens, and prize fish. Finally skin the HUD and placeholder pause, restart, and game-over states. No concept thing adds a new rule, system, or screen. A top-down real-time tower defense is enemies, waves, spawn points, fixed lanes, a defended point, placeable attackers, and currency; nothing in the concept changes what a top-down real-time tower defense is.

# 3. THE GAME WE WANT

## Story

You are the new Night Shift Manager of the Whiskerhaven Fish Market, a bright, noisy, slightly smelly harbour market where cats run every stall, every crate, and every suspiciously tidy mop bucket. One morning you realise the obvious solution to every problem — “just pick up the fish and run” — is not open to you, because the market is not just a pile of fish. It is a defended point: the last good fish market in the city, the one place where cats can buy, sell, swap, and loudly inspect tuna without being chased by gulls. Your job is simple in name and chaotic in practice: defend the fish market in a tower defense game where cats defend a fish market.

The stakes are silly but serious in the way small things can become huge when everyone is hungry. If you fail, the fish market closes, the cats scatter, the harbour becomes a sad grey place of empty nets and disappointed meows, and the city’s one remaining fish-based culture vanishes into snack bars and sad sandwich shops. The market is not just a building; it is a social hub, a black market for sardines, a place where elderly cats argue about anchovy prices, and where kittens learn to say “no, that one is for the boss cat.” You cannot abandon the counters, cannot carry the market away, and cannot negotiate with the invaders. You must place defenders, aim, shoot, spend currency, and keep the point alive.

## World

The world is a top-down, brightly coloured fish market seen from above: wooden stalls, stacked crates, ice bins, fishing nets, chalkboard prices, and cats in aprons doing their best to look professional. When the player does nothing, the market keeps living. Cats sweep, polish scales, arrange sardines into decorative fans, haggle over prices, and watch the spawn points with nervous tails. Fishermen unload crates, delivery cats push carts, and customers inspect goods without buying anything, which is always suspicious.

The player acts only with the cursor. They can place buildable pieces, aim turrets, shoot incoming enemies, open shops, buy upgrades, merge cats, place decoration, and use consumables. Each action changes the world in a visible way. Placing a fish-crate barrier slows enemies. Aiming a tuna-turret cat causes it to shoot with a crisp particle burst and a hit flash on impact. Buying armour improves the market’s defence. Placing decoration changes how customers react, unlocking bonus currency if the market looks cheerful enough. The spawn points pulse with intent. Enemies do not simply walk; they path, circle, panic, steal, and try to reach the defended point.

## Content

The places are market zones: the Salmon Quay, the Tuna Alley, the Sardine Stalls, the Ice Court, and the final Harbour Core. Each zone changes the path, spawn points, and objectives. Some spawn points are hidden behind barrels, some open only after a wave, and some can be blocked temporarily by buildable pieces. The people include cat shopkeepers, seagull thieves, raccoon bandits, hungry tourists, and boss cats who demand tribute in fish.

The things to take are coins, fish tokens, scrap nets, and bonus rewards. The things to make are upgraded defenders, armour, decoration, and temporary market stalls. The things to fight are waves of enemies: quick gulls, heavy raccoons, sneaky mice, and bosses that require planning. The things to find are secret recipes, hidden decoration, and secret objectives that reward medals and ranks.

Cats differ by role. A Sardine Sniper shoots single targets. A Tuna Cannon shoots splash damage. A Catnip Bard stuns with silly damage types. A Litterbox Tank takes hits and provides armour. A Catapult Cat lobs frozen fish that slow enemies. Each has clear placement trade-offs: range, speed, damage, area, and cost. Prices vary by shop and difficulty, and the difficulty ramp increases enemy health, speed, and special attacks. Unlocks appear as rewards after levels, including new cats, consumables, and decoration.

Extra systems deepen the silly strategy. Hints appear as scribbled notes on the market board. A hand of consumables lets the player play cat bombs, fish shields, or emergency price hikes. Merge lets two cats become a stronger cat, but only if placement is correct. Decoration raises customer morale and can unlock extra currency. Medals and ranks are awarded for score, speed, and style. Cutscenes show the market reacting to failure or success with tiny animated vignettes.

## A Session

A session begins at the title screen, where a cartoon cat knocks on a chalkboard that says “Defend the Fish Market.” From there the player may open settings, choose difficulty options, toggle reduced motion, select a colour-blind safe palette, or enter level select. The level select shows a handful of levels, each under thirty minutes, arranged as a sequence. The player chooses a level, watches a short cutscene, and enters the market.

The HUD shows health, score, wave number, and currency. A hint tells the player where enemies will spawn and what objective matters most. The player places the first cat, opens the shop, checks prices, and aims carefully. Enemies arrive from spawn points. The player shoots, blocks, merges, and uses consumables. Waves escalate. A boss may enter with a warning banner. The player can pause, adjust strategy, and restart the level if health reaches zero.

If the player succeeds, they clear the objectives, earn score, unlock rewards, and see a silly cutscene of cats celebrating the defended point. If they fail, they get a game over screen for that level, but the whole game does not end in a simple win or loss. The player is invited to try again with better placement, better aim, better timing, or a different build.

## Resolution

The whole game ends not with a single victory screen but with a market-wide ranking. After the final level, the player sees their best scores, medals, ranks, unlocked decoration, and the final state of the fish market. The player is left with a completed market map, a list of unlocked cats and strategies, and a playful record of how well they defended the point across every level. The game does not declare a final win or loss; it leaves the player with mastery, silly trophies, and the satisfaction of having kept the fish market alive.
