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

# 3. DEFINITION OF DONE — STAGE 13
- [x] A clue list panel of its own sits on the fixed play screen beside the record and the statement.
- [x] Pressing a record fact to inspect it adds one short clue line to the clue list.
- [x] Pressing a statement claim to inspect it adds one short clue line to the clue list.
- [x] Pressing the same fact or claim again adds no second line for it.
- [x] The clue list and its count stay visible while the request is open and after it is resolved, and clear only when the next request opens.
- [x] Inspect, ask, compare, mark, accept and reject still work, each press still spends one turn, and the queue still locks while a request is open.
- [x] The title screen, how to play card, options panel, reference sheet and run-over message still work.

# 3. DEFINITION OF DONE — STAGE 14
- [x] The ask button works with any selected claim of the open request, not only the ones with a written answer.
- [x] Pressing ask spends exactly one turn, and the turns readout drops at once.
- [x] Each ask press reveals exactly one answer, clue, or contradiction: one line in the clue list and one line in the detail area.
- [x] Pressing ask again on the same claim reveals the next single answer, and every claim can be asked at least three times.
- [x] The clue line an ask earns is tagged with its kind (answer, clue, contradiction) and is never written twice.
- [x] Ask stays shut with no claim selected, after the request is resolved, and once the turn budget is spent.
- [x] Inspect, compare, mark, accept and reject still work, the queue still locks, and the title screen, how-to card, reference sheet and run-over message still work.

# 3. DEFINITION OF DONE — STAGE 15
- [x] The compare button works with any selected claim and any selected fact of the open request.
- [x] Pressing compare spends exactly one turn, and the turns readout drops at once.
- [x] The verdict of the pair is highlighted beside the selected claim and the selected fact.
- [x] The verdict is one of match, mismatch, or unknown, and a result line beside the compare button names the pair and the verdict.
- [x] Every claim and every fact of an open request can be compared, and each pair reaches its own verdict.
- [x] The pair stays highlighted until another pair is compared or the next request opens.
- [x] Compare stays shut with no claim selected, no fact selected, after the request is resolved, and once the turn budget is spent.
- [x] Inspect, ask, mark, accept and reject still work, each press still spends one turn, the queue still locks, and the title screen, how-to card, reference sheet and run-over message still work.

# 3. DEFINITION OF DONE — STAGE 16
- [x] The mark toggle sets the selected claim to true, and pressing it again sets the same claim to false.
- [x] The visible count of unresolved claims drops when a claim is first marked, and the count stays on screen beside the statement.
- [x] Pressing mark spends exactly one turn, and the turns readout drops at once.
- [x] The new mark is shown on the claim button itself as soon as the press is made.
- [x] Every claim of the open request can be marked, and the unresolved count reads zero once all of them are marked.
- [x] Mark stays shut with no claim selected, after the request is resolved, and once the turn budget is spent.
- [x] Inspect, ask, compare, accept and reject still work, each press still spends one turn, the queue still locks, and the title screen, how-to card, reference sheet and run-over message still work.

# 3. DEFINITION OF DONE — STAGE 17
- [x] Accept and reject resolve the open request, and the panel locks with its record, statement, marks and clue list still on it.
- [x] After a decision the next queued request opens on its own; a press on a pending request during that hold opens the one pressed instead.
- [x] The score/error meter changes on the same press as the decision, and a short flash marks which number moved.
- [x] A feedback banner names the result correct or incorrect, the wrong claim if any (its words, its mark and the mark it should have), and the score/error change with the new totals.
- [x] The banner stays up while the next request is open, until the next decision or a new run.
- [x] After the last request the banner says every request is resolved and the panel stays locked.
- [x] A decision still spends exactly one turn, does not advance once the turn budget is spent, and inspect, ask, compare and mark still work on the next request.
- [x] The queue still lists resolved requests dimmed and locks while a request is open; the title screen, how-to card, options panel, reference sheet and run-over message still work.


# 3. DEFINITION OF DONE — STAGE 20
- [x] Each shift asks for more claims a request than the one before: three, then four, then five, and the claim count is shown on the shift line and on each queued request.
- [x] A false claim in the later shifts states the value right beside the record's value instead of a far-off one, so shifts 2 and 3 read close and shift 1 does not.
- [x] Each shift allows fewer asks a claim: three, then two, then one; the ask button stops at the allowance and the hint names it.
- [x] Each shift hands out its own turn budget, shorter than the shift before, and the turns readout and the shift line both show it.
- [x] The queue, record, statement, clue list, marks, accept/reject, feedback, case file, title screen, how-to card, reference sheet and run-over message still work.

# 3. DEFINITION OF DONE — STAGE 21
- [x] A plain error limit of 4 sits beside the errors number on the score/error meter, and the press that brings the errors to it ends the run.
- [x] When the last request of the run is resolved with errors under the limit, a win screen takes the place of the play screen.
- [x] The win screen shows the final score, the errors against the limit, the requests resolved and the turns used.
- [x] The win screen offers a next level button, which opens the play screen on a fresh run of the next level with tighter turn budgets.
- [x] The win screen offers a new run button, which opens the play screen on a fresh level-1 run.
- [x] Resolving the last request with the error limit reached does not show the win screen, and that loss keeps the plain run-over message.
- [x] Inspect, ask, compare, mark, accept and reject still work, each press still spends one turn, and the queue still locks.
- [x] The title screen, how-to card, options panel, reference sheet, case file, shifts and run-over message still work.

# 3. DEFINITION OF DONE — STAGE 22
- [x] When the errors reach the plain limit, a loss screen takes the place of the play screen.
- [x] When the shift turn budget runs out, the same loss screen takes the place of the play screen.
- [x] The loss screen names why the run was lost, with the score, the errors against the limit, the requests resolved and the turns used.
- [x] The loss screen shows the failed request with its object record, its statement, and the truth of each claim.
- [x] The loss screen shows the resolution the failed request called for, and the press the player made against it.
- [x] The loss screen offers a retry button that restarts the run from a fresh queue with zero errors and a full turn budget.
- [x] The loss screen offers a continue button that returns to the title screen, and the title screen still reaches the lost run.
- [x] Inspect, ask, compare, mark, accept and reject still work, each press still spends one turn, the queue still locks.
- [x] The title screen, how-to card, options panel, reference sheet, case file, shifts, win screen stat totals and run-over message still work.

# 3. DEFINITION OF DONE — STAGE 23
- [x] The title screen's quit button closes the game: it asks the page to close and the closed panel replaces every other screen.
- [x] The play screen carries a plain quit control, and pressing it opens a confirmation without spending a turn.
- [x] Cancelling the confirmation leaves the open request exactly as it was, with its record, statement, clues, marks and selections.
- [x] Confirming the quit clears the active request panel — record, statement, detail, clues, marks and selection — and its queue row goes back to pending.
- [x] The title screen is shown again after the confirmation, and the run is kept, so continue returns to the play screen with that request pending again.
- [x] Inspect, ask, compare, mark, accept and reject still work, each press still spends one turn, and the queue still locks.
- [x] The how-to card, options panel, reference sheet, case file, shifts, win screen and loss screen still work.
