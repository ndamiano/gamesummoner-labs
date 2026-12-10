"""One set of sound effects: the model writes a synthesis program from brief.txt, we run it and
check each WAV. A failing program gets its error back, up to FIX_ROUNDS times."""
import json
import re
import subprocess
import sys
import time
import urllib.request
import wave
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from lib.paths import OUTPUT, bootstrap  # noqa: E402

bootstrap()
from config.settings_manager import read_settings  # noqa: E402

LOCAL = "http://127.0.0.1:5001/v1"
SETTINGS = HERE.parents[1] / "src/config/settings.json"
USD_CAP = 1.0
FIX_ROUNDS = 3
VENV_PY = HERE / ".venv/bin/python"


def target(entry_name, reasoning=None):
    entry = read_settings(SETTINGS)["llm"][entry_name]
    api = entry.get("api") or {}
    wanted = reasoning or entry["reasoning"]
    effort = (api.get("effort") or {}).get(wanted, wanted)
    return {"model": entry["model"], "url": api.get("base_url", LOCAL), "key": api.get("api_key"),
            "reasoning": effort, "max_tokens": entry["max_tokens"],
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


def wanted_names():
    return re.findall(r"^- `([a-z_]+)`", (HERE / "brief.txt").read_text(), re.M)


def run_program(code, out, names):
    (out / "compose.py").write_text(code)
    for n in names:
        (out / f"{n}.wav").unlink(missing_ok=True)
    try:
        p = subprocess.run([str(VENV_PY), "-I", "compose.py"], cwd=out, capture_output=True,
                           text=True, timeout=120)
    except subprocess.TimeoutExpired:
        return "the program ran for 120 seconds without finishing"
    if p.returncode != 0:
        return (p.stderr or p.stdout)[-4000:]
    missing = [n for n in names if not (out / f"{n}.wav").exists()]
    if missing:
        return "the program finished but wrote no " + ", ".join(f"{n}.wav" for n in missing)
    return None


def inspect(path):
    with wave.open(str(path)) as w:
        rate, width, channels, frames = (w.getframerate(), w.getsampwidth(), w.getnchannels(),
                                         w.getnframes())
        raw = w.readframes(frames)
    dtype = {1: np.uint8, 2: np.int16, 4: np.int32}[width]
    x = np.frombuffer(raw, dtype).astype(np.float64)
    x = (x - 128) / 128 if width == 1 else x / float(2 ** (8 * width - 1))
    x = x.reshape(-1, channels).mean(axis=1)
    return {"seconds": round(frames / rate, 3), "rate": rate, "bits": 8 * width,
            "channels": channels, "peak": round(float(np.abs(x).max()), 3),
            "rms": round(float(np.sqrt((x ** 2).mean())), 4),
            "clipped_share": round(float((np.abs(x) > 0.999).mean()), 4)}


def reel(out, names):
    """All sounds in brief order, one second of silence between them."""
    args = []
    for n in names:
        args += ["-i", f"{n}.wav"]
    parts = "".join(f"[{i}]aresample=44100,aformat=channel_layouts=mono,apad=pad_dur=1[a{i}];"
                    for i in range(len(names)))
    joined = "".join(f"[a{i}]" for i in range(len(names)))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args, "-filter_complex",
                    f"{parts}{joined}concat=n={len(names)}:v=0:a=1", "-q:a", "5", "reel.ogg"],
                   cwd=out, check=True)


def main(label, entry_name, reasoning=None):
    tgt = target(entry_name, reasoning)
    names = wanted_names()
    out = OUTPUT / "labs/sfx-writing" / label
    out.mkdir(parents=True, exist_ok=False)
    prompt = (HERE / "prompt.txt").read_text().replace("{brief}", (HERE / "brief.txt").read_text())
    messages = [{"role": "user", "content": prompt}]
    rounds, total_s, usage_sum, error, usd = [], 0.0, Counter(), None, 0.0
    with open(out / "calls.jsonl", "w") as log:
        for attempt in range(FIX_ROUNDS + 1):
            reply, usage, secs = chat(tgt, messages, log)
            usd += cost(usage, tgt["usd_per_mtok"])
            total_s += secs
            usage_sum.update({k: v for k, v in usage.items() if isinstance(v, int)})
            code = code_of(reply)
            error = run_program(code, out, names) if code else "no ```python block in the reply"
            rounds.append({"seconds": round(secs, 1),
                           "completion_tokens": usage.get("completion_tokens"), "error": error})
            print(f"round {attempt}: {secs:.0f}s, {usage.get('completion_tokens')} tok, "
                  f"{'ok' if not error else error.splitlines()[-1][:200]}", flush=True)
            if not error or usd >= USD_CAP:
                break
            messages += [{"role": "assistant", "content": reply},
                         {"role": "user", "content": f"Running it failed:\n\n{error}\n\n"
                                                     "Reply with the whole corrected program."}]
    result = {"entry": entry_name, "model": tgt["model"], "reasoning": tgt["reasoning"],
              "usd": round(usd, 4), "rounds": rounds, "llm_seconds": round(total_s, 1),
              "usage": dict(usage_sum)}
    if not error:
        result["sounds"] = {n: inspect(out / f"{n}.wav") for n in names}
        reel(out, names)
    (out / "result.json").write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:4])
