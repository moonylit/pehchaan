"""Practice set, with perfect copies (no Patram), only to set the limits and find bugs. Its numbers are not results."""
import sys; from people import make; from reader import read; from evaluate import *
tot = {}
for seed in range(1, 6):
    P, T = make("dev", seed); txt = {k: "".join(f"<tr><td>{a}</td><td>{b}</td></tr>" for a, b in p["rows"]) for k, p in P.items()}; F = {k: read(v) for k, v in txt.items()}
    for k, p in P.items():
        v = dict(enumerate(b for _, b in p["rows"])); n = v[4].count(",") + 1 - v[4].count("missing,") - v[4].count("limp,") - v[4].count("Cataract,")
        if len(F[k]["marks"]) != n or any(not m["part"] or not m["side"] for m in F[k]["marks"]) or not F[k]["sex"] or not F[k]["age"] or not F[k]["date"]: print("CHECK", k, v[4], F[k]["marks"])
    a, res = pehchaan(F, T); show(f"dev {seed} Pehchaan", a); show(f"dev {seed} word search", score(T, {h: word_search(txt, h, [k for k in P if k[0] == "M"]) for h in T}))
    if "-v" in sys.argv:
        for h, r in res.items():
            b = r["best"][0]
            if b["report"] != T[h] and (T[h] or r["verdict"] != "NO GOOD MATCH"): print("  ", h, "truth", T[h], r["verdict"], b["report"], P[b["report"]]["why"], b["score"], b["why"])
