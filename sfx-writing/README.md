# sfx-writing

Status: done
Control: `lib/audio.js` sound calls (`tone`, `noise`, `sound`), the only effects any game has had;
`docs/experiments.md` "The audio candidates" for MOSS-SoundEffect, the diffusion route, not built.

## Purpose

`labs/music-writing` (2026-12-09): every model tried wrote music Nick heard as "much better than
what we have". Nick, 2026-12-10, asked whether Qwen4-35B-A3B can make sounds that are not music,
"like a sword slash". The experiments.md audio entry argued a model-written synth beats a diffusion
pod for short game sounds and never tried it.

## Hypothesis

Asked for a set of game sound effects, Qwen4-35B-A3B writes a numpy program that synthesizes each
from scratch, and the sounds are recognizably what the brief names. Measured: whether the program
runs (fix rounds), and per sound length, peak, RMS and clipped share (a silent or square-clipped
file shows here); LLM seconds and tokens; Nick's ear on `reel.ogg`.

Idea failure: the program cannot be made to run in 3 fix rounds, or Nick cannot tell what most
sounds are meant to be.

## Setup

`brief.txt`: five one-shots written by Claude (sword slash, sword hit, grass footstep, coin pickup,
explosion), each with a name, a character line and a length; no studio game asked for a sword.
`prompt.txt`: one Python program, numpy and the standard library only, writing `<name>.wav` per
sound. Model by settings `llm` entry (`qwen4-35b`: `xhigh`, 50,000, local 5090 via llama-swap), the
same fix loop and $1 cap as `labs/music-writing`.

    python3 -m venv .venv && .venv/bin/pip install numpy
    .venv/bin/python run.py <label> <settings llm entry>   # writes ~/output/labs/sfx-writing/<label>/

Output: `compose.py`, one WAV per sound, `reel.ogg` (all five in brief order, a second apart),
`calls.jsonl`, `result.json`.

## Log

**2026-12-10, `action-set-qwen4-1`.** Qwen4-35B-A3B (`qwen4-35b`, `xhigh`). Ran first time, no
fix round: 76 s, 26.0K output tokens. All five WAVs at the asked length (0.30, 0.40, 0.15, 0.30,
1.5 s), 44.1 kHz mono 16-bit, peaks 0.62 to 0.89, none silent, nothing clipped. The program is a
small DSP kit (seeded white noise, biquad filters, percussive envelopes, pitch glides, soft
drive) and one function per sound; the slash is band-passed noise swept up and down plus four
inharmonic partials for the metal edge and low-passed noise for weight. Awaiting Nick's ear on
`reel.ogg`.

**2026-12-10, Nick's ear on `action-set-qwen4-1`** (not blind: he had read the list and the slash
description first). Slash and hit "will make sense with an animation"; footstep "I don't really get /
like"; coin fine; explosion fine. "Given that these will all be with animation / actions, it seems
fine." Next: the same brief on DeepSeek V4.1 Flash and Muse Ember, $1 cap each.

**2026-12-10, `action-set-deepseek-1` and `action-set-muse-1`.** Both ran first time, no fix round,
all five WAVs at the asked lengths, none silent or clipped. DeepSeek V4.1 Flash (`high`): 52 s,
15.1K output tokens, $0.018 at peak prices; every sound normalized to peak 0.88. Muse Ember (`max`):
34 s, 11.6K output tokens, $0.006; peaks 0.45 (footstep) to 0.92. Reels sent to Nick with only the
order named. Awaiting his ear.

**2026-12-10, reopened: thinking off.** Nick, on the Private-game cost of composing (~$0.14 to
$0.45 a piece on a rented card, nearly all of it reasoning): "How different are the sounds with
thinking off?" `run.py` takes an optional third argument that replaces the entry's reasoning; for
`none` it also sends `chat_template_kwargs: {enable_thinking: false}`, since llama.cpp ignores
effort `none`. One run per model on the same brief: Qwen4-35B and Flash-Next and DeepSeek at
`none`, Muse Ember at `minimal` (it refuses `none`).

**2026-12-10, thinking off, effects.** Qwen4-35B: 4.7 s, 2.7K tokens (26K thinking on). DeepSeek:
12 s, 2.1K tokens, $0.0026 (was $0.018); three sounds peak at 1.0. Muse at `minimal`: 9.4 s, 2.5K
tokens, $0.0013 (134 reasoning tokens). All first time, all five at length, none silent. Flash-Next
did not run (Basalt out of host RAM, see music-writing). Sent with only the model named.

## Outcome

Works. Every model tried wrote something Nick judged good enough to put in a game and much better
than `lib/audio.js`, at about a cent per piece on an API model. Not shipped yet: next is a sound
tool for the build and one game built with it. `docs/experiments.md`, 2026-12-09 to 12-10.

Thinking off (2026-12-10): about the same quality on every model by Nick's ear, the one worse Muse
song judged variance after a second run, at 10 to 20 times less time and money (Qwen4 music 7.6 s
against 149 s). Thinking off is the choice for the sound tool.
