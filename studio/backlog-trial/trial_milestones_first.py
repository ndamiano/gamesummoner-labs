"""Asks the model for a whole game's milestones from a premise, then, in a fresh context, for the tickets of each."""
import json
import pathlib
import requests

HERE = pathlib.Path(__file__).parent
ENTRY = json.loads((HERE.parents[2] / "src/config/settings.json").read_text())["llm"]["deepseek-4.1"]
PRICE = {"in": 0.30, "cached": 0.006, "out": 1.20}


def ask(prompt):
    api = ENTRY["api"]
    r = requests.post(f"{api['base_url'].rstrip('/')}/chat/completions", timeout=900,
                      headers={"Authorization": f"Bearer {api['api_key']}"},
                      json={"model": ENTRY["model"], "messages": [{"role": "user", "content": prompt}],
                            "reasoning_effort": "high", "max_tokens": 32000})
    r.raise_for_status()
    body = r.json()
    u = body["usage"]
    cached = u.get("prompt_cache_hit_tokens", 0)
    usd = ((u["prompt_tokens"] - cached) * PRICE["in"] + cached * PRICE["cached"] + u["completion_tokens"] * PRICE["out"]) / 1e6
    return body["choices"][0]["message"]["content"], u, usd


premise = (HERE / "premise.md").read_text()
milestones, u1, c1 = ask((HERE / "milestones.txt").read_text().format(premise=premise))
(HERE / "milestones-3.md").write_text(milestones)
tickets, u2, c2 = ask((HERE / "tickets.txt").read_text().format(premise=premise, milestones=milestones))
(HERE / "tickets-3.md").write_text(tickets)
print(json.dumps({"milestones": u1, "tickets": u2, "usd": round(c1 + c2, 4)}))
