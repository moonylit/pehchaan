"""Public benchmark: BaFCo (ECCV 2026), real Bangladeshi government forms in Bangla and English.
NOT READY, DO NOT USE ITS NUMBERS: the pages we looked at are blank, and the marked values are not drawn on them. The test has to be redesigned.
The images are CC BY-NC 4.0, so they are downloaded from Hugging Face and never stored in this repository.
Two questions: does the reader keep what was written in the form, and can we then find the right page for it?"""
import json, math, os, pathlib, random, re, urllib.parse, urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
from reader import fold
SHA = "72c361615a906606a9e2b5876ffd130e1a33f0f3"; BASE = f"https://huggingface.co/datasets/Mausul/bafco/resolve/{SHA}/bafco_kie/"; PER_LANGUAGE = 30; SEED = 11
def get(path, to):
    to = pathlib.Path(to)
    if not to.exists():
        to.parent.mkdir(parents=True, exist_ok=True); b = urllib.request.urlopen(BASE + urllib.parse.quote(path), timeout=90).read(); to.write_bytes(b)
    return to
def pages(folder="bafco"):
    """30 Bangla and 30 English pages, picked at random from pages with at least three filled-in values."""
    out = {}
    for lang in ("bn", "en"):
        pool = []
        for f in json.loads(get(f"{lang}_annotations.json", f"{folder}/{lang}.json").read_text(encoding="utf-8")):
            for p in f["annotations"]:
                v = [dict(key=a["key_text"].strip(), value=a["value_name"].strip()) for a in p["annotations"] if (a.get("value_name") or "").strip() and (a.get("key_text") or "").strip()]
                v = [x for x in v if len(clean(x["value"])) >= 2]
                if len(v) >= 3 and p["page"] < len(f["local_images"]): pool.append((f"{lang}{f['id']}p{p['page'] + 1}", f["local_images"][p["page"]], v))
        random.Random(SEED).shuffle(pool); out.update({k: dict(lang=lang, path=i, values=v, file=f"{folder}/{k}.jpg") for k, i, v in pool[:PER_LANGUAGE]})
    with ThreadPoolExecutor(8) as ex: list(ex.map(lambda p: get(p["path"], p["file"]), out.values()))
    return out
def clean(s): return " ".join(re.sub(r"[^\w\u0980-\u09ff]+", " ", fold(re.sub(r"<[^>]+>|&\w+;", " ", str(s)))).split())
def inside(value, text):
    """True when the value is on the page as read, allowing about one wrong letter in seven."""
    v, t = clean(value), clean(text)
    if not v: return False
    if f" {v} " in f" {t} " or (len(v) >= 5 and v in t): return True
    if len(v) < 6: return False
    w = t.split(); n = len(v.split()); return any(SequenceMatcher(None, v, " ".join(w[i:i + m])).ratio() >= 0.86 for m in {max(1, n - 1), n, n + 1} for i in range(max(1, len(w) - m + 1)))
grams = lambda s: Counter(s[i:i + 3] for i in range(max(1, len(s) - 2)))
class Pages:
    """Search over letter groups, so one misread letter does not lose the page. Returns pages with a 0 to 1 share of the question found."""
    def __init__(self, texts): self.g = {k: grams(f" {clean(t)} ") for k, t in texts.items()}; n = len(self.g); df = Counter(x for g in self.g.values() for x in g); self.w = lambda x: math.log(1 + n / (df[x] + .5))
    def ask(self, q):
        g = grams(f" {clean(q)} "); total = sum(self.w(x) for x in g); return sorted(((sum(self.w(x) for x in g if x in p) / total, k) for k, p in self.g.items()), reverse=True)
def questions(P):
    """Something written on exactly one page: 'which form belongs to Alvi Sarkar?' The answer is a page."""
    all_v = Counter(clean(v["value"]) for p in P.values() for v in p["values"]); q = []
    for k, p in P.items():
        u = [v["value"] for v in p["values"] if len(clean(v["value"])) >= 6 and all_v[clean(v["value"])] == 1 and not any(inside(v["value"], " ".join(x["value"] for x in o["values"])) for n, o in P.items() if n != k)]
        q += [(x, k) for x in random.Random(k).sample(u, min(3, len(u)))]
    return q
FOUND = 0.6          # below this share, answer "not found"
def score(P, texts):
    texts = {k: texts.get(k, "") for k in P}; out = {}; Q = questions(P); S = Pages(texts)
    for lang in ("bn", "en"):
        v = [(x["value"], k) for k, p in P.items() if p["lang"] == lang for x in p["values"]]; out[lang] = dict(kept=sum(inside(a, texts[k]) for a, k in v), values=len(v))
        q = [(a, k) for a, k in Q if P[k]["lang"] == lang]; r = [(S.ask(a), k) for a, k in q]; out[lang].update(page_right=sum(x[0][1] == k and x[0][0] >= FOUND for x, k in r), questions=len(q))
        gone = 0
        for a, k in q: gone += Pages({n: t for n, t in texts.items() if n != k}).ask(a)[0][0] < FOUND          # the same question with its page taken away
        out[lang]["not_found_right"] = gone
    return out
def show(name, s):
    for l, n in (("bn", "Bangla"), ("en", "English")): x = s[l]; print(f"{name:34} {n:8} values kept {x['kept']}/{x['values']} ({100 * x['kept'] / x['values']:.0f}%)   right page cited {x['page_right']}/{x['questions']}   said 'not found' when the page was removed {x['not_found_right']}/{x['questions']}")
def tesseract(P):
    import subprocess; os.environ["OMP_THREAD_LIMIT"] = "1"
    def one(k): return k, subprocess.run(["tesseract", P[k]["file"], "-", "-l", "ben+eng", "--psm", "4"], capture_output=True, text=True).stdout
    with ThreadPoolExecutor(os.cpu_count()) as ex: return dict(ex.map(one, P))
if __name__ == "__main__":
    P = pages(os.environ.get("BAFCO", "bafco")); print(len(P), "pages,", sum(len(p["values"]) for p in P.values()), "values,", len(questions(P)), "questions")
    T = tesseract(P); s = score(P, T); show("Tesseract 5", s); json.dump(dict(scores=s, text=T), open("results/bafco_tesseract.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    show("(perfect reading, upper limit)", score(P, {k: " ".join(v["key"] + " " + v["value"] for v in p["values"]) for k, p in P.items()}))
