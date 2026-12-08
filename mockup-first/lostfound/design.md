# 0. CONCEPT
A document inspection game, shown as a fixed 2D panel screen. The player works a queue one request at a time: press a request to open its object record and person’s statement; press record facts and statement claims to inspect them; press to ask one question; press to compare a selected claim with a selected fact; press each claim to mark it true or false; then press accept or reject. Each press spends a clock or turn budget and can reveal a clue, answer, or contradiction. The screen shows the queue, object record, statement, clue list, true/false marks, decision buttons, and score/error meter. The run is won by resolving the request set with enough correct decisions and errors under the limit; it is lost by hitting the error limit or spending the clock/turn budget. Plain nouns only.

# 1. WHAT EVERY ONE HAS
- A title screen with start, continue, options, and quit.
- A one-screen how-to-play card that shows the inspect, ask, compare, mark, and accept/reject presses and the win/loss conditions.
- A fixed 2D play screen with a queue panel, a reference/record panel, a statement panel, a clue panel, a score/error meter, and decision buttons.
- A queue of pending requests; pressing one selects it, opens its object record and person’s statement, and locks the rest until it is resolved.
- A clock or turn budget that each inspect, ask, compare, mark, or decision press spends.
- A reference sheet of valid fact types and statement rules, always reachable in one press and usable beside the current request.
- An object record with a small fixed set of fact fields (4-8), all visible while the request is open.
- A person statement with several separate claims (3-6), each selectable and markable true or false.
- A clue list that grows when the player presses a record fact or a statement claim to inspect it.
- An ask button; pressing it asks one person about one selected claim and reveals one answer, clue, or contradiction.
- A compare button; pressing it puts a selected claim beside a selected fact and highlights match, mismatch, or unknown.
- A mark toggle; pressing it sets a claim to true or false and updates the count of unresolved claims.
- An accept button and a reject button; pressing either resolves the request, locks the panel, and advances to the next request.
- A visible score or error meter that changes immediately after each decision.
- A feedback banner after each decision: correct/incorrect, the wrong claim if any, and the score/error change.
- A limited error budget (3-5 errors) or score threshold that can end the run.
- A run of 10-20 requests grouped into 3-5 shifts or levels of increasing claim count and subtlety.
- A small fixed vocabulary of fact types and claim types (4-8 kinds), introduced one at a time in the first few requests.
- A case file or notebook that stores the last few resolved requests and their correct outcomes.
- A win screen with final score, errors, requests resolved, and time/turns used.
- A loss screen with the failed request, its correct resolution, and a retry button.
- A continue/retry choice on loss and a next-level or new-run choice on win.
- A session length of 10-20 minutes for one run; one request takes 20-90 seconds.
- Difficulty progression through more claims, closer wording, fewer asks, and shorter time/turn budgets.

# 2. HOW IT IS BUILT

The way a person would build it with an AI: a crappy framework first, plain shapes with their generic names on them, until it plays; then every feature in the list, one at a time, each whole and working before the next; then the levels, the two ends and the balance. No theme, no art, no name: a theme is put on afterwards by someone else. Pick the numbers yourself and keep them plain.
