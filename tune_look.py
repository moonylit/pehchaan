"""Chooses how Patram is asked to look at a page again, on practice pages only, then measures that choice once on test pages.
Practice: forms that are not in the BaFCo test, and the ten papers of test 1. Test: BaFCo's test pages, and test 2. Needs a GPU, about 30 minutes."""
import json, pathlib, random
from concurrent.futures import ThreadPoolExecutor
import bafco, docs
from bafco import FOUND, Pages, clean
R = pathlib.Path(__file__).resolve().parent
ASK = {1: "What is this person's sex and age?", 2: "Where was this person found or last seen?", 3: "What is the date on this report?", 5: "What clothes was this person wearing?"}
def filled(papers, folder, each, seed=5):
    """Questions in English about filled pages in three languages: (question, picture, what the page says)."""
    from PIL import Image
    r = random.Random(seed); out = []
    for k, rows in papers:
        for i in r.sample(sorted(ASK), each): out.append((ASK[i], (k, lambda k=k: Image.open(R/folder/f"{k}.jpg").convert("RGB")), rows[i][1]))
    return out
def forms(P, each, seed=5):
    r = random.Random(seed); Q = [x for g in ("bn", "en") for x in r.sample([q for q in bafco.questions(P) if P[q[1]]["lang"] == g], each)]
    return [(f'Where does this form ask for "{n}"?', (k, lambda k=k: bafco.picture(P[k])), n) for n, k in Q]
def right(text, value):
    a = docs.reply(text); v = clean(value); return bool(a and v and Pages({0: clean(" ".join(a))}).rank(v)[0][0] >= FOUND)
def measure(p, look, F, G):
    """Each question once with its own page, and once with a page of the other kind, where the right reply is 'none'."""
    out = {}
    with ThreadPoolExecutor(len(p.readers)) as ex:
        for name, A, B in (("filled pages", F, G), ("forms", G, F)):
            jobs = [(q, a) for q, a, _ in A] + [(q, B[i % len(B)][1]) for i, (q, _, _) in enumerate(A)]; t = list(ex.map(lambda x: p.read(x[1], docs.LOOKS[look].format(q=x[0]), 200), jobs)); n = len(A)
            out[name] = dict(questions=n, answered=sum(right(x, v) for x, (_, _, v) in zip(t, A)), declined=sum(docs.reply(x) is None for x in t[n:]))
    for name, s in out.items(): print(f"  {look:12} {name:13} right answer {s['answered']}/{s['questions']}   says 'none' on a page without it {s['declined']}/{s['questions']}", flush=True)
    return out
def main(patram, out="out", bafco_folder=None):
    from cases import CASES
    out = pathlib.Path(out); out.mkdir(exist_ok=True); f = bafco_folder or str(out/"bafco"); p = docs.Remember(patram, out/"looks_practice.json"); print("PRACTICE PAGES", flush=True)
    F = filled([(c["id"], c["rows"]) for c in CASES], "papers", 2); G = forms(bafco.pages(f, practice=True), 10); tried = {n: measure(p, n, F, G) for n in docs.LOOKS}
    best = max(tried, key=lambda n: sum(s["answered"] * s["declined"] for s in tried[n].values()))          # both must be good: always saying "none" scores zero
   ; docs.LOOK = best; print("Chosen on practice pages:", best, "\n\nTEST PAGES", flush=True)
    d = json.loads((R/"test2/papers.json").read_text(encoding="utf-8"))["papers"]; r = random.Random(5); ks = [k for g in range(3) for k in r.sample([k for k in d if d[k]["lang"] == g], 10)]; P = bafco.pages(f)
    test = measure(docs.Remember(patram, out/"looks_test.json"), best, filled([(k, d[k]["rows"]) for k in ks], "test2", 1), forms(P, 10))
    b = {k: v["text"] for k, v in json.loads((R/"results/patram/bafco_copies.json").read_text(encoding="utf-8")).items()}; whole = docs.benchmark(P, b, patram, out/"second_looks_best.json", docs.meaning())
    s = dict(chosen=best, practice=tried, test=test, documents=whole); (out/"tune_look.json").write_text(json.dumps(s, indent=1)); return s
