"""Questions about any documents, not only our forms. Patram is used twice: it copies every page, and then looks again at the few pages
that seem to answer the question. An answer is given only when its quote is really on the page; otherwise it is 'Not found'."""
import json, pathlib, re
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
from bafco import FOUND, Pages, clean
from ask import QUESTION_WORDS, WORDS
LOOKS = dict(two_lines="""Question: {q}
Answer using only this page. Reply in exactly two lines:
ANSWER: a short answer in the language of the question
QUOTE: the exact words on the page that prove it, copied in the page's own language
If this page does not answer the question, reply only: NOT ON THIS PAGE""",
 copy_line="""Look for this on the page: {q}
Copy the line of the page that has it, exactly as written. If no line has it, reply only: NONE""",
 read_first="""{q}
Read the page carefully first. Reply with the exact words on the page that answer this, and nothing else. Reply NONE only when the page is about something else.""")
LOOK = "two_lines"          # the first wording, and the one behind every saved result. tune_look.py compares it with the other two on practice pages
def pages_of(files, limit=40):
    """Every page of the PDFs and pictures as (name, image)."""
    import pypdfium2 as pdfium
    from PIL import Image, ImageOps
    out = []
    for f in files:
        f = pathlib.Path(f)
        if f.suffix.lower() == ".pdf":
            d = pdfium.PdfDocument(str(f)); out += [(f"{f.name}, page {i + 1}", d[i].render(scale=min(3, 1700 / max(d[i].get_size()))).to_pil().convert("RGB")) for i in range(min(len(d), limit))]
        else: im = ImageOps.exif_transpose(Image.open(f)).convert("RGB"); im.thumbnail((1800, 1800)); out.append((f.name, im))
    return out[:limit]
def meaning():
    """A small open model that finds a page by meaning, also across languages. Without it only the letter search is used."""
    try:
        from sentence_transformers import SentenceTransformer
        m = SentenceTransformer("intfloat/multilingual-e5-small", device="cpu"); return lambda kind, texts: m.encode([f"{kind}: {t}" for t in texts], normalize_embeddings=True)
    except Exception: return None
def pieces(copy, size=350):
    """The page in short stretches of whole lines, because one vector for a full page is too vague."""
    out = [""]
    for l in re.sub(r"<[^>]+>", " ", re.sub(r"</t[dh]>\s*<t[dh][^>]*>", ": ", re.sub(r"</tr>|<br ?/?>", "\n", copy))).splitlines():
        l = " ".join(l.split())
        if l and out[-1] and len(out[-1]) + len(l) > size: out.append("")
        out[-1] = f"{out[-1]} {l}".strip()
    return [p for p in out if p]
def words(q):
    """What to look for: the words in quotation marks when there are any, otherwise the question without its question words."""
    quoted = re.findall(r'["“]([^"”]{3,})["”]', q)
    if quoted: return clean(" ".join(quoted))
    return clean(" ".join(w for w in WORDS.findall(q) if w.lower() not in QUESTION_WORDS | {"field", "form", "document", "written", "say", "says"}) or q)
def reply(t):
    """Patram's reply as (answer, quote), or None when it says the page has no answer. It often leaves out the labels it was asked for."""
    if re.search(r"not on this page|not given|not found|^\W*none\W*$", t, re.I): return None
    a, b = (re.search(rf"{x}\s*:\s*(.+)", t, re.I) for x in ("ANSWER", "QUOTE")); lines = [l.strip() for l in t.splitlines() if l.strip()]; marked = re.findall(r'["“]([^"”]{2,})["”]', t)
    quote = (b[1] if b else marked[-1] if marked else lines[-1] if lines else "").strip(" \"'“”*"); return ((a[1] if a else quote).strip(" *"), quote) if quote else None
