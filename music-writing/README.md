# music-writing

Status: single-run
Control: none. Every game so far plays `music.start(seed)` from `lib/audio.js`, a seeded chiptune
(`labs/music`, Purpose). Nothing has ever asked a model to compose.

## Purpose

`penguin-sled` (labs/studio, 2026-12-07) is the best studio game yet, and Nick named audio its
biggest fault. Its creative lead asked for "a playful marimba-style melody over a simple, springy
accompaniment with light brass-style accents" and got the `lib/audio.js` chiptune, which has no
marimba or brass. `labs/music` plans rendered music (ACE-Step); Nick, 2026-12-09, wants to know
first that the model the studio runs locally, Qwen4-35B-A3B, can *write* music at all, before any
integration.

## Hypothesis

Asked for a piece from a studio brief, Qwen4-35B-A3B writes a mido program whose MIDI file, played
through a General MIDI soundfont (FluidR3_GM: real marimba, brass, drums), is a coherent piece that
fits the brief. Measured: whether the program runs (and fix rounds needed), length, instruments,
note count, share of pitched notes inside one diatonic set (a key check), LLM seconds and tokens,
and Nick's ear on the whole piece and on the loop seam (`loop_twice.ogg`).

Idea failure: the program cannot be made to run in 3 fix rounds, or it runs and Nick hears noise,
no tune, nothing like the brief, or a seam that jars.

## Setup

`brief.txt` is `penguin-sled`'s `design/creative/sound-m1.md` §7 nearly verbatim, plus one line of
game context. Removed: "chiptune" and "played through the synth audio library", both artefacts of
`lib/audio.js`. `prompt.txt` asks for one Python program writing `song.mid` with `mido` for a GM
soundfont. Model `qwen4-35b-a3b-official-basalt` on the local 5090 via llama-swap :5001, reasoning
`xhigh`, `max_tokens` 50,000, the `qwen4-35b` settings entry's values. One call, plus up to three
fix rounds that hand back the error.

    python3 -m venv .venv && .venv/bin/pip install mido
    .venv/bin/python run.py <label>     # writes ~/output/labs/music-writing/<label>/

Output: `compose.py`, `song.mid`, `song.ogg`, `loop_twice.ogg` (the piece twice, cut at the MIDI
length so soundfont reverb tail does not hide the seam), `calls.jsonl` (with reasoning),
`result.json`.

## Log

## Outcome
