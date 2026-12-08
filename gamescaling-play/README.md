# gamescaling-play

Status: single-run (prepared 2026-11-17, not yet run)
Control: the play gate as it ships (`src/maestro/codegen/play_gate.py`, gate seat on local
Flash-Next) on the same build; the owner's hand verdicts in `../jev-play-probe/runs.txt`.

## Purpose

The play gate is the only part of the pipeline that plays a game. Each session costs up to ten
reasoning calls with screenshots plus a verdict call on the gate seat, and it runs again after
every fix round. The game keeps running while the model thinks, so each press lands on a frame
that is seconds old, and the session makes about ten presses in total. Pods bill per second, so
a cheaper session leaves more of a build's time for the steps that improve the game.

jev-play-probe (2026-10-14) tried a fast model as the judge only. It caught dead 2D games and made
no false alarms on games that play. It could not read first-person camera motion from two frames,
and it read a drifting starfield as player movement. The harness still chose every press.

GameScaling (THUSI-Lab, arXiv 2610.28698, Apache-2.0) is a family of Qwen3.5 checkpoints trained
on 1,600 h of keyboard-and-mouse gameplay. These are the released checkpoints from the scaling
study behind miHoYo's Gamer (arXiv 2611.18397). Each call takes the current frame plus up to five
earlier frames and actions, and returns the next 200 ms of input: six 33 ms key groups and one
mouse move. Its system prompt takes the game's name, rules and key bindings, so it can be pointed
at a generated game. Gamer's instruction-tuned and RL models are not released, and neither is
Streaming-vLLM, the serving engine behind its ~20x latency cut, so this runs on plain vLLM.

## Hypothesis

Run 1 asks one question: can a GameScaling checkpoint drive one of our games? Judging the
session is a later arm, not this run.

Build: `f78fd2e54349` (lib platformer). The owner says it plays: platforms are reachable,
stomps and coins work. It starts from a START button. A/D or the arrows move, Space jumps, and
E/Enter is action (`game/lib/input.js`).

Measured, against the play gate's own session on the same build:
- **Serving:** per-decision latency on the 5090. Under 200 ms keeps up with the game in real
  time. Over that, the frame it acts on is stale, as the gate's are now, but less so.
- **Parse rate:** the share of replies that parse to an action. Unparsed replies become no-ops.
- **Drive:** does it click START and leave the title? Does it press every documented key at
  least once? Does it reach the first coin or the first enemy? These are read from the recorded
  frames and the action log.
- **Cost:** GPU-seconds for a 60 s session against the gate's session, both on the 5090.

Works: it leaves the title, presses all the documented keys, and gets further in the level than
the gate's ten presses, in fewer GPU-seconds.
Idea failure: it never clicks START, mashes keys our games don't bind, or stays stuck on the first
screen. That would mean training on commercial 3D games doesn't carry over to small generated
browser games.

If run 1 works, the next arm is a judge over the session: either the gate's verdict call on
sampled frames plus the action log, or JEV's before/after questions on the presses. Then the
battery is the 14 builds in `../jev-play-probe/runs.txt`, against the owner's verdicts.

## Setup

Not yet built. What it needs:

1. **Checkpoint:** `GameScaling-9B-S3` (S3 mixes Minecraft with other games; S1 is Minecraft
   only). 18.8 GB bf16 fits one 5090. Also download the client repo, `THUSI-Lab/GameScaling`:
   prompts, `gamescaling/` client, `scripts/serve_vllm.sh`.
2. **Serving:** vLLM ≥ 0.17 in its own venv, not the repo's. Before any run, check that the wheel
   has sm_120 kernels and the `Qwen3_5ForConditionalGeneration` arch. Serve with the shipped
   chat template and `skip_special_tokens: false`, max-model-len 32768, at most 8 images. Nothing
   else may hold the card (`scripts/local_gpu.py`). Other labs come first.
3. **Driver** `play.py <run_id> --seconds 60`. It reuses the error gate's `_serve` and the
   browser setup from `play_gate.play`, including the `pageerror` handler and the network fence.
   Each step:
   - screenshot the page;
   - call `GameScalingPolicy.act`;
   - run its six 33 ms key groups with Playwright. A key held into the next group stays held;
     the mouse move is per-mille of the viewport. `keymaps.py` maps names to browser keys.
   It logs per-step latency, the raw reply, the parsed action and the frame. GameScaling's
   actions have no absolute click, so START is reached by moving the mouse and pressing LB.
4. **Prompt:** `prompts/system_prompt_template.txt` from the client repo, left byte-exact. The
   rules are the build's request text; the key bindings for run 1 are in
   `keys/f78fd2e54349.txt`. In prod, both would come from the design's UX section.
5. **Control:** `play_gate.play(game_dir, request)` on the same build with the gate seat on local
   Flash-Next. Log the wall time and GPU time of each call.

Frames, actions and timings go to `~/output/gamescaling-play/<run_id>/<arm>/`. Keep them off
tmpfs.

## Log

2026-11-17: lab prepared. Checkpoints, prompt format and action format are read from the
GameScaling-9B-S3 model card. Streaming-vLLM is "coming soon" in RainBowLuoCS/Gamer. vLLM is not
in the repo venv. Run 1's build is on disk with its `game/` intact.

## Outcome
