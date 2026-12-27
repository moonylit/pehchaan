"""Chooses the page search's two settings on practice pages from forms that are not in the test. Prints every setting tried.
  python3 tune_search.py [folder with BaFCo pictures]"""
import json, pathlib, sys
import bafco
from bafco import clean, Pages
F = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "bafco"); P = bafco.pages(str(F), practice=True); Q = bafco.questions(P); f = F/"practice_tesseract.json"
if not f.exists(): f.write_text(json.dumps(bafco.tesseract(P), ensure_ascii=False), encoding="utf-8")
T = {"perfect": {k: " ; ".join(p["names"]) for k, p in P.items()}, "Tesseract": json.loads(f.read_text(encoding="utf-8"))}
print(len(P), "practice pages,", len(Q), "questions")
for span in (None, 1.0, 1.25, 1.5, 2.0, 3.0):
    R = {}
    for n, t in T.items(): L = Pages({k: clean(v) for k, v in t.items()}, span); R[n] = [(L.ask(a), L.ask(a, without=k)[0], k) for a, k in Q]
    for limit in (.5, .55, .6, .65, .7, .75, .8, .85, .9):
        c = {n: (sum(x[1] == k and x[0] >= limit for x, _, k in r), sum(w < limit for _, w, _ in r)) for n, r in R.items()}
        print(f"window {span or 'whole page':>10}  limit {limit:.2f}   " + "   ".join(f"{n}: right page {a}, not found {b}, both {a + b}" for n, (a, b) in c.items()) + f"   total {sum(a + b for a, b in c.values())} of {4 * len(Q)}")
