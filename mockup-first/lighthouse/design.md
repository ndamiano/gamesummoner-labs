# 0. CONCEPT
Tower defense: a fixed-camera, usually top-down view of a path from a spawn point to a goal. The moving units are not player-controlled; they follow set routes, speeds, and timings. The player spends currency between and during waves to place, improve, or sell defenses, and presses an aim control to rotate a continuous damaging or slowing area over the path. The screen shows the path, goal health, wave number, currency, defense slots, cooldowns, and unit health. The player wins by surviving all waves or keeping the goal intact; they lose when the goal's health reaches zero. The loop is watch the route, rotate the aim to affect the right units, spend the resulting currency, improve defenses, and prepare for the next wave.

# 1. WHAT EVERY ONE HAS
- A title screen with start, continue, options, and quit.
- A how-to-play screen of one screen or less showing the path, goal, currency, aim, and wave flow.
- A fixed-camera playfield with one or more visible paths from spawn points to a goal.
- A visible goal health or life total that drops when a unit reaches the goal.
- Timed waves of units that enter from spawn points and follow preset routes without player steering.
- Units with distinct health, speed, armor, reward, and special behavior values.
- Three to six unit kinds and three to five defense kinds per level, with counter relationships.
- Currency earned from defeated units and wave clears.
- A spend choice between waves, and often during waves, for placing, improving, or selling defenses.
- Defense slots or build points with range and line-of-sight constraints.
- A rotate/aim control: the player presses a key, drags a mouse, or touches to point or sweep an aim indicator; units inside the indicator lose health or speed, and that buys time or currency for the next defense choice.
- Fire-rate, cooldown, or energy limits on the aim effect and defenses.
- Range/area feedback that shows what the aim or defense will affect before and during use.
- Hit feedback: health bars, flashes, damage numbers, slow icons, or equivalent.
- A preparation phase with a next-wave button or a visible countdown.
- Pause and game-speed controls.
- A score, star rating, or equivalent per-level result.
- A level progression of roughly 10-30 levels, or an endless mode with escalating waves.
- A boss or elite unit at intervals, usually every 5-10 waves.
- A win screen after the final wave.
- A loss screen when goal health reaches zero, with retry and level-select.
- Sessions of about 5-20 minutes per level and 10-40 waves per level.
- A progression layer: new levels, new defense kinds, or persistent upgrades.

# 2. HOW IT IS BUILT

The way a person would build it with an AI: a crappy framework first, plain shapes with their generic names on them, until it plays; then every feature in the list, one at a time, each whole and working before the next; then the levels, the two ends and the balance. No theme, no art, no name: a theme is put on afterwards by someone else. Pick the numbers yourself and keep them plain.
