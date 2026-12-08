"""Five small calls to the qwen4-max entry in settings, shaped as the api worker sends them (one
tool, no streaming): plain, with reasoning_effort, with enable_thinking, then one long system
prompt sent twice for the implicit cache. Prints status, finish reason, tool call, reasoning length
and usage for each. A few cents."""
import json
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib.paths import bootstrap

bootstrap()
from config import llm_models

ENTRY = "qwen4-max"
TOOLS = [{"type": "function", "function": {
    "name": "write_file", "description": "Write a file.",
    "parameters": {"type": "object", "required": ["path", "content"],
                   "properties": {"path": {"type": "string"}, "content": {"type": "string"}}}}}]
ASK = "Write hello.txt containing the single word hello. Use the tool."
LONG = "You build small browser games. " + "Keep every file under 300 lines. " * 600
VARIANTS = [("plain", {}, "You build small browser games."),
            ("reasoning_effort", {"reasoning_effort": "high"}, "You build small browser games."),
            ("enable_thinking", {"enable_thinking": True}, "You build small browser games."),
            ("cache first", {}, LONG),
            ("cache second", {}, LONG)]


def main():
    entry = llm_models.entry(ENTRY)
    api = entry["api"]
    for name, extra, system in VARIANTS:
        body = {"model": entry["model"], "max_tokens": 2000, "tools": TOOLS, **extra,
                "messages": [{"role": "system", "content": system},
                             {"role": "user", "content": ASK}]}
        r = requests.post(f"{api['base_url'].rstrip('/')}/chat/completions", json=body, timeout=300,
                          headers={"Authorization": f"Bearer {api['api_key']}"})
        if r.status_code != 200:
            print(f"{name}: {r.status_code} {r.text[:400]}")
            continue
        out = r.json()
        choice, message = out["choices"][0], out["choices"][0]["message"]
        print(f"{name}: finish={choice.get('finish_reason')} "
              f"tool_call={bool(message.get('tool_calls'))} "
              f"reasoning_chars={len(message.get('reasoning_content') or '')} "
              f"usage={json.dumps(out.get('usage'))}")


if __name__ == "__main__":
    main()
