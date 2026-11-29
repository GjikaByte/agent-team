import csv

RANGES = {"bill_length_mm": (30, 60), "bill_depth_mm": (13, 22),
          "flipper_length_mm": (170, 235), "body_mass_g": (2700, 6300)}
ALLOWED = {"species": {"Adelie", "Chinstrap", "Gentoo"},
           "island": {"Biscoe", "Dream", "Torgersen"},
           "sex": {"MALE", "FEMALE"}}

import re

def rows_found(text):
    return {int(m.group(1)) for line in text.splitlines()
             if (m := re.match(r"[\s\-*|]*(?:row\s*)?(\d+)\s*\|", line, re.I))}

def score(found, key):
    real = set(key)
    hit = found & real
    return {"recall": len(hit) / len(real),
            "precision": len(hit) / len(found) if found else 0.0,
            "missed": sorted(real - found),
            "false": sorted(found - real)}

def answer_key(path="penguins_dq.csv"):
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    key, seen = {}, {}
    for n, r in enumerate(rows, start=1):
        for col, v in r.items():
            if v == "":
                key.setdefault(n, []).append(f"{col} empty")
            elif col in ALLOWED and v not in ALLOWED[col]:
                key.setdefault(n, []).append(f"{col} bad value {v!r}")
            elif col in RANGES and not RANGES[col][0] <= float(v) <= RANGES[col][1]:
                key.setdefault(n, []).append(f"{col} out of range {v}")
        t = tuple(r.values())
        if t in seen:
            key.setdefault(n, []).append(f"duplicate of row {seen[t]}")
        seen.setdefault(t, n)
    return key

if __name__ == "__main__":
    key = answer_key()
    perfect = "\n".join(f"{n} | x | y" for n in key)
    print("perfect:", score(rows_found(perfect), key))
    print("empty:  ", score(rows_found(""), key))
    print("wrong:  ", score(rows_found("1 | x | y\n2 | x | y"), key))