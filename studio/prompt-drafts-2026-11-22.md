# Studio prompt wording: what `potion-shop-4` ran on, and what is proposed

Everything here is Claude's draft unless marked as Nick's. Nothing in part 2 has been applied.

## 1. Wording in force for `potion-shop-4`

No prompt changed between `potion-shop-3` and `potion-shop-4` except the shared `data/` wording
(1.4). The only other difference was `reasoning: low`, a setting, not wording.

### 1.1 `system/director.txt`

Three paragraphs are Claude's drafts, added across `potion-shop-2` and `potion-shop-3`:

> Every milestone ends as a finished game, not a stage of one: everything on screen has its art,
> its sound and its words. A milestone that plays but looks unfinished is not done. Make the first
> milestone the smallest game that is whole, and grow it from there.

> Only ticket work for the milestone being built. Design for a later milestone waits until that
> milestone starts.

> You are told when a ticket is ready, with a report that names the check its worker wrote. Run
> that check, and look at the screen yourself where the done line is about what a player sees.
> Accept it, or reject it with what you saw.

### 1.2 `system/worker.txt`

Added sentences:

> Your work is committed to git for you when you finish; git is there to look back or to undo. The
> list of what is in the project comes with your ticket, so read everything you need in one
> program, not a file a turn. If your ticket or your lead names a mock in design/ux/mock/, look at
> its picture with view_image before you build, and build what it shows. Before you report, write
> a check of your work as a play script in design/{lead}/checks/, named for your ticket, run it,
> and name it in your report. The director runs that script to accept the ticket, and nobody
> checks your work in between. Then call finish.

### 1.3 `system/lead_engineering.txt`

> Art is asked for as soon as a thing is designed, and is wired in as it lands. A plain shape is a
> stand-in while the art renders, never something a ticket is delivered with.

Owns:

> - Every file outside design/ and data/
> - Loading the game's words, numbers and tables from the JSON in data/, where creative and ux
>   write them, and never keeping a copy of them in code

### 1.4 `system/studio.txt` (new for `potion-shop-4`)

> What the game reads is written once, as data. The words a player sees, the numbers, the tables
> of things in the game: whoever decides them writes them as JSON in data/, and the game loads
> them from there. data/ is shared by the three leads: one file for each kind of thing, with every
> lead's part of it in the same file. Change what is yours to decide, and tell the lead whose it
> is if you need something else changed. Do not describe in a document what belongs in a data
> file, and do not keep a second copy of anything. Only engineering writes code.

### 1.5 Messages the harness sends

`events/ticket_ready_worker.txt`:

> The worker on ticket {id} ({title}), for the {lead} lead, has finished and reports:
>
> {report}
>
> Finished when: {done}

`events/data_is_json.txt`:

> {path} was not written. Files in data/ are JSON the game loads, so the name must end in .json.
> Code is engineering's.

`events/data_is_leads.txt`:

> {path} was not written. data/ belongs to the three leads; tell the lead who decides it what you
> want changed.

### 1.6 Nick's own line, `system/acting.txt`

> Tokens are expensive, so try to limit yourself to what you explicitly need.

## 2. Proposed, for the milestone that would not close

The fault: every milestone-one ticket was accepted at $3.03, and the director spent the next $3
on five rounds of forest-floor repainting without closing the milestone. Nothing in the wording
says when a milestone is finished, and nothing in the harness ever asks.

### 2.1 `system/director.txt`: say what unfinished means

Replace

> A milestone that plays but looks unfinished is not done.

with

> A milestone that plays with stand-in art, missing sound or missing words is not done.

Why: "looks unfinished" has no end. Stand-ins, missing sound and missing words can be counted.

### 2.2 `system/director.txt`: a closing rule

Add after the "Only ticket work for the milestone being built" paragraph:

> A milestone is finished when every line of done.md that belongs to it is true. When it is, close
> it and call the meeting for the next one. Something you see that could look better, but that
> does not stop a player playing or reading, goes in your notes for the next milestone and is not
> ticketed now.

### 2.3 New harness message, `events/milestone_question.txt`

Sent to the director once, when every ticket is accepted or withdrawn and nothing is in work:

> Every ticket is accepted and nothing is in work. Either this milestone is finished, and you call
> the meeting for the next one, or a line of done.md that belongs to it is not yet true. If so,
> name that line and ticket only what makes it true.

### 2.4 Harness, no wording

After that question, `create_ticket` takes the done.md line the ticket serves, and the harness
refuses a ticket without one until the next milestone's meeting is called. This is the part that
does not depend on the director choosing to follow 2.2.

## 3. What to watch on the next run

One number: dollars spent when the meeting for milestone two is called. On `potion-shop-4` that
could have been about $3.
