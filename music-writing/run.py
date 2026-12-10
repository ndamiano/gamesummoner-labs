"""One composition: the model writes a mido program from brief.txt, we run it, check the MIDI and
render it through FluidR3_GM. A failing program gets its error back, up to FIX_ROUNDS times."""
import json
import re
import subprocess
import sys
import time
import urllib.request
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from lib.paths import OUTPUT, bootstrap  # noqa: E402

bootstrap()
from config.settings_manager import read_settings  # noqa: E402

LOCAL = "http://127.0.0.1:5001/v1"
SETTINGS = HERE.parents[1] / "src/config/settings.json"
USD_CAP = 1.0
FIX_ROUNDS = 3
SF2 = "/usr/share/sounds/sf2/FluidR3_GM.sf2"
VENV_PY = HERE / ".venv/bin/python"
MAJOR = {0, 2, 4, 5, 7, 9, 11}


def target(entry_name, reasoning=None):
    entry = read_settings(SETTINGS)["llm"][entry_name]
    api = entry.get("api") or {}
    wanted = reasoning or entry["reasoning"]
    effort = (api.get("effort") or {}).get(wanted, wanted)
    return {"entry": entry_name, "model": entry["model"], "url": api.get("base_url", LOCAL),
            "key": api.get("api_key"), "reasoning": effort, "max_tokens": entry["max_tokens"],
            "usd_per_mtok": api.get("usd_per_mtok")}


def cost(usage, prices):
    if not prices:
        return 0.0
    cached = ((usage.get("prompt_tokens_details") or {}).get("cached_tokens")
              or usage.get("prompt_cache_hit_tokens") or 0)
    missed = (usage.get("prompt_tokens") or 0) - cached
    return (missed * prices["input"] + cached * prices["cached_input"]
            + (usage.get("completion_tokens") or 0) * prices["output"]) / 1e6


def chat(tgt, messages, log):
    body = {"model": tgt["model"], "messages": messages, "max_tokens": tgt["max_tokens"],
            "reasoning_effort": tgt["reasoning"]}
    if tgt["reasoning"] == "none":
        body["chat_template_kwargs"] = {"enable_thinking": False}
    headers = {"Content-Type": "application/json"}
    if tgt["key"]:
        headers["Authorization"] = "Bearer " + tgt["key"]
    req = urllib.request.Request(tgt["url"] + "/chat/completions", json.dumps(body).encode(),
                                 headers)
    t = time.time()
    with urllib.request.urlopen(req, timeout=3600) as r:
        resp = json.load(r)
    msg = resp["choices"][0]["message"]
    log.write(json.dumps({"seconds": round(time.time() - t, 1), "usage": resp.get("usage"),
                          "finish": resp["choices"][0].get("finish_reason"),
                          "reasoning": msg.get("reasoning_content") or msg.get("reasoning"),
                          "content": msg.get("content")}) + "\n")
    log.flush()
    return msg.get("content") or "", resp.get("usage") or {}, time.time() - t


def code_of(reply):
    blocks = re.findall(r"```(?:python)?\n(.*?)```", reply, re.S)
    return max(blocks, key=len) if blocks else None


def run_program(code, out):
    (out / "compose.py").write_text(code)
    (out / "song.mid").unlink(missing_ok=True)
    try:
        p = subprocess.run([str(VENV_PY), "-I", "compose.py"], cwd=out, capture_output=True,
                           text=True, timeout=120)
    except subprocess.TimeoutExpired:
        return "the program ran for 120 seconds without finishing"
    if p.returncode != 0:
        return (p.stderr or p.stdout)[-4000:]
    if not (out / "song.mid").exists():
        return "the program finished but wrote no song.mid"
    return None


def inspect(mid_path):
    import mido
    mid = mido.MidiFile(mid_path)
    notes, programs, tempos = [], {}, set()
    for track in mid.tracks:
        for m in track:
            if m.type == "program_change":
                programs.setdefault(m.channel, set()).add(m.program)
            elif m.type == "set_tempo":
                tempos.add(round(mido.tempo2bpm(m.tempo), 1))
            elif m.type == "note_on" and m.velocity > 0:
                notes.append((m.channel, m.note))
    pitched = [n for c, n in notes if c != 9]
    pcs = Counter(n % 12 for n in pitched)
    fit = max((sum(pcs[(p + r) % 12] for p in MAJOR), r) for r in range(12)) if pitched else (0, 0)
    return {"seconds": round(mid.length, 1), "tracks": len(mid.tracks), "bpm": sorted(tempos),
            "programs": {c: sorted(p) for c, p in sorted(programs.items())},
            "notes": len(notes), "drum_hits": len(notes) - len(pitched),
            "channels_used": sorted({c for c, _ in notes}),
            "pitch_range": [min(pitched), max(pitched)] if pitched else None,
            "in_best_diatonic_set": round(fit[0] / len(pitched), 3) if pitched else None}


def render(out, seconds):
    subprocess.run(["fluidsynth", "-ni", "-q", "-r", "44100", "-F", "song.wav", SF2, "song.mid"],
                   cwd=out, check=True, capture_output=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "song.wav", "-q:a", "5",
                    "song.ogg"], cwd=out, check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-t", str(seconds), "-i", "song.wav",
                    "-filter_complex", "[0]asplit[a][b];[a][b]concat=n=2:v=0:a=1", "-q:a", "5",
                    "loop_twice.ogg"], cwd=out, check=True)


def main(label, entry_name, reasoning=None, brief="brief.txt"):
    tgt = target(entry_name, reasoning)
    out = OUTPUT / "labs/music-writing" / label
    out.mkdir(parents=True, exist_ok=False)
    prompt = (HERE / "prompt.txt").read_text().replace("{brief}", (HERE / brief).read_text())
    messages = [{"role": "user", "content": prompt}]
    rounds, total_s, usage_sum, error, usd = [], 0.0, Counter(), None, 0.0
    with open(out / "calls.jsonl", "w") as log:
        for attempt in range(FIX_ROUNDS + 1):
            reply, usage, secs = chat(tgt, messages, log)
            usd += cost(usage, tgt["usd_per_mtok"])
            total_s += secs
            usage_sum.update({k: v for k, v in usage.items() if isinstance(v, int)})
            code = code_of(reply)
            error = run_program(code, out) if code else "no ```python block in the reply"
            rounds.append({"seconds": round(secs, 1), "completion_tokens": usage.get("completion_tokens"),
                           "error": error})
            print(f"round {attempt}: {secs:.0f}s, {usage.get('completion_tokens')} tok, "
                  f"{'ok' if not error else error.splitlines()[-1][:200]}", flush=True)
            if not error:
                break
            if usd >= USD_CAP:
                print(f"stopped at ${usd:.3f}, cap ${USD_CAP}", flush=True)
                break
            messages += [{"role": "assistant", "content": reply},
                         {"role": "user", "content": f"Running it failed:\n\n{error}\n\n"
                                                     "Reply with the whole corrected program."}]
    result = {"entry": entry_name, "model": tgt["model"], "reasoning": tgt["reasoning"],
              "max_tokens": tgt["max_tokens"], "usd": round(usd, 4), "rounds": rounds,
              "llm_seconds": round(total_s, 1), "usage": dict(usage_sum)}
    if not error:
        result["midi"] = inspect(out / "song.mid")
        if result["midi"]["seconds"] <= 600:
            render(out, result["midi"]["seconds"])
    (out / "result.json").write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:5])
