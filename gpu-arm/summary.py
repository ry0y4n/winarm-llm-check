"""Summarize results/*.json into a Markdown table (stdout)."""

import glob
import json

print("| model | task | ok checks | gen tok/s | prompt tok/s | seconds | finish |")
print("|---|---|---|---|---|---|---|")
for path in sorted(glob.glob("results/*.json")):
    r = json.load(open(path, encoding="utf-8"))
    for t in r["tasks"]:
        if "error" in t:
            print(f"| {r['label']} | {t['id']} | ERROR {t['error'][:60]} | | | | |")
            continue
        c = t["checks"]
        bools = [v for v in c.values() if isinstance(v, bool)]
        extra = {k: v for k, v in c.items() if not isinstance(v, bool)}
        ok = f"{sum(bools)}/{len(bools)}" + (f" {extra}" if extra else "")
        print(f"| {r['label']} | {t['id']} | {ok} | {t['gen_tps']} | {t['prompt_tps']} | {t['seconds']} | {t['finish_reason']} |")
