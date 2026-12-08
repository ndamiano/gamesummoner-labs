# 0. CONCEPT

This is a 2D top-down bullet-hell shoot-’em-up. The player moves a small avatar second by second, fires projectiles at enemies, dodges dense enemy projectile patterns, and keeps enemies and their shots away from a central allied object with a health bar. The screen shows the avatar, the object, enemies, projectiles, pickups, score, lives, and the object’s health. Play is wave by wave: clear enemies, collect drops, upgrade firepower, and face a stronger pattern-heavy enemy at the end of a stage. The run is won by clearing every wave and final pattern-heavy enemy, and lost when the avatar runs out of lives or the protected object’s health reaches zero. The player’s defense is active: move into firing lines, destroy attackers before they reach the object, and spend limited screen-clearing resources when patterns become too dense.

# 1. WHAT EVERY ONE HAS

- A title screen, with start, continue, options, and score/high-score display.
- A how-to-play screen or overlay of one screen or less showing movement, fire, bomb/focus, and the protected object’s health.
- A win screen after the last wave and final pattern-heavy enemy, offering retry or return to title.
- A loss screen after lives or the protected object’s health reach zero, offering retry or continue.
- A top-down 2D playfield with the avatar near the bottom or center, enemies entering from the edges, and a visible protected object with health.
- Eight-direction movement plus a slower/focus movement state that shrinks or indicates the avatar’s tiny hitbox.
- Continuous or press-and-hold fire that emits projectiles forward or at the nearest enemy and destroys enemies or projectiles on contact.
- Enemy projectiles in dense, repeating patterns that the player dodges by moving between gaps; contact costs a life or object health.
- A defense rule: enemies and their shots target the protected object; the player intercepts, blocks, or destroys them before they connect, and the object’s health is the second loss condition.
- At least 5–10 enemy kinds with distinct movement and firing patterns, plus a pattern-heavy end-of-stage enemy.
- Waves or stages, 3–6 per run, each 1–3 minutes, with a short break or pickup phase between them.
- Power-up drops that raise firepower or weapon level, add options or helpers, restore lives, or add bombs or limited screen clears.
- A score counter, combo/chain or graze bonus for close dodging, and a high-score table.
- Lives (2–5), invincibility frames after a hit, and a limited bomb or screen-clear resource.
- Continues or retries that reset the current stage or run, with score preserved or reset in a standard way.
- A small set of weapon or fire modes that change shot spread, rate, or direction, selected by pickup or at stage start.
- Risk/reward choices: stay close to graze or collect drops, spend bombs now or save them, and chase score versus safety.
- Clear feedback: hit flashes, enemy explosions, projectile-cancel effects, screen shake, sound cues, and readable health and score.
- A pause screen and restart or quit option at any time.
- Difficulty levels or a fixed escalating difficulty curve; later waves add projectile density and speed rather than only more health.
- A boss or end-stage enemy with multiple phases and a health bar; phase changes alter projectile patterns.
- Run-based or persistent progression: unlockable continues, extra lives, or higher starting power after repeated play; no long narrative.
- A brief tutorial or first-wave safe demonstration of movement, firing, dodging, and protecting the object.

# 2. HOW IT IS BUILT

The way a person would build it with an AI: a crappy framework first, plain shapes with their generic names on them, until it plays; then every feature in the list, one at a time, each whole and working before the next; then the levels, the two ends and the balance. No theme, no art, no name: a theme is put on afterwards by someone else. Pick the numbers yourself and keep them plain.
