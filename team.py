import time
from agent import client, MODEL, cost_eur
LOG=[]

LAST = {}

def ask(role, prompt):
    start = time.time()
    resp = client.messages.create(model=MODEL, max_tokens=16000, messages=[{"role": "user", "content": prompt}])
    if resp.stop_reason == "max_tokens":
        print(f"!! {role} was CUT OFF at {resp.usage.output_tokens} tokens")
    text= "".join(b.text for b in resp.content if b.type =="text")
    row = {"role": role, "in": resp.usage.input_tokens, "out": resp.usage.output_tokens,
            "eur": cost_eur(resp.usage), "sec": time.time() - start }
    LOG.append(row)
    print(f"{role:10} | in {row['in']:5} out {row['out']:5} | €{row['eur']:.5f} | {row['sec']:.1f}s")
    return text

DATA = open ("penguins_dq.csv", encoding="utf-8").read()

def chain():
    issues = ask("find", "Here is a CSV. Each line starts with its row number. List every data-quality problem, one line per row: row | column | problem, e.g. '51 | body_mass_g | negative'. Never put several rows on one line. " + slice_data(HEADER))
    LAST["found"] = issues
    if "|" not in issues:
        return "stopped at find: no list came back\n" + issues[:600]
    ranked = ask("rank","Group these data-quality findings by type and rank the groups by impact on an analysis of penguin body size. Keep the row numbers " + issues)
    return ask("write", "Write a short data-quality report. Start with a 2-3 sentence executive summary: verdict, key numer, next step. Then the groups, with row numbers " + ranked)

import json
from concurrent.futures import ThreadPoolExecutor

lines  = open("penguins_dq.csv", encoding="utf-8").read().splitlines()
HEADER = lines[0].split(",")
ROWS   = [l.split(",") for l in lines[1:]]

def slice_data(cols):
    idx = [HEADER.index(c) for c in cols]
    out = ["row," + ",".join(cols)]
    for n, r in enumerate(ROWS, start=1):
        out.append(f"{n}," + ",".join(r[i] for i in idx))
    return "\n".join(out)

def parse_json(text):
    return json.loads(text[text.find("{"): text.rfind("}") + 1])

def run_worker(w):
    return w["name"], ask(w["name"],
        w["instructions"] + "\nEach line starts with its row number. List every data-quality "
        "problem, one line per row: row | column | problem, e.g. '51 | body_mass_g | negative'. "
        "Never put several rows on one line.\n\n" + slice_data(w["columns"]))

def orchestrator():
    plan = parse_json(ask("plan",
        f"You plan a data-quality review of a CSV with {len(ROWS)} rows and columns {HEADER}.\n"
        "First rows:\n" + "\n".join(lines[1:6]) + "\n\n"
        "Split the columns between exactly 2 workers. Reply with JSON only: "
        '{"workers": [{"name": "...", "columns": [...], "instructions": "..."}]}'))

    for w in plan["workers"]:
        bad = [c for c in w["columns"] if c not in HEADER]
        if bad:
            raise RuntimeError(f"plan uses unknown columns: {bad}")
    missing = set(HEADER) - {c for w in plan["workers"] for c in w["columns"]}
    if missing:
        print("WARNING: no worker checks", missing)

    with ThreadPoolExecutor() as pool:
        found = list(pool.map(run_worker, plan["workers"]))

    notes = "\n\n".join(f"## {name}\n{text}" for name, text in found)
    LAST["found"] = notes
    return ask("merge", "Write a data-quality report from these workers' findings. Start with a "
               "2-3 sentence executive summary: verdict, key number, next step. Then the problems "
               "grouped by type, with row numbers. Say if anything looks incomplete.\n\n" + notes)

if __name__ == "__main__":
    #report = chain()
    t0 = time.time()
    report = orchestrator()
    print(report)
    print(f"TOTAL €{sum(r['eur'] for r in LOG):.5f} | {len(LOG)} calls | "
          f"model time {sum(r['sec'] for r in LOG):.0f}s | wall {time.time() - t0:.0f}s")