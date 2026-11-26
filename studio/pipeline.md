# Studio as a pipeline (draft for Nick to tear apart)

The harness owns the process. The model is asked one question at a time, in a fresh context that
holds only the files that question needs, and its answer is a file. Then that context is thrown
away. No seat lives longer than its question. Built as `pipeline.py` on 2026-11-26; where it
differs from this page, the README Log entry of that date is right.

## The steps

| # | Asked of | Given | Asked | Leaves behind |
|---|---|---|---|---|
| 1 | creative | the player's prompt | write the high level design of the game | `design/premise.md` |
| 2 | director | premise | break this into milestones: for each, what a player can do after it that they could not before | `design/plan.md` |
| 3 | each lead, separately | premise, the one milestone, the file map | what your discipline has to make for this milestone, as tickets | tickets in the book |
| 4 | a worker per ticket | the ticket, the file map | make it, and write a check that proves it | files, a check |
| 5 | nobody | | harness runs the check, and its own: the page loads, the game starts, a key changes something | pass or fail |
| 6 | director | the ticket, screenshots of what it changed | accept, or reject with what you saw | verdict |
| 7 | reviewer | the milestone line, the running game | play it and list what is wrong, each with the discipline that fixes it | findings |
| 8 | nobody | | harness makes one fix ticket per discipline from the findings; steps 4 to 6 run once more | |
| 9 | nobody | | harness commits; this commit is what a player gets; next milestone goes to step 3 | a closed milestone |

Steps 3 to 9 repeat per milestone until the money is gone. At the cap the player gets the last
commit from step 9.

A failed step 5 goes back to the same worker, whose context is still open, once. A reject at step 6
does the same.

## What the model no longer decides

When work starts, in what order, when to wait, whether a found problem is ticketed now or later, how
fixes are grouped, when a milestone is finished, whether the game still starts, who is told what.

## What goes away

Standing seats and their contexts. `wait`, `send_message`, `meeting`, `propose`, `alert_defect`,
`request_information`, `commit_tickets`, `close_milestone`, `end_run`. The 48-hour clock. Most of the
58 event files, which correct process mistakes that can no longer be made. The "how you work"
sections of every system prompt. What is left is roughly one short prompt per row of the table.

## What it should cost, from `potion-shop-7`

Of $3.01: workers $2.00, director and leads $0.98. Tickets added one at a time after the plan cost
$0.94 of milestone one and $2.00 of milestone two. The pipeline removes most of the $0.98 and turns
the added tickets into at most three per milestone. It does not touch what a worker costs (about
$0.10, half of it reading the project cold), which becomes the next thing to look at.

## Open questions

1. Step 6 on every ticket, or only step 7 at the end of the milestone? Every ticket is safer and
   costs a turn each.
2. Today a worker starts by asking its lead what it needs to know. Here there is no lead to ask: the
   answer has to be in the files. Is that enough?
3. One fix round per milestone, or as many as fit a share of the money?
4. Step 3 gives each lead one milestone at a time, so the whole game is never ticketed up front.
   That drops the backlog of later milestones we built this week. Fine?
5. Does the depth survive? Guess: yes, it comes from step 1 being its own mind and from design files
   existing before code. Not proven.
