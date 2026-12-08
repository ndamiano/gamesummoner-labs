# music

Status: planned
Control: every game the studio and the one-shot builder have made so far, all of which play
`music.start(seed)` from `lib/audio.js`; `labs/model-owned-audio` (2026-10-22, the builder writing
its own WebAudio, still awaiting a listen); the ACE-Step and MOSS measurements in
`docs/experiments.md` ("Two candidates were installed locally").

## Purpose

Nick, 2026-11-20, playing `labs/studio` run `potion-shop-2`: "do we have a library for music? It
seems everything is the same and all kinda mediocre". We do, and it is the cause. Every game is
seeded with the same 182-line `lib/audio.js`, whose music is one call, `music.start(seed)`: "a
looping chiptune from the seed; every integer is a different tune". It has square, saw and triangle
voices and no instruments, so a potion shop at dusk and a space shooter get the same bleeps with a
different number. The frontier-ceiling battery said the same a month earlier: "Our sound thing kinda
sucks, the audio in our games are bad".

The model to make real music is already on the card and already measured. ACE-Step 1.5 (MIT, code
and weights) runs through ComfyUI's own nodes on the path the image worker uses, and makes 60 s of
music in 1.8 s to 5.6 s warm. What has never been done is the part that decides it: nobody has
listened to its music inside one of our games.

## Hypothesis

Draft, mine, for Nick to reword. Music rendered by ACE-Step from a short brief per scene, written
from the game's own design, sounds like it belongs to that game, and Nick prefers it to the
chiptune.

First run, one game, no build: take the kept `potion-shop-2` game, write a brief for each of its
scenes from what its creative lead already decided (`design/creative/sound.md`), render each on
ACE-Step turbo, and put the files in a copy of the game in place of `music.start`. Nothing else in
the game changes.

Measured: Nick's ear, the copy against the original, scene by scene; seconds to render each track;
whether the loop point can be heard.

An idea failure: the music does not fit the scene it was briefed for, the loop seam is plain on
every track, or Nick prefers the chiptune.

Not in the first run, and only worth doing if it passes: the studio asking for music itself (a
`music` kind beside image and mesh in `generate_media`, the ladder already written out in
`docs/experiments.md`), sound effects (MOSS, which needs its own server), and whether music and an
image model can share the card.

## Setup

Known before the first run, from `docs/experiments.md`:

- Weights are in `~/comfy/mess-with-comfy/models`: `acestep_v1.5_turbo`, `_base`, `_xl_turbo_bf16`,
  `_xl_sft_bf16`, text encoders `qwen_0.6b/1.7b/4b_ace15`, `ace_1.5_vae`.
- 60 s warm on the 5090: turbo-1.7b with the planner off 1.8 s at 12.7 GB; turbo-1.7b 4.3 s at
  20.4 GB; xl_turbo-4b 5.6 s at 29.3 GB. Length is linear in time, 30 to 120 s with no cliff. Whether
  the planner (`generate_audio_codes`) is worth its 2.5 times is an ear question, so the first run
  renders each brief both ways.
- ComfyUI needs `--use-pytorch-cross-attention` for ACE-Step on this card, and caches a graph it has
  seen, so each render needs its own seed and an unload between configs.
- ComfyUI writes MP3 or Opus itself. The box has no ffmpeg.
- Local ComfyUI is started under `labs/rig-lab/safe -m 30G`, one model on the card at a time, and
  not while a studio run is using it for art.

The command and the briefs are written when the run is set up.

## Log

## Outcome
