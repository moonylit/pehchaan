"""Public benchmark: BaFCo (ECCV 2026), real Bangladeshi government forms in Bangla and English.
Most pages we looked at are blank forms, so we do not use the benchmark's sample answers, which are not on the page. We use its hand-marked
printed field names ("father's name", "licence number"), which are. The pictures are CC BY-NC 4.0: downloaded from Hugging Face, never stored here.
Two questions: does the reader keep the text that is on the page, and does a search over all pages then cite the right page or say "not found"?"""
import json, math, os, pathlib, random, re, sys, urllib.parse, urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
from reader import fold
SHA = "72c361615a906606a9e2b5876ffd130e1a33f0f3"; BASE = f"https://huggingface.co/datasets/Mausul/bafco/resolve/{SHA}/bafco_kie/"; PER_LANGUAGE = 30; SEED = 11; LONG_SIDE = 1600
WINDOW = 1.0          # both settings were chosen on practice pages by tune_search.py, before looking at the test pages
FOUND = 0.75         # when less of the question than this is on the best page, answer "not found"
def get(path, to):
    to = pathlib.Path(to)
    if not to.exists():
        to.parent.mkdir(parents=True, exist_ok=True); to.write_bytes(urllib.request.urlopen(BASE + urllib.parse.quote(path), timeout=90).read())
    return to
def clean(s): return " ".join(re.sub(r"[^\w\u0980-\u09ff]+", " ", fold(re.sub(r"<[^>]+>|&\w+;", " ", str(s)))).split())
def picture(p):
    from PIL import Image
    im = Image.open(get(p["path"], p["file"])).convert("RGB")
    if max(im.size) > LONG_SIDE: im.thumbnail((LONG_SIDE, LONG_SIDE), Image.LANCZOS)          # the same size for every reader
    return im
def pages(folder="bafco", practice=False, pictures=True):
    """30 Bangla and 30 English pages, picked at random from pages with at least five marked field names.
    practice: the next 30 of each, from forms that are not in the test, for choosing settings.
    pictures: False downloads only the marked field names, which is all that scoring saved text needs."""
    out = {}
    for lang in ("bn", "en"):
        pool = []
        for f in json.loads(get(f"{lang}_annotations.json", f"{folder}/{lang}.json").read_text(encoding="utf-8")):
            for p in f["annotations"]:
                names = list(dict.fromkeys(a["key_text"].strip() for a in p["annotations"] if a.get("key_type") == "Key" and len(clean(a.get("key_text") or "")) >= 4))
                if len(names) >= 5 and p["page"] < len(f["local_images"]): pool.append((f"{lang}{f['id']}p{p['page'] + 1}", f["local_images"][p["page"]], names, f["id"]))
        random.Random(SEED).shuffle(pool); test = pool[:PER_LANGUAGE]; used = {x[3] for x in test}; pick = [x for x in pool if x[3] not in used][:PER_LANGUAGE] if practice else test
        out.update({k: dict(lang=lang, path=i, names=n, file=f"{folder}/{k}.jpg") for k, i, n, _ in pick})
    if pictures:
        with ThreadPoolExecutor(8) as ex: list(ex.map(lambda p: get(p["path"], p["file"]), out.values()))
    return out
def inside(value, text):
    """True when these words are in the text, allowing about one wrong letter in seven. Both must be cleaned already."""
    if f" {value} " in f" {text} " or (len(value) >= 6 and value in text): return True
    if len(value) < 6: return False
    w = text.split(); n = len(value.split()); m = SequenceMatcher(None, "", value, autojunk=False)
    for size in {max(1, n - 1), n, n + 1}:
        for i in range(max(1, len(w) - size + 1)):
            m.set_seq1(" ".join(w[i:i + size]))
            if m.real_quick_ratio() >= .86 and m.quick_ratio() >= .86 and m.ratio() >= .86: return True
    return False
