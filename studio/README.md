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

## Outcome

One run, `cats` (`6a4b385c7a09`), "a tower defense game where cats defend a fish market", Flash-Next
on the local 5090. Paused by Nick at 16.6 h of the 48 h box, played, and called finished. About
6000 turns; 30 tickets accepted, 13 withdrawn, 13 still open. No score given.

**What came out.** One map, 5 cats (3 from wave 1, one at wave 4, one at wave 7), 4 pests, 10
waves, no sound, no menu, upgrades in the data and not reachable in play. Nick, after playing:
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
