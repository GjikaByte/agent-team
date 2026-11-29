import team
from truth import answer_key, rows_found, score

key = answer_key()
for name, fn in [("chain", team.chain), ("orchestrator", team.orchestrator)]:
    for run in range(1, 4):
        team.LOG.clear()
        out = fn()
        if out.startswith("stopped"):
            print(out)
        s = score(rows_found(team.LAST["found"]), key)
        eur = sum(r["eur"] for r in team.LOG)
        print(f"{name} run {run} | recall {s['recall']:.0%} precision {s['precision']:.0%} "
              f"| €{eur:.4f} | missed {s['missed']} | false {s['false']}")