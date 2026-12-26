"""Step 3 of Pehchaan. Compares one patient with every missing report and explains each point for and against.
It only suggests. A police officer decides."""
import math
from reader import skeleton
ALIKE = [{"scar", "cut", "burn"}, {"birthmark", "mole"}]; NEAR = [{"hand", "wrist", "arm", "finger"}, {"foot", "knee"}, {"cheek", "chin"}, {"forehead", "eye"}]
GOOD = 6.0; CLEAR = 3.0; MISSED = 1.0          # smallest score worth showing, and smallest lead over the next report
near = lambda a, b, groups: any(a in g and b in g for g in groups)

class Matcher:
    def __init__(self, reports):
        self.r = reports; self.n = len(reports)
    def rare(self, test):
        """Something few reports mention says more than something many mention."""
        return 1 + math.log((self.n + 1) / (sum(1 for r in self.r.values() if test(r)) + 1)) / math.log(self.n + 1)
    def mark(self, a, b):
        """points and reason for one pair of body marks; None when they are about different things"""
        if a["kind"] == b["kind"]: p = 2.0
        elif near(a["kind"], b["kind"], ALIKE): p = 1.0
        else: return None
        if a["part"] and b["part"]:
            if a["part"] == b["part"]: p += 1.0
            elif near(a["part"], b["part"], NEAR): p += 0.2
            else: return None
        else: p -= 0.7
        why = f"{b['kind'].replace('_', ' ')}" + (f" on {b['part']}" if b["part"] else "")
        if a["word"] and b["word"]:
            if skeleton(a["word"]) == skeleton(b["word"]): p += 2.0; why += f" reading '{a['word']}'"
            else: return -2.5, f"tattoo words differ: '{a['word']}' and '{b['word']}'"
        if a["side"] and b["side"]:
            if a["side"] == b["side"]: p += 0.8; why = f"{a['side']} side, " + why
            else: return -2.0, f"{why} is on the {a['side']} for the patient and the {b['side']} in the report"
        return p * self.rare(lambda r: any(m["kind"] == b["kind"] and m["part"] == b["part"] for m in r["marks"])), why
    def compare(self, h, m):
        s = 0.0; yes = []; no = []
        if h["sex"] and m["sex"]:
            if h["sex"] != m["sex"]: s -= 8; no.append(f"sex differs: {h['sex']} and {m['sex']}")
            else: s += 0.3
        if h["age"] and m["age"]:
            d = abs(h["age"] - m["age"]); room = 4 + h["age"] * 0.1
            if d <= room: s += 1.0 - 0.5 * d / room; yes.append(f"age fits: {h['age']} and {m['age']}")
            else: s -= min(6, (d - room) * 0.5); no.append(f"age is far apart: {h['age']} and {m['age']}")
        if h["date"] and m["date"] and (h["date"] - m["date"]).days < -1: s -= 5; no.append(f"patient was found on {h['date']}, before this person went missing on {m['date']}")
        used = set(); pairs = sorted(((r[0], i, j, r[1]) for i, a in enumerate(h["marks"]) for j, b in enumerate(m["marks"]) if (r := self.mark(a, b))), key=lambda x: -x[0]); seen = set()
        for p, i, j, why in pairs:
            if i in seen or j in used: continue
            seen.add(i); used.add(j); s += p; q = f"{why}  [patient: {h['marks'][i]['quote']} | report: {m['marks'][j]['quote']}]"; (yes if p > 0 else no).append(q)
        for who, mine, done, other in (("report", h["marks"], seen, m), ("patient", m["marks"], used, h)):          # a clear mark the other paper never mentions
            left = [a for i, a in enumerate(mine) if i not in done]; excuse = len(other["unclear"])
            if h["marks"] and m["marks"]:
                for a in left[excuse:]: s -= MISSED; no.append(f"{a['quote']}: not mentioned for the {who}")
            if left and excuse: no.append(f"CHECK THE PAGE of the {who}, this was not understood: {'; '.join(other['unclear'])}")
        for x in {i["item"] for i in h["items"]} & {i["item"] for i in m["items"]}: s += 1.2 * self.rare(lambda r: any(i["item"] == x for i in r["items"])); yes.append(f"both have: {x}")
        for x in {c["what"] for c in h["condition"]} & {c["what"] for c in m["condition"]}: s += 0.9 * self.rare(lambda r: any(c["what"] == x for c in r["condition"])); yes.append(f"both: {x}")
        for g in {c["garment"] for c in h["clothes"]} & {c["garment"] for c in m["clothes"]}:
            a = next(c["colour"] for c in h["clothes"] if c["garment"] == g); b = next(c["colour"] for c in m["clothes"] if c["garment"] == g)
            if a == b: s += 0.5 if a else 0.2; yes.append(f"clothes: {a or ''} {g}".replace("  ", " "))
        return round(s, 2), yes, no
    def search(self, h, top=3):
        r = sorted(((*self.compare(h, m), k) for k, m in self.r.items()), key=lambda x: -x[0]); lead = r[0][0] - (r[1][0] if len(r) > 1 else 0)
        return dict(verdict="SHOW TO OFFICER" if r[0][0] >= GOOD and lead >= CLEAR else "UNSURE, SHOW THE TOP FEW" if r[0][0] >= GOOD else "NO GOOD MATCH", best=[dict(report=k, score=s, why=y, against=n) for s, y, n, k in r[:top]])
