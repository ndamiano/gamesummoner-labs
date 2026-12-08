# qwen4-max-seat — a Steam store blurb with Qwen4-Max in every llm seat

Status: planned (waiting on a Qwen Cloud API key)
Control: prod run `836056bcdc01` (2026-11-15, same ask, `deepseek-4.1` in every seat, full chain).
Also `docs/experiments.md` 2026-10-18 and 2026-10-30 (frontier models in the llm seat: Opus 8–9,
DeepSeek V4.1 Flash 6.25–7, Flash-Next 4 with the harness held fixed).

## Purpose

An ask on prod was the store blurb of a recent, well-reviewed Steam co-op incremental game with
its tags in front, 60 words. The run succeeded for $1.20 and the core loop works (walk to the first
zone, sweep, dust lands in the bag), but it is nowhere near the store page it was asked to match:

- Zero asset files. Design decision D11 ruled "Zero external files", so the builder never called
  `generate_media`. About 90 code-built primitives, six canvas textures.
- "Up to 16 players" was ruled to one player plus 15 bots.
- First-frame defects: the title logo stays on screen during play, `?` where the hand-drawn font
  has no glyph, HUD elements overlapping, a player about 20 px tall (10 px out in the zones).
- Dust is flat discs, not mounds, and a pile does not visibly shrink when swept.

The frontier labs already say the model is the gap with the harness held fixed. Qwen4-Max is a
hosted model at $1.50 in / $0.075 cached in / $4.50 out per million tokens. Replaying the control
run's tokens at those prices gives $6.13 against $1.20 actual, which is over the $3.00 grant and
over the $5 credit. This lab asks what that 5× buys on the same ask.

`control/` (local only, images are not tracked) holds four frames of the control game and the
store page it was aiming at.

## Hypothesis

**What changes.** Every llm seat (design, build, gate, assets, worldgen) calls the `qwen4-max`
entry over Qwen Cloud's OpenAI-compatible API. Nothing else: the prod prompts, the full chain
(design write, JEV decisions, stage plan, staged build), tools, gates and the 200-step cap are the
working tree's. JEV stays on the local card, as do images and meshes.

**Measured.**

| | Control (`deepseek-4.1`) | This run |
|---|---|---|
| Nick's score, played blind against `control/steam_page.png` | not scored | |
| `generate_media` calls / asset files | 0 / 0 | |
| "Up to 16 players" ruling | 1 player + 15 bots | |
| First-frame defects from the list above | 4 of 4 | |
| Builds (design / build / fix) | 1 / 10 / 2 | |
| llm jobs, failed | 439, 0 | |
| Cost | $1.20 (DeepSeek peak rates) | |
| Cache hit rate on input | 96.2% | |
| Input / output / reasoning tokens | 26.4M / 605K / 348K | |
| Wall time | 2 h 05 min | |

**Expected.** A visibly better first frame and a design that does not rule art out, for $6–7. The
number that decides whether this model is worth more labs is Nick's score: it should clear the
control by a full point or more on his scale to justify five times the cost.

**Idea failure.** The same class of game (primitives only, the same HUD defects) at five times the
price. Or a cost that runs into the $12 grant because the implicit cache does not hit, which makes
the model unaffordable on this harness regardless of quality.

## Setup

One hosted run. Estimated $6–7, capped at $12 by the run's grant (`GRANT_CREDITS = 4` in
`build.py`). The cap is deliberately above prod's $3.00 so the run finishes and the log can say
where a prod grant would have stopped it.

1. Create a key at https://home.qwencloud.com/api-keys.
2. Add the entry to `src/config/settings.json` under `llm`, with the key in `api_key`:

       "qwen4-max": {
         "model": "qwen4-max",
         "n_ctx": 131072,
         "max_tokens": 32000,
         "reasoning": "high",
         "slots": 4,
         "api": {
           "base_url": "https://ap-southeast-1.maas.qwencloudapi.com/compatible-mode/v1",
           "api_key": "",
           "usd_per_mtok": {"input": 1.5, "cached_input": 0.075, "output": 4.5}
         }
       }

   `n_ctx`, `max_tokens`, `reasoning` and `slots` are the `deepseek-4.1` entry's, to hold the
   harness fixed. The model's own window is 1M.
3. Probe before spending on a build:

       venv/bin/python labs/qwen4-max-seat/probe.py

   It answers the three things the model page does not:
   - Does the endpoint accept `reasoning_effort`, which is what the api worker sends? The page
     documents `enable_thinking` in the body instead, and the worker has no way to send that.
   - Does thinking work without streaming? The worker does not stream.
   - Does the implicit cache hit on a repeated prefix, and does it report the hit in
     `usage.prompt_tokens_details.cached_tokens`, the field billing reads?

   If `reasoning_effort` is refused, add `"effort": {"none": "none"}` to the `api` block so the
   worker drops it, and the run goes at the provider's default thinking. If thinking only comes
   with `enable_thinking`, that is a worker change and gets decided before the run, not during.
4. Put `"qwen4-max"` first in every list under `seats`, restart `run.py`, then:

       venv/bin/python labs/qwen4-max-seat/build.py

   It refuses to start unless a public run lands on `qwen4-max` in every seat. It writes `run.txt`
   and `build.json` (status, minutes, cost, tokens, cache hit rate, builds, jobs).
5. Restore `seats` and restart `run.py`. While `qwen4-max` is first, every public run on this box
   is billed by Qwen Cloud.

Watch the first twenty llm jobs. A cache hit rate under 80% there means the run is heading for the
cap: pause it and log that instead of spending the grant.

The ask is `ask.txt`, the control run's ask word for word. It is kept local (ignored by git, like
`control/`): it is a user's request, which the privacy note says we do not share, and its text is
another studio's store copy, which is not ours to put under this repo's license.

## Log

**2026-11-16.** Lab written, nothing run. `build.py` checked against current settings: it refuses
to start, every seat still resolves to `deepseek-4.1`. Prices and endpoint read from
https://www.qwencloud.com/models/qwen4-max?region=ap-southeast-1 the same day; the page shows no
tiered pricing by context length.

## Outcome
