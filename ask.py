"""Answers a question across all pages, in English, Hindi or Bengali, whatever language the pages are in.
Every answer names its page and quotes it. When no page fits everything that was asked, the answer is 'Not found'."""
import re
from reader import read, get_marks, get_clothes, find, tokens, rows, skeleton, MARKS, PARTS, SIDES, CLOTHES, COLOURS, ITEMS, CONDITION, SEX, NO
from bafco import Pages, clean
ARM = {"hand", "arm", "wrist"}          # people write these three for the same tattoo or scar
WORDS = re.compile(r"[^\W\d_][\w\u0900-\u097f\u0980-\u09ff]*")
QUESTION_WORDS = set("""who whose this these which what where when is was has have had a an the on in of with person patient report reports page pages missing found any there anyone someone name named wearing wore and or for does did do are called man woman find show me
कौन किस किसके किसकी कौनसा कौनसी कहाँ क्या है हैं था थी पर में के की का को से साथ मरीज़ मरीज रिपोर्ट पेज लापता नाम वाला वाली पहने हुए और कोई व्यक्ति किसने उसका
কে কার কোন কোথায় কি আছে ছিল রোগী রিপোর্ট পাতা নিখোঁজ নাম পরা এবং ও কোনো ব্যক্তি এর""".split())
QUOTED = re.compile(r"['‘’\"“”]([^'‘’\"“”]{2,30})['‘’\"“”]")
def asked(q):
    """What the question is about, in the same terms as the pages."""
    marks = get_marks(q); written = QUOTED.findall(q)
    for m in marks:
        if m["kind"] == "tattoo" and not m["word"] and written: m["word"] = written[0].strip()          # tattoo on left wrist, name 'Hari'
    clothes = get_clothes(q); t = tokens(q); mark_words = marks and marks[0]["quote"]
    sex = find([x for x in t if len(x) > 1], SEX); age = [int(x) for x in t if x.isdigit() and 5 <= int(x) < 115]
    items = [i for i in find(t, ITEMS) if not (i == "ring" and "earring" in t)]; cond = find(t, CONDITION)
    known = lambda w: any(find(tokens(w), x) for x in (MARKS, PARTS, SIDES, CLOTHES, COLOURS, ITEMS, CONDITION, SEX))
    quoted = [m["word"] for m in marks if m["word"]]; names = [w for w in WORDS.findall(q) if w.lower() not in QUESTION_WORDS and not known(w) and w not in quoted and len(skeleton(w)) >= 2]
    return dict(marks=marks, clothes=clothes, items=items, condition=cond, sex=sex[0] if len(sex) == 1 else None, age=age[0] if age else None, names=names)
def same_mark(a, b):
    finger = "finger" in a["kind"]          # "a finger missing" and "a finger missing on the hand" are the same thing
    if a["kind"] != b["kind"] or (not finger and a["part"] and b["part"] and a["part"] != b["part"] and not {a["part"], b["part"]} <= ARM): return False
    if a["part"] and not b["part"] and not finger: return False
    if a["side"] and a["side"] != b["side"]: return False
    if not a["word"]: return True
    want = skeleton(a["word"]); return skeleton(b["word"]) == want if b["word"] else want in {skeleton(x) for x in WORDS.findall(b["quote"])}
class Library:
    def __init__(self, copies, facts=None): self.copies = copies; self.facts = facts or {k: read(v) for k, v in copies.items()}; self.search = Pages({k: clean(v) for k, v in copies.items()}); self.names = {skeleton(x) for f in self.facts.values() for x in WORDS.findall(f["name"])}
    def fits(self, w, f):
        """The quotes that prove each thing asked, or None when something asked is not on the page."""
        proof = []
        for m in w["marks"]:
            hit = next((x for x in f["marks"] if same_mark(m, x)), None)
            if not hit: return None
            proof.append(hit["quote"])
        for c in w["clothes"]:
            hit = next((x for x in f["clothes"] if x["garment"] == c["garment"] and (not c["colour"] or x["colour"] == c["colour"])), None)
            if not hit: return None
            proof.append(hit["quote"])
        for i in w["items"]:
            hit = next((x for x in f["items"] if x["item"] == i), None)
            if not hit: return None
            proof.append(hit["quote"])
        for c in w["condition"]:
            hit = next((x for x in f["condition"] if x["what"] == c), None)
            if not hit: return None
            proof.append(hit["quote"])
        if w["names"]:
            have = {skeleton(x) for x in WORDS.findall(f["name"])}
            if not all(skeleton(n) in have for n in w["names"]): return None
            proof.append(f["name"])
        if w["sex"] and f["sex"] != w["sex"]: return None
        if w["age"] and (not f["age"] or abs(f["age"] - w["age"]) > 3): return None
        if w["age"] or (w["sex"] and not proof): proof.append(f["raw"]["sexage"])
        return proof
    def ask(self, q, limit=5):
        w = asked(q); solid = any(w[k] for k in ("marks", "clothes", "items", "condition", "age"))
        if solid: w["names"] = [n for n in w["names"] if skeleton(n) in self.names]          # other left-over words are just part of the question
        if solid or w["names"]:
            hits = [(k, p) for k, f in self.facts.items() if (p := self.fits(w, f)) is not None]
            if hits: return dict(found=True, how="facts", pages=[dict(page=k, quote="; ".join(dict.fromkeys(p)), name=self.facts[k]["name"]) for k, p in hits[:limit]], more=max(0, len(hits) - limit))
            if solid: return dict(found=False, how="facts", pages=[], more=0)
        c = clean(" ".join(w for w in WORDS.findall(q) if w.lower() not in QUESTION_WORDS) or q); found = self.search.near(c)          # anything else: letter search
        if not found: return dict(found=False, how="search", pages=[], more=0)
        def line(k): l = [f"{a}: {b}" for a, b in rows(self.copies[k])] or self.copies[k].splitlines(); return max(l, key=lambda x: len(set(c.split()) & set(clean(x).split())))
        return dict(found=True, how="search", pages=[dict(page=k, quote=line(k), name=self.facts[k]["name"]) for k in found[:limit]], more=max(0, len(found) - limit))
