B1 | creative | Write design pillars and tone bible | Finished when the studio signs off a one-page tone guide covering warm, funny, haunted, no combat, and customer-as-puzzle. | none
B2 | creative | Lock v1 content scope and counts | Finished when the v1 content sheet lists exact counts for zones, ingredients, recipes, customer archetypes, story days, calendar events, and upgrades. | B1
B3 | creative | Define essence axes and tag vocabulary | Finished when the four numeric essences and all ingredient/customer tags are named, described, and approved for data entry. | B1
B4 | engineering | Define data schemas for all content | Finished when JSON schemas for ingredients, recipes, customers, zones, upgrades, calendar, and saves validate sample files. | B2, B3
B5 | ux | Map core screen flow | Finished when a flow diagram shows every screen, modal, transition, and return path from boot to ending/post-game. | B1
B6 | creative | Write story outline and Morwen mystery beats | Finished when the story outline identifies the inciting note, five zone clues, fair climax, and resolution beats. | B1
B7 | creative | Write customer archetype bible | Finished when the roster defines each archetype's voice, needs, quirks, budgets, patience, and recurring-story role. | B1, B3
B8 | creative | Write zone bible and hazard rules | Finished when each of five zones has a purpose, ingredient pool, hazard behavior, unlock gate, and Morwen clue. | B2, B6
B9 | engineering | Create project scaffold and build pipeline | Finished when the project builds and runs a boot scene on the target platform from a clean checkout. | B4
B10 | engineering | Implement data loading and validation from data/ | Finished when the game loads all registries from data/ and fails with clear errors on invalid content. | B4, B9
B11 | engineering | Implement save schema and autosave at sleep | Finished when the game writes, reads, and migrates a valid day-state save at each sleep. | B4, B10
B12 | engineering | Implement global game state and day state machine | Finished when game state transitions through menu, forage, brew, sell, sleep, calendar, and ending states without losing data. | B11
B13 | ux | Wireframe shop hub layout | Finished when wireframes show cauldron, counter, shelves, door, ledger, upgrade spots, and HUD in a learnable fixed layout. | B5
B14 | ux | Wireframe forest play screen | Finished when wireframes show top-down clearing, basket, light meter, tool slot, hazard prompts, and exit gate. | B5, B8
B15 | ux | Wireframe brew screen | Finished when wireframes show ingredient slots, essence preview, heat control, foam/stir prompt, peak window, and bottle action. | B5, B3
B16 | ux | Wireframe sell counter and request cards | Finished when wireframes show queue, card details, patience, quirks, budget, shelf selection, quote, and serve/turn-away actions. | B5, B7
B17 | ux | Wireframe ledger and collection screens | Finished when wireframes show recipe pages, known/discovered/unknown states, ingredient entries, customer stories, and clues. | B5, B6
B18 | ux | Wireframe sleep, spend, and day summary | Finished when wireframes show coin/renown review, upgrades, calendar preview, and sleep action. | B5
B19 | ux | Define accessibility and readability guidelines | Finished when guidelines cover text size, contrast, color-independent potion cues, input remapping, and reduced motion. | B13, B14, B15, B16, B17, B18
B20 | engineering | Implement input abstraction and remapping | Finished when keyboard/arrow controls and remappable bindings work across forest, brew, sell, and menus. | B9, B19
B21 | creative | Write art direction guide | Finished when guide defines shop vs forest palettes, bottle readability, prop density, and animation style. | B1, B13, B14
B22 | creative | Write audio direction guide | Finished when guide defines forest ambience, shop music, cauldron pitch, UI chimes, and cat/door/coin SFX. | B1
B23 | ux | Build UI style guide | Finished when style guide defines fonts, panels, buttons, icons, card layout, and accessibility states for all wireframes. | B19
B24 | engineering | Implement UI framework and modal stack | Finished when reusable panels, buttons, tooltips, modals, focus states, and input routing work in a test scene. | B20, B23
B25 | engineering | Implement audio bus and sound event system | Finished when game can play, mix, and duck music/SFX/ambience events by category. | B22
B26 | engineering | Implement scene transition and loading system | Finished when shop, forest, brew, sell, and menu scenes load/unload with fades and preserve day state. | B12, B24
B27 | engineering | Implement debug console and content inspection tools | Finished when developers can grant items, jump days, unlock zones, and inspect state in dev builds. | B10, B12
B28 | ux | Define tutorial and first-day onboarding flow | Finished when a step-by-step plan teaches forage, brew, sell, ledger, and sleep using in-world prompts. | B13, B14, B15, B16
B29 | creative | Write first-day tutorial script and prompts | Finished when all tutorial text, NPC barks, and prompt copy for day one are final. | B28, B1
B30 | engineering | Implement first-day tutorial trigger system | Finished when new saves run the tutorial prompts in order and can skip or replay them. | B24, B29, B12
B31 | engineering | Implement ingredient registry runtime | Finished when ingredients expose essences, quality modifiers, tags, wilt rules, and visuals from data/. | B10, B3
B32 | engineering | Implement recipe registry and matching runtime | Finished when recipes can be looked up, matched by essence profile/potency/shape, and flagged known/discovered/unknown. | B10, B4
B33 | engineering | Implement customer registry and request evaluation | Finished when customer requests can be validated against potion effect, potency, quirks, budget, and patience. | B10, B7
B34 | engineering | Implement zone registry and spawn data runtime | Finished when zones load size, spawn points, hazards, exits, ingredients, and unlock gates from data/. | B10, B8
B35 | engineering | Implement upgrade registry and effects | Finished when upgrades expose costs, prerequisites, and gameplay modifiers from data/. | B10, B2
B36 | engineering | Implement calendar event registry | Finished when calendar events load dates, effects, and story gates from data/. | B10, B2
B37 | engineering | Implement economy formulas for price, renown, and fair score | Finished when configurable formulas calculate coin, renown change, and final score from ticket-approved values. | B33, B35, B36
B38 | creative | Fill ingredient data table | Finished when every v1 ingredient has name, essences, quality range, tags, wilt rate, zones, and flavor text in data/. | B31, B2, B3
B39 | creative | Fill recipe data table | Finished when every v1 known, discoverable, and Morwen-partial recipe has profile, potency, shape, description, and bottle visuals in data/. | B32, B2, B38
B40 | creative | Fill customer data table | Finished when every v1 customer card, archetype, need, quirks, budget, patience, and story flag is in data/. | B33, B2, B7
B41 | creative | Fill zone data table | Finished when all five zones have layouts, spawn tables, hazards, exits, light behavior, unlock gates, and clue slots in data/. | B34, B8, B38
B42 | creative | Fill upgrade data table | Finished when every v1 upgrade has cost, prerequisite, effect, shop visual, and description in data/. | B35, B2
B43 | creative | Fill calendar and fair scoring data | Finished when all events, day gates, fair requirements, and ending thresholds are in data/. | B36, B37, B6
B44 | engineering | Implement inventory and shelf storage | Finished when ingredients and potions have stack/quality storage, capacity limits, and day-based wilting. | B31, B11
B45 | engineering | Implement basket limit and quality handling | Finished when the forest basket enforces capacity and preserves individual ingredient quality. | B44, B34
B46 | engineering | Implement potion bottle data and shelf display | Finished when brewed potions store recipe, quality, essences, tags, and shelf slot for visual display. | B32, B44, B39
B47 | engineering | Implement player wallet and renown tracker | Finished when coin and renown change through approved events and persist in saves. | B12, B37
B48 | engineering | Implement unlock and gate manager | Finished when zones, upgrades, customers, and story beats unlock from renown, calendar, and flags. | B35, B36, B47
B49 | engineering | Implement story flag and clue tracking | Finished when Morwen clues, recipe fragments, and recurring customer beats set and report flags in the save. | B12, B43
B50 | engineering | Implement content seed and deterministic RNG | Finished when daily spawns, customers, and events can be reproduced from a saved seed for debugging and tests. | B10, B12
B51 | engineering | Build shop hub scene layout | Finished when the fixed shop room renders cauldron, counter, shelves, door, ledger, and upgrade anchor points. | B26, B13
B52 | engineering | Implement shop hub interaction hotspots | Finished when player can click/select cauldron, counter, shelves, ledger, door, upgrades, and sleep. | B51, B24
B53 | ux | Design shop HUD and interaction prompts | Finished when HUD shows coin, renown, day, phase, selected object prompt, and ledger shortcut clearly. | B13, B23
B54 | engineering | Implement shop HUD | Finished when coin, renown, day, phase, and prompts update live from game state. | B53, B47, B52
B55 | engineering | Implement shop shelves and potion display | Finished when bottles appear in shelf slots with readable colors/shapes and update when stock changes. | B46, B51
B56 | engineering | Implement cauldron station entry and exit | Finished when interacting with cauldron opens brew flow and returns to shop with state preserved. | B52, B24
B57 | engineering | Implement counter station entry and exit | Finished when interacting with counter opens sell flow and returns to shop with queue state preserved. | B52, B24
B58 | engineering | Implement ledger access from shop | Finished when ledger opens from shop and returns with collection state intact. | B52, B17
B59 | engineering | Implement door bell and customer arrival hook | Finished when entering sell phase triggers door bell, customer spawn, and queue setup. | B57, B25, B33
B60 | engineering | Implement shop upgrade visual anchors | Finished when purchased upgrades swap correct shop props/placeholders and persist visually in save. | B51, B42, B35
B61 | ux | Design shop upgrade purchase screen | Finished when screen shows upgrade cards, costs, prerequisites, effects, owned state, and confirmation. | B18, B42
B62 | engineering | Implement shop upgrade purchase screen | Finished when player can buy, inspect, and apply upgrades between days with coin checks and persisted state. | B61, B35, B47, B60
B63 | engineering | Implement sleep transition and day summary | Finished when sleeping shows coin/renown/recipe summary, advances day, autosaves, and starts next day. | B12, B11, B54
B64 | ux | Design day summary and calendar preview | Finished when summary clearly shows income, renown change, new recipes, expenses, upcoming events, and sleep action. | B18, B43
B65 | engineering | Implement day summary and calendar preview | Finished when end-of-day values and next calendar events are displayed and confirmed before sleep. | B63, B64, B36
B66 | creative | Write shop upgrade descriptions and flavor text | Finished when every upgrade has final name, effect copy, and shelf/ledger flavor text. | B42
B67 | ux | Design pause, settings, and save feedback | Finished when pause menu includes resume, settings, save status, and quit with confirmation. | B23
B68 | engineering | Implement pause, settings, and save feedback | Finished when pause/settings work in all scenes and autosave status is visible. | B24, B67
B69 | engineering | Implement top-down player movement | Finished when WASD/arrows move the player with collision against zone bounds and obstacles. | B20, B26
B70 | engineering | Implement forest camera and clearing bounds | Finished when each zone fits the screen or scrolls correctly with no out-of-bounds exits. | B69, B34
B71 | engineering | Implement ingredient spawn and respawn in forest | Finished when daily spawn tables place gather-ready ingredients with quality and visual variation. | B34, B38, B50
B72 | engineering | Implement ingredient picking interaction | Finished when player can approach, highlight, and pick ingredients into the basket with feedback. | B69, B71, B45
B73 | engineering | Implement basket HUD and capacity warnings | Finished when basket contents, capacity, quality icons, and full warnings update during forage. | B72, B53
B74 | engineering | Implement day light timer and forced return | Finished when light drains during forage and ends the outing with appropriate warning and return. | B12, B69
B75 | ux | Design forest HUD and light meter | Finished when HUD shows basket, light, tool, hazard state, and exit prompt legibly. | B14, B23
B76 | engineering | Implement forest HUD | Finished when basket, light, tools, hazards, and exit prompts render from live state. | B75, B73, B74
B77 | engineering | Implement zone gates and transition rules | Finished when entering a gate loads the selected clearing and exit returns to shop with gathered basket. | B70, B26, B48
B78 | engineering | Implement bramble hazard | Finished when brambles cost time and can spill basket space per zone rules with clear feedback. | B70, B41
B79 | engineering | Implement Moonfen mist and fast light fade | Finished when Moonfen applies slow movement, mist visibility, and faster light drain as configured. | B70, B41
B80 | engineering | Implement Cinder Ridge footing and heat hazard | Finished when Cinder Ridge applies slipping/heat penalties and cooling-pouch mitigation as configured. | B70, B41
B81 | engineering | Implement Starfall Glade darkness and late unlock | Finished when Starfall Glade enforces darkness, late unlock, and richest spawns from data. | B70, B41, B48
B82 | engineering | Implement lantern tool | Finished when lantern purchase/equip extends visibility and light behavior in Moonfen/dark zones. | B48, B79, B80
B83 | engineering | Implement cooling pouch tool | Finished when cooling pouch mitigates Cinder Ridge heat and shows equipped state. | B48, B80
B84 | engineering | Implement basket upgrade effects | Finished when basket upgrades change capacity in forage and persist in save. | B45, B62
B85 | ux | Design forest tool selection and feedback | Finished when tool slot, equip/use feedback, and hazard mitigation states are clear. | B14, B82, B83
B86 | engineering | Implement forest tool selection UI | Finished when player can equip/unequip unlocked tools and see their effects in the HUD. | B85, B82, B83, B76
B87 | engineering | Implement forage end-to-shop return | Finished when time expiry or manual exit returns to shop, applies picked items, and shows result feedback. | B74, B77, B44
B88 | ux | Design forage result and basket review | Finished when return screen shows picked ingredients, quality, spills, and any lost items. | B87
B89 | engineering | Implement forage result screen | Finished when picked basket summary appears and confirms adding items to shelves. | B88, B87
B90 | creative | Write zone tutorial and hazard copy | Finished when each zone has first-entry text, hazard warnings, and tool hints final. | B41, B8, B29
B91 | ux | Design brew ingredient selection flow | Finished when wireframes show selecting ingredients from shelves, slot limits, essence preview, and recipe hints. | B15, B32
B92 | engineering | Implement brew ingredient selection | Finished when player can add/remove ingredients from shelves into cauldron slots up to recipe/upgrade limits. | B91, B44, B56
B93 | engineering | Implement essence preview and recipe matching preview | Finished when the brew UI updates combined essences, potency estimate, tags, and possible known recipe matches live. | B92, B32
B94 | ux | Design cauldron tending minigame | Finished when wireframes show heat band, foam/stir prompt, peak window, boil-over risk, and bottle action. | B15, B93
B95 | engineering | Implement cauldron heat control | Finished when stoke/bellows control raises/lowers heat with visible band and audio pitch response. | B94, B92, B25
B96 | engineering | Implement foam and stirring events | Finished when foam appears on timing and stirring clears it; missed foam raises boil-over risk. | B95
B97 | engineering | Implement brew peak window and bottling | Finished when bottling during peak yields best quality and outside peak yields lower quality or sludge per rules. | B96, B46
B98 | engineering | Implement boil-over and failed sludge | Finished when overheat/missed foam can ruin the batch, consume ingredients, and produce sludge feedback. | B96, B44
B99 | engineering | Implement recipe discovery and unknown recipe handling | Finished when accidental profile matches unlock discovered recipes and Morwen partial recipes reveal clues. | B93, B49, B39
B100 | engineering | Implement brew quality calculation | Finished when potion quality combines ingredient quality, peak timing, heat/stir performance, and cauldron tier. | B97, B38, B35
B101 | engineering | Implement brew time cost and day phase advance | Finished when each brew consumes configured time and updates day phase/clock without breaking forage/sell windows. | B12, B100
B102 | engineering | Implement higher-tier cauldron effects | Finished when better cauldrons widen peak, allow more slots, and enable multi-batch per upgrade data. | B100, B62
B103 | engineering | Implement multi-batch brewing | Finished when upgraded cauldron can start/manage multiple batches with separate tending states. | B102, B97
B104 | ux | Design brew result and recipe reveal | Finished when screen shows potion name/color, quality, essences, new recipe/discovery, and ledger save feedback. | B94, B99
B105 | engineering | Implement brew result and recipe reveal screen | Finished when bottling displays result, updates ledger, and returns to shop. | B104, B99, B100
B106 | creative | Write brew tutorial and cauldron barks | Finished when all first-brew instructions, failure copy, and peak/foam barks are final. | B29, B94
B107 | engineering | Implement brew tutorial prompts | Finished when first brew walkthrough triggers heat, foam, peak, and bottling prompts in sequence. | B106, B92, B95
B108 | engineering | Implement brew audio and VFX hooks | Finished when bubbles, steam, foam, peak flash, boil-over, and bottling events trigger configured SFX/VFX. | B25, B95, B97, B98
B109 | creative | Define potion color and shape rules | Finished when rules map essence combinations to bottle colors, shapes, and readable shelf silhouettes. | B3, B39, B21
B110 | engineering | Implement potion color and shape generation | Finished when brewed potions derive readable color/shape from essences and recipe data. | B109, B46, B55
B111 | ux | Design recipe book detail view | Finished when recipe pages show known/discovered/unknown, profile, potency, shape, ingredients, and Morwen fragments. | B17, B32
B112 | engineering | Implement recipe book detail view | Finished when ledger recipe pages open from list and display correct state, clues, and brewing hints. | B111, B58, B99
B113 | ux | Design sell queue and customer card | Finished when card layout shows need, essence profile hint, potency tolerance, quirks, budget, patience, and customer portrait. | B16, B33
B114 | engineering | Implement customer queue and arrival schedule | Finished when customers arrive over the sell phase according to schedule, patience, and upgrade/bell effects. | B59, B33, B50
B115 | engineering | Implement customer request card display | Finished when cards render need text, quirks, budget, patience bar, and portrait from customer data. | B113, B114
B116 | ux | Design shelf selection and potion comparison | Finished when player can compare shelf potions against a request without losing card context. | B16, B33, B115
B117 | engineering | Implement shelf selection and potion comparison | Finished when player can pick a shelf potion and see match indicators for effect, potency, quirks, and tags. | B116, B55, B33
B118 | engineering | Implement price quote and customer budget check | Finished when player can name a price and the customer accepts, haggles, or refuses based on budget and renown. | B37, B117, B47
B119 | ux | Design quote, serve, and turn-away flow | Finished when flow shows price slider/buttons, customer reaction, confirm, and consequences before committing. | B118
B120 | engineering | Implement serve potion resolution | Finished when serving updates coin, removes potion, changes renown, marks customer served, and shows result. | B118, B47, B48
B121 | engineering | Implement turn-away and patience failure | Finished when waiting customers time out or are turned away, applying renown/coin consequences and queue cleanup. | B114, B120
B122 | engineering | Implement wrong-potion consequences | Finished when mismatched potion applies fit penalties, possible refund, renown loss, and clear feedback. | B120, B33
B123 | engineering | Implement customer quirks evaluation | Finished when color, temperature, smell, size, tag, and potency quirks affect match score and price. | B120, B33, B39
B124 | engineering | Implement brew-on-the-spot from counter | Finished when sell phase can open brew flow for a waiting customer at time/patience risk. | B57, B92, B114, B101
B125 | ux | Design sell summary and renown feedback | Finished when end-of-queue summary shows served, turned away, coin, renown, and story beats. | B120, B122
B126 | engineering | Implement sell summary | Finished when sell phase ends with a summary of customers, coin, renown, and flags before returning to shop. | B125, B124, B65
B127 | engineering | Implement recurring customer story flags | Finished when serving specific recurring customers advances their small stories and ledger entries. | B49, B120, B40
B128 | creative | Write customer request cards and barks | Finished when all v1 customer needs, quirks, accept/refuse lines, and recurring dialogue are final. | B40, B7
B129 | engineering | Implement customer dialogue and barks | Finished when cards, reactions, waiting fidgets, and storm-out lines display from final copy. | B128, B115, B121
B130 | engineering | Implement bell over door upgrade effect | Finished when bell upgrade increases customer arrivals per schedule and plays door/bell feedback. | B62, B114
B131 | engineering | Implement better scales upgrade effect | Finished when scales upgrade increases acceptable price/renown efficiency per data. | B62, B118
B132 | engineering | Implement cat upgrade effect | Finished when cat upgrade adds patience relief and cat presence/animation in shop. | B62, B114, B60
B133 | engineering | Implement stove upgrade effect | Finished when stove upgrade reduces brew time or improves heat control per data. | B62, B101, B95
B134 | engineering | Implement shelf jar upgrades and slower wilting | Finished when better shelves reduce wilt rate and show jar visuals on stored ingredients. | B62, B44, B60
B135 | engineering | Implement renown gates and customer tiers | Finished when renown thresholds unlock better customer cards and content per data. | B47, B48, B40
B136 | engineering | Implement zone unlock progression | Finished when new zones unlock from renown/story flags and appear as selectable gates. | B48, B77, B41
B137 | engineering | Implement calendar events runtime | Finished when scheduled events such as inspection, festival, and storm alter the day as configured. | B36, B65, B12
B138 | engineering | Implement Guild inspection event | Finished when inspection day checks renown/stock/recipes and applies pass/fail consequences from data. | B137, B47
B139 | engineering | Implement storm event | Finished when storm day restricts or alters foraging with clear warnings and recovery. | B137, B77
B140 | engineering | Implement festival event | Finished when festival day changes customer mix/prices/renown opportunities per data. | B137, B114
B141 | engineering | Implement shop failure and Guild closure ending | Finished when renown collapse triggers closure ending and prevents further days, with no crash. | B47, B48, B43
B142 | engineering | Implement Fair unlock and final day transition | Finished when the calendar reaches Fair day, locks normal loop, and starts the Fair sequence. | B43, B137, B65
B143 | ux | Design Fair scoring screen | Finished when screen shows final Renown, recipes, coin, customer stories, score breakdown, and ending. | B142, B43
B144 | engineering | Implement Fair scoring and ending | Finished when Fair calculates final grade, displays ending, and records best score. | B143, B37, B142
B145 | creative | Write Fair ending and post-game text | Finished when final grade variants, Morwen resolution, and endless-mode invitation are final. | B6, B43
B146 | engineering | Implement post-game endless mode | Finished when after ending the player can continue days with all content and persistent best score. | B144, B145
B147 | engineering | Implement best score and run summary persistence | Finished when best Fair grade, stats, and completed story flags persist across saves. | B144, B11
B148 | ux | Design failure/closure screen | Finished when screen explains Renown collapse, shows run summary, and offers restart/load. | B141, B23
B149 | engineering | Implement failure/closure screen | Finished when closure ending displays and routes to restart or load safely. | B148, B141
B150 | creative | Write calendar event copy and warnings | Finished when all event previews, warnings, and outcomes have final text. | B137, B43
B151 | creative | Write ingredient names, descriptions, and ledger entries | Finished when all v1 ingredients have final names, flavor text, and collection notes. | B38, B17
B152 | creative | Write recipe names, descriptions, and Morwen fragments | Finished when all v1 recipes have final names, flavor text, and clue fragments. | B39, B6
B153 | creative | Write Morwen clue sequence and zone reveals | Finished when each zone clue, fragment, and story reveal is written and mapped to triggers. | B6, B41, B49
B154 | creative | Write ledger customer story pages | Finished when recurring and notable customer stories have final ledger entries. | B40, B127
B155 | creative | Write main menu and settings copy | Finished when boot, new game, continue, settings, credits, and quit copy is final. | B67
B156 | creative | Write help/accessibility copy | Finished when controls, tooltips, and accessibility option labels are final. | B19, B23
B157 | creative | Write economy and upgrade tutorial copy | Finished when all spend/sleep/upgrade tutorial text is final. | B61, B63
B158 | creative | Write day-one through day-seven onboarding arc | Finished when the first week's customer/recipe/story beats are mapped and written. | B28, B40, B39
B159 | creative | Write all zone ambience barks and discovery lines | Finished when each zone has first-visit, ingredient-discovery, and hazard barks final. | B90, B41
B160 | creative | Write all brew failure and success barks | Finished when cauldron success, sludge, boil-over, and discovery lines are final. | B106, B100
B161 | creative | Write all sell accept/refuse/haggle lines | Finished when every archetype has final price and result reactions. | B128, B118
B162 | creative | Write Fair grade variant endings | Finished when each score band has final ending text and post-game hook. | B145, B144
B163 | creative | Write credits and attribution text | Finished when credits include team, tools, and asset attributions. | B1
B164 | ux | Design main menu and save slot flow | Finished when wireframes show new game, continue, load, settings, credits, and save status. | B5, B11
B165 | engineering | Implement main menu and save slot flow | Finished when player can start, continue, load, and inspect saves from boot. | B164, B11, B26
B166 | ux | Design ledger index and filters | Finished when ledger index supports ingredients, recipes, customers, clues, and known/unknown filters. | B17, B151, B152
B167 | engineering | Implement ledger index and filters | Finished when ledger filters and search categories update from save state. | B166, B112, B58
B168 | ux | Design tutorial skip/replay settings | Finished when settings expose tutorial skip, replay, and prompt frequency. | B28, B67
B169 | engineering | Implement tutorial skip/replay settings | Finished when tutorial flags respect settings and replay from menu or ledger. | B168, B30
B170 | creative | Produce shop background and prop art | Finished when shop room, cauldron, counter, shelves, door, ledger, and upgrade props are final and imported. | B21, B51
B171 | creative | Produce forest tile and prop art for five zones | Finished when each zone has ground, obstacles, hazards, gates, and ingredient art final. | B21, B41
B172 | creative | Produce ingredient sprites and icons | Finished when every ingredient has world sprite, basket icon, and ledger icon. | B38, B171
B173 | creative | Produce bottle sprites and potion color/shape set | Finished when bottles display readable color/shape variants on shelves and in UI. | B109, B110
B174 | creative | Produce customer portraits and queue sprites | Finished when every customer archetype and recurring character has portrait and waiting/storm-out frames. | B40, B128
B175 | creative | Produce UI art and icon set | Finished when buttons, panels, cards, meters, icons, and cursor art match style guide. | B23, B53
B176 | creative | Produce shop upgrade visual states | Finished when every upgrade has a visible owned/unowned prop or fitting state. | B42, B60
B177 | creative | Produce animation set for player, ingredients, cauldron, customers, cat | Finished when all required loop and one-shot animations are imported and named for code. | B170, B171, B172, B174
B178 | creative | Produce VFX set for brewing, discovery, serving, weather, and transitions | Finished when all required particle/flash/steam/coin effects are imported and named. | B108, B21
B179 | creative | Compose shop and forest music loops | Finished when each place has an approved looping theme that fades correctly between scenes. | B22, B26
B180 | creative | Produce forest ambience and movement SFX | Finished when wind, birds, wet steps, brambles, and gate sounds are imported and mixable. | B22, B69
B181 | creative | Produce cauldron SFX set | Finished when bubbling, heat pitch, foam, peak chime, boil-over, and bottle sounds are imported. | B22, B95
B182 | creative | Produce shop ambience, coins, door, cat, and UI SFX | Finished when shop loop, coin, bell, cat, button, and card sounds are imported. | B22, B59, B132
B183 | engineering | Integrate shop background and prop art | Finished when shop scene displays final art with correct anchors and upgrade swaps. | B170, B60
B184 | engineering | Integrate forest tile and prop art | Finished when all zones display final tiles, hazards, gates, and ingredient art with collision. | B171, B70, B77
B185 | engineering | Integrate ingredient and bottle visuals | Finished when ingredients and potions show final sprites/icons on ground, basket, shelves, and ledger. | B172, B173, B55, B110
B186 | engineering | Integrate customer portraits and animation | Finished when queue customers display portraits, waiting animation, and storm-out animation. | B174, B177, B114
B187 | engineering | Integrate UI art and icons | Finished when all UI screens use final panels, buttons, icons, and accessibility states. | B175, B24
B188 | engineering | Integrate animation system and named clips | Finished when player, ingredients, cauldron, customers, and cat play correct clips from state. | B177, B51, B69, B91, B114
B189 | engineering | Integrate VFX events | Finished when brew, discovery, serving, weather, and transition events play correct VFX. | B178, B108, B120
B190 | engineering | Integrate music, ambience, and SFX | Finished when all final audio plays through buses, fades by scene, and responds to brew heat. | B179, B180, B181, B182, B25
B191 | engineering | Write automated data validation tests | Finished when CI rejects invalid ingredients, recipes, customers, zones, upgrades, and saves. | B10, B38, B39, B40, B41, B42
B192 | engineering | Write save/load regression tests | Finished when tests cover autosave, continue, day transition, upgrades, story flags, and ending persistence. | B11, B47, B49, B144
B193 | engineering | Write core gameplay smoke tests | Finished when automated smoke tests complete forage, brew, sell, sleep, and fair sequences. | B12, B87, B105, B126, B144
B194 | ux | Playtest forage controls and readability | Finished when five testers complete Forest Edge with no control/readability blockers and notes are triaged. | B76, B184
B195 | ux | Playtest brew timing and clarity | Finished when five testers brew a known recipe and describe heat, foam, peak, and bottling correctly. | B105, B108, B181
B196 | ux | Playtest sell reading and card clarity | Finished when five testers correctly match potion to request and explain quirks/price consequences. | B126, B129, B187
B197 | ux | Playtest ledger collection and discovery | Finished when five testers find recipes, ingredients, and clues and understand known/discovered/unknown states. | B167, B112, B185
B198 | creative | Balance economy and progression | Finished when a full month can be completed at target difficulty with coin, renown, recipe, and upgrade pacing approved. | B37, B62, B137, B144
B199 | creative | Balance ingredient quality and wilting | Finished when basket, shelf, and wilt tuning supports meaningful but forgiving choices across all zones. | B44, B134, B198
B200 | creative | Balance brewing difficulty and rewards | Finished when heat/foam/peak tuning yields fair success rates and quality spread for tiered cauldrons. | B102, B198
B201 | creative | Balance customer requests and prices | Finished when customer budgets, patience, quirks, and renown effects produce fair sell-phase challenge. | B118, B123, B198
B202 | ux | Accessibility audit and fixes | Finished when contrast, text size, remapping, color-independent cues, and reduced motion pass the guidelines. | B19, B187, B190
B203 | engineering | Performance optimization pass | Finished when shop, all forests, and sell phase hit target frame rate on min-spec hardware. | B183, B184, B186, B190
B204 | engineering | Build settings, credits, and platform packaging | Finished when signed builds include settings, credits, version info, and run on target platforms. | B165, B163, B203
B205 | engineering | End-to-end release candidate test | Finished when a fresh save can reach the Fair, continue post-game, and reload without blockers. | B193, B202, B204
B206 | ux | Final usability and polish pass | Finished when all high-priority usability issues from playtests and release candidate are closed. | B194, B195, B196, B197, B205
B207 | creative | Final copy and content proof pass | Finished when all text has no placeholder strings, typos, or unimplemented content references. | B151, B152, B153, B154, B155, B156, B157, B158, B159, B160, B161, B162, B163
B208 | engineering | Final save migration and corruption handling | Finished when invalid/corrupt saves fail safely and older test saves migrate or report clearly. | B11, B147, B192
B209 | engineering | Release build and launch checklist | Finished when release build is archived, version tagged, and launch checklist signed off. | B205, B206, B207, B208
B210 | creative | Post-launch content hook and known issues list | Finished when endless-mode goals, remaining known issues, and patch priorities are documented. | B146, B209
B211 | engineering | Implement impossible-request handling | Finished when customers can request potions not yet makeable, the game explains why, and they become future hooks. | B33, B40, B115
B212 | engineering | Implement low-coin recovery state | Finished when zero coin reduces customer quality and ingredient access but allows the shop to limp on without game over. | B47, B114, B141
B213 | ux | Design low-coin recovery messaging | Finished when UI clearly explains reduced customers and cheaper ingredients without implying game over. | B212, B23