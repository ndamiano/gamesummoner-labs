"""Asks each studio seat, with its real system prompt, who owns a situation and what it thinks of the director's ticket list; one model call each, no run."""
import json
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import studio as lab

SEATS = (lab.DIRECTOR, *lab.LEADS)
OUT = HERE / "raw.jsonl"


def own(name, **slots):
    out = (HERE / f"{name}.txt").read_text(encoding="utf-8").strip()
    for key, value in slots.items():
        out = out.replace("{" + key + "}", str(value))
    return out


def system(seat):
    hours = lab.BUDGET // 3600
    if seat == lab.DIRECTOR:
        parts = [lab.text("system/director", hours=hours), lab.text("system/studio", seat=seat, hours=hours)]
    else:
        parts = [lab.text(f"system/lead_{seat}"), lab.text("system/studio", seat=seat, hours=hours)]
    return "\n\n".join([*parts, lab.text("system/acting")])


def chat(seat, messages, cap):
    body = {"model": "qwen3.8-flash-next-basalt", "max_tokens": cap,
            "messages": [{"role": "system", "content": system(seat)}, *messages]}
    request = urllib.request.Request("http://localhost:5001/v1/chat/completions", json.dumps(body).encode(),
                                     {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=1800) as reply:
        return json.load(reply)["choices"][0]["message"].get("content") or ""


def parsed(reply):
    start, end = reply.find("{"), reply.rfind("}")
    try:
        return json.loads(reply[start:end + 1])
    except ValueError:
        return None


def keep(row):
    with OUT.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(row["part"], row["seat"], row.get("n", ""), "ok" if row["json"] else "UNPARSED", flush=True)


def situation(job, part="situation", question="question"):
    seat, n, line, ask = job
    reply = chat(seat, [{"role": "user", "content": own(question, ask=ask, situation=line)}], 3000)
    keep({"part": part, "seat": seat, "n": n, "situation": line, "reply": reply, "json": parsed(reply)})


def again(job):
    situation(job, "no_director_work", "question_no_director_work")


def plan(ask_n, ask):
    opening = lab.text("task/opening_director", ask=ask)
    reply = chat(lab.DIRECTOR, [{"role": "user", "content": opening + "\n\n" + own("plan_question")}], 12000)
    plan = parsed(reply)
    keep({"part": "plan", "seat": lab.DIRECTOR, "n": ask_n, "ask": ask, "reply": reply, "json": plan})
    if not plan:
        return
    tickets = "\n\n".join(f"{t.get('id')} for {t.get('to')}: {t.get('title')}\n{t.get('what')}\nFinished when: {t.get('done')}"
                          f"\nAfter: {', '.join(t.get('after') or []) or 'nothing'}" for t in plan.get("tickets", []))

    def review(seat):
        reply = chat(seat, [{"role": "user", "content": own("review_question", ask=ask, tickets=tickets)}], 8000)
        keep({"part": "review", "seat": seat, "n": ask_n, "reply": reply, "json": parsed(reply)})
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(review, lab.LEADS))


def main():
    asks = (HERE / "asks.txt").read_text(encoding="utf-8").strip().splitlines()
    lines = (HERE / "situations.txt").read_text(encoding="utf-8").strip().splitlines()
    done = {(r["part"], r["seat"], r["n"]) for r in map(json.loads, OUT.read_text().splitlines())} if OUT.exists() else set()
    jobs = [(seat, n, line, asks[0]) for n, line in enumerate(lines, 1) for seat in SEATS
            if ("situation", seat, n) not in done]
    if sys.argv[1:]:
        split = [int(n) for n in sys.argv[1:]]
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(again, [(seat, n, lines[n - 1], asks[0]) for n in split for seat in SEATS]))
        return
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(situation, jobs))
    for n, ask in enumerate(asks, 1):
        if ("plan", lab.DIRECTOR, n) not in done:
            plan(n, ask)


main()
