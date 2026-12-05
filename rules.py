import csv
from team import ask, lines, HEADER, parse_json, LOG
from truth import answer_key, score

def get_rules():
    return parse_json(ask("rules",
        f"You design data-quality checks for a CSV with columns {HEADER}.\n"
        "First rows:\n" + "\n".join(lines[1:21]) + "\n\n"
        "Reply with JSON only, in this shape:\n"
        '{"ranges": {"col": [min, max]}, "allowed": {"col": ["value", ...]},\n'
        ' "conditional": [{"if": {"col": "value"}, "ranges": {...}, "allowed": {...}}]}\n'
        "ranges and allowed apply to every row. conditional rules apply only to rows that match "
        "their 'if': use them for combinations that cannot happen and for limits that differ "
        "by category. Use realistic real-world limits, not the min and max of these sample rows."))

def apply(part, r, n, found, why=""):
    for col, ok in part.get("allowed", {}).items():
        v = r.get(col, "")
        if v and v not in ok:
            found.setdefault(n, []).append(f"{col} bad value {v!r}{why}")
    for col, (lo, hi) in part.get("ranges", {}).items():
        v = r.get(col, "")
        if not v:
            continue
        try:
            if not lo <= float(v) <= hi:
                found.setdefault(n, []).append(f"{col} out of range {v}{why}")
        except ValueError:
            found.setdefault(n, []).append(f"{col} not a number {v!r}{why}")

def check(rules, path="penguins_dq.csv"):
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    found, seen = {}, {}
    for n, r in enumerate(rows, start=1):
        for col, v in r.items():
            if v == "":
                found.setdefault(n, []).append(f"{col} empty")
        apply(rules, r, n, found)
        for c in rules.get("conditional", []):
            if all(r.get(k) == v for k, v in c["if"].items()):
                apply(c, r, n, found, f" for {c['if']}")
        t = tuple(r.values())
        if t in seen:
            found.setdefault(n, []).append(f"duplicate of row {seen[t]}")
        seen.setdefault(t, n)
    return found

if __name__ == "__main__":
    rules = get_rules()
    found = check(rules)
    s = score(set(found), answer_key())
    print(f"rules+code | recall {s['recall']:.0%} precision {s['precision']:.0%} "
          f"| €{sum(r['eur'] for r in LOG):.5f} | missed {s['missed']} | false {s['false']}")
