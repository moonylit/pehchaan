"""Practice check of questions, on perfect copies of invented people. Questions are asked in a different language from the page."""
import random
from people import make, MK, WORD, S
from ask import Library
bad = []; n = [0, 0, 0, 0]; r = random.Random(5)
for seed in (31, 32):
    P, _ = make("dev", seed); L = Library({k: "".join(f"<tr><td>{a}</td><td>{b}</td></tr>" for a, b in p["rows"]) for k, p in P.items()})
    # rebuild what each page says from its own row text, by trying every phrase we can write
    def says(k, side, w, g): return MK["dev"][k][g].format(s=S[side][g], w=WORD["dev"][w][g]).lower()
    for _ in range(60):
        k, side, w = r.randrange(len(MK["dev"])), r.choice(["left", "right"]), r.randrange(len(WORD["dev"])); g = r.choice([0, 1, 2]); q = {0: "Who has this: %s?", 1: "किसके पास है: %s?", 2: "কার আছে: %s?"}[g] % says(k, side, w, g)
        truth = {p for p, x in P.items() if says(k, side, w, x["lang"]) in x["rows"][4][1].lower()}; a = L.ask(q, limit=99); got = {x["page"] for x in a["pages"]}
        if truth: n[0] += truth <= got; n[1] += 1
        else: n[2] += not a["found"]; n[3] += 1
        if (truth and not truth <= got) or (not truth and got): bad.append((q, sorted(truth - got)[:2], sorted(got - truth)[:2]))
print(f"all right pages found: {n[0]}/{n[1]}   said not found: {n[2]}/{n[3]}"); [print("  ", b) for b in bad[:8]]
for q in ["Who has a tattoo 'Sita' on the left hand?", "किसके दाएँ गाल पर तिल है?", "Which page is Imran Ali on?", "इमरान अली की रिपोर्ट कौनसी है?", "Who has a tattoo 'Pikachu' on the left hand?", "What is the capital of France?"]:
    a = L.ask(q); print(q, "->", [(x["page"], x["name"], x["quote"]) for x in a["pages"]][:2] or "Not found")
