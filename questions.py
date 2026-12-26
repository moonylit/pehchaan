"""Writes the question set for the 120 papers: questions with an answer and 20 without, in three languages. The right pages come from
the text that was drawn on each page, never from our reader. Fixed once and saved in test2/questions.json."""
import json, pathlib, random
from people import MK, WORD, S
Q = ("Who has this: {}?", "किसके पास है: {}?", "কার আছে: {}?")
def make(P, seed=404):
    B, Wd = MK["test"], WORD["test"]; combos = [(k, s, w if "{w}" in B[k][0] else None) for k in range(len(B)) for s in S for w in (range(len(Wd)) if "{w}" in B[k][0] else [0])]
    say = lambda c, g: B[c[0]][g].format(s=S[c[1]][g], w=Wd[c[2] or 0][g]); on = {c: sorted(p for p, x in P.items() if say(c, x["lang"]).lower() in x["rows"][4][1].lower()) for c in combos}
    r = random.Random(seed); yes = r.sample([c for c in combos if on[c]], min(40, sum(bool(v) for v in on.values()))); no = [c for c in combos if not on[c]]; no = r.sample(no, min(20, len(no))); out = []
    for c in yes + no:
        g = r.choice([0, 1, 2]); t = say(c, g); out.append(dict(q=Q[g].format(t[:1].lower() + t[1:]), lang=g, pages=on[c]))
    B, Wd = MK["dev"], WORD["dev"]; tattoo = next(i for i, m in enumerate(B) if "{w}" in m[0]); absent = [(s, w) for s in S for w in range(len(Wd)) if Wd[w][0] not in ("Sita", "Om")]          # tattoo words nobody here has
    for s, w in r.sample(absent, 20 - len(no)): g = r.choice([0, 1, 2]); t = B[tattoo][g].format(s=S[s][g], w=Wd[w][g]); out.append(dict(q=Q[g].format(t[:1].lower() + t[1:]), lang=g, pages=[])); assert not any(x[1].lower() in y["rows"][4][1].lower() for y in P.values() for x in enumerate(Wd[w]))
    return out
if __name__ == "__main__":
    P = json.loads(pathlib.Path("test2/papers.json").read_text(encoding="utf-8"))["papers"]; q = make(P); pathlib.Path("test2/questions.json").write_text(json.dumps(q, ensure_ascii=False, indent=1), encoding="utf-8"); print(len(q), "questions,", sum(bool(x["pages"]) for x in q), "with an answer")
