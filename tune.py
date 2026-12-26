"""Chooses the three limits on practice people only (seeds 1-12)."""
import matcher; from people import make; from reader import read; from evaluate import pehchaan
sets = []
for seed in range(1, 9):
    P, T = make("dev", seed); sets.append(({k: read("".join(f"<tr><td>{a}</td><td>{b}</td></tr>" for a, b in p["rows"])) for k, p in P.items()}, T))
for miss in (1.0,):
    for good in (6, 7):
        for clear in (1.5, 3):
            matcher.MISSED, matcher.GOOD, matcher.CLEAR = miss, good, clear; r = [pehchaan(F, T)[0] for F, T in sets]; t = {k: sum(x[k] for x in r) for k in r[0]}
            shown = sum(1 for (F, T) in sets for h, v in pehchaan(F, T)[1].items() if T[h] and v["verdict"] != "NO GOOD MATCH")
            print(miss, good, clear, "| first", t["first"], "of", t["pairs"], "| true pairs not hidden", shown, "| quiet", t["quiet"], "of", t["alone"], "| sure", t["sure"], "wrong", t["sure_wrong"])