class Documents:
    def __init__(self, patram, embed=None): self.p = patram; self.embed = embed; self.names = []; self.pics = {}; self.copies = {}; self.parts = []; self.search = None
    def add(self, pages):
        with ThreadPoolExecutor(len(getattr(self.p, "readers", [0]))) as ex: self.put(pages, list(ex.map(lambda x: self.p.read(x[1]), pages)))          # one page per GPU at a time
    def put(self, pages, texts):
        """Adds pages that are already copied."""
        for (name, im), text in zip(pages, texts):
            k = name; n = 2
            while k in self.copies: k = f"{name} ({n})"; n += 1
            self.names.append(k); self.pics[k] = im; self.copies[k] = text
            if self.embed:
                t = pieces(self.copies[k])
                if t: self.parts.append((k, self.embed("passage", t)))
        self.search = Pages({k: clean(re.sub(r"<[^>]+>", " ", v)) for k, v in self.copies.items()})
    def likely(self, q, top=3, without=None):
        """The pages worth a second look: the best by letters and the best by meaning, taken in turns."""
        c = words(q); a = [k for _, k in self.search.rank(c, without)]; b = []
        if self.embed and self.parts: v = self.embed("query", [q])[0]; b = [k for _, k in sorted(((float((m @ v).max()), k) for k, m in self.parts if k != without), reverse=True)]
        out = []
        for x in (y for pair in zip(b or a, a + b) for y in pair):
            if x not in out: out.append(x)
        return out[:top]
    def on_page(self, quote, k):
        """How much of the quote stands together on the page Patram copied."""
        q = clean(quote); return Pages({k: clean(re.sub(r"<[^>]+>", " ", self.copies[k]))}).rank(q)[0][0] if q else 0
    def ask(self, q, top=3, without=None):
        """Patram's answer when its quote is really on the page. When Patram gives none, a passage that holds the question's own words is shown instead."""
        looked = self.likely(q, top, without) if self.names else []
        for k in looked:
            r = reply(self.p.read(self.pics[k], LOOKS[LOOK].format(q=q.strip()), 200))
            if r and self.on_page(r[1], k) >= FOUND: return dict(found=True, by="Patram", page=k, answer=r[0], quote=r[1], looked=looked)
        if looked:
            c = words(q); share, k = self.search.ask(c, without)
            if share >= FOUND: return dict(found=True, by="search", page=k, answer="", quote=self.passage(c, k), looked=looked)
        return dict(found=False, looked=looked)
    def passage(self, c, k):
        """The stretch of the page that holds most of the question's words."""
        t = pieces(self.copies[k], 200) or [""]; return t[Pages({i: clean(x) for i, x in enumerate(t)}).ask(c)[1]]
class Remember:
    """Keeps every second look in a file, so a run can go on after a stop and be scored again without a GPU."""
    def __init__(self, patram, file): self.p = patram; self.file = pathlib.Path(file); self.done = json.loads(self.file.read_text(encoding="utf-8")) if self.file.exists() else {}; self.readers = getattr(patram, "readers", [0]); self.lock = Lock()
    def read(self, page, prompt, limit):
        name, im = page; key = f"{name}|{prompt}" if not prompt.endswith("NOT ON THIS PAGE") else f"{name}|{prompt.splitlines()[0]}"
        if key not in self.done:
            if self.p is None: return "NOT ON THIS PAGE"
            t = self.p.read(im(), prompt, limit)
            with self.lock: self.done[key] = t; self.file.write_text(json.dumps(self.done, ensure_ascii=False, indent=1), encoding="utf-8")
        return self.done[key]
def benchmark(P, copies, patram, file, embed=None, each=30):
    """'Which page asks for this?' on the BaFCo forms: once with the right page there, once with it taken away. The same questions with and without Patram's second look."""
    import random
    from bafco import picture, questions
    Q = questions(P); Q = [x for g in ("bn", "en") for x in random.Random(5).sample([q for q in Q if P[q[1]]["lang"] == g], each)]; r = Remember(patram, file); D = Documents(r, embed); D.put([(k, (k, lambda k=k: picture(P[k]))) for k in P], [copies.get(k, "") for k in P])
    def one(x): n, k = x; q = f'Which page has the field "{n}"?'; return D.ask(q), D.ask(q, without=k), D.search.ask(n), D.search.ask(n, k), k
    with ThreadPoolExecutor(len(r.readers)) as ex: A = list(ex.map(one, Q))
    out = dict(questions=len(Q), looks=len(r.done), refused=sum(reply(t) is None for t in r.done.values()), by_patram=sum(a.get("page") == k and a.get("by") == "Patram" for a, *_, k in A), letters=dict(right=sum(c[1] == k and c[0] >= FOUND for _, _, c, _, k in A), not_found=sum(d[0] < FOUND for _, _, _, d, _ in A)), look=dict(right=sum(a.get("page") == k for a, *_, k in A), wrong=sum(a["found"] and a["page"] != k for a, *_, k in A), not_found=sum(not b["found"] for _, b, *_ in A)))
    for n, x in (("Letter search alone", out["letters"]), ("Patram looks again before answering", out["look"])): print(f"{n:44} right page {x['right']}/{len(Q)}   'not found' when its page is taken away {x['not_found']}/{len(Q)}")
    print(f"   Patram said the answer was not on the page in {out['refused']} of {out['looks']} looks. {out['by_patram']} of the right pages came with its own checked quote, the rest from the letter search")
    return out
