"""Run tasks.json against a running llama-server and save results.

usage: python3 bench.py <label> <sampling-json> [port]
Writes results/<label>.json. Only the standard library is used.
"""

import json
import re
import sys
import time
import urllib.request

label, sampling = sys.argv[1], json.loads(sys.argv[2])
port = sys.argv[3] if len(sys.argv) > 3 else "8080"
tasks = json.load(open("tasks.json", encoding="utf-8"))


def ask(prompt):
    body = {"messages": [{"role": "user", "content": prompt}], "max_tokens": 8192, **sampling}
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}/v1/chat/completions",
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=3600) as r:
        res = json.load(r)
    return res, time.time() - t0


def norm(s):
    return re.sub(r"[\s,，、％%]", "", s or "")


def check(task, answer):
    a, e, out = answer or "", task["expect"], {}
    if task["id"] == "T1":
        out["says_not_written"] = "記載なし" in a
    elif task["id"] == "T2":
        na = norm(a)
        out["best_2026"] = e["best_2026"] in a
        out["best_2026_total"] = str(e["best_2026_total"]) in na
        out["worst"] = e["worst"] in a
        out["worst_pct"] = str(abs(e["worst_pct"])) in na
        out["best_growth"] = e["best_growth"] in a
        out["best_growth_pct"] = str(abs(e["best_growth_pct"])) in na
    elif task["id"] == "T3":
        for k, v in e.items():
            out[k] = v in a
    elif task["id"] == "T4":
        try:
            j = json.loads(a.strip())
            out["json_only"] = True
            out["date"] = e["date"] in str(j.get("date", ""))
            out["place"] = e["place"] in str(j.get("place", ""))
            out["attendees"] = all(n in json.dumps(j.get("attendees", []), ensure_ascii=False) for n in e["attendees"])
            out["decisions_n"] = len(j.get("decisions", []))
        except Exception:
            out["json_only"] = False
    elif task["id"] == "T5":
        out["chars"] = len(a.strip())
        out["within_200"] = len(a.strip()) <= e["max_chars"]
        out["desu_masu"] = ("です" in a) or ("ます" in a)
    return out


results = {"label": label, "sampling": sampling, "tasks": []}
for t in tasks:
    try:
        res, sec = ask(t["prompt"])
        m = res["choices"][0]["message"]
        tim = res.get("timings", {})
        row = {
            "id": t["id"],
            "seconds": round(sec, 1),
            "finish_reason": res["choices"][0].get("finish_reason"),
            "prompt_tokens": tim.get("prompt_n"),
            "prompt_tps": round(tim.get("prompt_per_second", 0), 1),
            "gen_tokens": tim.get("predicted_n"),
            "gen_tps": round(tim.get("predicted_per_second", 0), 1),
            "reasoning": m.get("reasoning_content"),
            "answer": m.get("content"),
            "checks": check(t, m.get("content")),
        }
    except Exception as ex:  # keep going: a failure is a result too
        row = {"id": t["id"], "error": repr(ex)}
    results["tasks"].append(row)
    print(label, t["id"], {k: row.get(k) for k in ("seconds", "gen_tps", "finish_reason", "checks", "error")}, flush=True)

json.dump(results, open(f"results/{label}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
