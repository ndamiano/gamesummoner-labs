# 0. CONCEPT

3D action-platformer. The camera sits behind and above a character in a third-person view. Second to second the player runs, jumps, and steers across connected platforms, paths, and vertical surfaces; presses a grab input at a wall to climb up, down, and sideways; and presses a charge/shove input to ram movable items and walkers so they slide, topple, or fall off edges. The screen shows the character, the path ahead, movable items, walkers, guards, collectible items, counters, health, and an objective marker. The player wins by reaching the exit of a level with the required items; the player loses when health runs out or the character falls out of the level, then retries from a checkpoint.

# 1. WHAT EVERY ONE HAS

- A title screen with start, continue, and options, and no gameplay running behind it.
- A how-to-play screen one screen or less covering move, jump, grab/climb, charge/shove, camera, health, and goal.
- A win screen after the exit: level results, items and currency collected, time or score, and next/retry/map choices.
- A loss screen on health zero or a fall: retry from checkpoint, restart level, or quit.
- A third-person camera behind and above the character, with look/orbit control, auto-follow, zoom, and collision against surfaces.
- Movement with run, jump, air steering, and landing; it must be tight enough to cross gaps and reach platforms.
- A grab/climb input: pressed next to a vertical surface, it sticks the character to it and moves them up, down, and sideways; releasing or jumping off lets the player reach a higher platform or cross a gap.
- A charge/shove input: pressed while moving, it makes the character lunge or ram; contact applies force to a movable object or walker, pushing it along the ground and letting the player clear a path or move an object.
- Pushed movable objects near an edge fall, break, or score; this lets the player remove obstacles, open routes, or earn currency.
- Collectible items placed on paths and side routes, counted in the HUD and spent as currency at shops, checkpoints, or unlock screens.
- A health meter and lives or retries; contact with walkers/guards and falls remove health, while pickups and checkpoints restore it.
- Checkpoints and respawn: death sends the player to the last checkpoint, restores some health, and keeps the level’s collected currency or score.
- Walkers and guards with simple patrol, chase, and contact damage, defeatable by shove or jump, or avoidable; defeating them clears a path and awards score.
- Movable props such as blocks, breakables, springs, switches, and doors, used to block paths, bridge gaps, open gates, or launch the player.
- Level structure with a main path, side paths, vertical routes, edges and drops, hidden areas, and an exit.
- An objective gate: the exit needs a set number of items or switches; optional items improve score or rank.
- A level-select or world-map screen with locked levels; completing a level unlocks the next.
- An economy of one common currency item and one rarer item, with prices for extra health, extra retries, upgrades, or unlocks.
- Choices: route through a level, order of unlocked levels, spending currency on health/retries/upgrades, and optional collection versus heading for the exit.
- Feedback on every interaction: hit flash, knockback, sound, screen shake, score popups, collectible sparkle, checkpoint chime, and low-health warning.
- A HUD showing health, currency, collectible count, current objective, timer or score, and checkpoint indicator.
- Counts settle at 3–6 movable/walker kinds, 3–6 collectible/prop kinds, 4–8 worlds of 3–5 levels, 5–15 minutes a level, and 15–60 minutes a session.
- A save file or auto-save at checkpoints and level ends, able to resume from the last unlocked level.
- A pause menu with resume, restart level, options, and quit.

# 2. HOW IT IS BUILT

The way a person would build it with an AI: a crappy framework first, plain shapes with their generic names on them, until it plays; then every feature in the list, one at a time, each whole and working before the next; then the levels, the two ends and the balance. No theme, no art, no name: a theme is put on afterwards by someone else. Pick the numbers yourself and keep them plain.
