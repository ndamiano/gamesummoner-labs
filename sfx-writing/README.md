# sfx-writing

Status: single-run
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

## Outcome
