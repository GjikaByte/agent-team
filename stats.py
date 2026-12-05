import csv, statistics
from collections import Counter
from team import ask, lines, HEADER, parse_json, LOG
from truth import answer_key, score
from hard import hard_key

def get_plan():
    plan = parse_json(ask("plan",
        f"You plan data-quality checks for a CSV with columns {HEADER}.\n"
        "First rows:\n" + "\n".join(lines[1:21]) + "\n\n"
        "Do not give limits or allowed values: code will measure them from the data. Only say "
        "what to check. Reply with JSON only:\n"
        '{"numeric": [cols], "categorical": [cols], "group_by": "col or null", '
        '"combos": [[col, col]]}\n'
        "numeric: columns to check for outliers. categorical: columns to check for rare, "
        "misspelled values. group_by: a column whose categories have different normal ranges "
        "for the numeric columns. combos: pairs of columns where some combinations should "
        "not exist."))
    cols = plan["numeric"] + plan["categorical"] + [c for p in plan["combos"] for c in p]
    if plan.get("group_by"):
        cols.append(plan["group_by"])
    bad = [c for c in cols if c not in HEADER]
    if bad:
        raise RuntimeError(f"plan uses unknown columns: {bad}")
    return plan

def check_stats(plan, path, k=3, rare=3):
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    found, seen = {}, {}
    flag = lambda n, msg: found.setdefault(n, []).append(msg)

    for col in plan["categorical"]:
        counts = Counter(r[col] for r in rows if r[col])
        for n, r in enumerate(rows, start=1):
            if r[col] and counts[r[col]] < rare:
                flag(n, f"{col} rare value {r[col]!r} (seen {counts[r[col]]}x)")

    for a, b in plan["combos"]:
        counts = Counter((r[a], r[b]) for r in rows if r[a] and r[b])
        for n, r in enumerate(rows, start=1):
            if r[a] and r[b] and counts[(r[a], r[b])] < rare:
                flag(n, f"rare combo {a}={r[a]!r} {b}={r[b]!r}")

    g = plan.get("group_by")
    for col in plan["numeric"]:
        groups = {}
        for n, r in enumerate(rows, start=1):
            v = r[col]
            if not v:
                continue
            try:
                groups.setdefault(r[g] if g else "all", []).append((n, float(v)))
            except ValueError:
                flag(n, f"{col} not a number {v!r}")
        for name, pairs in groups.items():
            if len(pairs) < 10:
                continue
            q1, _, q3 = statistics.quantiles([x for _, x in pairs], n=4)
            lo, hi = q1 - k * (q3 - q1), q3 + k * (q3 - q1)
            for n, x in pairs:
                if not lo <= x <= hi:
                    flag(n, f"{col} outlier {x} for {name} (normal {lo:.0f}..{hi:.0f})")

    for n, r in enumerate(rows, start=1):
        for col, v in r.items():
            if v == "":
                flag(n, f"{col} empty")
        t = tuple(r.values())
        if t in seen:
            flag(n, f"duplicate of row {seen[t]}")
        seen.setdefault(t, n)
    return found

def report(name, found, key):
    s = score(set(found), key)
    print(f"{name:5} | recall {s['recall']:.0%} precision {s['precision']:.0%} "
          f"| missed {s['missed']} | false {s['false']}")

if __name__ == "__main__":
    plan = get_plan()
    print(plan)
    report("easy", check_stats(plan, "penguins_dq.csv"), answer_key())
    key = hard_key()
    hard = check_stats(plan, "penguins_hard.csv")
    for n in (100, 120, 290):
        print(n, hard.get(n, "NOT FOUND"))
    report("hard", hard, key)
    print(f"€{sum(r['eur'] for r in LOG):.5f}")
