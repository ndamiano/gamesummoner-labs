# sound-deps

Status: done
Control: the lab render path (`labs/music-writing`): apt fluidsynth, FluidR3_GM, ffmpeg.

## Purpose

`generate_sound` needs to render MIDI, encode Ogg and measure loudness on the prod image
(`python:3.12-slim`). Installed the obvious way, measured in that image with caches cleaned and
numpy already present: apt `fluidsynth` 243 MB (it pulls pipewire, pulse, jack, SDL2), apt
`ffmpeg` 211 MB, `fluid-soundfont-gm` 141 MB, pip `soundfile` 5 MB, pip `mido` 1 MB. About 600 MB.
Nick: fine with new dependencies "if they're light weight".

## Hypothesis

fluidsynth built from source with every audio driver off is a few MB and renders the same files;
`soundfile` (Ogg Vorbis) plus our own BS.1770 loudness code replaces ffmpeg; and a smaller
soundfont may pass Nick's ear. Measured: the stripped build's size and shared libraries, and Nick's
ear on three pieces through three soundfonts, blind (A/B/C).

## Setup

`build-fluidsynth.sh` builds image `gs-fluidsynth-min`: fluidsynth master, CMake with alsa, pulse,
jack, pipewire, sdl, oss, dbus, readline, libsndfile, libinstpatch, ladspa, openmp, network,
midishare and systemd all off, stripped, copied into a fresh `python:3.12-slim`. Renders to raw
s16 (`-T raw -O s16`), which needs no libsndfile.

Fonts: A = FluidR3_GM (141 MB, MIT), B = TimGM6mb (5.7 MB, GPL-2), C = GeneralUser GS v2.0.3
(31 MB, own licence: free for any use including commercial; its author cannot vouch for every
sample's origin, none from commercial packs). Pieces: `mood-victory-deepseek`, `mood-grief-qwen4`,
`mood-cozy-qwen4` from `labs/music-writing`, each rendered with the stripped build and normalized
to -23 LUFS. Output `~/output/labs/sound-deps/listen/<piece>-<A|B|C>.ogg`.

## Log

**2026-12-10.** Stripped build: 1,004 KB installed (`libfluidsynth.so.3.6.3` 750 KB), FluidSynth
2.6.3, links only libc, libm, libstdc++ and libgcc_s; no glib. Rendered every piece through every
font. All nine at -22.2 to -23.5 LUFS. Sent blind to Nick.

**2026-12-10, Nick's ear (blind).** "Cozy qwen B I don't like, grief all sound fine, victory all
sound fine, with a *slight* bias against B." B is TimGM6mb (5.7 MB, GPL-2): out. A (FluidR3_GM,
141 MB, MIT) and C (GeneralUser GS, 31 MB) were not told apart.

**2026-12-10, Nick's pick.** "I could hear a difference, but I would say they were both fine. I think
C is fine given this." GeneralUser GS it is.

## Outcome

Sound on prod: fluidsynth built with no audio drivers (1 MB), pip `mido` and `soundfile` (6 MB),
GeneralUser GS (31 MB), loudness measured by our own code. About 38 MB, against about 600 MB for apt
fluidsynth, ffmpeg and FluidR3.
