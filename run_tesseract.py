"""The other document reader: Tesseract 5 with English, Hindi and Bengali, on the same 120 pages and the same matcher."""
import json, os, pathlib, re, subprocess
from concurrent.futures import ThreadPoolExecutor
os.environ["OMP_THREAD_LIMIT"] = "1"
R = pathlib.Path(__file__).parent; d = json.loads((R/"test2/papers.json").read_text(encoding="utf-8")); P, T = d["papers"], d["truth"]
def ocr(k): return k, subprocess.run(["tesseract", str(R/f"test2/{k}.jpg"), "-", "-l", "eng+hin+ben", "--psm", "4"], capture_output=True, text=True).stdout
def read_all(P):
    with ThreadPoolExecutor(os.cpu_count()) as ex: return dict(ex.map(ocr, P))
from people import HL, ML; from reader import fold
LABELS = sorted({x for t in HL + ML for x in t if x}, key=len, reverse=True)
def lines(t):
    """Tesseract gives plain lines, so each is cut after the printed row name, to help it."""
    out = []
    for l in t.splitlines():
        l = l.strip(" |[]"); hit = next((a for a in LABELS if fold(l).startswith(fold(a))), None)
        if hit: out.append(hit + ": " + l[len(hit):].strip(" :|[]"))
        elif l and out: out[-1] += " " + l
    return "\n".join(out)
if __name__ == "__main__":
    from reader import read; from evaluate import pehchaan, show, word_search, score
    raw = read_all(P); txt = {k: lines(v) for k, v in raw.items()}; s, res = pehchaan({k: read(v) for k, v in txt.items()}, T); show("Tesseract + same matcher", s)
    show("Tesseract + word search", score(T, {h: word_search(raw, h, [k for k in P if k[0] == "M"]) for h in T}))
    for g, n in enumerate(["English", "Hindi", "Bengali"]):
        for hand in (True, False):
            v = [(fold(b), fold(raw[k])) for k, p in P.items() if p["lang"] == g and (p["font"] in ("Caveat", "Reenie", "Kalam")) == hand for _, b in p["rows"]]
            if v: print(f"  {n:8} {'handwritten' if hand else 'printed':12} {sum(a in t for a, t in v)}/{len(v)} values copied exactly")
    json.dump(dict(scores=s, text=raw), open(R/"results/tesseract.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