grams = lambda s: Counter(s[i:i + 3] for i in range(max(1, len(s) - 2)))
class Pages:
    """Search by groups of three letters, so one misread letter does not lose a page. A page's score is the share of the question found
    together in one stretch of text. window: length of that stretch, as a multiple of the question; None counts matches anywhere on the page."""
    def __init__(self, texts, window=WINDOW):
        self.window = window; self.at = {}; df = Counter()
        for k, t in texts.items():
            t = f" {t} "; self.at[k] = d = {}
            for i in range(max(1, len(t) - 2)): d.setdefault(t[i:i + 3], []).append(i)
            df.update(d.keys())
        n = len(self.at); self.w = lambda x: math.log(1 + n / (df[x] + .5))
    def share(self, g, size, at):
        hit = [x for x in g if x in at]
        if not self.window: return sum(g[x] for x in hit)
        spots = sorted((i, x) for x in hit for i in at[x]); inside_now = Counter(); best = now = 0.0; left = 0
        for i, x in spots:
            if not inside_now[x]: now += g[x]
            inside_now[x] += 1
            while spots[left][0] < i - size:
                y = spots[left][1]; inside_now[y] -= 1; left += 1
                if not inside_now[y]: now -= g[y]
            best = max(best, now)
        return best
    def rank(self, q, without=None):
        """Every page with its share of the question, best first."""
        g = {x: self.w(x) for x in grams(f" {q} ")}; total = sum(g.values()); size = len(q) * (self.window or 1); return sorted(((self.share(g, size, d) / total, k) for k, d in self.at.items() if k != without), reverse=True)
    def ask(self, q, without=None): return self.rank(q, without)[0]
    def near(self, q):
        """Every page about as good as the best one, or none when even the best holds too little of the question."""
        r = self.rank(q); return [k for s, k in r if s >= max(FOUND, r[0][0] - 0.1)]
def questions(P):
    """Field names marked on exactly one of the pages: 'which form asks for this?' The answer is a page."""
    N = {k: [clean(n) for n in p["names"]] for k, p in P.items()}; out = []
    for k, p in P.items():
        only = [n for n in N[k] if len(n) >= 12 and not any(inside(n, " ".join(o)) for j, o in N.items() if j != k)]; out += [(n, k) for n in random.Random(k).sample(only, min(3, len(only)))]
    return out
def score(P, texts, Q=None):
    texts = {k: clean(texts.get(k, "")) for k in P}; Q = Q or questions(P); S = Pages(texts); out = {}
    for lang in ("bn", "en"):
        v = [(clean(n), k) for k, p in P.items() if p["lang"] == lang for n in p["names"]]; q = [(a, k) for a, k in Q if P[k]["lang"] == lang]; r = [(S.ask(a), k) for a, k in q]
        out[lang] = dict(kept=sum(inside(a, texts[k]) for a, k in v), names=len(v), questions=len(q), page_right=sum(k == x[1] and x[0] >= FOUND for x, k in r), not_found_right=sum(S.ask(a, without=k)[0] < FOUND for a, k in q))
    return out
def show(name, s):
    for l, n in (("bn", "Bangla"), ("en", "English")): x = s[l]; print(f"{name:24} {n:8} printed text kept {x['kept']}/{x['names']} ({100 * x['kept'] / x['names']:.0f}%)   right page cited {x['page_right']}/{x['questions']}   'not found' when its page is taken away {x['not_found_right']}/{x['questions']}")
def tesseract(P):
    import io, subprocess; os.environ["OMP_THREAD_LIMIT"] = "1"
    def one(k): b = io.BytesIO(); picture(P[k]).save(b, "PNG"); return k, subprocess.run(["tesseract", "-", "-", "-l", "ben+eng", "--psm", "4"], input=b.getvalue(), capture_output=True).stdout.decode("utf-8", "replace")
    with ThreadPoolExecutor(os.cpu_count()) as ex: return dict(ex.map(one, P))
if __name__ == "__main__":
    P = pages(os.environ.get("BAFCO", "bafco")); Q = questions(P); print(len(P), "pages,", sum(len(p["names"]) for p in P.values()), "field names,", len(Q), "questions")
    show("(perfect reading)", score(P, {k: " ; ".join(p["names"]) for k, p in P.items()}, Q))
    T = tesseract(P); s = score(P, T, Q); show("Tesseract 5", s); json.dump(dict(scores=s, text=T), open("results/bafco_tesseract.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
