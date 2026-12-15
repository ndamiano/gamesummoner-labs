# studio — the whole game studio as code: a director, leads, and a fresh worker per ticket

Status: finished 2026-11-17 (`cats`, one run, paused by Nick at 16.6 h of a 48 h box and called finished; see Outcome)
Control: `labs/dev-team`, same ask ("a tower defense game where cats defend a fish market"),
Flash-Next on the local 5090. Run one `ce2c2bc1b589` (three seats, ended by product at 5.41 h;
Nick: 7.5, "pretty much still"). Run two `abbad1f72202` (`cats3`, stopped by Nick at 5.24 h;
"It looks kinda bad though", not played, no score).

Everything below is Claude's draft from the 2026-11-16 conversation, for Nick to reword. The
goal and the shape are Nick's; the open questions are marked as open.

## Purpose

Nick, 2026-11-16: "My idea is to take the entire game studio, and make them into code. If I had
a million dollars per game, I would have an agent per role, and they'd do their job like a
human." One agent makes the main character (image, mesh, bones, animation) while another makes
buildings, a third makes two or three hero enemies, several coding agents build functionality,
a story agent writes the story, and a creative director checks that the models fit together.

Why he wants it: "it allows us to improve individual things really really well. Building an
entire '3d character creation agent' and making it make an absolutely banger amazing 3d
character is a huge win. The downside is every agent needs to be updated."

What the two dev-team runs showed that this is meant to fix:

1. **Work nobody owns does not get done.** Both runs shipped a map nobody designed: creative
   rendered a picture, engineering laid waypoints over it. `cats3`: one junction, a longest
   walk of about 700 px on a 1280 screen, most of the screen decoration, no visible spawn or
   goal, the third route opening beside the thing defended. The look had no owner either:
   faint wireframe slots, route lines that read as debug output and still sprites were on
   screen with every art ticket marked met.
2. **Tickets exist only as text.** `plan.md` is a markdown file product edits by hand. No
   owner, no tool, engineering only, one at a time. Creative had no queue. Nothing that cannot
   be checked by a script ("the map is good", "this screen looks good") ever became a ticket.
3. **It is slow for what comes out.** 5.2 h for a run-one-sized game: engineering 711 turns in
   one thread, creative 478, product 253. Nick: "With the absurd length of this (5+ hours for
   what we got), we need to take big swings."
4. **Nothing moves, and no tool in the build makes it move.** Both runs shipped still 2D
   renders. The image-to-video sheet path went with MiniMax-H3 (licence, 2026-09-12, and
   one-shot actions came back as stills). The mesh, rig, motion, sheet path
   (`labs/rig-lab`, `labs/anim-still/FINDINGS_3D.md`) never left the lab; Nick, 2026-11-16:
   killed "because of licensing and also not being able to get it to work well at all". What
   the build has is images and TRELLIS.2 meshes. A character agent that animates is its own
   lab with its own bench, not something this lab can assume.

Evidence against, to keep in view: on 2026-07-27 splitting a build into pieces lost to one
thread holding the whole game, because "decomposition splits knowledge no single turn then
holds" (a function declared, written, and never called; `docs/experiments.md`). Staged
construction on 2026-08-02 then won by building the hardest system alone first. This lab
splits by discipline and by ticket, so the same failure is the first thing to look for: an
asset or a function a worker finished that nothing in the game uses.

## Hypothesis

**What changes.** The team becomes an org chart.

- **Director** (was product). Owns what finished means and the milestones. Calls a meeting of
  the leads at each milestone, asks each for proposals, then creates tickets and assigns each
  to a lead. Accepts or rejects what comes back. Ends the run.
- **Leads**: creative, engineering, UX. A lead proposes what its discipline should do for the
  milestone, questions a ticket it is given, writes the brief, starts a worker on it, checks
  the result, and reports to the director. A lead holds its discipline's memory (the style,
  the architecture, what was decided) and no tool noise.
- **Workers**. A fresh thread per ticket, given the lead's brief and the files, gone when it
  reports. Specialist worker prompts only where the build already has the tool: still art (images,
  meshes), environment and level, code, interface. Motion in the first run is made in code
  (movement, squash, hit and death feedback on still sprites) and is ticketed like any other
  work.
- **Critics**. Readers with no context, as `blind_test` is now: one for "what can I do here",
  one for "how can I make this look better", one that sees several assets side by side for
  the creative lead.
- **Roles are tickets, not seats.** Whether a game needs a level designed is the director's
  call per game after the leads propose. A game with a fixed board gets no level ticket.

**What is measured.**

- Nick's grade against 7.5, same ask.
- Whether a level was designed: a ticket for it exists, was accepted, and the path and slots
  were laid out before the art.
- Whether anything moves: a motion ticket exists and was accepted, Nick's read on "still".
- Orphans: assets and functions a worker finished that the shipped game never uses.
- Hours to end, turns per role, tickets opened, rejected and reworked.
- Proposals: how many tickets came from a lead's proposal rather than the director's own list.

**Why it should move.** A lead that proposes makes the director ticket work it would not have
thought of. An owner per ticket closes the gaps between seats. A worker with a short context
does not carry a 700-turn history. A specialist worker can be improved and judged alone, in
minutes, on its own output, without building a whole game to find out.

**What an idea failure looks like.**

- The game is no better than 7.5 and takes as long or longer.
- Orphans: finished pieces that never meet, the 2026-07-27 failure again.
- Leads pass their own workers' output and the look is as it was.
- Tickets drown in hops (director to lead to worker and back) and small fixes take an hour.
- Assets from separate workers do not look like one game.

## Setup

Built 2026-11-16 on Nick's "Go", against the drafts as they stood: `studio.py` (usage
`studio.py start|resume <label>`), every prompt in `prompts/`, the tool schemas in `tools.json`,
`test_studio.py` (scripted model, no GPU), `guard.sh <label>` to keep a run alive unattended.
The prompts are Claude's unreviewed drafts. Design as built:

- Starts from `labs/dev-team/team.py` (threads, messaging, `blind_test`, resume, `guard.sh`).
- **Tickets** are a store the harness owns (`<label>/book.json`, with the live workers and an
  open meeting): id, title, lead, what, done, after, status (held, given, working, ready,
  accepted, rejected), times sent back. Proposals made outside a meeting are kept in
  `proposals.jsonl`, meetings in `meetings.jsonl`, each worker that left in `workers.jsonl`. A ticket whose `after` tickets are not accepted is held
  and given to its lead when they are.
- **Who can call what.**

  | | calls |
  |---|---|
  | director | `meeting`, `create_ticket`, `tickets`, `accept`, `reject`, `screenshot`, `blind_test`, `look_test`, `send_message`, `end_run` |
  | creative lead | `propose`, `start_worker`, `deliver`, `tickets`, `screenshot`, `view_image`, `look_test`, `send_message` |
  | engineering lead | `propose`, `start_worker`, `deliver`, `tickets`, `screenshot`, `send_message` |
  | ux lead | `propose`, `start_worker`, `deliver`, `tickets`, `screenshot`, `blind_test`, `look_test`, `send_message` |
  | worker | `finish`; `art` also `view_image`; `screens` also `screenshot` |

  Everyone has `python` with the file tools. Writes follow the lead: `design/director/`,
  `design/creative/`, `design/ux/`, and everything else engineering's. A worker writes what
  its lead may write. Only creative's side calls `generate_media`.
- **Meeting.** `meeting(about)` sends the question to the three leads; each answers with
  `propose`; the director gets the three answers together and each lead sees all three. A
  meeting a lead has not answered closes after 20 minutes with what it has.
  `propose` outside a meeting reaches the director as a suggestion.
- **Workers.** `start_worker(ticket, kind, brief)` starts a thread with a fresh context: the
  worker prompt, the prompt for its kind (`code`, `art`, `space`, `screens`), how to act, and
  the brief. It ends on `finish`, after 150 turns, on a second reply in a row with no tool call, or
  when the director accepts its ticket, and the lead is told. One worker per
  lead at a time, so two code workers never write the same file.
- **Critics.** `blind_test` as in dev-team. `look_test` is the same with the question in
  `prompts/look_question.txt`, the one that was tried by hand on `cats3`
  (`labs/dev-team/cats3/cold/`). The side-by-side asset critic is left out of the first run.
- **Motion** is made in code and ticketed; creative says what moves, engineering builds it.

- Local limits: one GPU queue at a time, two language-model slots is the measured sweet spot.
  On the 5090 the org chart mostly cannot run at once; any time saved comes from short worker
  contexts. On the Quality path the language-model calls fan out.
- Decided by Nick 2026-11-16: a lead may do a trivial ticket itself; UX owns what is drawn
  over the play space, creative owns the play space and the picture.
- Open: what the leads agree at the meeting so a character worker's output fits the code
  worker's loader (names, sizes, anchors, animations). Who judges a ticket that has no
  checkable done line.
- First run: one ask, once.

## Log

### 2026-11-16, `cats` started

First run, one ask, once: "a tower defense game where cats defend a fish market", Flash-Next on
the local 5090, 48 hour budget, `guard.sh cats` watching. Nothing measured yet.

### 2026-11-16, `cats` paused at 1.10 h, the engine retuned, resumed 19:03

Paused by Nick at 17:52 ("There is *ZERO* reason we should be getting 129 t/s aggregate"). What was
measured while it sat:

- Language-model jobs run one at a time (`llm.qwen-flash-next.slots` is 1): 243 jobs in the first
  33 minutes, concurrency 1.00, 127 tok/s aggregate, queue wait median 19 s. The threads only take
  turns on the card.
- Both guard recycles (17:20, 17:52) followed a switch to the image leg, not the agent count. Each
  image prompt asked Basalt to keep 12 GB of VRAM free again, so its expert cache went 9866 to 4435
  to 510 slots and 18 to 20 GB of experts moved into RAM beside ComfyUI.
- Engine decode in the run: 165 tok/s. Clean engine, one 116K worker context, 6000-token turns,
  `resident-budget-gib 20`: 168 to 197 tok/s at 88 to 91% expert cache hits. Budget 28 (no expert on
  the SSD): 240 to 250. Three contexts taking turns did not slow the long turns (231 to 246); short
  turns after a switch ran 133 to 160 at 73 to 79% hits. One sitting, 5 or 6 repeats each.
- Changed with Nick's OK, outside this repo: `basalt-iq3s.json` to `resident-budget-gib 28` and
  `conversation-cache-mib 4096`; llama-swap now unloads Basalt when ComfyUI starts and ComfyUI when
  Basalt starts (22 s and 15 s) instead of lending VRAM. After: 260 to 292 tok/s on the same context.
- Not found: what lifts the hit rate from 89% to the 95% where the old log shows 300+.
- `guard.sh` now recycles under 6 GB available (was 10): Basalt alone leaves 15 to 18.

### 2026-11-16, `cats` paused 22:19 at 4.35 h, `wait` taken out, resumed 22:28

Nick, on the 30 minute wake and the `wait` tool: "We know when it gets work...? Two why does wait
even exist? Shouldnt the model just kinda die on its own?", then "We are in control of
*everything* right? Why is there ambiguity", then "pause and fix this... Every time we wake up a
pointless model that's downtime for *actual* calls".

What the first 4.35 h showed, read from `book.json`, `turns/` and `studio.log`:

- `creative-T5-2` stayed alive on T5 from about 17:40 to the pause, 84 turns, after T5 was
  accepted. It re-asked for art whose id had already been announced once; the harness announced
  each id once ever, so no "art landed" came and it slept the full 30 minutes each lap. Creative's
  `start_worker` was refused 7 times because of it, and T10 came back rejected with no worker
  able to start on it.
- `engineering-T2-3` and `-T2-4` used all 150 turns with no report. Only `-T2-1` finished itself.
- The engineering lead works long stretches itself: 479 turns, context about 112K, about 100
  turns alone before starting `engineering-T8-5`.
- Slips that reached the book: creative `ready T10` with the report "z" (rejected), engineering
  `ready T14` with the report "placeholder" (the director checked by script and accepted). The
  director tried `accept` on tickets nobody had called ready 3 times, and accepted T5's art from
  the manifest without viewing an image.
- Board at the pause: T1 to T7, T13, T14 accepted (9 of 18); T8 working; T10 rejected; T9, T15,
  T16 given; T11, T12, T17, T18 held.
- The comfy leg under unload-on-switch was clean: 20:17:27 to 20:20:30, 7 images, no recycle.

