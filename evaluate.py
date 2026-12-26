"""Scores a search over many papers. Three ways are compared on the same pages."""
import math
from reader import read, from_json, tokens
from matcher import Matcher
def word_search(texts, h, reports, k1=1.5, b=0.75):
    """BM25, the usual keyword search, over the same copied text."""
    d = {m: tokens(texts[m]) for m in reports}; avg = sum(map(len, d.values())) / len(d); out = []
    for m, t in d.items():
        s = 0
        for w in set(tokens(texts[h])):
            f = t.count(w)
            if f: n = sum(w in x for x in d.values()); s += math.log(1 + (len(d) - n + .5) / (n + .5)) * f * (k1 + 1) / (f + k1 * (1 - b + b * len(t) / avg))
        out.append((s, m))
    return [m for _, m in sorted(out, reverse=True)]
def score(truth, ranked, verdicts=None):
    has = [h for h in truth if truth[h]]; none = [h for h in truth if not truth[h]]; r = dict(first=sum(ranked[h][0] == truth[h] for h in has), top3=sum(truth[h] in ranked[h][:3] for h in has), pairs=len(has))
    if verdicts: r.update(quiet=sum(verdicts[h] == "NO GOOD MATCH" for h in none), alone=len(none), sure=sum(v == "SHOW TO OFFICER" for v in verdicts.values()), sure_wrong=sum(verdicts[h] == "SHOW TO OFFICER" and ranked[h][0] != truth[h] for h in truth))
    return r
def pehchaan(facts, truth):
    M = Matcher({k: f for k, f in facts.items() if k[0] == "M"}); res = {h: M.search(facts[h]) for h in truth}
    return score(truth, {h: [b["report"] for b in r["best"]] for h, r in res.items()}, {h: r["verdict"] for h, r in res.items()}), res
def show(name, r):
    print(f"{name:44} right report first: {r['first']}/{r['pairs']}   in top 3: {r['top3']}/{r['pairs']}" + (f"   stayed quiet when no family report: {r['quiet']}/{r['alone']}   sure: {r['sure']}, of which wrong: {r['sure_wrong']}" if "quiet" in r else "   (always shows someone)"))
