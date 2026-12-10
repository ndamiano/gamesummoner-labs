# music-writing

Status: done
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
    .venv/bin/python run.py <label> <settings llm entry> [reasoning] [brief file]     # writes ~/output/labs/music-writing/<label>/

Output: `compose.py`, `song.mid`, `song.ogg`, `loop_twice.ogg` (the piece twice, cut at the MIDI
length so soundfont reverb tail does not hide the seam), `calls.jsonl` (with reasoning),
`result.json`.

## Log

**2026-12-09 18:02, `bunny-slope-1`.** Ran after two fix rounds: round 0 (104 s, 45.3K tokens)
`TypeError` in its own note parser, round 1 (21 s) its own assert that bar 1 sums to 4 beats
failed (6.0), round 2 (24 s) ran. 149 s of LLM time, 73.2K output tokens in all. The plan it wrote:
F major, 112 BPM, 56 bars in sections A A' B B' C A'' D, ~120 s; acoustic bass, two marimbas
(melody and off-beat chinks), pizzicato, brass section, celesta, French horn pad, shaker and
tambourine on GM drums. 1,833 notes, every pitched note inside one diatonic set.

The file it wrote was 16,504 s long. Two timing bugs, both in the program, neither raising an
error, so the fix loop never saw them: `BEAT = 60/BPM*TPB` (257 ticks, though the file's tempo
already makes a beat 480 ticks) and `ticks(at_beat * BEAT)` where `ticks()` already multiplies by
`BEAT`. Hand-fixed copy, those three lines only: `~/output/labs/music-writing/bunny-slope-1-handfix`,
120.2 s, as planned. The harness check that would have caught it: the MIDI's length against the
brief's. Awaiting Nick's ear on the hand-fixed copy.

**2026-12-09 18:17, `bunny-slope-flashnext-1`.** Same brief, prompt and settings,
`qwen3.8-flash-next-basalt` (the `qwen-flash-next` entry: `xhigh`, 50,000). Ran after two fix
rounds, both mido API misuse (`delta_time` instead of `time`): 226 s, 101 s, 152 s; 479 s of LLM
time, 97.2K output tokens. No timing bug: 115.2 s, exactly its plan (48 bars at 100 BPM, C major).
Smaller and plainer than Qwen4's: three chords (C, F, G) in six 8-bar sections, marimba melody,
brass section, electric bass and GM drums, 1,574 notes, all in key. Played as written, no hand fix.
Awaiting Nick's ear.