Changed in the harness (prompt wording is Claude's draft, as the rest):

- `wait` is gone from every seat and worker. A reply with no tool call ends the turn; the next turn
  comes only when something is delivered. No timer, `no_mail.txt` and `nudge.txt` deleted.
- Every tick the harness reads the book: a stopped lead with a given, working or rejected ticket
  and no worker running, or a stopped director with a ticket ready, is told once
  (`still_yours.txt`) and not again until it has made a tool call.
- A worker's first reply with no call gets `worker_stopped.txt`; the second in a row ends it.
- An agent whose program asked for art takes no turn until every piece it asked for has left the
  job queue, then gets one "art landed" with all of them. Only the asker is told. This reads the
  jobs table, so re-asking for an existing id is seen (the manifest alone could not show it).
- The director accepting a ticket ends that ticket's worker.
- `studio.txt` line 18 and `worker_art.txt` line 5 reworded to match; `all_waiting.txt` says
  "have stopped".
- By hand for the resume: `creative-T5-2` taken out of `book.json`, the saved system prompts given
  the new line 18, and each seat sent one message that `wait` is gone.

Not changed, still open: `ready` takes any report text; no warning before the 150 turn cap; no
bound on how long a lead works a ticket itself.

### 2026-11-16, `cats` paused 23:05 at 5.1 h, `ready` renamed `deliver`, leads parked, resumed 23:12

Nick: "Why are the leads working while workers are working?" and, on the fix, "Go for it". Then:
"You can pause to fix bugs btw. I do not mind that, so long as you don't pause *and wait for me to
fix it*."

Found in the run:

- Every junk `ready` was the model reaching for `read_file`. Tool call decoding only allows the
  listed tool names; `read_file` is a helper inside `python`, not a tool, and `ready` was the only
  name starting with `read`, so the name was forced and the two required arguments were filled
  with stubs ("x", "z", "y", "placeholder"). Creative turns 290 to 293 each ended their reasoning
  "Let me read cues.js" and each called `ready`; the turn 291 reasoning names it: "That was a
  stray/misfire call (I passed placeholder args)". The T10 "z" slip earlier ended its reasoning
  "read premise.md". At least 6 such calls, 2 reached the book (T10 rejected, T19 falsely ready).
- Leads worked beside their own workers. On the one LLM slot that halves the worker: engineering
  took 32 turns to its worker's 32 between 22:28 and 22:50, hand-editing `main.js`, then called T8
  ready itself at 23:00 while `engineering-T8-5` was still on T8 at turn 141, and was refused
  `start_worker` for T16 twice because that worker was live. Creative edited `style.md` under its
  art worker and lost a write to it ("a concurrent write overwrote mine").
- First live "Art has landed" at 23:12:37, four pieces to `creative-T10-6` in one message.

Changed in the harness (prompt wording is Claude's draft):

- `ready` is `deliver` in `tools.json`, `lead.txt` and the code. No tool name now starts with
  `read`. The ticket status is still called ready.
- A lead with a worker running is parked after any call that is not `python`, `tickets`,
  `screenshot`, `view_image`, `blind_test` or `look_test`, and after `ANSWER_TURNS` = 5 calls since
  it last woke. It wakes on a message, a ticket or its worker's report, as any stopped seat does.
  `lead.txt` gained "While it runs you are given no turns, except to answer what arrives." The 5 is
  a guess.
- `deliver` ends the worker still on that ticket, as accept already did.
- By hand for the resume: `engineering-T8-5` taken out of `book.json` (T8 was already handed in),
  T19 set back to given with its report cleared, the three leads' saved system prompts given the
  two `lead.txt` changes, and one message each to the leads and the director saying what changed.

Not verified live yet: parking, and `deliver` ending a worker. Not changed, still open: `deliver`
takes any report text; no warning before the 150 turn cap; a lead with no worker can still work a
ticket itself without bound.

### 2026-11-17, `cats` at 5.6 to 6.1 h: Nick's pause, then the worker queue, the accept nudge and withdraw

Paused 23:48 to 01:34 at Nick's ask ("I want to pause it for a bit I think", then "We can also
continue btw"). Two harness swaps after, each under a minute: 02:01 and 02:04.

Nick on a lead taking turns with no ticket: "UX as roaming qa is fine. In general I think this is
fine, the biggest issue is if we're invoking them at any point when they do not have assigned work.
If they have assigned work and keep going after, that's fine". The harness already wakes a seat
only on mail, a ticket, a worker report, landed art, a reminder of a ticket it holds, or (director
only) the whole studio stopped. Nothing changed for this.

Found in the run:

- From the 23:12 resume to 02:00, one ticket was accepted (T8) and none delivered. Engineering made
  112 `python` calls, 3 `tickets` calls, no `deliver` and no message, holding up to 8 given tickets
  with no worker, 23 compactions. Its reasoning at turn 549 has T20 "done, needs delivering"; at
  turn 611, "one more balance iteration ... then lock T16 and deliver it". The director checked T19
  and T16 itself and tried to accept each; both refused, the lead had not delivered. The director
  then messaged engineering ("T16 is met (call it ready)"), engineering delivered T16 at 02:01:12
  and it was accepted at 02:02:15 (11 accepted).
- `start_worker` with a worker live was refused 5 times (engineering twice for T16, creative three
  times), each time throwing away a written brief.
- The director gave T24 to ux by mistake, tried `reject` to take it back and was refused; it made
  T25 for engineering and T24 stayed on ux.
- An art ask costs the asking worker about 12 minutes: the runner keeps the card on the llm queue
  until the comfy job has waited `STARVE_SECONDS` = 600. Asked 23:14:15, landed 23:26:10.
- ux, with T12 held, kept testing the running board; the arch finding became T21.

Changed in the harness (prompt wording is Claude's draft):

- Nick: "Why does start worker fail when a worker exists instead of queuing it for after the worker
  dies?" `start_worker` with a worker live now queues the brief (`book.json` "queued", one per
  lead and ticket, a later brief for the same ticket replaces the earlier). When the lead's worker
  ends, its next queued brief whose ticket is still open starts and the lead is told
  (`worker_queued.txt`, `worker_dequeued.txt`; `worker_busy.txt` deleted).
- Nick: "I like option 1." The director's `accept` on a ticket that is given, working or rejected
  is still refused, and the lead is told the director tried (`accept_wanted.txt`).
- Nick: "allow the director to reject an oopsie ticket". `reject` on a given or held ticket
  withdraws it: status withdrawn, the lead is told why (`ticket_withdrawn.txt`), and a ticket held
  only behind it is given. Working and rejected tickets cannot be withdrawn.

Not verified live yet: the queue, the accept nudge, withdraw, `deliver` ending a worker. Known and
left: with a queued worker starting as the last one reports, the lead reviews that report while
parked (5 calls a wake). A resume logs "starting the GPU runner" every 15 s until the previous
runner has exited.

### 2026-11-17, `cats` at 6.3 to 6.6 h: the three changes seen live, a stale belief corrected, main.js truncated and restored

Seen live, in order:

- Accept nudge, 02:12:02: the director's `accept` on T19 was refused and creative was told.
  Creative delivered at 02:12:53, T19 was accepted at 02:13:55 and T20 was given to engineering.
  T19 had been finished and undelivered since about 23:35.
- Withdraw, 02:14:41: the director withdrew T11 (held). Its why: "Your art worker slot cannot be
  cleared (start_worker refuses verbatim and there is no cancel tool), so no art pass is possible:
  the 26 files on disk are FINAL and M3 is re-cut around them." That refusal had been removed at
  02:01. The director was cutting art from the milestone on a harness limit that no longer existed.
- Paused 02:14:50 to 02:15:05 to put one note in the inbox of the director and each lead: that
  `start_worker` behind a running worker now queues. T11 was left withdrawn.
- Queue, 02:16:08: creative's first call after the note was `start_worker` for T10, queued behind
  `creative-T10-6`.
- Engineering delivered T20 unprompted at 02:19:37, accepted 02:20:24 (13 accepted).

main.js, 02:24:35: an engineering edit to `gateArch()` used a `find()` that missed and spliced to
end of file. 2920 lines became 2079; the `api` object, `draw()`, `boot()` and the input half were
gone and the page did not boot. Engineering's words to the director: "the truncation is mine". It
copied the broken file to `design/engineering/backup/main-before-t28.js`, wrote a brief to have a
worker rebuild about 880 lines from the design docs, called `start_worker` on T28 (a ticket it had
only proposed, so refused), and began rebuilding by hand. No seat knew the harness snapshots the
game folder each hour; the hour 6 snapshot (02:00:26, `game.git` a123c62) held main.js at 2919
lines.

Paused 02:35:49 to 02:36:20. Copied that snapshot's main.js and sim.js into
`design/engineering/backup/` as `main-snapshot-0200.js` and `sim-snapshot-0200.js`, and told
engineering and the director where they were and what they were. main.js itself was not touched.
Engineering diffed the heads (only its own T21 and T23 edits differed), appended the snapshot's
881-line tail, checked for duplicate declarations and booted the page by its third turn, 02:38.
main.js is 2959 lines.

Open from this: seats cannot see or reach the hourly snapshots, and nothing tells them the
snapshots exist. One hour is also a wide gap for a file edited every few minutes.

### 2026-11-17, `cats` at 6.9 h: every seat and worker given git

Nick, on the hourly snapshots: "Can we not just... Give the model git?", then "Our harness probably
shouldn't be using git at all tbh ... we can just not worry about it and let the local git handle
it. At some point we need to trust something."

Paused 02:51:49, resumed about 02:52. Added a `git` call for the director, the leads and every
worker kind. It takes the command line after the word git and runs it with no allowlist, as the
calling seat (author name is the seat), under the studio lock, 60 s limit, output cut at 12000
characters. The model's `python` cannot start a process (seccomp denies execve), so the harness
runs git for it.

The repository is the run's existing `game.git` beside the game folder, with the folder as its
work tree, so the six hourly commits are the history the seats start with. It was not moved into
the folder: `list_files` and `stage_for_play` in `src/maestro` would walk a `.git` there. Left for
Nick to call. The hourly harness commit is unchanged.

One line added to `studio.txt` and one to `worker.txt`, and the tool description in `tools.json`
(all Claude's draft). The live system prompts were given the line and each seat an inbox note.
Tests: 4 passed; the new one commits a file, breaks it and restores it.

First live use, 02:52:52: the director ran `commit -am "7.2h: my arch.js + road-surface.js v2
..."`, 30 files, authored as director. A `commit -a` by one seat commits every seat's work in
progress.

### 2026-11-17, `cats` at 7.6 to 8.0 h: the queue dequeues live; Nick's read of the game

- 03:32 to 03:40: engineering delivered T21, T23 and T27 and all three were accepted (16
  accepted). Its T27 deliver was first refused, T27 being held behind T21; accepting T21 gave it,
  the director's `accept` on it fired the nudge, and engineering delivered 27 s later. Engineering
  committed with git before delivering (`ef23277`).
- 03:51:59: the director sent T30 back to ux after running both audio checks itself. The checks'
  finding: the game has no sound at all.
- 03:56:18: `creative-T10-6` used all 150 turns. In the same second `creative-T10-7` started from
  the queued brief and creative was told. Every change made tonight has now fired live except
  `deliver` ending a running worker.

Screenshots taken by Claude at 03:20 (title, prep, wave 1, wave 2 ready, four cats placed by
script): boots clean, five cat types, real sprites, one grey road. The board is crates repeated at
the tile pitch over most of the market, so road and build tiles do not separate from clutter (T18,
open). Range rings are large and always on in prep; stalls overlap.

The studio has scoped one map, ten waves and a boss, and no ticket or design file plans a second
level. Nick, 03:35, going to bed: "I'm hopeful what comes out of this is a really good single
level tomorrow morning". Nothing was sent to the director about scope.

### 2026-11-17, `cats` at 8.6 to 8.7 h: a delivered ticket taken back by a worker, and a worker killed unseen

- 04:28:57: creative delivered T10 with `creative-T10-7` still running; the worker ended in the
  same second. The last of the 5.6 h changes seen live.
- 04:30:45: creative, with every ticket of its own delivered and two art files still to fix,
  started `creative-T10-8` on T10. The harness let a worker start on a `ready` ticket and set it
  back to `working` without telling the director.
- 04:31:52: the director's `accept` on T10 was refused and the nudge sent. 04:32:18: creative
  delivered T10 again, writing "one small optional art pass is still running under this id". The
  deliver stopped that worker 2 minutes into its work, and creative's tool answer said only that
  the director had been told. 04:33:41: T10 accepted. Creative was left waiting on a report that
  could not come.
- Fix, paused 04:37:56, resumed 04:38:11: `deliver` now tells the lead when it stopped a running
  worker (`prompts/deliver_stopped_worker.txt`), and `start_worker` on a `ready` ticket is refused
  with a line to ask the director for a ticket (`prompts/worker_on_ready.txt`). Both lines are
  Claude's drafts. Creative got an inbox note with what happened. Tests: 4 passed, three times.

### 2026-11-17, `cats` at 9.2 to 11.6 h: T18 in, the run-in re-scoped, a false "control plane is down"

- 06:40:46: engineering delivered T18 (the dressing table drives the prop pass) with
  `engineering-T18-9` at turn 117; the new line told it the worker was stopped. Accepted 06:46:16,
  which gave T31, T36 and T39. 23 accepted.
- The director withdrew and re-issued instead of editing: T35 to T36 (wrong desk), T34 to T37 and
  T33 to T39 (re-specced against checks that now exist), and after a 06:25 meeting T17 to T42 and
  T9 to T43 (the leads found motion.md about 70% in the build already). 8 withdrawn. A ticket
  cannot be edited or moved, so each costs two director turns.
- The 06:25 meeting ran its whole 20 minutes: creative answered at 10 min, engineering at 19, ux
  88 s after the cap. A second meeting at 07:08.
- 11 of the 13 open tickets at 06:35 were engineering's, one writer on main.js at a time.
- `tiers.Services.ensure` called the control plane down six times outside any resume (04:08,
  05:37, 05:50, 06:03, 06:17, 07:25). It was never down (one `run.py`, up 36 h): the check is one
  GET with a 3 s timeout. Each time a second `run.py` started, failed to bind 8000 and exited;
  while it lived it opened the database and registered a DeepSeek API worker. At 06:17 that cost
  engineering one turn to `database is locked`, retried. No job of this run went to that worker:
  4360 llm jobs, all `qwen-flash-next`, none with an `api-` worker. Fix in
  `labs/tier-chain/tiers.py`: down means three GETs of 10 s each all fail. Paused 07:27:03, resumed
  within a minute.

### 2026-11-17, `cats` at 11.6 to 16 h: no harness fault, the picture stands still, Nick's status ask

- No false "control plane is down" since the 07:27 fix, no traceback, no recycle.
- Board at 11:45 (16 h): 30 accepted, 13 withdrawn, 5 given, 5 held, 1 working, about 5600 turns.
  Accepted in this stretch: T25 (unlock line, 08:08), T45 and T26 (ux checks), T47 (panel-reveal
  rule), T49 and T53 (card blurbs, 11 and 4 minutes each), T52 (a repetition metric,
  `pitch-real.js`).
- Stills at 08:35 and 11:45 are the same picture. Three hours went to checks, specs and strings.
  Still wrong on the board: props cover nearly everything and build pads do not announce
  themselves, the ground tiles show dark seams, the title card sits off-centre over the board
  (T15), and there is no sound (`AudioContext` appears nowhere in main.js; T43 is last in
  engineering's chain T36, T42, T43).
- The director cut T39 (ground as one sheet) at 10:08 because its own `floor-sheet.js` read
  VALID:false: no open floor to sample, pads flat. The seams are plain in the stills. It then
  ordered T52, a metric that measures what its name says. A defect its check could not see was
  dropped.
- T37 withdrawn 09:30, re-issued as T46 thirty seconds later. Engineering had called `deliver` on
  "T46" at 09:05, before the ticket existed, and was refused. T40 withdrawn 11:14 and split into
  T50 (dressing data, after T44) and T51 (contact shadow).
- The director writes the id it expects into the title, and drifts: T48 titled "T47", T50 titled
  "T51", T51 titled "T52", T52 titled "T53". T48 was a duplicate of the open T47, made 40 minutes
  after it and withdrawn a minute later.
- The director closed "the two ends" after 23 blind reads never mentioned them, then made T54
  (arch lamp pool) for the same place.
- Engineering holds 9 of the 11 open tickets. The director makes tickets faster than one writer
  closes them.
- Engineering has not committed since 06:39; its work is in the tree and in the hourly commits,
  and it finds its own changes there with `git log -S`.
- Earlier, not logged at the time: a read-only look at prod, allowed by Nick for that one check,
  and an entry in `docs/ideas.md` he signed off, uncommitted.
- Nick asked for status at 11:44 and got this, with two stills.

### 2026-11-17, `cats` paused 12:35 at 16.8 h: Nick plays it, and corrects the record

- Paused at Nick's word, 12:35:35. No outcome written, state on disk. Served the game folder on
  127.0.0.1:8765 for him to play.
- Correction to the 7.6 to 8.0 h entry and everything after that leans on it: Nick did not accept
  one level. He asked whether more levels were planned, was told no, and said he hoped the one
  level would at least be really good. That is "this is what this test will give", not "this is
  enough". Read as acceptance, it let 11 hours of polish on one map pass without a flag.
- Last 8 h measured (03:40 to 11:45): about 2700 turns, 2276 of them `python`, 17 screenshots.
  `main.js` changed by 618 lines; notes, plans and 54 check scripts by several thousand.
- Content was all in by about hour 5 and has not grown: 5 cats (3 at wave 1, Siamese at wave 4,
  Tom at wave 7), 3 levels each, 4 pests, 10 waves, 1 map. Clicking a placed cat shows nothing
  (T31 open), so upgrades are not reachable in play.
- Nick's read after playing: better in many ways than earlier labs, "a slightly funky first
  draft", "honestly pretty alright", and no better on the one thing he cares about, depth.
- What depth means to him: 10 to 12 towers that are meaningfully different, 4 to 5 maps with
  unique layouts and meaningful differences, and polish better than this. If this were level 1
  of a game where levels 2 and 3 unlock more towers and level 4 is a challenge, with a few large
  improvements, he would call it an actual game.
- His three faults, given for the next run and not as fixes for this one:
  1. The clutter. It limits where towers go, which is some depth, and it is hideous.
  2. Placing a tower. Click a spot, the tower menu opens, click a tower, then click a spot again.
     If placing is by click, the menu should be open at the bottom all the time. The menu has no
     way to scroll, so it could not hold a larger roster.
  3. No menu. The title screen is a start button laid over the map.
- Against the studio: the clutter is its own work, and T18 (the crate lattice, logged here as a
  gain) added to it. The title screen has been ticket T15 since early and never reached the front
  of engineering's queue. The director's done list holds legibility lines and no content lines,
  so nothing in the studio pulls toward more game.

### 2026-11-17, Nick on what his notes are for

- A second correction, to the entry above: his 03:30 remark was not something to flag either. A
  run is touched once started only for bugs and technical faults. What a run chose to build is a
  prompting issue, and his notes are for making the next run better, not for changing this one.
- For the next run: do not tune toward a good tower defense. The approach has to build any game,
  Moon Sweepers (the one paying customer's game) as much as cats. Cats stays the ask because the
  baselines are on it; he is worried about overfitting to tower defense and open to a pivot.

### 2026-11-17, the seats grilled on the rewritten prompts, no run

Nick rewrote `studio.txt`, the director and the creative lead by hand today; Claude put the director,
engineering and ux prompts in the same five sections (who, goal, own, do not own, how you work), and
the prompts now sit in `prompts/system/`, `prompts/task/` and `prompts/events/`. `create_ticket` now
announces each ticket to the two leads who do not own it (`prompts/events/ticket_created.txt`).

Asked by Nick to check the seats agree before a run: `grill/`, one call a question on each seat's
real system prompt. 30 situations and two draft ticket lists. Full read in `grill/README.md`.

- Who builds is agreed. Who decides splits on six: the order things are introduced (three owners),
  win and lose screens, a button's look, an icon, a story screen, and who commits.
- The leads caught every ownership mistake in the director's draft tickets, and asked for more
  content than the director planned.
- The director still reaches for "minimal" and "smallest", and tests done by the first minute.
- Creative and engineering believe `blind_test` and `look_test` do not exist.

### 2026-11-17, correction: upgrades were reachable in `cats`

The 12:35 entry says "Clicking a placed cat shows nothing (T31 open), so upgrades are not reachable
in play." That was read off an open ticket, not off the game. Nick, who played it: a cat "can go up
to level 3", and the later cats unlock over time. What was missing was the game saying so: no mark
on a newly unlocked cat, and its messages lost in the clutter. The Outcome and the
`docs/experiments.md` row are corrected.

### 2026-11-17, the premise is a forced first step, `lead.txt` deleted, no run

- `prompts/system/lead.txt` is gone. Everything in it a lead could not learn elsewhere was about
  workers (what a brief holds, one worker at a time), and workers are due to change.
- The run no longer opens with the director calling a meeting. A meeting is a blind poll, so
  engineering and ux were answering "what would this premise take" before any premise existed. Now
  the harness runs three steps before the director's first turn: creative is given
  `task/premise.txt` and writes `design/creative/premise.md`; when it stops with the file written,
  engineering and ux are each given the premise (`task/premise_review.txt`) and answer with
  `propose`; the director's first message is the ask, its task, the premise and both answers. If
  creative stops with no file it is told so (`events/premise_missing.txt`). The review closes on the
  meeting timer like any meeting.
- `opening_director.txt` lost its "call a meeting to settle the game" paragraph. `opening_lead.txt`
  is the ask alone. The four new prompt files are drafts.

### 2026-11-17, premise trials (`planetoids`, `cats-premise`), answers to the director only, `cats-done` through done.md

Changes since the entry above, all in `studio.py` and `prompts/`:

- Director mail is held until the premise is settled, not only while a meeting is open. In `planetoids` the creative lead's `send_message` woke the director before the review.
- The review answers go to the director only, inside `task/opening_director.txt` (`{premise}`, `{answers}`). `events/premise_answers.txt` deleted. The leads are not sent each other's answers.
- `task/premise.txt` (Nick's) ends with "respond with a simple done, and no tool call". Without it, `planetoids` creative went on to notes, git, style.md and generate_media after the premise (stopped by hand at turn 14). With it, `cats-premise` creative stopped at turn 9.
- Tests assert content, not prompt wording (Nick: no wording-pinned tests, least of all in a lab).

`cats-premise` (run `7e8ca4630366`, stopped after the review was called): premise "Cat & Crate", 8.7 KB: 12 days, 10 tower roles at 3 tiers, about 12 enemies and 4 bosses, perks, endless mode. The original `cats` premise (run `6a4b385c7a09`) promised 1 map, 5 cats, 4 pests, 12 waves and a "what this game must never become" list, and the studio built exactly that. Depth was never asked for before.

`cats-done` (run `1351368c3b33`, same ask, from the bare prompt, stopped by a watcher once done.md and plan.md existed; 28 turns, about 2.5 minutes of wall clock):

| Seat | Turns | What it did |
|---|---|---|
| creative | 12 | read docs, premise "Dockside Nine" 13.3 KB (first write failed on quoting, rewritten in three parts), 4 turns on git (`add && commit` in one call again), a message to the director (held), "done" |
| engineering | 5 | read lib and docs, proposed the JSON (21 toMake, 12 undecided, 6 notPossible), wrote notes.md, slept |
| ux | 5 | same shape (36 toMake, 11 undecided, 5 notPossible), wrote notes.md, slept |
| director | 6 | one 31 KB first message (ask, premise, both answers, creative's held message, clock), read files, done.md 8.9 KB (first write failed on quoting), plan.md 6.0 KB |

What flowed: the order held, nobody woke early, the leads answered in the asked JSON shape, the director got everything in one message and wrote both files without asking for a premise change.

What did not:

1. The premise's depth went into done.md as a stretch section. The 24 checkable lines are mechanics, UX and feel, and name content only as "the shipped roster". 12 days, 9 cats at 3 forms, 8 thieves and 3 bosses appear in section 3, "kept only while the milestones above hold". plan.md does put the full roster in M3, the shipping target, so the two files disagree on what must land.
2. Generated art is M4, after the shipping target, called "additive polish". M1 to M3 are placeholder shapes.
3. Scope fear from every seat. Creative offered a 3 day, 4 cat slice unasked; engineering and ux each proposed a 3 to 4 day slice and each put "cannot finish in 48 hours" art in notPossible. The director wrote a cut line.
4. 2D versus 3D took attention from all four seats: the top undecided item for both leads, a paragraph of creative's message, ruling 1 in plan.md. The source is `docs/compose_world.md` and `world.js` in the project.
5. The director answered the leads' undecided items as nine rulings inside plan.md and had told no lead by the stop. Both leads ended their turn saying they were waiting on the director's call.
6. Both leads wrote a notes.md after proposing, unasked.

No harness fault. No prompt changed on the back of this; the findings are Nick's to act on.

### 2026-11-17, `cats-done2`: the same trial on Nick's rewritten `director.txt`

Run `b2037f78bc6f`, same ask, stopped by the same watcher at plan.md. 22 turns, 135 s. `director.txt` is now goal / own / do not own / how you work, with two new statements: a functional game ships no matter what, and the blind and look test viewer cannot see motion, hear sound or interact.

- Premise "Seaward & Whisker", 10.2 KB, in 5 creative turns (one write, one git call, "done").
- done.md puts the content under "The shape of it (this is the target, not the stretch)": 4 halls, 8 cats at 3 tiers with a branch at tier 3, 8 pests, 4 bosses, perks, difficulty, endless. Stretch is only what goes beyond that. Finding 1 of the entry above did not recur.
- plan.md is M0 to M5 and every milestone from M2 on is a hall of content. Art is still the last milestone (M5, "never later than hour 36"); M0 is placeholder art.
- The functional statement shows: a cut order ending in a named floor, and a "non-negotiable quality floor at every gate".
- The test statement shows in part: line 21 hedges ("blind_test playthrough ... where allowed, or a scripted auto-play"), and sound is judged by the creative lead, who cannot hear either. Every milestone gate still carries a blind_test or look_test, and "a milestone that fails its gate does not close".
- 2D versus 3D again read and ruled on by every seat.

One sample each; the premise differs, so the done.md difference is not attributable to the prompt change alone.

### 2026-11-17, compose_world out of the studio, the git tool takes `a && b`

- `compose_world` is no longer a call any seat has (`OWNED_CALLS`), and a new run's game folder is seeded without `world.js` and `docs/compose_world.md`. Nick: basics first, compose_world is untested on the current pipeline. In both done.md trials every seat spent turns on 2D versus 3D because those two files were in the folder. `acting.txt` lost its two mentions (my edit, Nick's to reword). `lib/lights.js` still names compose_world in its header; it is the product's file and was left.
- The `git` tool runs `add -A && git commit -m ...` as two commands in order, stopping at the first that fails. Seats sent that form in every trial and lost a turn or more each time.

### 2026-11-17, `cats-done3`: compose_world gone; leads build before any ticket; the python claim in `acting.txt`

Run `c5023beb6c99`, same ask, stopped at plan.md. 21 turns, 151 s.

- With `world.js` and `docs/compose_world.md` out of the folder, neither lead's answer mentions 2D or 3D, and the director made no ruling on it. Creative took 3 turns (list, write, "done").
- done.md names a ship floor (Acts I and II: 14 waves, 6 cats, 5 thieves, 2 bosses), a target (3 acts, 20 waves, 9 cats, 8 thieves, 3 bosses, permits, endless) and a stretch. plan.md is M1 to M5 with hour targets, M3 the ship floor, M4 the target.
- New fault: after proposing, both leads went on working with no ticket. Engineering wrote notes.md, then index.html, main.js and src/ (turns 5 to 7). Ux wrote notes.md, title.md, controls.md and hud.md (turns 3 to 7). Nothing tells a lead to stop after its answer; `premise.txt` tells creative to, and creative did.
- Nick, reading `acting.txt`: "You have the full base python to run" is not true. The sandbox allows 27 modules and refuses a set of builtins. Counted over every studio and dev-team turn file: 152 refused programs in 8,184 tool results. subprocess 31, exec() 25, time 22, sys 15, `__import__` 10, `__name__` 10, struct 6. Each is a lost turn.

### 2026-11-17: `cats-done4` and `cats-done5`: the stop line in `premise_review.txt`, a plain-text answer counts

Nick added a last line to `task/premise_review.txt`: once you've proposed, stop working and reply
with `done` and nothing else.

`cats-done4` (run `dcd8124d8282`) stalled and was stopped by hand at about ten minutes. Engineering
read, proposed and replied `done` in four turns, with no notes and no code, so the line does what it
was written for. UX wrote its JSON answer as its reply text with no `propose` call and went to
sleep; the review waits for both answers, so nothing moved. `premise_review.txt` says "Propose a
JSON string" and never names the tool. Creative's `add design/ && git commit` ran as two commands,
the first use of the `&&` fix in a live run.

Harness change: when a lead that owes a meeting an answer replies with text and no tool call, the
text is filed as its answer (`Team.owed`, used in `Agent.turn`). No prompt was changed.

`cats-done5` (run `dd461752d53e`), same ask, reached `done.md` and `plan.md` in 150 s and 25 turns.
Both reviewing leads called `propose` and replied `done`, so the new path was not exercised.
Neither wrote code before a ticket. The director called one meeting (renderer and the smallest
playable slice) and wrote both files after the answers. During that meeting creative wrote a
5 KB `style.md` unasked. `done.md` points at `design/director/contracts.md`, which is milestone 0
of the plan and does not exist yet.

### 2026-11-17: worker kinds replaced by guideline files

Nick's call. The four kind prompts moved unchanged from `prompts/system/worker_<kind>.txt` to
`prompts/guides/{art,code,screens,space}.md`; `start` copies them into the game folder as
`docs/guides/`. A worker's system prompt is now `system/worker` + `system/acting`, and `worker.txt`
has one new paragraph (a draft for Nick to reword) naming the four files and telling the worker to
read the one that fits its ticket. `start_worker` takes `ticket` and `brief` only; a worker's tools
are its lead's set (`WORKER_CALLS`): creative `finish, view_image, git`, engineering `finish, git`,
ux `finish, screenshot, git`. Leads are not told the guides exist.

Tests: the kind steps and the wrong-kind refusal are gone, and five assertions that pinned the
wording of `meeting.txt`, `meeting_answers.txt` and `look_question.txt` (all reworded by Nick) now
check the content carried and not the sentence around it. 4 pass. Not yet run live.

### 2026-11-18: `planetoids-full` killed at 11.1 h: checks never touched the input path

Run `ef584b5fa64a`, ask: "A creature collector where the creatures are planetoids and you are a
sentient star that keeps their planetoids in orbit around itself". Started 04:50 on the rewritten
prompts and the guideline files, paused at 15:58 at Nick's ask and killed after he played it: a
star collecting planets, nothing else about it legible, and the tether drops for good if the mouse
is let go. No harness fault in the whole run; the guard never fired.

What it did: M0 closed at 0.5 h and M1 ("the smallest game that plays start to end") at 2.9 h with
"all 18 checks green"; M2 and M3 were open. About 4,600 turns, 47 tickets accepted, 16 in hand,
about 3,400 lines of game code, 23 blind tests. 40 tickets were accepted in the first 5.4 h and 7 in
the next 4.

Why the plan read green on a game that does not make sense:

- Of 872 `play` calls, 515 drove the game through `window.__game` (`addWorld`, `tick`,
  `setCondition`) and 1 sent a mouse or key event. The checks prove the simulation, not that a hand
  can play it.
- The blind question was "What can the player do on this page?", and the cold viewer answered each
  time by reading the controls legend back.
- The depth went into rules specified in `design/` and checked by script (resonance, warmth,
  husks, harmony), not onto the screen.

Workers: the leads did every ticket themselves for 7.9 h (`studio.txt` lets a lead do small work).
One worker ran, `engineering-T43-1`: it read `docs/guides/code.md` on its second turn, wrote
`src/resonance.js` by turn 50, and spent its other 100 turns testing; it hit the 150 turn cap
unfinished with its context trimmed 7 times. Engineering held 14 of 16 open tickets while the
other three seats took equal GPU turns.

Tool time, measured on `cats` the day before: 5.4 h of tool execution summed over the seats against
15.2 h of model time on a 16.6 h clock, and the GPU ran one request at a time almost without a gap,
so tools overlap other seats' model calls and cost little wall clock. Basalt with `--parallel 2`
gave 213 to 219 tok/s for two requests against 213 for one slot, and 182 alone: not worth it.

Changed for the next run: `events/blind_question.txt` is now Nick's four questions (what can you
tell me about this game, what is on the screen, what do you think you can do, what would you do
next). The next ask will be a less obscure premise.

### 2026-11-18: correction to the `planetoids-full` entry, and the refusal counts

Nick, who played it: the inputs all worked, and the tether could be used again after a wait
(probably a cooldown), so it was not lost for good. The counts stand (515 of 872 `play` calls went
through `window.__game`, 1 sent an input event), but they are not why the game does not make
sense, and checks through the input path are not being added. What stands is the blind question
and the depth that never reached the screen.

Refused python programs, per python program, old `acting.txt` (`cats`) against the one that lists
the importable modules (`planetoids-full`), one run each: refused imports 85 of 4,886 (1.74%)
against 47 of 3,993 (1.18%), with `time` 18 to 5, `sys` 15 to 5 and `subprocess` 26 to 27; refused
calls and dunder names 49 against 31; all refusals 2.95% against 2.35%. Runtime tracebacks 5.1% in
both.

`studio.txt` now tells leads to spawn workers for a ticket unless the change takes fewer than 5
turns (Nick's line).

### 2026-11-18: why three seats never idled in `planetoids-full`, and the director line

Turns: director 1,184, creative 1,143, ux 1,207, engineering 1,091. Replies without a tool call
(the only way a seat sleeps): 2, 5, 5 and 3. The director cut 75 tickets, 24 to creative, 18 to ux
and 33 to engineering, and between accepts wrote and ran its own checks (306 `play` programs, 142
that wrote files). Creative and ux ran about three read-only programs per writing one. So about
three quarters of the GPU went to seats that were not building.

`director.txt` now says to wait for the team's work to finish before assigning new work (Nick's
line).

### 2026-11-19: `dragon-rpg` started, left to run overnight

Run `bd554b5a2ff7`, ask: "A top down heros journey rpg with multiple arcs where the player has to
save his town from a dragon." Started 01:31 with the four question blind test, the spawn-workers
line in `studio.txt` and the wait line in `director.txt`. The studio named it Ashvale Ascending.

At 0.59 h: 11 tickets, 4 accepted (3 creative, 1 ux), engineering holding 6 with one in hand and 5
held behind it; 1,800 lines of code, 18 art files, 2 blind tests. Leads slept while waiting
(creative 3, ux 3 times) and the director once. No worker hired: engineering quoted the line at
turn 9 and ux planned "via workers" at turn 7, and each then did its ticket itself.

For the morning:

- Workers. The line is policy in the system prompt and the ticket message that starts the work
  says nothing of workers. A candidate is to say it in the ticket event. Nick: workers are nice
  for the contexts they save, not needed.
- Whether the director waits or fills the time with its own checks: count its replies without a
  tool call and its `play` programs.
- T7's done line is again "a play() script proves, with numbers printed".
- `unparseable tool args: 'done'` is logged when a seat replies `done`; harmless.

### 2026-11-19: `dragon-rpg` paused at 9.6 h; `dragon-rpg-ds`, the same ask on DeepSeek V4.1 Flash

`dragon-rpg` (local Flash-Next, run `bd554b5a2ff7`) was paused by Nick at 9.6 h and is resumable:
41 tickets with 17 accepted, 6,600 lines, 117 art files, M1 closed at 6 h, 4 workers hired, the
director slept 11 times. Nick: the current build is not playable. Creative's 756 turns were
assigned work, 44% of them read-only programs, and the story text stood at 1,121 words. Its token
use priced at DeepSeek's peak rates would be about $19 (46.6M missed input, 253.1M cached, 2.8M
output; 84% cache hits).

Harness: a label's `config.json` may name the llm entry, its `n_ctx` and a `usd_cap`; spend is
counted per call from the entry's prices in settings (DeepSeek's peak rates) and the run ends at
the cap.

`dragon-rpg-ds` (run `5a784dae71e9`): entry `deepseek-4.1`, `n_ctx` 1,000,000, same ask, started
12:53. Stopped by the cap at $3.00 and 1.49 h (1,060 turns, 28 tickets, M1 closed at about 1 h; copy
kept at `~/output/studio/dragon-rpg-ds-usd3`), resumed 20 seconds later with the cap at $6 and the
cache intact, and the director called `end_run` at 2.29 h and $4.88: 1,570 turns, 41 tickets, 1
worker, 5,161 lines, 71 art files with 52 wired in, 29 blind tests. Its summary claims a town,
three regions, a dragon in three phases, two endings, with one region cut and the hub shop unbuilt.
No trim happened; cache hits ran at 99%, and the largest context was engineering's at about 460K.
At $3 the game drew nothing generated: the director's plan held art back as placeholder shapes
until a late milestone. Nick on the build at about $2.50: "plays better than the local one by far".

### 2026-11-19: `dragon-rpg-ds` art repaired by hand, and why the run ended at 2.3 h

Nick, on playing it: "The biggest issue with this is tiles look like absolute butt" and "The art
style clash is pretty noticeable". No game code was changed; only files in `assets/` were replaced.

- Tiles (11): the creative's tile prompts carried the sprite style line and "no leaves, no stones"
  in the positive prompt, and DreamShaperXL drew leaves and outlined blobs; quilting then chopped
  them. Re-rendered on the same graph with the material clause only and the negations in the
  negative prompt, then packed by hand for what `art.js` does to a tile (centre third to 32 px,
  flipped at random). Five materials reworded. Scripts and sheets in `dragon-rpg-ds/tiles/`.
- Sprites (37 files): all padded to the box the game draws them in, because the game stretches every
  image to a fixed width and height. Nine re-rendered on the same Qwen graph with one framing line
  and a tall canvas for tall props; three prompts reworded (a fisher that came out a fish-man, coins
  that came out a book, then barrels).
- What images cannot fix: houses are code-drawn rectangles, several blocks are placeholders that
  never had art asked for, and the poker pickup points at the anvil image.
- Did anyone look: art was wired about 11 minutes before the end. T36 was accepted on
  `art()` = 52/52 loaded, which counts images that were asked for, not things drawn without one. The
  director's last blind test saw "dark rectangles (houses) that look like holes" and it wrote
  "Given time, I'll accept".
- Why it ended: the director decided its context, not the clock, was the deadline. Turn 379: "Time
  2.0h of 48 ... tokens/context are my constraint. I'll aim to finish within ~15-20 more turns."
  From turn 374 every turn plans the wrap-up. Nothing in the harness told it so. The nearest prompt
  wording is `acting.txt`, "As we are token limited ... If something is unimportant for your current
  task, leave it undone.", with the two compaction lines beside it.
- Verdict: the game is good and the ending is a prompt failure, not an idea failure. Nick replaced
  the `acting.txt` paragraph with "Tokens are expensive, so try to limit yourself to what you
  explicitly need." Untested until the next run.

The unattended version of the art repair is its own lab, `labs/art-service`.

### 2026-11-20: where the $4.88 went, and the harness changes for the next run

Split from `dragon-rpg-ds/turns/` at peak prices. 1,720 turns, 230K tokens of context a turn on
average, 622K at engineering's peak, never compacted.

| Bucket | Tokens | Cost |
|---|---|---|
| Cached context re-read | 393M | $2.36 |
| Output | 1.24M | $1.49 |
| Uncached input | 3.16M | $0.95 |

- 385 turns ($1.01) were a single `git`, `accept`, `deliver`, `create_ticket` or `send_message`,
  each its own reply because those were tools of their own and a reply is one tool call.
- 165 turns ($0.33) were a seat replying with no call so that it would be left alone.
- 2.57M of the 3.16M uncached tokens ($0.77) were old context read again. All 72 such turns come
  directly after a turn that added a picture, none after an idle gap: only the last two pictures
  were sent, so each new one changed an old message and broke the cache from there.
- Engineering spent $1.90 doing its tickets itself in one context. The whole run started one worker.

Nick: "why aren't these python tools to begin with? The *whole* point of switching to python tools
in the first place was that it allows for batching", and on workers, "instead of telling the lead to
spawn a worker, why don't we spawn it, and automatically send a message to the lead". Changed, for
the next run:

- `send_message`, `tickets`, `git`, `create_ticket`, `accept`, `reject`, `propose` and `deliver` are
  functions inside the program, so one reply can make many. Only the calls that show a picture or
  stop the seat are tools of their own. The product runner now exposes any function its caller adds
  (`src/maestro/codegen/pyexec`, with a test).
- `wait()` in a program ends the seat's turns without a reply spent on saying so.
- A ticket given to a lead is picked up by a worker at once, one per lead at a time. The worker
  writes to the lead, "Hey, I picked up ticket {id} ({title}), what do I need to know for it?", and
  starts on the answer: a message, the lead's reply in words, or nothing if the lead stops without
  one. A ticket the director sends back gets a fresh worker that is told why. `start_worker` is gone.
- A picture is sent for three turns after it is taken and then dropped, so what is re-read is three
  turns and not everything since the picture before.

New wording, all drafts of mine for Nick: `prompts/system/calls_*.txt`, `events/worker_asks.txt`
(his sentence), `lead_silent.txt`, `sent_back.txt`, `waiting.txt`, `task/opening_worker.txt`,
`events/recall_worker.txt`, and two sentences of `system/studio.txt`. The harness as it ran
`dragon-rpg-ds` is kept in `harness-2026-11-19.tgz`; the paused `dragon-rpg` cannot be resumed on
the new one. Nothing here is measured yet.

### 2026-11-20: python is the only tool

Nick, of the calls still left as tools of their own: "Why are screenshot, view image, the tests,
meeting etc their own tools? What difference does returning an image make?" None that holds. Every
call is now a function in the program and `tools.json` holds python alone. A picture a call took is
shown when the program ends, so one program can take several. `blind_test` and `look_test` are asked
when the program ends, outside the lock, because their answer is a model call that would eat the
program's 120 seconds. `meeting` returns at once and the answers arrive as a message. Each call's
description is its own file, `prompts/calls/<call>.txt` (the wording of the old schemas, with a line
on when the picture or answer arrives; drafts where changed).

Pictures in `dragon-rpg-ds`, asked before deciding whether to keep them all in context: 129 shown
(ux 46, creative 31, ux's worker 24, engineering 16, director 12). One file was viewed twice (the
hero, 10 turns apart) and one screenshot was taken twice with the same js. Dropping pictures did not
make anyone look again.

### 2026-11-20: `card-world` started on the reworked harness; a lead starved of turns, fixed at 1.0 h

Ask: "An open world game where you fight enemies through card games for ante. You can edit your
deck, upgrade cards, buy and sell cards to shops, and there is a loose story about stopping an evil
person from taking over the world." DeepSeek V4.1 Flash, `usd_cap` 6 (peak; $3 off-peak), a copy of
the game taken as the meter passes $3. Run 8b18f5182536.

- First ten minutes against `dragon-rpg-ds`: $0.54 against $0.42, 208 turns against 227, 87 worker
  turns against 16, 7 no-call replies against 17. The director made nine tickets in two programs.
- At $2.28: 39 minutes against 79; 11,344 lines of code against 11,031; 9,937 lines of design
  against 3,484; 8 tickets accepted against 17. The dragon run had milestone one playable by then;
  here the duel engine is in and the duel screen and world are not yet delivered, while creative and
  ux have already written milestones two and three.
- Harness bug, mine: a lead with a live worker was still stopped after five turns, a rule from when
  a lead chose to start a worker. With a worker on every ticket the lead is always busy, so it got
  five turns per message and no reminder. Engineering sat 16 minutes with T7 reported and
  undelivered, then held T7 and T8 while T9's worker ran. Removed the five-turn stop; a lead is now
  reminded of a ticket whose worker has reported even while another worker runs. Paused at 18:05,
  resumed in under a minute; the reminder woke engineering at once.
- My watcher was silent for an hour through two faults of its own (a buffered `cut`, then `grep`
  treating the log as binary). The guard was unaffected.

### 2026-11-20: `card-world` stopped by its cap at $6.03, 1.99 h

Ended by budget, not by the director, partway into milestone two. 2,576 turns, 40 tickets (29
accepted), 25 workers. The final build boots with no console errors into a walkable town (Low Ferry)
with named duelists; kept at `~/output/studio/card-world`, the $3 copy at
`~/output/studio/card-world-usd3` (10 accepted, 1.12 h). Game code 12,231 lines, design 14,975
lines, art three style tests and nothing wired. Nick, on the $3 copy: "this is like... the closest
I've gotten to a real version of this game. It's not finished at $3, but it is *mostly* functional."

| | `dragon-rpg-ds` | `card-world` |
|---|---|---|
| Spend, hours | $4.88, 2.29 | $6.03, 1.99 |
| Turns (worker turns) | 1,720 (150) | 2,576 (1,551) |
| Cached re-read | $2.36 | $2.12 |
| New input | $0.95 | $0.82 |
| Output | $1.49 | $3.00 |
| Average context, largest | 230K, 622K | 138K, 439K |
| Replies with no call | 165 | 22 |
| Old context read again | 2.57M | 0.62M |
| Spent by workers | $0.36 | $3.40 |

- What moved as intended: a turn costs $0.0023 against $0.0028; no-call replies and cache breaks are
  nearly gone; workers did the work.
- What did not: the run was not cheaper. Output doubled, because 25 workers each wrote and checked
  their own ticket and three ran at once. Lead contexts still grew to 330K to 439K, since a lead
  reads every report and verifies; engineering workers reached 230K to 277K on the big tickets and
  one used all 150 turns.
- Code grew from 11,344 lines at $2.28 to 12,231 at $6. The second half went to milestone one's
  fixes, probes and verification (T14 to T29) and to milestone two's design, not to new game.
- The early-quit wording is still untested: the cap came before the director would have had the
  chance.
- Verdict: the harness works; cheaper is not shown. One run, a different ask, so the two games are
  not the same amount of work.

### 2026-11-20: `card-world-m1`, the same ask with every milestone a finished game

`card-world` at $6 and at $3 play the same: milestone one. Split by ticket, milestone one cost
$4.30, and $1.63 went to milestone two and three design that nothing was built from. Art was
milestone four of five, because the plan was paced to the 48 hours the prompts name ("M1 by ~10h ...
M4 by ~42h", "Placeholder art is fine in M1; art pass is M4"). At the pace it kept, the whole plan
is about $21. Nick: "It is a very reasonable V1, and while I'd be annoyed at getting this out
because it's not a finished game (art is just completely missing), it's overall actually just pretty
good." He did not want a dollar budget in the prompt: "I am concerned that the dollar budget coming
up sooner will cause suicide again".

Changed, wording a draft of mine that Nick agreed to try:

- Director, added: "Every milestone ends as a finished game, not a stage of one: everything on
  screen has its art, its sound and its words. A milestone that plays but looks unfinished is not
  done. Make the first milestone the smallest game that is whole, and grow it from there." and "Only
  ticket work for the milestone being built. Design for a later milestone waits until that milestone
  starts."
- Engineering lead: "The game is built in plain shapes first ..." became "Art is asked for as soon
  as a thing is designed, and is wired in as it lands. A plain shape is a stand-in while the art
  renders, never something a ticket is delivered with."

Expected: milestone one arrives with its art on screen, for about what it cost before. Measured:
spend and hours when the director opens milestone two (its second meeting, or a ticket for it),
where the run is stopped and the game kept; art files wired; Nick's read. A failure of the idea is a
first milestone as large as before with art still unasked for, or one that costs far more because
it waits on renders. Cap $6 as a backstop.

### 2026-11-20: `card-world-m1` killed by Nick at $0.22, 8 minutes: the plan moved, the result is not measured

Run dd250e424bee, stopped by hand with three tickets in progress and nothing accepted. Nick's
question was only "did this move art into the plan earlier?"

- It did. `plan.md` opens by quoting the new line, and milestone one lists "M1 art set; M1 sound
  set; copy deck" where `card-world` had "Placeholder shapes and system fonts are acceptable here".
  Its done line reads "with no console errors and art, sound and words everywhere", and `done.md`
  adds "no placeholder art remains" and "A functional, whole, small game beats an unfinished large
  one."
- Three milestones instead of five; the separate look milestone is gone. Milestone one is one
  hamlet, three duelists, a boss, shop, inn deck editor and a chapter-end card.
- The first ticket is the milestone's art manifest, "Art generation is the next ticket".
- Not shown: no image was asked for before the stop, so whether the art is wired, how it looks and
  what the milestone costs are all unknown.

Verdict: the wording changes the plan. Works as far as it was run; the milestone itself is untested.

### 2026-11-20: what the $6 bought by kind of turn, the design folder, and ux mocks

`card-world` by what each turn's program did (rough, by the functions it called): only read files
998 turns $1.75; other programs 590 turns $1.39; played or looked 460 turns $1.02; wrote design 247
turns $0.89; wrote game code 255 turns $0.77. Half the output, 1.24M of 2.5M tokens, was reasoning.
By discipline: engineering $2.97, ux $1.43, creative $1.15, director $0.38.

The design folder at the end: 91 files, 152,517 words (ux 78,758 in 31 files, creative 48,485,
engineering 15,304, director 9,959). It holds screen specs with a coordinate for every icon, every
UI string in a keyed table, 6,794 words of accessibility rules and 2,389 of touch for a game drawn
in rectangles, card data as JSON inside markdown, and checklists that quote the other files. At
least 54,000 words describe things not in the game. Nick: "we should probably give UX instructions
to make simple images ... that represent the UX for every page. No need to define everything when
we have an image".

PIL is in the venv but a seat's program cannot import it (the import check refuses it, and it fails
under the confinement when forced), so the mock is a web page instead, which Nick preferred:

- `mock(path)`, for the ux lead and its workers, renders an .html page in design/ at the size game
  screenshots are taken at, saves the picture beside it as a .png and shows it (`mock.py`).
- `view_image` is now everyone's, so an engineering worker can look at a mock's picture.
- Draft wording, mine, for Nick: a paragraph in `system/lead_ux.txt` and its first owned line,
  `guides/screens.md` rewritten, one sentence in `system/worker.txt`, `calls/mock.txt` and three
  `events/mock_*.txt`.

Expected: ux's per-screen prose (about 79,000 words here) becomes a page and a picture per screen,
and engineering reads a picture instead of coordinates. Not run yet.

### 2026-11-20: `potion-shop-2`, a new ask with mocks and art-in-every-milestone: capped at $3.01, 1.04 h

Ask: "A game where you run a potion shop. You gather ingredients in the forest, brew potions, and
sell them to customers with weird requests. You can upgrade the shop and learn new recipes."
DeepSeek V4.1 Flash, `usd_cap` 3. Run 1703184c30e0, kept at `~/output/studio/potion-shop-2`.

A first attempt, `potion-shop`, was stopped at $0.19 and restarted clean on Nick's word after two
harness faults of mine. A ticket refused for a missing `done` did not say which argument was missing,
and the director made ten test tickets to find out; the refusal now names it. A queued ticket
withdrawn while its lead's worker was leaving still got a worker, and two such workers blocked the
real tickets; a worker never starts on a closed ticket now and the queue is drained every tick.

Result: 1,261 turns, 30 tickets (15 accepted, 12 withdrawn and re-made by the director as it
re-planned), 13 workers. Game code 5,201 lines. Design 65 files, 55,044 words (ux 26,236, creative
15,870), with 16 mock pages, all drawn by the ux lead in the first 12 minutes. Art: 39 images asked
for in milestone one, 24 files on disk, none reported missing by the game. The build boots with no
console errors to a painted title ("Moonwort Apothecary") and a painted shop room with cauldron,
ledger, board, counter and shelf, a day clock, rent and hints (`potion-shop-2/shop-at-usd3.png`).
Counter and cauldron tickets were accepted; the forage scene was in progress and evening and
upgrades were not started when the cap came. I have not played a brew or a sale.

Against `card-world` cut at the same spend ($2.94): turns 1,261 against 1,172; output $1.51 against
$1.77; cached re-read $0.96 against $0.76; average context 128K against 108K. The money moved the
same way; what it bought did not. `card-world` at $6 had three style tests and rectangles.

- Art in every milestone: works. Art was the first ticket and was on screen at $3.
- Mocks: taken up at once and in place of per-screen prose. ux wrote 26K words here; in `card-world`
  it wrote 79K by $6 (not measured at $3, so the size of the drop is not known).
- Cost: not lower. One worker per lead leaves engineering the bottleneck: five of its tickets were
  still open at $2.07.
- The director re-planned a lot (12 withdrawals), mostly sound: it dropped mock tickets ux had
  already done, split a large ticket, and caught its own duplicates.

Verdict: works, on looks and on having a first milestone that is a game. Cheaper is still not shown.

### 2026-11-20: `potion-shop-2` at $3 cannot be started by a person; Nick's notes

Nick clicked "New game" in Firefox and in Chromium: music started and the title stayed, nothing in
the console. My checks had said it worked. They were scripted clicks in a headless browser, and I
had sent their pictures as what the game does.

- Cause: `js/ui.js` `updateChrome` empties and rebuilds the title's DOM every frame, so the button
  pressed is gone by the release and `click` never fires. Measured: the button element is replaced
  in 30 of 30 frames; a press held 120 ms leaves `scene` at `title`; an instant scripted click
  reaches the shop. The sound library unlocks on the press alone, hence the music.
- Nobody in the studio can find it. Workers' checks, the director's checks and the blind and look
  tests all use scripted input or call `window.__game` directly. The run accepted 15 tickets on a
  game a person cannot start.
- A copy with the four `click` listeners moved to `pointerdown` is at
  `~/output/studio/potion-shop-2-usd3-clickfix` (port 8772); the $3 build itself is untouched at
  `~/output/studio/potion-shop-2-usd3`.

Nick, playing the patched copy: "it's definitely broken. It's not completely fucked, but it's
definitely not working properly." His notes at $3: everything rebuilding every frame causes sound
glitches; and with a panel open he can click through it to what is behind.

The run was resumed to a $6 cap at 22:12 (the provider cache had survived the 12-minute stop: no
uncached tokens on any seat's first turn). To check at $6: whether a held press starts the game,
the sound glitches, and click-through.

Open, Nick's call: make the harness's own click a held press, so a button rebuilt every frame fails
the studio's checks the way it fails a person.

### 2026-11-20: `potion-shop-2` capped at $6.03, 2.04 h: more game, the same dead button

Resumed at 22:12 with the cap raised to 6 on Nick's word, ended by budget at 23:02. 56 tickets (37
accepted, 12 withdrawn), 27 workers. Game code 7,439 lines (5,201 at $3), design 80,924 words
(55,044), 37 art files (24), 25 mock pages (16).

- Milestone one closed at about $4.30 and 1.5 h, with its art. `card-world`'s milestone one cost the
  same $4.30 with none.
- No designing ahead held: milestone two was ticketed only after milestone one closed. Twelve of its
  tickets were accepted by the cap: alchemy, the Deep Ferns area with its art and placement, the
  writing, ux mocks, save format, zones, a wait action and fixes. Methods, compounds, orders,
  upgrades and chapter flow were not started.
- The button is still dead to a person at $6: replaced in 30 of 30 frames, a held press leaves the
  title up. The studio closed milestone one and polished for $1.50 without finding it. A copy with
  every `click` listener in `js/ui.js` on `pointerdown` is `~/output/studio/potion-shop-2-usd6-clickfix`
  (port 8773); a held press reaches the shop there.
- ux went back to prose once the mocks were done: a 377-line polish spec that engineering was told
  to "implement literally".

Verdict: the three prompt changes and mocks hold over a longer run. What is missing is a check that
plays the way a person does.

### 2026-11-20: a real press for checks, and where milestone one's $4.32 went

Nick, on the dead button: yes to making the studio's clicks real, and "the cost is basically *the*
most important thing. I cannot sell this at $6, so it will *always* cut off in prod at $3."

Changed in the product's play tool (`src/maestro/codegen/play.py`, with a test), so the studio and
the one-shot builder both get it:

- `await __click(x, y)` presses and releases the real mouse, held 120 ms, beside `__press`.
- While a play script runs, the page is watched for controls (buttons, links, inputs) that are
  removed and put back with the same words in three or more frames. They are named in the result's
  `errors`, with why a person cannot click them. Draft wording, mine. On the real `potion-shop-2`
  build any script lasting a second reports "New game"; `card-world` and `dragon-rpg-ds`, drawn on a
  canvas, report nothing; it adds no time.
- One sentence in `prompts/system/acting.txt` on `__click`, a draft.

`potion-shop-2` up to the close of milestone one, 1,819 turns, $4.32:

| By what the turn did | Turns | Cost |
|---|---|---|
| Wrote files | 491 | $1.88 |
| Only read | 627 | $0.95 |
| Played or looked | 377 | $0.85 |
| Only messages and tickets | 209 | $0.45 |
| Only git | 76 | $0.13 |

Cached re-read $1.52, new input $0.76, output $2.04, of which reasoning $1.01. The three leads and
the director cost $2.60 and the workers $1.72: engineering lead $0.99 with a context of 455K, ux
$0.63, creative $0.55, director $0.43. Workers on fix, polish and verify tickets cost $0.56.

The target this sets: a first milestone, whole and with its art, inside $3, which is 30% under what
it cost here.

### 2026-11-21: three changes aimed at a first milestone inside $3

The 123 git-only turns of `potion-shop-2` were mostly looking, not saving: `log` 81, `status` 69,
`show` 50, `diff` 35, against `commit` 29 and `add` 24, and 107 of the 123 were workers finding out
where things stood. Nick agreed to build the first three rows of the cost table.

- A worker's ticket now carries a map: every file with its size (pictures counted by folder, seeded
  libraries left out), the last eight commits and what is uncommitted. `events/worker_map.txt`.
- A worker's report goes straight to the director as the ticket's delivery. The lead is told and
  does not check it. The worker writes its check as a play script in `design/<lead>/checks/` and
  names it; the director runs that. A worker that runs out of turns still leaves its ticket with
  the lead.
- The harness commits when a ticket is delivered or accepted, as whoever did it. Seats are told
  git is for looking back and undoing.

Draft wording, mine, for Nick: `system/worker.txt` (two sentences), `system/studio.txt` (two),
`system/director.txt` (one), `events/ticket_ready_worker.txt`, `events/worker_report.txt`,
`events/worker_map.txt`, `task/opening_worker.txt`.

Expected, from the `potion-shop-2` split: read-only turns $0.95 roughly halved, lead cost ($2.17
for three leads) down by about $0.50, git-only turns $0.13 mostly gone; a first milestone near
$3.20 where it was $4.32. An idea failure is a milestone that costs the same because the director
now does the checking the leads did, or tickets accepted on a worker's word that do not work. Not
run yet.

### 2026-11-21: `potion-shop-3`, the same ask on the three cost changes: capped at $3.01, 1.17 h

Run b87f2d344b19, kept at `~/output/studio/potion-shop-3` (port 8774). 1,055 turns, 10 tickets in
three waves (8 accepted, 2 in progress), 10 workers. The first milestone did not close inside $3:
the whole loop was delivered and accepted (shell, alchemy engine, forage, cauldron minigame, potions,
shop, customers) and a fix pass and a copy pass were open at the cap. Game code 6,730 lines, design
64,202 words, 29 art files, 7 mocks, 9 check scripts written by workers.

Against `potion-shop-2` cut at the same $3.01:

| | `potion-shop-2` | `potion-shop-3` |
|---|---|---|
| Turns | 1,273 | 1,055 |
| Leads and director | $1.78 | $0.71 |
| Workers | $1.22 | $2.30 |
| Only read | 413 turns, $0.66 | 417 turns, $0.95 |
| Played or looked | $0.60 | $0.38 |
| Only git | 46 turns, $0.10 | 15 turns, $0.03 |
| Reasoning | $0.76 | $0.95 |
| Game code | 5,201 lines | 6,730 lines |
| Loop at $3 | forage in progress, evening not started | whole loop accepted, fix pass open |

- Leads stopped re-checking: their cost fell by $1.07 and their contexts stayed under 170K (338K
  before). The money went to the workers, who now carry bigger tickets and reached 314K.
- The file map did not cut reading. Read-only turns are the same count and cost more, because the
  workers reading are larger. Git-only turns fell from 46 to 15.
- No ticket was rejected. The director accepted every delivery on the worker's check.
- A held press on "Open the shop" starts the game and lands in a painted forest with ingredients, a
  daylight bar and a bag (`potion-shop-3/usd3-after-press.png`). This game draws its buttons on the
  canvas, so the rebuilt-control check had nothing to report. I have not brewed or sold.

Verdict: more game for the same $3, by moving spend from leads to workers; a closed first milestone
inside $3 is not reached. The expected $0.45 from the file map was wrong. Idea failure for the map
as a cost cut; the other two work.

### 2026-11-21: the game's text was typed three times; creative and ux may now write data

In `potion-shop-3` ticket T9 had a ux worker "lock the copy": one table of every string the game
shows. Nothing was copied by a command. The worker typed each string as a line of a program, in
several programs of 12,000 to 17,000 characters with much the same entries in three of them, and
retyped creative's prose that the ticket said to quote. It used all 150 turns and 197K output
tokens, $0.47 of the $3. The words then stood in `design/creative/writing/m1.md` (29 KB),
`design/ux/copy-lock.md` (40 KB) and `src/data/*.js`, with engineering told to build "from this
file and nothing else".

Nick: "in general, I support them being able to touch data, but not code". Changed:

- `data/<seat>/` is owned like `design/<seat>/`, so creative and ux can write there.
- A file in `data/` must end in `.json`; anything else is refused.
- Draft wording, mine: a paragraph in `system/studio.txt` (what the game reads is written once, as
  JSON in the decider's data folder; no documents describing it, no copies), the ownership lines
  beside it, one line in `system/lead_engineering.txt` (load from `data/`, keep no copy in code),
  `events/data_is_json.txt`.

Expected: the copy document and its retyping disappear, and engineering stops transcribing. Not run.
A known hole, unchanged: ownership is checked on `write_file` and `edit_file` only, and a program
can still write any file in the game folder with Python's own file calls.

### 2026-11-21: `data/` is one shared folder, not one per seat

Nick: "Should we limit data to be by seat? Can UX and creative not want to share some of it?" They
do: a customer has creative's name and request and ux's label, and the strings file is both leads'
words side by side. Per-seat folders would have split each kind of thing in two or had one seat
copy the other. Changed before any run used the per-seat layout: `data/` is writable by creative,
ux and engineering, JSON only, closed to the director; who decides a value is a line in
`system/studio.txt` (a draft), not something the harness enforces. `events/data_is_leads.txt` is the
director's refusal.

### 2026-11-21: `potion-shop-3` resumed to finish milestone one: not closed at the $4.52 backstop

Resumed at 01:25 on Nick's word with a $4.50 backstop and a watcher to stop it when milestone two
opened. It ran to the backstop at 1.92 h with milestone one still open: 16 tickets, 14 accepted, a
second fix pass and a last strings ticket in progress. The $3 build is kept at
`~/output/studio/potion-shop-3-usd3`, the final at `~/output/studio/potion-shop-3`.

`potion-shop-2` closed its first milestone at $4.32. So the three cost changes bought more game at
$3 and no cheaper milestone. Everything after $3 here was polish and text: the copy lock ($0.47),
two fix passes, a strings ticket.

Verdict on cost: not met. The first milestone the director plans is about $4.50 of work on either
harness; what the changes moved is how much of it is playable at $3.

### 2026-11-21: thinking is a quarter of the spend; `potion-shop-4` planned at low effort

Thinking tokens, from the usage lines in `turns/`: `card-world` $1.49 of $6.03, `potion-shop-2`
$1.28 of $6.03, `potion-shop-3` $1.33 of $4.52 (56% of its output tokens), `dragon-rpg-ds` $0.54
of $4.88 (36% of output, on the old harness). $4.26 of the $16.98 spent since 2026-11-20 17:00.

DeepSeek's chat API takes `reasoning_effort` of `none`, `low`, `high` or `max`, default `high`
(`medium` and `xhigh` are read as `high`, `minimal` as `low`). Every studio run so far ran at
`high`.

A label's `config.json` may now name `reasoning`, passed on every call of the run.

**Found on the way.** The API worker drops any effort its `api.effort` map does not name, and the
local map named only `xhigh`. So `low` would have been dropped and the run would have thought at
`high` unnoticed. The same holds for the build's own `low` calls (play gate, error gate) on
DeepSeek wherever the map is the same. Local `settings.json` now maps `high`, `low` and `none`;
the worker reads it at start, so it must be restarted first.

**Hypothesis (Claude's draft).** At `low`, on the same ask and harness as `potion-shop-3`,
thinking falls well under its $0.95 at the $3 mark, and the run gets further into milestone one
by $3 than `potion-shop-3` did. It fails if the saved thinking is spent on more turns (wrong
edits, repeated fixes), or if the game at $3 is worse to play.

**Measured.** Thinking dollars and share of output at $3; turns and dollars per ticket against
`potion-shop-3`; tickets accepted and rejected; Nick's read of the build at $3.

### 2026-11-21: `potion-shop-4` at low thinking: capped at $3.03, 1.58 h, then resumed to $6

Started 15:09 after the API worker was restarted on the new effort map (seven workers were
running, six of them orphans from 16 and 17 November; all killed, one restarted).

**At $3.03.** 17 tickets: 14 accepted, 1 withdrawn, 2 in work (C6 the forest ground's repeating
pattern, U5 the request board's wording). Accepted: the whole loop (forest, trait engine and
brewing, counter and serving, evening, sleep, day two, save), all ux mocks, and E6 "art, audio
and animation wiring: no stand-ins left". 58 art files. Milestone one not yet called closed.
`potion-shop-3` had milestone one open at $4.52.

**Thinking.** $0.71 of $3.03, 23% of spend, 46% of output tokens; `potion-shop-3` was 29% and
56%. Thinking tokens per turn about 430 against 674. Low cut thinking by about a third per turn,
not to near nothing.

**Where the $3 went.** Uncached input $0.77, cached $0.75, output $1.54. Leads and director
$1.21, workers $1.84. Engineering $1.47, ux $0.94, creative $0.49, director $0.15. Dearest
tickets: E6 art wiring $0.50, U4 mocks $0.23, E3 brewing $0.18, U3 mocks $0.18.

**The build at $3**, pressed with held presses in headless Chromium: title with art, letter,
forest with a walking sprite, daylight bar and basket; no page errors. Kept at
`~/output/studio/potion-shop-4-usd3`, pictures `usd3-title.png` and `usd3-press3.png`. Nick has
not played it yet.

**Not shown.** That low thinking is why it got further: one run each, and the director cut
different tickets this time (no reconcile or copy-lock tickets for ux).

Resumed at 16:44 with the cap at $6 on Nick's word, three seconds after the stop.

### 2026-11-21: `potion-shop-4` at $6.01, 3.24 h: the second $3 went on the forest floor

Stopped by the cap at $6.01. 34 tickets: 31 accepted, 1 withdrawn, 1 in work, 1 held. Milestone
one still not accepted: the held ticket is "E18 - the last four screen defects before M1 is
accepted".

**What $3 to $6 bought.** 17 tickets, 12 of them the look of one screen's ground: C6 break the
scallop lattice, E8 bake the second pass, C9 stop tiling, E11 bake once, C10 second look, E13
rebake, C11 a path route as data, E16 draw the track, C12 warm the teal ("LAST ground pass"), E17
apply C12, plus C7 the depleted node and E9/E12 HUD chrome. The rest: a standing customer at the
counter (C8, E10) and counter defects (E14, E15). No new mechanic, recipe, customer or screen.
Art files 58 to 76. Picture `usd6-forest.png` against `usd3-press3.png`: the paths curve and the
hedges have edges; the game is the same game.

**Thinking over the whole run.** $1.51 of $6.01, 25% of spend, 53% of output tokens. From $3 to
$6 it was $0.80 of $2.98. The share rose back to where high-effort runs sit (`potion-shop-3`
56% of output) once the work became look-and-fix passes.

**Split at $6.** Uncached $1.31, cached $1.82, output $2.86. Engineering $3.24, creative $1.32,
ux $1.15, director $0.28. Workers $3.62, leads and director $2.38.

**Read (Claude's).** The first $3 is the best $3 the studio has spent: the whole loop with art.
The second $3 repeats the `cats` verdict: with the loop built and the milestone not closed, the
director buys polish of what it can see, one creative ticket and one engineering ticket per pass.
Low thinking did not hurt the first $3 on anything measured here; its saving held only while
workers were building.

### 2026-11-22: a milestone can be closed, and closing it starts every seat fresh; `potion-shop-5` planned

Nick, on `potion-shop-4`: milestone one's size was right, the failure was that the director never
said it was complete. He also asked how big contexts were at a milestone close: on the two runs
that closed one (`potion-shop-2` at $4.32, `card-world` at its milestone-two meeting) the director
held about 230K tokens, creative 270-290K, ux 290-316K, engineering 416-434K; workers stay near
120K. A cached read of 200K is $0.0012 a call. Lead and director cached reads above a 60K fresh
context cost $0.19 of `potion-shop-4`'s first $3 and $0.70 by $6, $1.26 of `potion-shop-2`'s $6.

**Built.**
- `close_milestone(note)`, a director call. Refused while any ticket is open.
- When the director accepts or withdraws the last open ticket, the answer carries
  `events/milestone_question.txt`: close, or name the done.md line that is not true.
- On close each lead is told to write its notes (`events/milestone_closed.txt`) and takes its
  turn; then all four seats start fresh. The new opening (`task/opening_fresh.txt`) holds the
  ask, the director's note, the seat's own notes.md and the project map.
- `book.json` gains `closed` (one row a milestone), `closing` and `fresh`.
- Test: a closed milestone gives every seat a notes turn and a fresh context holding its notes.

**Wording changed (Claude's drafts, read by Nick on his phone, his "go").**
- `system/director.txt`: "A milestone that plays but looks unfinished is not done." becomes "A
  milestone that plays with stand-in art, missing sound or missing words is not done."
- `system/director.txt`, new: "A milestone is finished when every line of done.md that belongs to
  it is true. When it is, close it with close_milestone and start the next one. Something you see
  that could look better, but that does not stop a player playing or reading, goes on a polish
  list in your notes. The polish list is worked after the last milestone's content is in, not
  before."
- `system/studio.txt`, new: "When a milestone is finished, everyone starts the next one fresh.
  What you have read and said so far is set aside, and you begin again from the project's files,
  the project map and the notes you keep. Nothing in the project is lost, so keep what you will
  need in your notes file."
- New files, not yet read by Nick word for word: `calls/close_milestone.txt`,
  `events/milestone_closing.txt`, `events/milestone_open.txt`, `events/milestone_next.txt`,
  `task/opening_fresh.txt`.
- Left out on purpose: refusing tickets that name no done.md line. Added only if the director
  still loops.

**Hypothesis (Claude's draft).** On the same ask at low thinking, the director closes milestone
one near $3 and milestone two's work starts on fresh contexts. It fails if the director still
buys repaint tickets after the question, if it closes with stand-ins on screen, or if talk of
starting fresh makes it wrap up or hurry the way the token line did.

**Measured.** Dollars when milestone two's meeting is called; tickets between the last content
ticket and the close; each seat's context before and after the close; what the fresh seats
re-read; the build at $3 and at $6.

### 2026-11-22: `potion-shop-5`: milestone one closed at $5.75, every seat restarted, cap at $6.02 (3.05 h)

Run 540bf6b0a297, same ask, low thinking, kept at `~/output/studio/potion-shop-5` (port 8787);
copy at $3.09 in `potion-shop-5-usd3` (the snapshot script copied from a folder that exists only
after a run ends; redone by hand a minute late). 29 tickets, 28 workers.

**The close.** The director called `close_milestone` at 2.75 h and $5.75, with a note listing the
done.md lines it holds true. The question fired three times:
- at $3.55, 13 tickets in. It walked its done lines, wrote "Then close M1", and first opened a
  creative verdict ticket and a ux audit ticket.
- at about $5.2, after the audit's blockers were fixed (three sell and forage fixes, four missing
  potion sprites, duplicated labels, four missing sounds, stale check assertions, a verdict
  re-run). It opened two more.
- at $5.75, closed.
So $2.20 went between "every content ticket accepted" and the close, on verdicts, audits and the
defects they found. The forest-ground repaint ticket (E13) was withdrawn, not worked: the
polish-list rule held. The director told creative "Blocking items become tickets; everything else
goes to my polish list."

**The reset.** Contexts at the close: director 193K, creative 305K, engineering 432K, ux 307K.
After: 9-18K, growing to 25-37K over the next 12-14 turns. Those turns cost $0.012 to $0.046 a
seat. The fresh director called the milestone-two meeting and three milestone-two tickets were
in work at the cap. No seat hurried or wrapped up because of the fresh-start wording.

**Two harness faults, mine.**
- The close took 14 minutes and $0.16. `close_milestone` waits for every seat to rest, and
  nothing stops them working meanwhile: the director held the milestone-two meeting and the leads
  took 67 turns of milestone-two work on their old 300-430K contexts. A lead should restart
  right after its notes turn, and a meeting should be refused while closing.
- The question arrives a step late when the director accepts the last ticket and creates new
  ones in the same program.

**Spend.** Uncached $1.31, cached $1.87, output $2.80; thinking $1.28 (21%). Engineering $2.81,
creative $1.61, ux $1.26, director $0.29. Workers $3.57, leads and director $2.40.

**The game.** Milestone one here was larger than `potion-shop-4`'s: by the end the data holds 12
ingredients, 10 recipes, 6 customers, 2 zones, upgrades and a 7-day levy (part of that is
milestone-two content creative landed during the close). 122 art files. Title, letter and the
first morning open with held presses, no page errors (`usd6-0.png`, `play-b.png`). Not played
further, not judged by Nick.

**Against the hypothesis.** The director closes: yes. Near $3: no, $5.75. Milestone two starts on
fresh contexts: yes, at a twentieth of the context. The repaint loop: gone. What replaced it is a
close-out of verdict and audit tickets that costs about as much.

### 2026-11-23: the close restarts each lead after its notes turn, and the closing question rides the last ticket's ready message

Two faults from `potion-shop-5`, fixed in the harness. No run yet.

**The slow close.** The close waited for every seat to go idle and nothing stopped them working: 14
minutes, $0.16, and 67 lead turns of milestone-two work on 300-430K contexts. Now:

- `close_milestone` records the closed milestone at once and marks the director fresh.
- Each lead takes exactly one more turn, the one that reads `events/milestone_closed.txt`, then is
  put to rest and marked fresh. Its next turn opens from `task/opening_fresh.txt`.
- When the last lead has taken that turn, the director is sent `events/milestone_next.txt`. A lead
  that takes no turn within the meeting timeout is restarted anyway.
- Mail to the director during the close is held and delivered with that message, so the director's
  next turn is on the fresh context.
- `call_meeting` and `create_ticket` are refused from the moment of the close until the director
  has restarted.

**The late question.** The question was attached to the reply of the accept that emptied the
board, which the director reads after its program has already run. Now the message telling the
director a ticket is ready carries the question when that ticket is the only one not closed
(`events/milestone_last.txt`, Claude's draft). The director reads it before it writes the accept,
and can accept and close in one program. The reply to the accept still carries the old question
when no ready message did, which happens when the last two tickets come ready together or the
last one is withdrawn. It is asked once either way, and neither path costs a turn.

A first version of this fix refused the first `create_ticket` on an empty board. Nick turned it
down: it spends a director turn per milestone, and a turn that does no work is a cost.

The close test was rewritten to cover both: three tickets, the fallback and the ready-message
question each seen exactly once, a meeting and a ticket refused after the close, every lead's turn
after its notes turn opening fresh, and the leads' late messages reaching the fresh director.
5 of 5 pass.

### 2026-11-23: "everyone starts fresh" cut from the two closing questions

Nick asked what the sentence was for. It was a third copy: `system/studio.txt` and the
`close_milestone` call description already say it, and in the question it gives the director a
reason to put the close off. Cut from `events/milestone_question.txt` and
`events/milestone_last.txt` on Nick's go. It stays in the lead's `events/milestone_closed.txt`,
the one moment a lead can act on it.

### 2026-11-23: where `potion-shop-5`'s $5.97 went, by turn

Nick's target is the whole game inside $3, not milestone one. Measured from `turns/*.jsonl`:

| Group | Turns | Uncached | Cached | Output | of which thinking | Total |
|---|---|---|---|---|---|---|
| 24 workers | 1,761 | $0.89 | $0.85 | $1.83 | $0.92 | $3.57 |
| Engineering lead | 310 | $0.09 | $0.45 | $0.31 | $0.10 | $0.85 |
| Creative lead | 287 | $0.13 | $0.26 | $0.27 | $0.11 | $0.66 |
| ux lead | 197 | $0.13 | $0.20 | $0.27 | $0.10 | $0.60 |
| Director | 163 | $0.07 | $0.10 | $0.12 | $0.05 | $0.29 |

- 2,718 turns in all, about $0.0022 each. The run is priced by its turn count.
- A worker ticket is 73 turns and $0.149 on average, and climbs from a 4K to a 100-200K context.
- Worker turns by what the program did: 765 only read ($1.14), 443 only played or looked ($0.94),
  383 wrote something ($1.21). Median worker output is 404 tokens a turn.
- Lead and director turns that only called `wait`: 147, $0.24.
- E2, "the loop spine: a whole day end to end", cost $0.20. E3 to E7, which rebuilt each screen of
  that day as "final", cost $1.01. The audit and verdict tickets (U2, U3, C4, C6, U4) cost $0.78,
  and the fix tickets they raised (E9 to E12, E15, U5, C5) another $0.75.

From here the lab is committed at each run start, so a run can be tied to the code and prompts it
ran on. Earlier runs cannot be: the lab was committed once at the cats run and once today, with
every potion-shop run in between.

### 2026-11-23: wait-only turns: accepted notices no longer wake a lead, and `wait` is reworded

`potion-shop-5` had 141 lead and director turns that did nothing but call `wait`, about $0.24.

- About 60 were a seat woken by mail it had nothing to do about: 31 messages from another lead, 8
  "the director created a ticket", 5 "the director accepted ticket".
- About 80 were `wait()` in a program of its own, after the program that did the work. The
  engineering lead put `wait()` at the end of a working program 85 times and alone 26 times; the
  creative lead 10 and 55.

Changed, on Nick's word:

- "The director accepted ticket" is held and delivered with the lead's next message. It takes no
  turn of its own (asserted in the first test; the assertion fails with the change reverted).
- `calls/wait.txt` gains "Call it on the last line of the program that finishes your work, not in
  a program of its own." Claude's draft.

Not built: resting a seat mechanically after a program that ends on a hand-off call. After such
programs seats kept working 40 times and waited 14, so the rule would stall them.

**A claim retracted.** I told Nick the 20,000-character cap on a program's output
(`MAX_STDOUT`, `src/maestro/codegen/pyexec/runner.py`) was forcing workers to page files. It is
not: 15 of 1,761 worker results reached the cap, the median read-only result is 3,000 characters,
and 8 of 301 re-reads followed a capped read. Workers read one to three files a turn by choice.
The cut is still silent, which is a small fault of its own.

### 2026-11-23: every notice that asks nothing of a lead now waits for its next message; how workers read

Nick's rule: a turn that does no work is a cost, so nothing wakes a seat to tell it there is
nothing to do. Two more notices now ride the lead's next message, like "accepted" before them:

- "The worker on ticket T has finished... you do not need to": 18 wakes in `potion-shop-5`, $0.10.
  The lead went on to do something in 14 of them, on a message that asked for nothing.
- "The director withdrew ticket T. It is no longer yours."

The first test asserts no lead turn is told only notices; it fails with either change reverted.

What woke a lead in `potion-shop-5`, when one kind of message arrived alone, and the cost of
everything the lead did before its next mail:

| Message | Wakes | Cost | Did nothing | Message only | Worked |
|---|---|---|---|---|---|
| From another lead or the director | 240 | $1.28 | 30 | 15 | 195 |
| Ticket created for another lead | 33 | $0.12 | 16 | 2 | 15 |
| Worker finished | 18 | $0.10 | 4 | 0 | 14 |
| Art landed | 15 | $0.09 | 1 | 9 | 5 |
| Accepted | 10 | $0.03 | 6 | 0 | 4 |
| Meeting answers | 9 | $0.13 | 2 | 0 | 7 |

Messages between seats start $1.28 of the leads' $2.11. Still waking: "ticket created for another
lead", which asks for an objection and got none 16 times of 33.

**How workers read.** Of 604 read-only worker turns that call `read_file`, 489 read exactly one
file. The median worker takes 31 turns before its first write, and the 24 workers took 752 turns
before their first writes, 43% of all worker turns. `system/worker.txt` says "read everything you
need in one program, not a file a turn"; `system/acting.txt` says "Tokens are expensive, so try to
limit yourself to what you explicitly need" and "only print exactly what you need". The workers
follow the second. An avoided read turn saves about $0.001 (its output and the cached re-read of
the context; the file's own tokens are paid either way), so collapsing 600 of them is worth about
$0.60 of a $6 run. No wording changed yet.

### 2026-11-23: leads no longer message each other; a defect goes to the director and a question gets one answer

`potion-shop-5` had 206 lead-to-lead messages, 322K characters. They woke leads 240 times and
what followed cost $1.28 of the leads' $2.11. From a sample of 14 they were contracts copied out
of files, status, defects and relayed test results. Only the defects needed anyone to act. Nick:
"If we had a billion dollars we'd leave this in there. However, we have $3."

Built, on his go:

- `alert_defect(path, what)`: to the director, with the owner of the path named by the harness.
  The director decides whether it is ticketed now. Logged in `defects.jsonl`.
- `request_information(lead, question)`: straight to that lead, one answer, which is the lead's
  next reply in words with no call. A lead that stops without answering closes the question and
  the asker is told. One question at a time per asked lead; the rest queue. `questions.jsonl`.
- `send_message` from a lead to another lead is not refused, which would waste the turn: it is
  delivered to the director marked "written to <lead>", and the sender is told.
- "The director created ticket T for another lead" is now a notice that rides the next message.
- Work another lead should do goes through `propose`, as before.

Wording, all Claude's drafts: `calls/alert_defect.txt`, `calls/request_information.txt`,
`calls/send_message.txt`, `events/defect.txt`, `events/question.txt`, `events/answer.txt`,
`events/unanswered.txt`, `events/message_redirected.txt`, the messaging paragraph and one clause of
the data paragraph in `system/studio.txt`, and one clause in `system/lead_engineering.txt`.

Also applied, Nick's wording with one sentence tightened by Claude: the "Tokens are expensive"
paragraph in `system/acting.txt`; Claude's duplicate sentence was cut from `system/worker.txt`.

What to watch on the next run: design documents going stale now that leads are not told of each
other's changes, and `request_information` being used as chat.

6 of 6 tests pass, ten runs in a row. An intermittent 60 s stall in the close test was a race in
the test script written this morning, fixed.

### 2026-11-23: `potion-shop-6` planned: same ask, $3 cap, everything since `potion-shop-5`

Nick's go: "let's try it". Same ask, low thinking, `usd_cap` 3. One run.

**Changed since `potion-shop-5`** (all in the entries above): the close restarts each lead after
its notes turn; the closing question rides the last ready message; four quiet notices; `wait` and
tokens wording; leads reach each other only through `alert_defect` and `request_information`.
Wording is Claude's draft except the tokens paragraph, which is Nick's. Nick on the drafts: "probably
fine", not sold on `send_message`'s.

**Not in this run.** Planning to the budget. Nick: the budget is far below the 48 hours the
director knows and would jump on it suddenly; a meter of some kind needs thinking through first.

**Hypothesis (Claude's draft).** At $3 the build is further along than `potion-shop-5` was at
$3.09 (9 of 12 milestone-one tickets). It fails if stale design documents or missing lead-to-lead
talk cost more rework than the $1.28 the messages cost.

**Measured.** Tickets accepted and milestone state at $3; lead and wait-only turn spend against
`potion-shop-5` at the same dollar; defects and questions logged, and what the director did with
each; worker read turns before first write; the build at $3, played.

### 2026-11-23: `potion-shop-6`: cap at $3.01 in 1.5 h, milestone one not closed, no night

Run e1738d233432, kept at `~/output/studio/potion-shop-6`. 26 tickets, 18 accepted, 3 working,
3 given, 2 held. 18 workers.

**Spend.** Workers $2.06 (18, mean 54 turns and $0.114; `potion-shop-5` 73 and $0.149). Leads and
director $0.96: engineering $0.45 (226 turns, 98 of them playing the game), creative $0.29,
director $0.16, ux $0.06. Wait-only turns 30, $0.03 (`potion-shop-5`: 141, $0.24 over $6).

**Lead messaging.** One `alert_defect` (ux, art paths in `data/essences.json`), two questions
logged, both from engineering. No lead-to-lead `send_message` was redirected.

**The build, played with held keys and clicks** (`judge-*.png`). Title, note, shop, forage (8
picked, qualities and essences shown), brew (two ingredients, stoke, stir, bottle, result card),
sell (pick, price, hand over, coin 12 to 24, renown 5 to 7) all work, and it is the best looking
build so far. There is no night: T10 (ledger, day rollover, save), T11 (sound) and T12
(integration) were never started, so the day cannot end. A "Back in the shop." toast stays on
screen over every later panel. A tap of E shorter than a frame is missed. `potion-shop-5` at $3
had the whole day and the levy.

**Where it went (Claude's reading).** Engineering tickets ran one after another and were the
critical path. While they queued, creative and ux bought eleven side tickets (art ids and numbers
moved into data, two judge passes, the fixes the judges asked for) and the last three core
tickets did not start. At the cap the three worker slots held a re-render of five art pieces, a
words sweep and six defect fixes from a judge pass, with T10 and T11 queued behind them. Cheaper per turn and per worker than `potion-shop-5`, and less of the game.

### 2026-11-24: correction to the `potion-shop-6` reading: nothing jumped the queue

The entry above says side tickets held slots ahead of T10. Wrong. T10 waited on T9, and T9 was
accepted at 13:06, three minutes before the cap. The director planned engineering as a chain
(scaffold, shop, forage, brew, sell, night, sound, integration), one worker per lead, so
engineering was single file for 85 minutes. Creative and ux finished their planned tickets by
12:17 and the director filled their free slots with T14 to T26. Those tickets did not delay
night; they spent the money night needed. One real waste: T22 took engineering's slot 24 seconds
before T9 was accepted, and the engineering lead had already done T22 itself.

### 2026-11-24: `backlog-trial`: can the model plan a whole game as tickets and milestones?

Nick's idea: `create_ticket` should mean "this work exists", not "do this work"; only committed
tickets are worked. Three trials on `potion-shop-6`'s premise, two calls each, the second in a
fresh context, about $0.05 a trial. Files in `backlog-trial/`.

| Trial | Order | Whole game | Milestone one |
|---|---|---|---|
| 1 | tickets, then sort into milestones | 213 tickets | 156 |
| 2 | same, with a ticket's size stated | 80 | 69 |
| 3 | milestones, then tickets for each | 90 | 16 |

- Trial 1: every ticket placed once and in dependency order, but tickets were a human team's
  size ("write the tone bible", "input remapping").
- Trial 2: the size sentence fixed ticket size. The sort got worse: milestone one was the whole
  game through its ending, and later milestones were content fill, accessibility and "final look
  and sound". A list written as one dependency web has no slices to cut along.
- Trial 3: five milestones of 15 to 23 tickets. Milestone one is a three-day run with a score and
  a restart. Its tickets are wide, not a chain: forage, brew and the shop screen each need only
  the data ticket. Still present: art, sound and words as tickets apart from their screen, and a
  "polish" and a "balance and integration check" ticket.
- At `potion-shop-6`'s $0.17 an accepted ticket: milestone one about $2.70, whole game about $15.

Wording is Claude's draft. The size sentence, with a game-specific example removed at Nick's word:
"A ticket is one whole piece of the game that one person builds in one sitting and someone else
checks by playing or looking: a whole screen, a whole system, a whole set of art. Work nobody
would notice on its own is part of the ticket that needs it, not a ticket of its own."

### 2026-11-24: the harness has a backlog, a commit and a planning phase

Built on Nick's "Yeah". No run yet. 6 of 6 tests.

- `create_ticket(to, title, what, done, after, milestone)` puts a ticket in the backlog. No
  worker, no notice, no wake.
- `commit_tickets(tickets)` is the only thing that starts work. Committed tickets go to their
  leads as before. A committed ticket that comes after a backlog ticket is named in the answer.
- Planning: the director writes done.md, plan.md and every ticket for every milestone, then
  commits milestone one. That first commit ends planning: every seat starts fresh, opened by
  `task/opening_planned.txt`, and the director takes no turn until a ticket is ready.
- Backlog tickets do not hold a milestone open, and withdrawing one tells nobody.
- Later milestones open with "its tickets are in the backlog... commit the ones this milestone
  needs" in place of "start it with a meeting". The meeting call is still there.

Wording, all Claude's drafts, unread by Nick: `system/director.txt` (three paragraphs),
`task/opening_director.txt` (planning steps and the size sentence), `task/opening_planned.txt`,
`calls/create_ticket.txt`, `calls/commit_tickets.txt`, `events/committed.txt`,
`events/commit_waits.txt`, `events/planning_over.txt`, `events/milestone_next.txt`, and
"ticket" to "commit" in `events/milestone_last.txt`, `milestone_question.txt`,
`milestone_closing.txt`, `ticket_created.txt`, `system/studio.txt`.

Not built: a rule stopping the director committing found work mid-milestone (wording only), and
any change to how leads report found work (still `propose` and `alert_defect`, which wake the
director).

### 2026-11-24: `potion-shop-7` planned: same ask, $3 cap, backlog and planning phase

Nick's go: "go for the run". Same ask, low thinking, `usd_cap` 3. One run. The only change since
`potion-shop-6` is the backlog, `commit_tickets` and the planning phase, with their draft wording.

**Hypothesis (Claude's draft).** The director plans the whole game as tickets, commits a small
milestone one, and closes it inside $3 with a game that has a start and an end. It fails if
planning itself is expensive, if milestone one is committed large, or if found work is committed
mid-milestone the way T14 to T26 were created in `potion-shop-6`.

**Measured.** Dollars when planning ends; tickets in the backlog by milestone; tickets committed
at the first commit and after it; dollars when milestone one closes, if it does; the build at $3,
played.

### 2026-11-24: `potion-shop-7`: milestone one closed at about $2.52, cap at $3.01 in 2.3 h

Run a94c28b97908, labs commit `2dddee7`, ended by budget at $3.01 after 2.31 h. No harness errors and
no restarts.

What was measured, at peak prices:

| | |
|---|---|
| Planning (11 director turns, 4.5 minutes) | $0.07 |
| Backlog at the end of planning | 31 tickets over five milestones: 8, 6, 5, 6, 6 |
| First commit | all 8 of milestone one, in one call |
| Milestone one closed | 14:42, 2.0 h in, about $2.52 |
| Milestone one tickets at close | 21: the 8 planned and 13 added along the way; 19 accepted, 2 withdrawn |
| Milestone two, last 13 minutes | 12 committed, 4 accepted, about $0.47 |
| Workers | 20 hired, $2.00, mean 47 turns and $0.100 (`potion-shop-6`: 54 turns, $0.114) |
| Director and leads | $0.98: director $0.29, creative $0.23, ux $0.23, engineering $0.22 |
| Backlog left | 22 tickets, milestones two to five |

This is the first run to close a milestone inside $3. The build, played with held keys over three
days: title, forest with a light timer and a six-slot satchel, cauldron with a heat dial and stir
timing, counter with written customers, price and reputation, night ledger, sleep into the next day,
save, pause, sound cues. Day two brought six customers. Everything `potion-shop-6` was missing at $3
(night, day rollover, save, sound) is here.

Defects seen in the build as it stood at the cap, which was partway through milestone two: the
cauldron's recipe list now holds eight recipes and runs under the target panel; three requests
returned 404 during play (not found again on a second pass through the four screens); trees block
the walk between the doorstep and the next clearing closely enough that a straight line from one
patch to the next gets stuck.

Reading:

- The commit gate held. Nothing from milestones two to five was worked before milestone one closed,
  and the director parked five things it found as backlog tickets for milestone two.
- Milestone one still took 84% of the money. The director added 13 tickets to it after the first
  commit: sound and motion (3), the forest reading as a wood and its door and light (5), controls
  that are rebuilt under a click (2), a console clean, a copy line, a legibility pass. Each cleared
  the rule in `system/director.txt` as the director read it. The loop was whole, with the
  night ticket accepted, at 13:47 and $1.58; the 55 minutes and $0.94 after that, up to the close,
  went on added tickets.
- Engineering was a chain again (shell, forest, cauldron, counter, night), and the night ticket was
  withdrawn and rewritten once. One worker was running for most of the run.
- The whole game is 31 planned tickets plus what gets found. At this run's price per milestone, five
  milestones is about $12, not $3.

### 2026-11-24: what $3 can buy, from shipped tokens

Counted from the platform DB and the kept builds, model-written code only (vendored files left out),
DeepSeek at peak prices.

| Path | Game | Dollars | Shipped code | Output tokens per shipped token | Dollars per Mtok shipped |
|---|---|---|---|---|---|
| One-shot | single html game | 0.21 | 33K | 3.6 | 6 |
| One-shot | ghost | 0.28 | 24K | 5.8 | 12 |
| One-shot and a fix | deckbuilder | 0.48 | 38K | 6.1 | 13 |
| Studio | `potion-shop-6` | 3.01 | 103K | 12 | 29 |
| Studio | `potion-shop-7` | 3.01 | 74K | 19 | 41 |
| Studio | the five runs before those | 4.52 to 6.04 | 77K to 127K | 17 to 26 | 47 to 66 |

Art is not in the studio meter: it ran on the local card and billed nothing. `potion-shop-7` made 94
images in 1,586 GPU seconds, about $0.44 at the roughly $1.00 an hour a rented 5090 costs;
`potion-shop-6` 96 images, about $0.45.

Reading: the director's whole game is five milestones of which `potion-shop-7` finished one. A whole
game of about 250K tokens for $3 needs $12 per Mtok shipped, which is the one-shot rate on games a
tenth of that size, with nothing spent on art. The studio's best rate is $29. At these prices $3
covers about one finished milestone with its art, and the whole game as planned is about $12 to $15.
Nick, same day: "it seems like this is going to be impossible to get to $3 at these prices", and
worse on rented cards than on DeepSeek.

### 2026-11-24: `potion-shop-7` resumed for a second $3

Nick's product shape, same day: a build uses as much of its compute as it can, and runs on past a
milestone close into the next one; milestones are shown as progress and are not the unit of sale.
So the question is what a second credit buys. `usd_cap` 3 to 6, same code (`2dddee7`), resumed from
where the cap stopped it: milestone two 13 minutes in, 12 tickets committed, 4 accepted. The state at
$3 is kept as `book-usd3.json`, `run-usd3.json`, `outcome-usd3.json` and
`~/output/studio/potion-shop-7-usd3`.

Measured: the cost of the cold cache on the first turn of each seat (about 435K tokens of live
context, $0.13 if none of it is cached); dollars when milestone two closes, if it does; tickets
added to milestone two after its first commit; the build at $6, played.

### 2026-11-24: `potion-shop-7` at $6.01: the second $3 did not close milestone two

Resumed 15:51, ended by budget at $6.01 and 4.52 h. No harness errors; the resume across the cap was
clean and the cold start cost about $0.03 (95K uncached tokens in the first five minutes).

| | First $3 | Second $3 |
|---|---|---|
| Milestone | one, closed at about $2.52 | two, not closed |
| Planned tickets | 8 | 6, all accepted by 16:22 at about $4.00 |
| Tickets added after the first commit | 13 | 30 |
| Accepted | 19 | 33 of 36, 3 in flight at the cap |
| Workers hired | 20 | 27 |
| Shipped code (src, data, css) | 224 KB | 308 KB, 84 KB more |
| Images | 94 in 1,586 s | 19 in 357 s |
| Workers / director and leads | $2.00 / $0.98 | $2.35 / $0.63 |

What the second credit bought, played with held keys for two days: recipe pages with a free brew, a
line above the cauldron saying who the brew is for, essence matching and judgement, a customer queue
that grows by day with returning faces, a recipe book, a dusk ramp in the forest, 38 more assets on
disk. No console errors and no 404s this time. The loop is the same loop; milestones three to five
(upgrades, the week and tithe, regions, the story) are untouched, 19 tickets in the backlog.

Reading: the planned milestone-two work was done about $1.00 into the credit. The other $2.00 went on
30 tickets the director added, most of them in pairs: a ux ticket that writes down how a clipped row
or sentence should look, then an engineering ticket that applies it (T60/T61, T62/T63, T66/T67,
T68/T69, T75/T76), plus sound, motion and a test-surface ticket. Each is a separate worker that reads
the project cold. The commit gate does not limit this, because every one of them is a ticket for the
milestone being built. The pattern is the same as the first credit and bigger: 13 added tickets
there, 30 here.

### 2026-11-25: found work is batched, and `potion-shop-8` planned

In `potion-shop-7` the director added 13 tickets to milestone one and 30 to milestone two after the
first commit. The leads raised 5 defects and 6 proposals in the whole run; the rest came from the
director's own accept checks, one thing at a time, a ticket or a pair of tickets every ten minutes,
each a fresh worker at about $0.09. Nick: tell them to "find all of the issues and batch them into
tickets instead of individual tickets."

Changed, wording drafted by Claude and not yet read word for word by Nick:

- `system/director.txt`: what is found along the way is written down, not ticketed one at a time;
  when the milestone's committed tickets are all accepted the director goes through the whole game
  once and writes one ticket per lead holding everything that lead has to fix, committed together.
- `system/studio.txt`: a lead finds all of what is wrong before telling the director, in one
  alert_defect or one proposal.

No harness change. `potion-shop-8`: same ask, DeepSeek V4.1 Flash, low reasoning, `usd_cap` 3.
Measured: tickets added to milestone one after the first commit (13 last time) and what they cost
($0.94); dollars when milestone one closes ($2.52); how far milestone two gets by $3; the build at
$3, played.

### 2026-11-25: `potion-shop-8`: worse; the plan was three times the size and the build cannot be started

Run e6c95c862ddb, labs commit `bb4f423`, ended by budget at $3.02 after 1.04 h. No harness errors.

| | `potion-shop-7` | `potion-shop-8` |
|---|---|---|
| Planning | $0.07, 31 tickets | $0.13, 61 tickets |
| Milestone one at the first commit | 8 tickets | 26 tickets |
| Added to milestone one afterwards | 13 | 9, in seven separate commits from 15:59 on |
| Milestone one | closed at about $2.52 | not closed: 27 accepted, 8 not finished |
| Workers / director and leads | $2.00 / $0.98 | $1.91 / $1.11 |
| Shipped code | 224 KB | 294 KB |

The build opens on an empty dark screen: the title ticket (title, pause, saving) was one of the 8
not started, and the title scene draws a flat colour and takes no input. A person cannot start the
game. The shop room, player, brewing, inventory and day phases are in the code behind it. Counter,
ledger, book, foraging (rejected once), sound and the first-day script were not finished.

Reading:

- The batching sentences did not do what they were for. The director still committed found work one
  or two tickets at a time (T62 at 15:59, fifteen minutes after planning, with 20 committed tickets
  still open), so "when the committed tickets are all accepted" was not waited for.
- The result is dominated by the plan, which the change did not touch. Milestone one was cut into
  26 tickets (seven ux tickets, one per screen, before any engineering), so each worker held a
  thinner slice and engineering still ran as a chain behind them. `potion-shop-7`'s 8 whole tickets
  closed the milestone; this run's 26 did not reach the title screen.
- The director wrote milestones four and five (12 tickets) and withdrew them in the same turn that
  ended planning.
- One run each way: the size of the plan varies more from run to run than anything the batching
  wording could move.

### 2026-11-26: the process moves into the harness (`pipeline.py`), and `potion-shop-9` planned

Nick, after `potion-shop-8`: "We're doing everything we can using the model, and minimal machinery
and that's the opposite of what it should be." A harness change is absolute where a prompt is a
request, so what is functionality (order, batching, when a thing is done, whether the game starts)
belongs in the harness and what is quality belongs in prompts. The three fixes that failed this week
were all functionality asked for in a prompt: batch what you find, only commit this milestone, the
game must start.

`pipeline.py` is the studio's steps as a program (`pipeline.md`), beside `studio.py`, which is
unchanged. No seat lives longer than one question, and every answer is a file:

1. creative: the prompt -> `design/creative/premise.md`
2. director: the premise only -> `design/director/plan.json`, milestones as what a player can do
3. per milestone, per lead in the order creative, ux, engineering: the lead writes
   `design/<lead>/tickets-m<n>.json`, then a new worker does each ticket in order, so ux tickets
   from creative's finished files and engineering from both
4. an engineering ticket is checked when its worker stops (every file parses, the page loads,
   `window.__game` appears, its own check returns true) and goes back to the same context once
5. the whole game is checked (the above, every check script, and `probe.py`: a click in the middle,
   Enter, Space, arrows and WASD must change the picture or `__game.state`); failures become a
   repair ticket, two per milestone at most
6. a reviewer who has not seen the game plays it once and writes `review-m<n>.json`, each finding
   with its discipline
7. one fix ticket per discipline from the findings; engineering's also lists the creative and ux
   files the other two fixes changed
8. the checks run again; a milestone that passes is committed and copied to
   `~/output/studio/<label>`, which is what a player would get; one that fails is left unserved and
   the run goes on. At the end the tree as it stood goes to `<label>-wip`.

Decided for the first run, cheapest first: no director accept per ticket; workers have no lead to
ask; one review and one fix round per milestone; leads ticket one milestone at a time, so there is
no whole-game backlog. Not in it: meetings, messages, proposals, defects, questions, wait, the
48-hour clock, commit_tickets, close_milestone, end_run, notes, git for the model. Only a worker can
call generate_media. Prompts are 26 files and about 1,700 words in `prompts/pipeline/` (the old set
is 98 files and about 6,000), plus the shared acting text; the discipline texts are Nick's lead
prompts without their "how you work" process, and the rest is a draft he has not read.

Known limits: steps run one at a time, so the wall clock will be longer than three leads in
parallel. The start probe passes any page that animates or ticks on its own, so it catches a dead
screen, not a title whose button it missed. The studio meter still does not count art.

`test_pipeline.py`: three tests on a scripted model with real tools and a real page (a prompt to a
served milestone and the cap; a game that does not start, repaired twice, left unserved, and a
resume that asks nothing twice; art landing with no turn spent).

`potion-shop-9`: the `potion-shop-7`/`8` ask and config ($3, low reasoning). Expected: fewer
director and lead dollars (they were $0.98 and $1.11 of $3), at most three added tickets per
milestone plus two repairs, and a build that starts. Watching: whether milestone one closes inside
$3, how many tickets each lead writes, what a worker costs with no lead to ask, and whether the
game still has the depth `potion-shop-7` had.

### 2026-11-27: `potion-shop-9`: process cost gone, milestone one built and passing, not served

Run c86b941a3231 on harness `d37e006`, $3.00 in 3.67 h, 1,021 turns, no restarts.

| | `potion-shop-7` | `potion-shop-9` |
|---|---|---|
| Premise and plan | $0.07 | $0.007, 36 s; 11 milestones |
| Director and leads | $0.98 | $0.07 (three ticketing steps) |
| Milestone one tickets | 8 planned + 13 added | 21 planned (7 / 7 / 7), none added |
| Creative workers | | $0.24, 7 to 27 turns each |
| UX workers | | $1.00, 15 to 38 turns each |
| Engineering workers | | $1.34, 50 to 150 turns each |
| Review | | $0.30, 30 findings (14 creative, 8 ux, 8 engineering) |
| Milestone one | closed at about $2.52 | every planned ticket done and the whole-game checks passing at about $2.65; not closed |
| Shipped code / images | 224 KB / about 95 | 193 KB / 54 |

What worked: every engineering ticket passed the harness checks the first time its worker stopped
(no send-backs, no repair tickets), the order held, and nothing was ticketed outside the plan. The
build starts: title, E, the shop room with the shopkeeper, and the seven check scripts, the last of
which plays the whole day, pass.

What did not:

- The milestone was never served. The harness serves only after the review and the fix round, and
  the money ran out in the first fix ticket. The game passed every check before the review started.
  A harness mistake: a milestone that passes its checks should be served then, and again after fixes.
- The review cost $0.30 and found 30 things; three fix tickets for 30 findings would not have fit
  in what any $3 run has left.
- T21 used all 150 turns ($0.38).
- UX is a third of the run: one ticket per screen, each a loop of mock, look, revise.
- 3.67 h, against 2.3 h, because steps run one at a time.

Seen in the build (two screens, scripted): the title is good; in the shop the shopkeeper is tiny
against a painted room that was drawn at another scale, and the kettle and its hearth float on the
wall. The reviewer found both, and more of the same kind: art and space that do not agree.

### 2026-12-04: `moon-sweep` planned: 48 hours on the local card, served on pass

The first pipeline run on the local 5090 and the first on a clock instead of a dollar cap.

Changed in `pipeline.py` since `potion-shop-9`:

- A milestone is served as soon as its planned tickets are done and the whole-game checks pass,
  before the review, and again when it is fixed and committed. `potion-shop-9` passed its checks
  at about $2.65 and was never served.
- `hours_cap` in a run's `config.json` stops the run where it stands, as `usd_cap` does. The clock
  counts only while the harness is up.

The run: `moon-sweep`, the paying customer's ask (the store blurb of a 3D co-op incremental game
about sweeping moon dust, `ask.txt`), `{"entry": "qwen4-35b", "n_ctx": 262144, "hours_cap": 48}`.
The model is Qwen4-35B-A3B NVFP4 on Basalt (`qwen4-35b-a3b-basalt` in llama-swap, a local
`settings.json` entry), Nick's choice over Flash-Next: it runs beside ComfyUI with no swap and its
window holds an engineering worker. It is not the production model, so nothing here transfers to
Private as measured. Reasoning is the entry's `xhigh`.

Expected: more than one milestone closed, since `potion-shop-9` built one in 1,021 turns and the
local card gave about 360 turns an hour on `cats`. Watching: how many of the plan's milestones are
served in 48 h, whether a 3D ask gets past the checks (the start probe was written against 2D
pages), whether later milestones keep earlier ones working, how workers hold up at 150 turns on
this model, and whether the depth is there when Nick plays it. Not changed: the review still
feeds one fix ticket per discipline however many findings it has.

### 2026-12-04: `moon-sweep` crashed on an unreadable image; `view_image` now answers instead

At 17:19, 3.1 h in, creative fix worker T19 called `view_image` on `assets/ground_dust.png`, a file
it had written itself whose bytes are not an image. PIL raised, the harness died, and the guard's
resume replayed the same turn into the same crash (two tracebacks). Nick is away, so fixed without
asking: `studio.py` `view_image` catches the unreadable file and tells the model
"<path> is not a readable image: its bytes are not png data." The wording is mine and unreviewed.
Guard and harness were stopped for about two minutes; T19 finished at turn 110 after the resume.

Before that: milestone 1's 17 planned tickets were done at 16:37 (T17 used all 150 turns without
writing its own check), the whole-game checks failed on six earlier ticket checks, one repair
ticket fixed them, and the milestone was served before its review at 16:51, 2.7 h in. The review
found 10 things.

### 2026-12-04: `moon-sweep` looped on a context refusal Basalt words differently

At 17:37, 3.6 h in, ux fix worker T20 (turn 86, 232,144 prompt tokens) asked for 30,000 output
tokens in a 262,144 window and Basalt refused: "request exceeds the context window ... Send a
smaller max_tokens (at most 29992 here)". The server keeps 8 tokens the harness does not know
about, and its wording is not one of `build_steps._PROMPT_REFUSED`, so the harness slept a minute
and sent the same request again, forever; the guard would not have seen it, because the log kept
moving. Fixed without asking:

- `pipeline.py` treats "exceeds the context" as a refused prompt, so the context is trimmed.
- `moon-sweep/run.json` `n_ctx` 262144 -> 258048, so the output cap fits with room to spare.

The pause was done badly: the old harness was inside its 60 s retry sleep and outlived my 30 s
wait, so for a moment two harnesses shared one GPU runner and the old one's exit stopped it. A
second full stop and a resume at 17:40 cleared it. About four minutes lost in all. Next time wait
for the process to be gone before resuming.

For the product: `_PROMPT_REFUSED` in `src/maestro/codegen/build_steps.py` does not match Basalt's
refusal either. Not changed here; Nick to decide.

### 2026-12-04: `moon-sweep`: the guard was about to kill a long check pass

At 23:28, 9.2 h in, `studio.log` had been silent 729 s: milestone 2's last whole-game check pass
was running (21 check scripts, a fresh browser each, up to a minute apiece) and the harness logs
nothing while it does. The guard calls 900 s of silence a stall and stops the run; a resume would
have started the same pass again and been stopped again, forever, since the pass only grows.
Caught about three minutes before it fired. Fixed without asking, harness not restarted:

- `guard.sh` stall threshold 900 s -> 2700 s, guard restarted.
- `pipeline.py` logs "checking <path>" before each check script, so the log moves; this takes
  effect at the harness's next restart.

Milestone 2 so far: served before its review at 22:17 (8.2 h), one repair; the review found 7.
Five of its eight engineering tickets ended on the 150-turn cap, two of them failing their own
check. The check pass took about 6 min at the first serve and more than 12 at the close.

### 2026-12-05: `moon-sweep`: a check pass is not repeated on an unchanged tree

Nick asked what the whole-game check pass is and why it took 18 minutes. Measured from the log: a
pass was 4 to 6 min in milestone 1 and 8 min in milestone 2 (23 check scripts, about 20 s each,
real-time play in a fresh browser, GPU idle), and the 18 minutes at milestone 2's close was two
passes back to back on the same tree: `milestone()` checks after each discipline's fix ticket and
then once more to close. 57 minutes of the first 11 hours went on passes.

Changed mid-run, 11.1 h in: `Line.sound()` keeps its last answer with the tree it was for (HEAD
plus `git status`) and answers from it when nothing has changed. This also skips the pass after a
discipline that had no fix ticket. Not changed: the pass still grows by one script per
engineering ticket.

The restart cost about seven minutes, the same way as on 12-04: the old GPU runner takes longer
to exit than I waited, the new harness's runner stops when it finds it, and the harness then waits
on a job nobody is serving. What works: stop guard and harness, wait until no `local_gpu.py`
process is left (it took over a minute), then resume. The wait loop I used matched its own command
line and so always ran to its limit.

By 11 h: milestones 1 and 2 closed (4.2 h, 9.4 h), 4,706 turns, 7.8M output tokens, 7 tickets
ended on the 150-turn cap and 4 of those failing their own check.

### 2026-12-05: `moon-sweep` killed by Nick at 11.6 h: half the clock was real-time browser tests

Run 73d9a742f394, Qwen4-35B-A3B on the local 5090, stopped at 01:48 at 11.63 h of 48 with T56
in progress. 5,251 turns, 57 tickets, milestones 1 and 2 closed (4.2 h, 9.4 h), milestone 3 in
engineering. No `outcome.json`; the run is resumable. Served build: `~/output/studio/moon-sweep`,
milestone 2. Nick has not played it. From two scripted frames: top-down with a sprite astronaut on
painted ground where the ask said 3D, four HUD panels over about a third of the screen, 0.1% of
the pad clean after 20 s of sweeping.

Why it was killed. Nick asked what the whole-game check pass was, and the answer was that every
engineering worker is told (`prompts/pipeline/ticket_check.txt`, and `system/worker.txt` since
`cats`; both Claude's drafts) to prove its ticket with a play script that drives the real page in
real time, and the harness reruns all of them. Nick: "we have a fucking stupid ass choice for our
tests to be real time in sequence actual playthroughs of the game." "This run is dead to me. This
requires a fix."

Where 11.63 h went (`tooltime.py`: a turn's tool time is its record time minus its model job's
`finished_at`; all turns matched):

| | Hours | Share |
|---|---|---|
| Model, queued to done | 5.41 | 47% |
| Tool execution inside turns | 4.92 | 42% |
| Harness between steps (check passes, commits) | 1.23 | 11% |

Tool execution by the slowest tool in each program, at 11.5 h: `play` 922 turns, 234.6 min, mean
15.3 s; `generate_media` 55 turns, 34.5 min (waiting on renders); `screenshot` 120 turns, 7.3 min;
everything else (reads, writes, syntax, mocks, plain python) 22 min. With the check passes, real-time
play is about 5 h, 43% of the clock, most of it with the GPU idle.

The scripts cost three ways:

- Wall time in `play`, above.
- Harness reruns: 4 to 8 min a pass, several passes a milestone, one more script per engineering
  ticket. Two of those passes per milestone were on an unchanged tree until 11.1 h.
- Worker turns. 23 check scripts were 670 KB against 430 KB of game. By milestone 3 a ticket's
  changes broke older scripts (T55 spent its last turns editing `checks/T33.js` over a quota
  hard-coded as 13,650) and five of the six engineering tickets worked ended on the 150-turn cap
  failing, two without writing their own check.

Correction to 2026-11-18: "tool time is not a bottleneck" was a reading of `cats`, where the GPU
idled 8.5% of the clock and 5.4 h of tool time hid under other seats' model calls. Nick: that
8.5% was a cost, and tool CPU is compute wherever it runs. On a serial pipeline with a model at
about 460 tok/s nothing hides it. Estimated the same way as above from turn gaps, browser-tool
turns were about 8 to 12% of the local Flash-Next runs and 20 to 43% of the DeepSeek runs.

What held: serve on pass (both milestones were served before their reviews), the hours cap
untested, four harness faults fixed in flight (entries above). Not learned: whether Qwen4-35B-A3B
is better than Flash-Next at this; nothing here compares them.

Next: the tests are replaced before any other run. Plan to be agreed with Nick.

### 2026-12-05: tests are a node suite on stepped time; `moon-sweep-2` planned

Nick, on a proposal to trial this as a later arm: "we are *in a lab*... I'm making big swings
because we need to improve our output. I don't care about how it builds tests... What is important
to me is that it builds tests that do not take 8 minutes to run, ideally taking less than seconds.
Same with play." So the speed is made a harness rule and the rest is Claude's choice:

- Time in the game moves only through `window.__game.step(ms)`; the frame loop is its only caller
  in the page. The ticket check fails if `__game.step` is not a function.
- An engineering ticket's proof is `tests/<id>.test.js`, node:test and node:assert, importing the
  game's rules. The harness runs the whole suite with `node --test` after every engineering ticket
  and at each whole-game check, and stops it at 10 s (`TEST_SECONDS`): a slow suite is a failed
  check. The per-ticket play scripts in `design/engineering/checks/` and their reruns are gone.
- node runs with `--experimental-permission --allow-fs-read=<game>` and no test isolation, so
  model-written tests cannot write files or start processes. They can still open a socket.
- Engineering workers have `test()`, which runs the suite and returns what node said.
- `play` gives a script at most 10 s (`PLAY_SECONDS`, was 60); scripts move time with `step`.
  `__press` and `__click` stay for finding out that real input reaches the game.
- The browser probe (loads, `__game` appears, input changes something) is unchanged and is now the
  only real-time check the harness runs.
- New prompt files, all Claude's drafts: `pipeline/acting.txt` (the shared acting text with its
  play paragraph rewritten and the node paragraph added), `pipeline/ticket_check.txt`,
  `pipeline/repair_what.txt`, `pipeline/suite_*.txt`, `calls/test.txt`.

Measured on a toy project: two test files, 39 ms.

`moon-sweep-2`: the same ask, model and 48 h cap. `tooltime.py moon-sweep-2` at the first
milestone close is the measure, against `moon-sweep` (tools 42% of the clock, harness between steps
11%, `play` mean 15.3 s a turn, 7 of 23 engineering tickets ended on the turn cap, milestone 1
closed at 4.2 h). Watching: whether the model separates rules from the page or fights it, whether
tests of rules miss what a real page would have caught (the probe and the reviewer are what is
left for that), and whether workers still burn turns on older tickets' tests.

### 2026-12-05: `moon-sweep-2`: one request that kills Basalt every time

At 05:54, 3.8 h in, engineering worker T27 (turn 134, 146K prompt tokens) got a 503: "the engine
exited (code 1), last error in its log: basalt: error: iq_embed_rows: invalid argument". The
harness waited a minute and sent the same request; the engine restarted and died the same way,
five times in six minutes. A plain request to the same engine, with the run paused, was answered.

What the request was: the first turn after a run of six screenshot turns on which no picture was
still shown (the last one, from turn 131, had just passed `IMAGE_TURNS`). Nothing in the text
looked unusual: no special tokens, no odd bytes. Picture expiry had happened about 140 times in
this run without trouble, so the cause is not known; it is an engine fault on the mainline Basalt
build of 12-04, and one for Nick to pass on.

Worked around without asking: in `state/T27.json` the turn-131 picture was marked as from turn
132, so it stayed in the prompt one more turn. The run resumed at 06:01 and went straight
through, including the turn where that picture then expired. The crashing state is kept as
`state/T27.json.crash-0559`. About eight minutes lost.

So this cannot loop again: `pipeline.py` now trims the context when the engine has exited twice
on the same request (`ENGINE_EXITS`), which changes the request. That costs a compaction and takes
effect at the harness's next restart.

At 3.4 h, before this: engineering 7 of 11 tickets done, every one passing its checks first time,
none on the 150-turn cap; `play` 2.6 s a turn; 16 tests in 46 ms.

### 2026-12-05: `moon-sweep-2` paused at 6.2 h; 3D models and Blender for creative; `moon-sweep-3` planned

`moon-sweep-2` closed milestone 1 at 4.81 h with a real 3D world and a hero that is a flat picture
on a billboard. Its 20-milestone plan has nothing that would replace it, and in 6.2 h creative
made about 31 art calls and not one with `kind="mesh"`. Nick paused it to find out whether the models
can rig and animate in Blender. `labs/blender-astronaut` (2026-12-05) says yes on one ask each:
all three models scripted a skinned astronaut with three clips, and Qwen4 rigged and animated a
TRELLIS mesh it was handed in 135 s, texture intact. Nick: "Can we add this to the lab we were
working on?"

**What changed.**
- `view_model(path)` for creative, engineering and the director: what a .glb holds (size, bones,
  animation names, Blender's slice-by-slice measurements) and one picture of it in three.js, four
  sides and four moments of each animation. `models.py`, `model_view.html`, `model_measure.py`.
  2.3 s a call on the troll.
- `blender(script, out)` for creative workers: runs a bpy script from the project in bubblewrap
  (no network, home hidden, the project read-only), saves the one file it writes into `assets/`,
  and answers as `view_model` does, or with the end of Blender's log. A lead is refused as it is
  for `generate_media`. A name `generate_media` has used is refused, so a script cannot overwrite
  the mesh it reads.
- `prompts/guides/models.md` (new): a mesh for anything in a 3D world; A-pose, then a script, for
  anything that bends; no animation left in the A-pose (the troll walked like a scarecrow); the
  two Blender 5 facts that cost Qwen4 its failed rounds. One line each added to `art.md`,
  `code.md` and `creative.txt`. All Claude's drafts.

**Expected.** Milestone 1's hero is a 3D model with a skeleton and named animations that the game
plays, and props in the world are meshes. Measured: `kind="mesh"` calls and `blender` calls in
milestone 1, rounds per `blender` script, the time both add (`tooltime.py`), and what Nick thinks
of the served milestone. Unknowns going in: TRELLIS has not run under this harness, and each mesh
is a second pool swap on one card. Idea failure: creative still ships billboards with the guide
in front of it, or the rigged models are too broken to serve.

**Run.** `moon-sweep-3`: same ask, same model (Qwen4-35B-A3B), same 48-hour cap. `moon-sweep-2`
stays paused and resumable; one card runs one of them. Started on Claude's call under Nick's
standing rule for this lab (build the fix and run it), not on a separate go-ahead.

### 2026-12-05: `moon-sweep-3`: Claude crashed the run by editing the viewer under it

At 0.6 h the first rigged hero (T7, `assets/contractor.glb`: a TRELLIS astronaut, 20 bones, five
named clips) came back with every animation row identical. The file has 60 channels a clip and no
motion in any, and `view_model` had said only each clip's name and length. Claude made it say how
many tracks of each clip change ("0 of its 60 tracks change") by editing `model_view.html` and
`models.py` with the run live, meaning it for the next resume. The page is read from disk on every
call and the module is not, so the next `view_model` got four values where the loaded code took
three and the harness died at 16:00 (`ValueError: too many values to unpack`). The guard resumed
it in under a minute on the new code and T7 carried on from its saved turn. Cost: about one minute
of the card and one repeated turn. Rule for this lab: a file the harness reads at call time is
not edited under a live run; stop, edit, resume.

The worker had found the dead clips by itself before the change and was already isolating the
cause in Blender's exporter.

### 2026-12-05: `moon-sweep-3`: a reply cut off at its token limit was taken as a ticket's report

T7 (the hero) ended at turn 109 with no call and 27,463 tokens of "Let me write the code. Here it
is. Making the call." on repeat. Its context was at 226K of 258K, so 27.5K was all the room the
reply had; it ran to that limit, and `turn` took a reply with no call as the worker's report. The
ticket closed on it with its checks unfinished. `assets/contractor.glb` was already good by then
(turn 91: upright, arms down, hop, idle, jump, land and walk all moving), so nothing was rolled
back; T7's report in `line.json` is the babble.

Fix: a reply with no call that spent its whole allowance is not a report. It is dropped, the
context is trimmed and the turn is asked again, twice at most. The engine does not hand back a
finish reason, so the test is tokens spent against the cap.

Second change in the same stop. T7 twice wrote its own parser for the .glb's binary animation
data, got it wrong, and chased corruption that was its parser (15 to 20 of its 109 turns), because
`view_model` gave it no numbers for motion. It now says, for each animation, how far each moving
track gets from where it starts (`root.position 0.53`, `upper_arm_r.quaternion 58°`).

Also learnt from T7, for the guide before the next run: clips stacked on NLA tracks that all cover
frame 0 write a pose into the skeleton at export (the hero came out crouched, then lying down); the
worker's fix was to mute the tracks. About half the ticket went to finding that.

Run stopped at 16:10 with T8 at turn 10, resumed on this commit. 0.85 h on the clock at the stop:
model 0.57 h, `generate_media` waits 11.0 min, everything else under 6 min.

### 2026-12-05: `moon-sweep-3`: `view_image` died on a path too long to be a file name

At 2.35 h, T24 (the title screen) passed `view_image` what `screenshot` had answered, a JSON error
several thousand characters long, as the path. `Path.is_file()` raises `OSError: File name too
long` for that and does not answer False, so the harness died; the guard resumed it, the worker
made the same call and it died again. An old fault in `studio.py`, not one of today's changes,
and `mock`, `view_model` and `blender` had the same check. All four now ask through one
`is_file` that answers False. Stopped at 17:41 after the second crash, resumed on this commit;
about three minutes of the card lost.

Seen in the same call and not fixed: the worker's `screenshot` script used `__press`, which exists
in `play` and not in `screenshot`, and neither call's description says so.

### 2026-12-05: `moon-sweep-3`: milestone 1 closed at 3.2 h with a rigged 3D hero

Built and served at 2.7 h, reviewed (14 found: 6 creative, 6 ux, 2 engineering), fixed in three
tickets with no repair, closed and served at 3.19 h. `moon-sweep-2` closed its milestone 1 at
4.81 h. 30 tickets, none left failing its checks.

**The new path.** Unasked, the creative lead planned a mesh Lander (T6), a mesh hero with a
skeleton (T7) and its working animations (T8). T5 asked for five prop meshes in one program and
all landed (23 art jobs, 17.2 s mean on the card). The hero is a TRELLIS astronaut, 20 bones,
eight clips (idle, walk, hop, jump, land, sweep, haul, dump), with a toothbrush and a hopper box
on their own bones. T7 took 109 turns, about half of them on clips stacked at frame 0 corrupting
the export; T8 took 49 with the per-track motion numbers in `view_model`. Engineering loaded the
model and plays the clips: Claude's screenshots show the sweep pose in the game. The worker also
used `blender` for scripts that write nothing and only print measurements, which was not planned
and costs 5 to 10 s a call.

**Time at 2.7 h.** Tools 0.48 h: `generate_media` waits 11.0 min, `play` 7.3 min at 2.9 s a call,
`screenshot` 2.8 min, `test` 0.3 min for 342 runs. `blender` and `view_model` are inside the 3.7
min of programs with no listed tool; `tooltime.py` does not name them yet.

**The review** found nothing broken in the hero or its clips. It found the toothbrush too small to
see, the piles tinted dark, the ground cross-fade backwards, no collision (walking into the Lander
blanked the screen), and a sweep arc that follows the last movement and not the camera. After the
fixes Claude sees pink piles, a drawn arc and a readable title; the shadow is still a hard black
blob and the toothbrush is still not visible. Creative's fix ticket stopped at the 150-turn cap.
Not checked by Claude: a whole sweep-and-dump loop by hand. Nick has six screenshots and has not
judged them.

## Outcome

One run, `cats` (`6a4b385c7a09`), "a tower defense game where cats defend a fish market", Flash-Next
on the local 5090. Paused by Nick at 16.6 h of the 48 h box, played, and called finished. About
6000 turns; 30 tickets accepted, 13 withdrawn, 13 still open. No score given.

**What came out.** One map, 5 cats (3 from wave 1, one at wave 4, one at wave 7), 4 pests, 10
waves, no sound, no menu, cats upgradeable to level 3 in play. Nick, after playing:
better in many ways than the earlier labs, "a slightly funky first draft", "honestly pretty
alright", and no better on depth, the one thing he cares about. Between 03:20 and 11:45 he saw
no real difference: "we spent 8 hours and got 2-3 very minor visual upgrades."

**What the studio did with the time.** All the content was in by about hour 5. The next 11 hours
went to making the one map read better, by measurement: in the last 8 h, 2276 of about 2700 turns
were `python`, 17 were screenshots, `main.js` changed by 618 lines while notes, plans and 54 check
scripts changed by thousands. The director accepted on instrument numbers and cut the ground-seam
ticket when its instrument could not measure the floor. Engineering, the only seat that writes
the game, held 9 of the 11 open tickets at the end; ux took the most turns and cannot change a
pixel. The director's done list had legibility lines and no content lines.

**Nick's three faults**, for the next run: the clutter is hideous (the studio's own work, and
T18 added to it); placing a tower is click a spot, pick a tower, click a spot again, in a menu
that could not hold a bigger roster; the title screen is a start button laid over the map.

**What he wants instead.** A full game, not a toy: for this ask, 10 to 12 meaningfully different
towers, 4 to 5 maps with unique layouts, progression across levels, and better polish. Stated
without the genre for the next run, which must not be tuned to tower defense.

**The harness.** Tickets with owners, a worker per ticket, the worker queue, withdraw, the accept
nudge, git for every seat, pause and resume all held up for 16.6 h. Faults found and fixed in
flight are in the Log; the last two were a worker started on a delivered ticket and a false
"control plane is down" that started a second `run.py`. Every prompt is still Claude's draft.

**Verdict.** The org chart as built buys polish by measurement and no depth. Not adopted as is.
Nick reads the whole lab, file by file, before the next run.

### 2026-12-05: `moon-sweep-3` closed milestone 2 at 5.9 h

M2 (tools, attachments, suit upgrades) started at 18:33, built and served at 20:50, reviewed with 13
findings, closed and served at 21:18: 2.7 h for the milestone, no harness faults in it. On the served
build Q opens a three-panel wheel (tools, attachments, suit) with a twelve-tier tool ladder, prices
and the milestone each later tier unlocks in. Claude's scripted play (walk forward 5 s, hold the
mouse 7 s) still collects 0 kg, as at milestone 1; whether that is the script or the game is not
settled, since the full sweep-and-dump loop has not been played by hand.

### 2026-12-06: `moon-sweep-3` closed milestone 3 at 8.8 h

M3 (nine zones, the Moon Meter) started at 21:18, built and served at 23:49, reviewed with 10
findings, closed and served at 00:10: 2.9 h, no harness faults. On the served build M opens a sector
map listing nine zones, each with its own grime type, rule, required tool tier, price per kg, quota
and share of the Moon; zones 2 to 9 show as gated. Three milestones in 8.8 h; `moon-sweep-2` had one
closed at 4.81 h and was paused at 6.22 h inside its second.

### 2026-12-06: `moon-sweep-3` closed milestone 4 at 11.4 h, then crashed on a Blender script that wrote no model

M4 (combo, flick, rich patches) closed and served at 02:48 after a review of 7 findings: 2.6 h. In
M5, worker T118's Blender script finished without error and left a file at `$OUT` that is not a
binary glTF. `blender` checked only that the file existed, copied it into `assets/` and handed it to
`view_model`, whose reading of the GLB header raised `JSONDecodeError`. The turn replays on resume, so
the guard used its five resumes in seven minutes and gave up at 03:16; the hourly check found it at
03:24. About 0.6 h of clock lost, counting the 20 minutes before the first crash that the replay
repeats.

Fix: `models.is_glb` reads the four magic bytes. `blender` answers with `blender_failed` ("what it
wrote ... is not a binary .glb file") and copies nothing; `view_model` answers with the new
`pipeline/model_not_glb.txt` (Claude's draft) for a `.glb` path that is not one. The test's worker now
does both. Resumed with the guard.

### 2026-12-06: `moon-sweep-3` closed milestone 5 at 15.3 h

M5 (the Factory) restarted at 03:25 after the Blender crash, was reviewed with 6 findings at 06:36
and closed and served at 06:57: 3.5 h from the resume. No harness faults in it. The served build has
`src/factory.js`, `src/ui/build.js` and a factory block in the state (plots, machines, stores, power).
Build mode opens with Tab over a certified zone's plot, and a zone is certified at its quota (450 kg
in zone 1), so a fresh save shows nothing of M5: Claude has no picture of it and has not seen it work.
Five milestones in 15.3 h.

### 2026-12-06: `moon-sweep-3` stuck 20 minutes on a request the engine exits on

At 09:04, in M6, worker T165's context was trimmed at turn 127 and every request after it ended with
`basalt: error: iq_embed_rows: invalid argument` and an engine exit. The harness's answer to a repeated
exit is to trim the context again, which rebuilds the same request, so it failed 33 times in a row.
The harness stayed alive and kept logging, so neither the guard nor the stall alarm fired; the hourly
check found it at 09:24.

Reproduced outside the harness from the saved state (`moon-sweep-3/faults/T165-engine-exit-messages.json`
with the one-tool schema, 147K tokens): the engine exits in 2 s. The same messages without the tool
schema are accepted, and so are the same messages without the last one, the "earlier turns were
trimmed" reminder that follows the last tool result. A short last message is accepted, the full 15 KB
one is not, and adding a few words does not change it. The cause inside Basalt is not found.

Fix: on a second engine exit, a reminder that closes the history straight after a tool result is
dropped and the request is asked again (`without_reminder`); trimming is the answer only when there is
no such message. The reminder repeats the ticket, which the opening message still carries. About
0.6 h of clock lost to the loop and the diagnosis.

### 2026-12-06: `moon-sweep-3` stopped by Nick at 19.2 h, inside the review of milestone 6

Why: the project outgrew the window. Engineering's planned tickets that ended at the 150-turn cap
with checks failing, by milestone: 1 of 11, 7 of 9, 7 of 11, 8 of 10, 10 of 11, 12 of 12. Five M6
tickets profiled: the first edit lands at turn 37 to 73, one never wrote a file, each read 700 to
1,000 KB of tool output against a 258K-token window, was trimmed one to three times and read the same
files again (`src/main.js` 30 times in one ticket). The files are the cause: `design/creative/sound.md`
410 KB, `src/factory.js` 281 KB, `src/ui/hud.js` 202 KB, `src/contractor.js` 156 KB.

Comments, counted on the stop: `src/` is 1,877 KB in 24 files, 34% of its lines and 54% of its bytes
are comments (`src/ui/hud.js` 66%, `src/ui/pause.js` 63%). `tests/` is 30% comment bytes. `data/*.json`
is 985 KB, 42% of it prose under `_note`-style keys.

Where the first 10.6 h went (`tooltime.py`): model 82%, tools 16% (play 33 min at 2.9 s mean). Output
tokens 14.2M: 72% thinking, 27% code and tool arguments; creative and ux tickets 44% of output; turns
that only read or search 55 to 60%. Generation speed is the same at 200K context as at 60K (about
480 tokens per engine second).

Five milestones closed in 15.3 h (3.2, 5.9, 8.8, 11.4, 15.3 h); `moon-sweep-2` closed one in 4.81 h.
The hero is a TRELLIS mesh rigged and animated by a worker's Blender script, eight clips, used in play.
Nick, on the videos of the M3 build: "It looks real." Next: Nick asked for files kept small, by prompt
and enforced by the harness.

### 2026-12-06: plan, `moon-sweep-4`: small files and no comments

Nick: "stop it here and do a prompt change saying keep files small, and a harness change is fine to
enforce that", and of the comments, "have the harness strip them out". Claude read 26 of the 2,884
comment blocks in `moon-sweep-3`'s `src/`: 79% of comment bytes cite a design doc, 47% name a ticket,
and the few worth having (an order two calls must run in) are a sentence inside ten lines.

Changed, all in the harness and its prompts:
- `tidy.py`: after every program a worker runs, comments are taken out of each `.js` file it wrote
  (strings, template literals and regular expressions left alone; a file that parsed before and does
  not after is left as written), and the worker is told which files (`pipeline/comments_removed.txt`).
  On `moon-sweep-3`'s code this takes `src/` and `tests/` from 2,276 KB to 1,160 KB, every file still
  parses and 143 of its 144 tests pass; the one that fails reads a source file for its comments.
- A text file the studio writes is at most 32 KB. A worker that writes a bigger one is told at once
  (`pipeline/too_big.txt`), and no ticket of any discipline passes its checks while one exists. `lib/`,
  `docs/`, `assets/` and the three.js files are exempt.
- Prompt lines (Claude's drafts): `worker.txt` and `guides/code.md` say files are small and comments
  are not written; `tickets.txt` says a ticket names only what its worker has to read;
  `guides/models.md` gains the NLA-mute finding from `moon-sweep-3`'s T7.

Not changed: the `_note` prose in `data/*.json` (42% of those files), thinking, the turn cap.

Same ask, model, window and 48 h cap as `moon-sweep-3`, one run. Expected: engineering's planned
tickets finish inside their turns in every milestone (they went from 1 of 11 capped in M1 to 12 of 12
in M6), so milestones after the first take less time than `moon-sweep-3`'s 2.6 to 3.9 h and not more as
the game grows. Measured: tickets at the cap by milestone, hours per milestone, output tokens per
milestone (3.3M to 3.8M before), and what Nick sees in the served build. Idea failure: the capped share
still climbs, or the game is visibly worse for the same hours.

### 2026-12-06: `moon-sweep-4` killed at two minutes; plan, `creature-rpg`

Nick stopped `moon-sweep-4` as it started: three runs of one ask are enough for an engine that is
meant to be general, and the next run is a different game. He chose a 3D creature-collecting RPG from
three Claude offered; `creature-rpg/ask.txt` is Claude's wording. He also chose to have the notes in
the data files stripped: `tidy.unnoted` removes every key that starts with `_`, at any depth, from
`data/*.json` when it is saved and tells the worker (`pipeline/notes_removed.txt`); `creative.txt`
says a data file holds values only. On `moon-sweep-3`'s data this takes 985 KB to 622 KB (427 keys).
Its twelve test files then all fail to load, because that game also kept real figures under `_` keys
(`machines._power.formulas`, `_cell`, `_plot`) and its loader requires them. A new run is told before
it writes any, and a worker whose `_` key held a figure is told the moment it is removed.

Everything else is as planned for `moon-sweep-4`: comments stripped from `.js`, files at most 32 KB,
same model, window and 48 h cap, one run. Expected and measured as written there, against
`moon-sweep-3` as the only comparison, which is a different game: tickets at the turn cap by milestone,
hours and output tokens per milestone, and what Nick sees. New in this ask: about a dozen creatures
as rigged meshes where Moon Sweepers had one hero, turn-based battles, and menus that carry the game.

### 2026-12-06: `creature-rpg` paused by Nick at 9.1 h, inside the milestone 4 review

Run `7bc431027293` on labs commit `98af01d`, one run, no faults, no resumes. Stopped by hand (guard,
harness, `local_gpu.py auto`); state is on disk and it resumes with `pipeline.py resume creature-rpg`.
The game names itself Mirrow. Against `moon-sweep-3`, a different game on the harness before `tidy.py`:

| Milestone | `creature-rpg` closed | engineering planned tickets at the 150-turn cap | output tokens | `moon-sweep-3` closed | at the cap | output tokens |
|---|---|---|---|---|---|---|
| 1 | 2.3 h | 0 of 9 | 1.77M | 3.2 h | 1 of 11 | 3.94M |
| 2 | 5.2 h | 3 of 7 | 2.32M | 5.9 h | 7 of 9 | 3.68M |
| 3 | 6.6 h | 0 of 4 | 1.40M | 8.8 h | 7 of 11 | 3.97M |
| 4 | built 9.0 h, in review | 1 of 5 | 2.50M so far | 11.4 h | 8 of 10 | 3.51M |

No studio-written file is over 32 KB: 181 files, 1,934 KB, the largest 30 KB; `src/` and `tests/` are
79 files, 680 KB. `moon-sweep-3` at its stop (19.2 h, six milestones built) had 75 files over 32 KB,
the largest 651 KB, and 36 files in `src/` and `tests/` at 2,292 KB. Output was 8.07M tokens in 9.1 h,
0.88M an hour, against 1.34M an hour over the first 10.6 h of `moon-sweep-3`.

The capped tickets here are a different failure from the one this run was for. The two profiled (T45
the duel, T46 the throw) never read a large file: T45's 150 turns held 63 `play`, 24 `screenshot`, 28
`check_syntax` and 24 `test` calls, T46's 55, 25, 22 and 31. They ran out of turns debugging a
mechanic in the browser. The engineering fix tickets of milestones 2 and 3 also ended at 150.

Assets at 7.3 h: 23 generated meshes, 2 built in Blender, 8 rigged (player, one person, six creatures)
with 69 clips from model-written Blender scripts over a shared `riglib.py` the model wrote. The six
creatures have the same ten clip names and durations; the four quadrupeds share one motion set with
changes, so about three distinct sets.

By Claude's eye on captures of the served builds: title, third-person walk, pause, a duel with three
bars, a throw meter with pips, a "Salt Marches" banner and a prompt on being seen all appear, with no
page errors. The player stood in its bind pose in milestone 1 and not after. The creatures are the
best-looking thing; the world is a flat pale beach under a grey sky with a boat and little else. The
Ledger and party screens did not appear in a scripted capture, which may be the script. Nick has the
videos and has not played it. Verdict so far: small files and stripping held for four milestones and
the run is ahead of `moon-sweep-3` on hours and tokens at each one; one run, different game.

### 2026-12-07: `creature-rpg` resumed 03:45, paused by Nick at 16.5 h inside milestone 7

Nick gave the card back overnight. Resumed on the same code (`98af01d`; the lab commit at resume was
refused by the session's permission check, so `run.json` records `README.md` as uncommitted). No
faults, no guard resumes. Stopped by hand at 11:08 in engineering ticket T163; state is on disk.

| Milestone | closed | engineering planned tickets at the 150-turn cap | output tokens | `moon-sweep-3` closed | at the cap |
|---|---|---|---|---|---|
| 1 | 2.3 h | 0 of 9 | 1.77M | 3.2 h | 1 of 11 |
| 2 | 5.2 h | 3 of 7 | 2.32M | 5.9 h | 7 of 9 |
| 3 | 6.6 h | 0 of 4 | 1.40M | 8.8 h | 7 of 11 |
| 4 | 9.8 h | 1 of 5 | 2.96M | 11.4 h | 8 of 10 |
| 5 | 12.9 h | 3 of 7 | 3.42M | 15.3 h | 10 of 11 |
| 6 | 15.4 h | 0 of 4 | 2.63M | not closed at 19.2 h | 12 of 12 |
| 7 | open | 0 of 2 so far | 1.24M so far | | |

15.83M output tokens in 16.5 h. No studio-written file over 32 KB at any check: 365 files, 4,155 KB
at the stop, several within 300 bytes of the limit. Seven of 36 engineering planned tickets ended at
the cap across six milestones, against 45 of 64 in `moon-sweep-3`, and the count did not rise with the
milestone number. One ticket (T118, milestone 5) ended at the cap still failing its checks. The
engineering fix ticket that follows each review ended at 150 turns in milestones 2 to 6.

By Claude's eye on captures of the served builds, moving the player by setting its position: the
Ledger opens as a two-page book; a creature's "It has seen you" prompt shows in the Salt Marches; the
Cinderlands ground is red; its town has one well-made person, standing in the bind pose, and a cluster
of stalls. The milestone 5 town site, cave mouth and ward hall showed water, a bare ramp and blank
grey. Milestone 4 showed a dark band over the top half of the view that was not diagnosed. The world
throughout is untextured ground under a grey sky with few objects, far apart; the plan's scope (towns,
caves, halls, dozens of species in data) runs well ahead of what is on screen. Nick has the videos and
has not played it.

Verdict: the change this run was for worked, on one run of a different game: files stayed small, the
turn-cap rate stayed low and flat, and six milestones closed in less time than `moon-sweep-3` took for
five. What is left is not file size: tickets that run out of turns debugging in the browser, the
review-fix ticket, and a world with little in it.

### 2026-12-07: plan, `penguin-sled`: the studio on Meta's Muse Ember, `usd_cap` 40

Nick's ask, after pricing `creature-rpg`'s tokens three ways: its 16.5 h (26.2M missed input, 1,029M
cached, 15.8M output over 10,974 calls) come to about $18 at Muse Ember's list prices, $33 at
DeepSeek's peak prices and $55 on a card at $3.36 an hour. That is a replay of the local engine's
counts and its 97.5% cache hits, not a measurement. This run is the measurement: one run, a new ask
in Nick's words ("A game about penguin sledding"), no comparison run.

Entry `muse-ember` in local settings: `muse-ember-1.0` at `https://api.meta.ai/v1`, $0.10 input,
$0.004 cached input and $0.50 output per million tokens, reasoning `max` (Nick's choice, the
provider's default; `none` is refused). A request over 200K input tokens is billed at three times
those prices in full and settings hold one price, so `n_ctx` is 200,000 and no request crosses.

Harness: a label's `config.json` may now carry `max_tokens`, which replaces the harness's per-call
output cap (30,000 or the room left in `n_ctx`) on every call. Here it is 65,536, because reasoning
tokens count against the cap and the provider's window is 1M, so the cap need not fit inside `n_ctx`.

Probe before the run, three things: a tool call and its result round-trip on our request body; usage
arrives as `prompt_tokens_details.cached_tokens`, which the meter already reads; the cache hits, but
a 7.6K prompt missed at 0 s and 5 s and hit at 25 s, so turns a second or two apart may pay full
price for the newest part of the prompt. Chat Completions does not carry reasoning between turns.

Measured: dollars and hours per milestone, the cache hit rate against the local 97.5%, output and
reasoning tokens per turn, tickets at the turn cap, and what Nick sees.

### 2026-12-07: `penguin-sled` paused at 2.6 h and $3.43 to send a cache key

Nick's ask after the first numbers. At 2.36 h: $2.94, 1,465 calls, 83.6% of input tokens cached,
milestones 1 and 2 closed (about 1.1 h and 2.35 h), no faults. Input that missed the cache was $1.70
of the $2.94, more than output ($0.90), and the hit rate had not moved since 38 minutes in (84.2%).

Probe, a fresh 10K prompt repeated six times per series, one series each: with no key every call
missed for 34 s; with `prompt_cache_key` the second call hit, 2.7 s in (10,100 of 10,448); with the
key and `prompt_cache_retention` "24h" the third call hit, 7.4 s in. The provider has no way to
write a cache ahead of a call. Earlier in this section a no-key prompt hit at 25 s, so without a key
a hit is a matter of where the request lands.

Harness: for an `api` entry every request now carries `prompt_cache_key`, the run id and the
worker's name (`6a5b1645c46d-T41`), so one worker's turns share a key. Nothing the model reads
changes. Paused at 18:44 inside T41 (milestone 3), resumed on this commit; the calls before the
pause are the no-key figure and the calls after are the keyed one, in one run.

### 2026-12-07: `penguin-sled` stopped by Nick at 7.67 h and $6.99, inside milestone 6

Run `6a5b1645c46d`, Muse Ember at reasoning `max`, one run. Stopped by hand at 23:49 in engineering
ticket T99; no failed turn, no guard resume, 4,616 calls. `usd_cap` 40 was never near.

| Milestone | closed at | took |
|---|---|---|
| 1 First Descent | 1.1 h | 1.1 h |
| 2 Score the Line | 2.35 h | 1.25 h |
| 3 Bumps and Wipeouts | 3.37 h | 1.0 h |
| 4 Air and Snow | 4.9 h | 1.5 h |
| 5 Pinewood and Glacier | 6.2 h | 1.3 h |
| 6 The Whole Mountain | open at 7.67 h, 1.45 h in | |

Money: $3.05 input that missed the cache, $2.62 output, $1.31 cached input. Five milestones closed
for $6.18. Before the cache key (2.61 h): 1,607 calls, 108.1M prompt tokens, 80.9% cached, $3.43,
$1.31 an hour. After it, measured at 6.23 h: 2,373 calls, 203.5M prompt tokens, 96.1% cached, $2.74,
$0.76 an hour. No request went over 200K input tokens (largest 183,785). Four tickets ended at the
150-turn cap (T16, T27, T45, T60) of 85 worked by milestone 5's close. Every ticket's closing report
came once as bare text (`unparseable tool args`) and was still taken as the report.

The game is a 2D top-down sledder, "Pip & the Big Slide". Nick played the milestone 5 build: "This is
honestly pretty good. The biggest issue with this one so far is audio." By Claude's eye on a scripted
run of the milestone 3 build: it starts, finishes in 1:28 and shows results with no page errors; the
screens are plain white panels, the HUD covers about a third of the top of the slope, and the slope
is sparse between fish arcs.

Kept: the game as it stood at the stop is the run's game folder; the milestone 5 build is
`~/output/studio/penguin-sled`. The per-ticket snapshots in the run's `game.git` gave the game at
milestone 2's close (commit `1d617ab`, 18:28, $2.92 spent), exported to
`~/output/studio/penguin-sled-3usd`: what $3 bought.

### 2026-12-08: plan, `creature-rpg-2`: tickets one per file, workers start with their reads, documents as folders

Found in `penguin-sled` and `creature-rpg`, the evidence for this run:

- `creature-rpg` lost 99 planned tickets. A lead's milestone plan was one file,
  `design/<lead>/tickets-m<n>.json`, about 3.2 KB a ticket; at 9 to 13 tickets it went over 32 KB, the
  harness told the lead to split it, the lead moved tickets into `tickets-m5-part2.json` and the like,
  and the harness read only the first file. None of the 99 duplicates a ticket it kept. Among them:
  "Make the Tide wildkin of the Salt Marches", "Lay out The Green Reach", "Cinderhook — six places,
  seven people". The empty world that run showed is, in part, tickets never worked.
- A program's output is cut at 20,000 characters with no word that it was (`pyexec/runner.py`
  `MAX_STDOUT`), while a file may be 32 KB: 341 of 3,643 results in `penguin-sled` hit the cut, and
  workers re-read files in slices (T47: `run.js[:20000]`, then `[7000:]`, then `[4000:7500]`).
- In `penguin-sled`, a worker took a median 9 turns (p90 31) and read a median 111K characters (p90
  269K) before its first write. `design/engineering/build.md` was read 107 times by 99 workers. File
  reads are 43% of what is resent each turn, weighted by the turns left; 36% of read volume named a
  file the same worker had already touched.
- 97 of `creature-rpg`'s 170 tickets pointed workers at sections of documents (535 references such as
  animation.md `## Wildkin clips`), and its largest design documents sit at 31.6 to 32 KB.

Harness and prompts (labs only; production is unchanged):

1. A lead writes each ticket as its own file, `design/<lead>/tickets-m<n>/01-….json`, one JSON object;
   the harness takes every file in name order, and `none.json` holding `{}` says there are none.
2. The run raises the output cut to 64,000 characters and says when it was cut (`output_cut.txt`).
3. A worker's first message carries the guides, `design/engineering/build.md` for engineering, and
   every project text file its ticket names, as they stand, up to 120,000 characters; names that do
   not fit are listed. `worker.txt` no longer asks the worker to find its guide.
4. A design document is a folder with one small file per part (`worker.txt`, `tickets.txt`,
   `creative.txt`, guides `art.md` and `models.md`), so a ticket names just the parts it needs.

Run: the `creature-rpg` ask on Muse Ember, `penguin-sled`'s config (`usd_cap` 40, `n_ctx` 200,000,
`max_tokens` 65,536). One run, four changes together, so what changed cannot be split between them.
Measured: dollars and hours at each milestone's close (milestone 2 against `penguin-sled`'s $2.92, a
different game), turns and characters read before a worker's first write, tickets ending at the
150-turn cap, planned tickets per milestone against what was worked, and what Nick sees.

### 2026-12-08: `creature-rpg-2` paused at 4.8 h and $2.74: the files a ticket came with outlived every trim

T36 (milestone 2, engineering) ended at the 150-turn cap trimmed four times. Its first message, the
ticket and the files it came with, was 132K characters (about 36K tokens), and trimming keeps the
first message, so each trim left about 120K tokens of a 200K window and the next came about 13
turns later. Five of 37 workers had been trimmed by then, against 6 of 99 in all of `penguin-sled`.
The plan said a trimmed worker would get its ticket back without the files; it did not.

Harness: when a context is trimmed, the files are taken out of its first message (`Step.unbrief`),
leaving the ticket. Paused at 06:34 inside T37, resumed on this commit; trims before it are the old
behaviour.

### 2026-12-08: `creature-rpg-2` paused again at 06:52: the 64K output cut is put back to 20K

After the fix above, T37 (milestone 2, engineering) still ended at the cap, trimmed 11 times in 150
turns, its tests never written. Trimming was not the fault this time: its programs printed 30K to
50K characters a turn (line-numbered dumps of several files), 10K to 14K tokens, so after each trim
the window was full again within 6 to 10 turns and what was trimmed was read again. `penguin-sled`,
same model and window with the 20K cut, trimmed 6 of 99 workers once each. A larger cut lets a turn
read more, and the model reads all it is let.

Harness: `OUT_CHARS` back to 20,000; the note that output was cut stays. Resumed in T38. Change 2 of
this run's four is withdrawn: from here the run measures tickets one per file, the files a ticket
comes with, and documents as folders.

### 2026-12-08: `creature-rpg-2` stopped by Nick at 7.89 h and $5.21, inside milestone 3

Run `8c1e95e7cb57`, Muse Ember, one run, two pauses to fix the harness (above). Stopped by hand in
engineering ticket T58; state is on disk. The milestone 2 build is `~/output/studio/creature-rpg-2`.

| | `creature-rpg-2` | `creature-rpg` (local card) | `penguin-sled` (Muse Ember) |
|---|---|---|---|
| milestone 1 closed | 3.29 h, $1.76 | 2.3 h | 1.1 h |
| milestone 2 closed | 5.88 h, $3.84 | 5.2 h | 2.35 h, $2.92 |
| turns before a worker's first write, median (p90) | 4 (26), 49 workers | 21 (41) | 9 (31) |
| characters read by tools before it, median | 56,534 | 104,735 | 97,889 |
| planned tickets the harness dropped | 0 | 99 | 0 |
| engineering planned tickets at the 150-turn cap | 7 of 19 | 7 of 36 | |
| workers trimmed / trims | 12 of 58 / 44 | 25 of 163 / 28 | 6 of 99 / 6 |

Cache hits 95.5% of 397M prompt tokens.

What held: one file per ticket lost nothing; a worker that starts with the files its ticket names
writes sooner and reads half as much first; leads wrote design documents as folders (`style/`,
`sound/`, `animation/`). What did not: a 64K output cut (withdrawn), and the first version of the
start-up files (fixed). Neither is what limits this game now.

What limits it is trimming on a 200K window. Trimming keeps a third of the window of recent turns and
adds a summary of the whole project, 49K characters at milestone 2; after a trim an engineering worker
held about 100K tokens, and with each milestone the next trim came sooner (25 to 30 turns in milestone
2, 16 to 20 in milestone 3). T36, T37 and T38 ended at the cap without writing their tests; the
whole-game checks passed anyway, as they do not look for a ticket's tests. Nick has not played it.

Next: the trimmer, judged by turns between trims and tickets at the cap.

### 2026-12-14: plan, `dragon-rpg-1214`: the studio on DeepSeek V4.1 Flash 1214

DeepSeek replaced the model behind `deepseek-flash` today with V4.1-Flash-1214, at the same price.
Nick: run the studio on it, keep the game at $3 and at $6 spent, cap at $15. The meter counts peak
prices, so $3 is what a user's $3 buys at peak and $6 is what it buys off-peak.

The ask is `dragon-rpg`'s. `dragon-rpg-ds` ran it on 1017 at high reasoning, with a build kept at $3
and the end at $4.88. That run was on `studio.py`; this one is on `pipeline.py`, so a difference
between them is the model and the harness together. `potion-shop-9` is the only 1017 run on
`pipeline.py`, and it is a different game at low reasoning.

Config: `n_ctx` 1,000,000, reasoning `high`, as `dragon-rpg-ds` had.

Expected (Claude's draft): DeepSeek's own numbers at high effort go from about 33 to 51 on
Terminal-Bench 4.1 and 76 to 83 on DeepSWE, so fewer engineering tickets at the 150-turn cap, fewer
repairs, and at least milestone one closed by $3. It fails if milestone one is still open at $6.

Measured: milestones closed at $3, $6 and the end; tickets at the turn cap; repair tickets; hours;
cache hits; and how often a reply carried more than one tool call. DeepSeek credits 1214's speed to
parallel calls, and the harness runs the first and drops the rest, so each such reply is output paid
for and thrown away. The "Only the first tool call ran" message in `turns/` counts them.

Harness: `captures` in a label's `config.json` lists dollar marks. At each one the tree as it stood
goes to `~/output/studio/<label>-usd<mark>-wip`, and the game last served, if there is one, to
`<label>-usd<mark>`. A new run takes `lib/audio.js` from commit `934b378`, the synthesiser the
studio's prompts describe: the working tree's plays files from `generate_sound`, which the studio
does not have yet.

### 2026-12-14 to 12-15: result, `dragon-rpg-1214`

Stopped by the $15 cap at 9.82 h, inside milestone 3 of 9 ("The Sunken Wood", 24 of its 31
tickets done). No faults, no guard resumes, no repairs beyond one per milestone.

| | |
|---|---|
| at $3.00 (2.1 h) | nothing served; milestone 1's engineering tickets still running |
| milestone 1 | built $3.64 (2.45 h), reviewed 14 found, closed $5.18 (3.52 h) |
| at $6.01 (4.28 h) | milestone 1 closed, the same tree as its close |
| milestone 2 | built $8.60 (5.6 h), reviewed 12 found, closed $9.93 (6.45 h) |
| at $15.00 | milestone 2 served; milestone 3 as it stood in `dragon-rpg-1214-wip` |
| spend at peak | $15.00: about $8.04 output (6.70M), $3.38 uncached input (11.26M), $3.32 cached (554M) |
| cache | 98.0% of prompt tokens |
| calls | 4,256; 86 tickets; longest 140 turns, none at the 150 cap |
| replies over the 30K output limit | 7, each retried |
| dropped parallel calls | 8 "Only the first tool call ran" in `turns/`, so at most 8 replies |
| images | not metered; the image server was up 76 min in 74 windows (an upper bound, it idles warm) |

Against the expectation: milestone 1 was not closed by $3 but was by $6, so the stated failure did
not happen. A $3 user at peak gets nothing served; off-peak $3 buys milestone 1 closed. Each closed
milestone cost $4.75 to $5.18 on the meter. The review caught real faults both times (a shop that
could not sell, an invisible wall, Wren hidden behind buildings, ugly repeating ground) and the fix
tickets reported them fixed. One was not: the north gate sign is still cut off by the warning
after 0.13 s. UX could not edit `src/sim/speech.js`, the refusal told it to use `send_message`,
which the pipeline does not have, and engineering's fix ticket missed it and said all was fixed.
The refusal text in `prompts/events/not_yours.txt` is from `studio.py` and is wrong in the pipeline.

Parallel calls, the thing DeepSeek credits for 1214's scores, barely happened here: 8 in 4,256.

Claude's look at the town, not a play-through: building and character art strong and of one style;
the town floats on a flat dark void with each building on its own grey rectangle, the cobble
repeats, the spawn steps are a blank slab. Nick has not played it.

Kept: `~/output/studio/dragon-rpg-1214-usd3-wip`, `-usd6`, `-usd6-wip`, `-m1-prereview`,
`-m1-closed`, `-m2-prereview`, `-m2-closed`, the end as served (`dragon-rpg-1214`) and as it stood
(`-wip`).
