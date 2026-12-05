import csv
from rules import get_rules, check, LOG
from truth import answer_key, score

def hard_key():
    rows = list(csv.reader(open("penguins_dq.csv", encoding="utf-8")))
    header, data = rows[0], rows[1:]
    data[100 - 1][5] = "2600"
    data[120 - 1][5] = "6100"
    data[290 - 1][1] = "Torgersen"
    with open("penguins_hard.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([header] + data)
    key = answer_key("penguins_hard.csv")
    key[120] = ["body_mass_g implausible for Adelie"]
    key[290] = ["island impossible for Gentoo"]
    return key

if __name__ == "__main__":
    key = hard_key()
    rules = get_rules()
    for c in rules.get("conditional", []):
        print(c)
    found = check(rules, "penguins_hard.csv")
    for n in (100, 120, 290):
        print(n, found.get(n, "NOT FOUND"))
    s = score(set(found), key)
    print(f"rules+code on hard | recall {s['recall']:.0%} precision {s['precision']:.0%} "
          f"| €{sum(r['eur'] for r in LOG):.5f} | missed {s['missed']} | false {s['false']}")