**2026-12-09, plan: DeepSeek V4.1 Flash and Muse Ember.** Nick's ask. `run.py` now takes a settings
`llm` entry and uses its endpoint, key, reasoning (through the entry's effort map) and
`max_tokens`: `deepseek-4.1` (`high`, 32,000) and `muse-ember` (`max`, 65,536). Each run stops
asking once it has spent $1 at the entry's prices (a call can cost at most $0.04).

**2026-12-09, `bunny-slope-deepseek-1` and `bunny-slope-muse-1`.** Both ran first time, no fix
round, and both play as planned. DeepSeek V4.1 Flash: 84 s, 26.5K output tokens, $0.032; 72 bars
at 104 BPM, 166.2 s; two marimbas, trumpet, tuba, drums; 2,022 notes, all in key. Muse Ember: 133 s,
31.6K output tokens, $0.016; 64 bars at 110 BPM in C major, 139.6 s, sized so the loop does not
repeat inside a 90 to 150 s run; two marimbas (lead and chords), acoustic bass, trumpet, trombone,
drums; 1,877 notes, all in key; ends on G to resolve into the loop. Awaiting Nick's ear on all four.

**2026-12-09, Nick's ear on all four.** "All of the music is fine. Nothing is like 'damn this is
amazing' but all of it is like 'dang, that's much better than what we have.'" Cost per piece: DeepSeek
$0.032 at peak prices (run at 23:24 UTC, inside the off-peak window, so about $0.016 billed); Muse
Ember $0.016; on a rented card at $3.36 an hour, Qwen4-35B's 149 s is $0.14 and Flash-Next's 479 s is
$0.45. Verdict: works, on every model tried.

**2026-12-10, reopened: thinking off.** Nick, on the Private-game cost of composing (~$0.14 to
$0.45 a piece on a rented card, nearly all of it reasoning): "How different are the sounds with
thinking off?" `run.py` takes an optional third argument that replaces the entry's reasoning; for
`none` it also sends `chat_template_kwargs: {enable_thinking: false}`, since llama.cpp ignores
effort `none`. One run per model on the same brief: Qwen4-35B and Flash-Next and DeepSeek at
`none`, Muse Ember at `minimal` (it refuses `none`).

**2026-12-10, thinking off, music.** No reasoning tokens on Qwen4 or DeepSeek (0 reported, no
reasoning text); Muse at `minimal` still spent 568. All three ran first time, all in key (Qwen4
98%). Qwen4-35B: 7.6 s, 4.3K tokens (73K thinking on), 147.3 s, 1,026 notes, marimba, bass,
trumpet, celesta. DeepSeek: 13 s, 4.6K tokens, $0.0056 (was $0.032), 61.0 s, 631 notes, six
programs. Muse: 14.5 s, 3.2K tokens, $0.0017 (was $0.016), 142.2 s, 1,696 notes. Flash-Next did not
run: Basalt refused to load (`--resident-budget-gib 28.0 too high: 21.7 GiB free`) with Minecraft
holding 24 GB of host RAM; both requests got 503 twice. Sent to Nick with only the model named.

**2026-12-10, Nick's ear on thinking off.** "Muse *song* is much worse with thinking off, every other
sound / song are approximately the same quality. I think the muse might just be variance. The cost
differential makes thinking off the choice though." Next: one more Muse `minimal` music run, to
see whether that was variance.

**2026-12-10, `bunny-slope-muse-minimal-2`.** Same brief, Muse `minimal`. Ran first time: 10.7 s,
3.6K tokens, $0.0018; 102.9 s, 713 notes, marimba, bass and drums, 91.6% of pitched notes in one
key (the least of any run). Sent with only the run named.

**2026-12-10, Nick's ear on the second Muse run.** "The second one is much much better. I think it's
just variance."

**2026-12-10, plan: five moods.** Nick: "We should generate 5 songs with different sentiments." So
far every piece answered one cheerful brief. `briefs/` holds five more, written by Claude, each a
different game and mood: `boss` (tense, minor, driving), `grief` (sad, sparse piano), `eerie`
(atmosphere, unresolved), `victory` (triumphant fanfare), `cozy` (warm, calm acoustic). `run.py`
takes the brief as an optional fourth argument. Thinking off, on the two models a game would use:
Qwen4-35B (Private) and DeepSeek V4.1 Flash (Quality). Measured: does each piece fit its mood, by
Nick's ear, told only which mood each was asked for.

**2026-12-10, five moods, thinking off.** DeepSeek all first time, 9 to 18 s, $0.003 to $0.008
each. Qwen4 needed fix rounds on all five (boss 1, cozy 1, victory 1, eerie 3, grief 3), every
one mido misuse (`MetaMessage` iterated, `ticks_per_second`, key `'am'`); victory's first draft
alone was 39.7K tokens. Lengths: boss DeepSeek 45.7 s / Qwen4 10.0 s (4 bars, no tempo set);
grief 92.3 / 71.1 s; eerie 73.8 / 313.2 s; victory 21.8 / 64.9 s; cozy Qwen4 53.3 s. Key share
0.82 to 1.0 (eerie lowest, as asked). Two timing faults that ran without error: DeepSeek's cozy is
3,434.7 s, its seven tracks ending between 122K and 1.98M ticks, not rendered; Qwen4's eerie has
tracks ending between 18 and 115K ticks, rendered as is. Same class as Qwen4's first music run:
the harness must check the file's length and that its tracks end together. Nine sent to Nick named
by mood and model.

**2026-12-10, Nick's ear on the moods (halfway through).** "They all seem fine... we're already
worlds ahead of where we were, but several of them are quiet as heck. But they all seem to fit."
Measured (EBU R128 integrated): boss -24.0 / -27.0 LUFS (DeepSeek / Qwen4), victory -24.9 / -24.5,
cozy Qwen4 -38.6, eerie -36.5 / -60.3, grief -51.4 / -54.8; the first bunny-slope pieces -33.6 to
-33.9. A 36 dB spread, the soft moods quietest. The model writes MIDI velocities and channel
volumes for the feel of the piece, not for a level. Fix belongs to the harness: render, then
loudness-normalize every piece to one target (ffmpeg `loudnorm`, -18 LUFS, true peak -1.5 dB);
all nine land at -17.2 to -18.7. Normalized copies of the five quietest sent.

**2026-12-10, loudness target.** Nick on the -18 LUFS copies: "much better, I would prefer to
normalize them a little lower, as playing music too loud is NOT good." Target moved to -23 LUFS
(the EBU R128 broadcast level), true peak -2 dB: all nine at -22.2 to -23.7. Three sent to check.

**2026-12-10, Nick on -23 LUFS:** "yep, this is right."

## Outcome

Works. Every model tried wrote something Nick judged good enough to put in a game and much better
than `lib/audio.js`, at about a cent per piece on an API model. Not shipped yet: next is a sound
tool for the build and one game built with it. `docs/experiments.md`, 2026-12-09 to 12-10.

Thinking off (2026-12-10): about the same quality on every model by Nick's ear, the one worse Muse
song judged variance after a second run, at 10 to 20 times less time and money (Qwen4 music 7.6 s
against 149 s). Thinking off is the choice for the sound tool.

Five moods (2026-12-10): every piece fit the mood it was asked for, by Nick's ear ("we're already
worlds ahead of where we were"). What the harness must do around the model, from this lab: check a
piece's length against the ask and that its tracks end together (two programs ran clean and wrote
57-minute and 4.6-hour files), and normalize every render to -23 LUFS, true peak -2 dB (as written,
pieces ranged -24 to -60 LUFS). Next: `generate_sound` in the build harness.
