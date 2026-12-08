# blender-astronaut — can the local models build and animate a character in Blender?

Status: single-run
Control: none. `studio` runs `moon-sweep` and `moon-sweep-2` (2026-12-04/05) are what it is for: their
hero is a flat image on a billboard, and no milestone in either plan would ever replace it.

## Purpose

Nick, 2026-12-05: giving a model Blender is producing good results for other people; our animation
path for meshes is not shipped (TRELLIS needs a rig bolted on, SkinTokens dropped limbs on 3 of 5
characters, Kimodo's text encoder is a Meta model). A model that writes bpy builds the armature
itself and keys the animation in the same script, on CPU, with nothing to licence. The question is
whether Qwen4-35B-A3B and Qwen3.8 Flash-Next can do it at all.

## Hypothesis

Each model, given one task and a loop that shows it Blender's errors and then a picture of its
file, produces a GLB with a skinned astronaut and three named animations that three.js loads.
Measured: rounds to a script that runs, whether the skin and all three clips are in the file, and
what Nick thinks of the picture. Idea failure: no script that runs inside ten rounds, or a file
with no usable animation.

## Setup

`trial.py <llama-swap model id> <folder>`, run from the repo root with `PYTHONPATH=src` and the
repo's venv. The task is `task.txt`; `error.txt` and `review.txt` are the two replies the loop
sends. Blender 5.1.2 runs each script headless inside bubblewrap: no network, the home folder
hidden, only the round's folder writable. The picture is `viewer.html`: the GLB in three.js (the
game's renderer), four views at rest and four moments of each clip. Ten rounds at most, three
picture reviews at most, 60,000 output tokens a reply. All three prompt files are Claude's drafts.

## Log

### 2026-12-05: one run on each model

Two harness faults first, both Claude's, both runs kept and not counted: a 30,000-token cap cut
Qwen4 off mid-script (`qwen4-cut30k/`), and the viewer returned blank pictures because the
headless browser drops its GL context after load and the page drew once, so Qwen4 reviewed three
empty images (`qwen4-blind/`). The viewer now redraws once the context has settled.

| | Qwen4-35B-A3B (`qwen4/`) | Qwen3.8 Flash-Next (`flashnext/`) |
|---|---|---|
| First script that ran | round 3 (two bpy API errors) | round 1 |
| Ended | said DONE at round 5 | third review used at round 4 |
| Wall time, output tokens | 290 s, 126K | 704 s, 182K |
| Final script | 644 lines | 734 lines |
| Skin | 1, 15 joints | 1, 15 joints |
| Clips | idle, hop, sweep, 45 channels each | idle, hop, sweep, 4 to 9 channels |
| three.js | loaded from its first file | first file would not load ("Invalid typed array length"), fixed in round 2; round 2 lay on its back, fixed in round 3 |

Both files show a recognisable astronaut in the asked colours, standing on the ground, with a
tucked-leg hop and a sweeping right arm. Qwen4's has a faceted helmet with a wraparound visor and
is the more toy-like; Flash-Next's is taller and thinner with jointed limbs and a small visor slot.
Qwen4's errors were calls that changed in Blender 5 (`primitive_icosphere_add`, `Action.fcurves`,
`Mesh.vertex_groups`). Verdict: works, on one ask. Nick has the two sheets and has not judged them.

### 2026-12-05: the same run on DeepSeek V4.1 Flash

Nick asked for it as a check against the hosted model. `trial.py deepseek-4.1 deepseek` calls the
entry's API directly. A first attempt with the entry's 32,000-token cap spent all of it thinking and
returned no script (`deepseek-cut32k/`, not counted); rerun at 60,000.

Ran on its first script, and three.js loaded it. Four rounds (the three reviews all used), 509 s,
139K output tokens, about $0.20 at peak rates. Skin 1 with 15 joints; hop, idle and sweep at 45
channels each. The best of the three by eye: big round helmet with a large dark visor, chunky
body, rounded hands, backpack; the hop crouches, rises with the legs tucked and the arms out, and
lands; the sweep moves the brush across the front of the body. Nick has the sheet.

### 2026-12-05: plan, rig a TRELLIS mesh by script

Nick, on hearing the idea: "try that". The scripted astronaut is flat primitives; a TRELLIS mesh is
detailed and textured and has no skeleton. If the model can write the armature, the weights and the
clips for a mesh it is handed, one character gets both. `trial.py <model> <folder> <mesh.glb>` now
shows the model what Blender measures of the mesh (`measure.py`: objects, bounds, twelve height
slices) with a picture of it, and asks for `rigged.glb` (`rig_task.txt`, `rig_review.txt`, Claude's
drafts). Mesh: `labs/rig-lab/meshes/troll.glb`, a TRELLIS mesh from 2026-09-04 in an A-pose (the
knight from the same set is near-black and unreadable in the picture). Clips asked: idle, walk,
attack. Model: Qwen4-35B-A3B, one run. Expected weak point: automatic weights failed on TRELLIS
meshes in September. Idea failure: no file with a skin inside ten rounds, or a skin that tears the
mesh when it moves.

### 2026-12-05: Qwen4 rigged the TRELLIS troll

`troll-qwen4/`. Five rounds, 135 s of model time, 46.8K output tokens: two bpy API errors
(`Action.fcurves` again, then an armature with no animation data), one file with a single unnamed
clip, then a file with all three, then DONE after one look at it. Final script 302 lines.
`rigged.glb` is 3.6 MB: one skinned mesh, 15 joints, idle, walk and attack at 45 channels each, the
texture intact, the size in three.js unchanged from the input. The script does not use Blender's
automatic weights; it writes its own from each vertex's distance to the bones.

By Claude's eye on the sheet: the troll looks the same at rest as the input; the walk lifts each
leg in turn; the attack swings the right arm forward and down. The arms stay stretched out to the
sides in idle and walk, as in the A-pose it was given, so it walks like a scarecrow. No tearing is
visible at sheet size, which is too small to rule it out. Verdict: works, on one mesh. Nick has the
sheet.

## Outcome
