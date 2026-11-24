B1 | engineering | Content data schema and validator | All ingredients, recipes, customers, zones, upgrades, calendar entries, and tuning values load from data and invalid content fails with clear errors. | none
B2 | engineering | Core game state and new/continue boot | New game initializes shop, inventory, ledger, calendar, Renown and coin and loads into the shop, while continue restores the last save. | B1
B3 | engineering | Save and autosave at sleep | Sleeping writes complete day state and relaunching returns to the same morning. | B2
B4 | engineering | Day phase and clock loop | A day runs morning forage, open-shop brewing and selling with time costs, and night close with correct phase transitions. | B2, B3
B5 | engineering | Coin, Renown, and ledger accounting | All sales, purchases, failures, upgrades, and day-close changes update coin, Renown, and ledger records consistently. | B4
B6 | ux | Main menu, pause, and settings shell | Player can start or continue, pause, change settings, and quit from a consistent shell. | B2
B7 | ux | In-game HUD and calendar strip | Phase, time and light, coin, Renown, basket, and upcoming calendar are readable during play. | B4, B5
B8 | creative | Shop room art, anchors, and base lighting | The side/three-quarter shop is playable with clear in-world anchors for cauldron, counter, shelves, ledger, upgrades, and door. | B1
B9 | ux | Shop interaction and hotspot navigation | Player can use cauldron, counter, shelves, ledger, upgrade board, and door with clear feedback. | B8
B10 | engineering | Ingredient inventory, quality, and wilting system | Ingredients retain essences, tags, quality, and wilt over days unless stored in the right fittings. | B1, B5
B11 | ux | Shop shelf inventory and storage screen | Player can inspect, move, and read wilt and quality state of ingredients on shelves and jars. | B10
B12 | creative | Ingredient catalog with essences, tags, sources, and art IDs | Every v1 ingredient is data-defined with four essences, quality scaling, tags, and source zones. | B1
B13 | creative | Ingredient and potion icon art set | Every ingredient and potion has a readable icon and bottle silhouette in the shared visual style. | B12
B14 | engineering | Essence and potency calculation | Selected ingredients produce additive essences multiplied by quality and correctly feed recipe matching and customer fit. | B10, B12
B15 | creative | Recipe catalog and Morwen half-recipe data | All v1 known, discoverable, and torn-page recipes are defined with profiles, potency bands, shapes, and sources. | B12
B16 | engineering | Recipe recognition and discovery system | Brews match known or unknown recipes by profile, reveal discoveries, and record them in the ledger. | B14, B15
B17 | ux | Ledger collection screen | Player can browse ingredients, recipes, customer stories, and Morwen clues with known and unknown states. | B11, B16
B18 | creative | Recipe source content: purchase, gift, and find | Recipes can be bought, gifted, or found, and each source updates the ledger with clear feedback. | B16
B19 | engineering | Morwen clue and torn-page progression | Half-recipes reveal zone clues and story beats in order as their conditions are met. | B15, B18
B20 | ux | Cauldron combine-slot interface | Player can add or remove valid ingredient slots and see projected essences and tags before brewing. | B12, B14
B21 | engineering | Real-time brew tending mechanic | Heat control, foam stirring, peak window, boil-over, and bottling work in a short playable brew. | B20
B22 | engineering | Brew quality, potency, and sludge outcomes | Bottling at peak creates graded potions or sludge, consumes ingredients, and records recipe outcomes. | B21
B23 | engineering | Brew time costs and on-the-spot brewing | Brewing spends day time and can be started during selling while waiting customers react. | B4, B21
B24 | creative | Cauldron art, VFX, and cauldron audio | Cauldron visibly bubbles, steams, foams, flashes at peak, and pitches sound with heat. | B21
B25 | engineering | Potion inventory and shelf display | Finished potions enter inventory with quality, recipe, colour, and shape, and can be selected or sold. | B22
B26 | creative | Procedural bottle colour and shape system | Potion colour and silhouette derive from essences and recipe so the shelf reads as a colour chart. | B13, B25
B27 | creative | Customer request-card data and archetype roster | All v1 customer cards have plain needs, profiles, tolerances, quirks, budgets, patience, and archetypes in data. | B1, B12
B28 | ux | Customer queue and request-card screen | Customers arrive, queue, show readable request cards with patience and budget, and leave at zero. | B27
B29 | engineering | Customer patience and queue scheduling | Customers spawn from day and upgrade rules and patience resolves served, turned away, and stormed-out states. | B4, B28
B30 | ux | Serving, quoting, and hand-over flow | Player can pick a bottle, compare fit, quote a price, hand over or turn away, and see the immediate result. | B25, B29
B31 | engineering | Customer fit and Renown/coin satisfaction calculation | Effect, potency, quirks, budget, overcharge, and empty counter correctly determine payment and Renown. | B5, B30
B32 | creative | Customer quirks and funny need-writing set | The quirk vocabulary, including colour, temperature, smell, bottle size, and illegal-ish tags, and the plain-language needs are written, varied, and readable on cards. | B27
B33 | creative | Recurring customer stories and later harsher customers | Recurring characters advance small stories and later customers use stranger, less forgiving request data. | B19, B32
B34 | creative | Customer art, portraits, and queue animations | Each archetype and recurring character is visually distinct and enters, waits, fidgets, and storms out. | B28, B33
B35 | ux | Sell feedback and impossible-request messaging | Wrong potion, overcharge, empty counter, and cannot-yet-make requests give clear, cosy feedback. | B30, B31
B36 | engineering | Shop upgrade system and purchase persistence | Upgrades are bought between days, persist, and apply their mechanical effects immediately. | B5, B9
B37 | creative | Upgrade catalog and visible fittings art | Bigger cauldron, shelves and jars, bell, scales, stove, and cat are defined and visibly appear in the shop. | B8, B36
B38 | engineering | Cauldron tier upgrades and multi-batch support | Higher cauldron tiers widen the peak window, allow more ingredients, and brew multiple batches. | B21, B37
B39 | engineering | Shelf and jar fittings and slower wilting | Shelf upgrades increase storage and slow wilting with visible jars and shelves. | B10, B37
B40 | engineering | Bell, scales, stove, and cat upgrade effects | Bell adds customers, scales raise prices, stove speeds brewing, and cat extends patience. | B21, B29, B37
B41 | creative | Cat behaviour and shop-life animation | The cat visibly lives in the shop and its patience effect is readable during selling. | B34, B40
B42 | ux | Day-close ledger and sleep flow | At night the player reviews coin, Renown, and recipe changes, buys upgrades, and sleeps to save. | B5, B17, B36
B43 | ux | Upgrade shop screen | Player can browse, compare, and buy fittings with clear prices, prerequisites, and visible effects. | B36, B37, B42
B44 | engineering | Renown thresholds, unlocks, and zone gating | Renown gates customers, recipe sources, upgrades, forest zones, and story beats with visible progress. | B5, B19, B36
B45 | engineering | Calendar and upcoming-events system | The calendar schedules and displays events, storms, inspections, unlocks, and the Fair with correct day effects. | B4, B44
B46 | creative | Calendar event content: inspection, festival, storm | Calendar events have written effects, feedback, and data for the month-long run. | B45
B47 | engineering | Poverty recovery and Renown-collapse ending | Running out of coin makes the shop limp on with fewer customers and cheaper ingredients, while Renown collapse triggers the Guild-closes ending. | B31, B44, B45
B48 | engineering | Forage phase framework and clearing selection | Player selects an unlocked clearing, enters a timed forage, fills a basket, and exits with results. | B4, B10, B44
B49 | creative | Shared forest art tileset, props, sway, and player bob | Forest clearings use a readable cool, dappled art kit with gates, props, swaying ingredients, and the player's walking bob. | B8, B12
B50 | engineering | Top-down forage movement and pickups | Player moves with WASD or arrows, collides with terrain, and picks or swaps ingredients with readable feedback. | B48, B49
B51 | engineering | Forage light timer and basket limit | Light drains per zone and action and basket capacity blocks pickups, forcing returns or ending the forage. | B48, B50
B52 | engineering | Forage hazard system | Brambles, fog, heat footing, and darkness cost time or basket space or require tools and are readable in play. | B50, B51
B53 | engineering | Forage tool system: lantern and cooling pouch | Lantern and cooling pouch can be bought and equipped, and they visibly change light and heat rules in Moonfen and Cinder Ridge. | B36, B48
B54 | creative | Forest Edge zone build | Forest Edge is a complete safe tutorial clearing with spawns, gate, basket lesson, and first Morwen clue opportunity. | B48, B49, B50, B51
B55 | creative | Bramble Hollow zone build | Bramble Hollow is complete with thorn hazards, route choices, good essences, time and basket spills, and its Morwen clue. | B52, B54
B56 | creative | Moonfen zone build | Moonfen is complete with slow wet crossings, fast-fading light, high-quality night blooms, lantern use, and its clue. | B52, B53, B54
B57 | creative | Cinder Ridge zone build | Cinder Ridge is complete with hot sparse footing, fire-essence minerals, cooling-pouch use, and its clue. | B52, B53, B54
B58 | creative | Starfall Glade zone build | Starfall Glade is complete as the late, dark, rich final clearing where Morwen's trail ends and its clue resolves. | B55, B56, B57
B59 | ux | Forage basket review and exit summary | Player can review picked ingredients, quality, and basket loss before returning to the shop. | B48, B51
B60 | engineering | Audio framework and mixing | Music, ambience, and SFX play, mix, duck, and fade between shop and forest correctly. | B2
B61 | creative | Forest ambience and per-zone music | Each forest zone has soft ambience and a warm looping theme that fits its hazards and ingredients. | B49, B54, B55, B56, B57, B58, B60
B62 | creative | Shop ambience, music, and interaction SFX | The shop has a warm looping theme, bubbling cauldron pitch, coins, door bell, recipe chime, bottle pours, and cat sounds. | B8, B24, B40, B60
B63 | ux | UI kit, iconography, and typography | Menus, HUD, cards, ledger, and upgrade screens share a readable in-world visual language. | B7, B17, B28, B43
B64 | creative | Bottle shelf art and pour/tip animations | Shelved potions are readable at a glance and tip and pour with satisfying animation during serving. | B26, B30, B63
B65 | creative | Shop upgrade fittings and day-to-night lighting polish | Bought fittings visibly accumulate and shop lighting moves from golden hour to dim night. | B37, B42
B66 | ux | Tutorial and first-day onboarding | A new player learns movement, picking, brewing, serving, and sleeping through playable prompts and can complete day one. | B7, B20, B21, B30, B42, B48, B50, B54
B67 | creative | Morwen story script and clue text | The missing-grandmother story, opening note, ledger voice, zone clues, and Fair beat are written and readable in the ledger. | B17, B19, B33
B68 | engineering | Grand Hollowmere Market Fair scenario and scoring | The month ends with a Fair where the shop is graded on Renown, recipes, and coin, with a clear result. | B44, B45, B46, B67
B69 | ux | Ending grade and second-run summary screen | The Fair score, ending text, and best-run comparison are presented and a new run can start. | B68
B70 | engineering | Endless post-game mode | After the Fair, the player can continue running days with escalating requests, unlocks, and no story gate. | B68
B71 | creative | Full content population and linkage | All v1 ingredients, recipes, customers, recurring stories, events, and Morwen clues are populated and cross-linked for a month-long run. | B12, B15, B27, B33, B46, B58, B67
B72 | engineering | Data and progression balance pass | Day length, prices, ingredients, recipes, customer difficulty, Renown gates, and Fair scores support the intended cosy month-long pace. | B44, B68, B71
B73 | ux | Accessibility and comfort pass | Text scaling, colourblind-safe bottle and card cues, reduced motion, volume controls, and readable timers are available. | B7, B63
B74 | ux | Input and focus navigation polish | Keyboard and mouse controls are consistent and focus navigation works across every screen and menu. | B6, B9, B20, B30, B43
B75 | engineering | Save integrity and resume edge cases | Saving and loading at sleep handles upgrades, queues, events, and ledger state without duplication or loss. | B3, B36, B42, B68
B76 | creative | Full art and animation polish pass | All screens, shop, forest, bottles, customers, cauldron, fittings, and transitions match the warm, haunted look and feel. | B8, B24, B34, B41, B49, B63, B64, B65
B77 | creative | Full audio polish pass | All ambience, music, and SFX are balanced, varied, and fade correctly across the full loop. | B60, B61, B62, B76
B78 | ux | Full UI/UX playtest and clarity pass | Every screen and critical feedback is played through, clarified, and free of blocking confusion for a new player. | B63, B66, B69, B73, B74
B79 | engineering | End-to-end full-day integration | A complete day from menu through forage, brew, sell, night close, save, and next morning runs without blockers. | B53, B59, B70, B75, B76, B77, B78
B80 | creative | Final full-month content and tune review | A played month reaches the Fair with the intended beats, content coverage, and no missing data. | B71, B72, B79