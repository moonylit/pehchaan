"""One command for every result in the README.
  python3 run_all.py             reads all pages with Patram 1.5 on your GPU, then scores (about an hour on Kaggle's free T4 x2)
  python3 run_all.py --replay    scores the Patram output saved in results/patram, no GPU needed
Tesseract runs in both cases when it is installed (tesseract-ocr, -hin, -ben)."""
import json, pathlib, re, shutil, sys
from reader import read, from_json, fold
from evaluate import pehchaan, word_search, score
from ask import Library
import bafco
R = pathlib.Path(__file__).parent; REPLAY = "--replay" in sys.argv; OUT = R/"results/patram" if REPLAY else pathlib.Path("out"); OUT.mkdir(parents=True, exist_ok=True)
def saved(name): f = OUT/name; return {k: v["text"] if isinstance(v, dict) else v for k, v in json.loads(f.read_text(encoding="utf-8")).items()} if f.exists() else None
def fields(t):
    m = re.search(r"\{.*\}", t, re.S)
    try: d = json.loads(m.group(0)) if m else {}
    except ValueError: d = {}
    return {str(k).lower(): v for k, v in d.items()} if isinstance(d, dict) else {}
def main(patram=None):
    d = json.loads((R/"test2/papers.json").read_text(encoding="utf-8")); P, T = d["papers"], d["truth"]; Q = json.loads((R/"test2/questions.json").read_text(encoding="utf-8")); table = []; ocr = shutil.which("tesseract")
    if not REPLAY:
        from PIL import Image; from patram import Patram, COPY, FIELDS
        patram = patram or Patram(); pics = {k: (lambda k=k: Image.open(R/f"test2/{k}.jpg").convert("RGB")) for k in P}
        print("Copying the 120 papers"); patram.read_many(pics, OUT/"test2_copies.json", COPY, 700); print("Asking for English fields in one step"); patram.read_many(pics, OUT/"test2_one_step.json", FIELDS, 500)
    copies, one = saved("test2_copies.json"), saved("test2_one_step.json"); M = [k for k in P if k[0] == "M"]
    def line(name, s): table.append((name, s)); print(f"{name:44} first {s['first']}/{s['pairs']}   top 3 {s['top3']}/{s['pairs']}   " + (f"no match said rightly {s['quiet']}/{s['alone']}   sure but wrong {s['sure_wrong']}/{s['sure']}" if "quiet" in s else "always shows someone"))
    def searches(name, texts):
        texts = {k: re.sub(r"<[^>]+>", " ", texts.get(k, "")) for k in P}; line(name + " + word search", score(T, {h: word_search(texts, h, M) for h in T}))
        try:
            from sentence_transformers import SentenceTransformer
            m = SentenceTransformer("intfloat/multilingual-e5-small", device="cpu"); a = m.encode(["query: " + texts[h] for h in T], normalize_embeddings=True); b = m.encode(["passage: " + texts[k] for k in M], normalize_embeddings=True); line(name + " + meaning search (e5-small)", score(T, {h: [M[j] for j in (-(b @ a[i])).argsort()] for i, h in enumerate(T)}))
        except ImportError: print("   (meaning search skipped: sentence-transformers is not installed)")
    def ask_all(name, texts):
        L = Library({k: texts.get(k, "") for k in P}); full = some = quiet = cited = wrong = 0; n = sum(bool(q["pages"]) for q in Q)
        for q in Q:
            a = L.ask(q["q"], limit=999); got, right = {x["page"] for x in a["pages"]}, set(q["pages"])
            cited += len(got); wrong += len(got - right)
            if right: full += right <= got; some += bool(right & got)
            else: quiet += not got
        print(f"{name:44} every right page cited {full}/{n}   at least one {some}/{n}   wrong pages {wrong} of {cited} cited   'not found' said rightly {quiet}/{len(Q) - n}"); return dict(every=full, some=some, questions=n, cited=cited, wrong=wrong, not_found=quiet, unanswerable=len(Q) - n)
    out = {}; LANG = ["English", "Hindi", "Bengali"]
    if copies:
        plain = {k: fold(re.sub(r"<[^>]+>", " ", copies.get(k, ""))) for k in P}; print("\n0. HOW WELL PATRAM READ THE 120 PAGES"); out["copied"] = {}
        for g, n in enumerate(LANG): v = [fold(b) in plain[k] for k, p in P.items() if p["lang"] == g for _, b in p["rows"]]; out["copied"][n] = [sum(v), len(v)]; print(f"  {n:9} values copied letter for letter {sum(v)}/{len(v)}")
        if one:
            lost = [k for k in P if str(fields(one.get(k, "")).get("marks", "NOT GIVEN")) in ("NOT GIVEN", "UNREADABLE", "", "[]")]; out["one_step_no_marks"] = {n: [sum(P[k]["lang"] == g for k in lost), sum(p["lang"] == g for p in P.values())] for g, n in enumerate(LANG)}; print("  English fields in one step, pages that came back with no body marks:", ", ".join(f"{n} {a}/{b}" for n, (a, b) in out["one_step_no_marks"].items()))
    print("\n1. FIND THE FAMILY (40 patients, 80 reports, invented people)")
    if copies:
        searches("Patram copy", copies); s, res = pehchaan({k: read(copies.get(k, "")) for k in P}, T)
        if one: line("Patram English fields in one step + matcher", pehchaan({k: from_json(fields(one.get(k, ""))) for k in P}, T)[0])
        line("PEHCHAAN: Patram copy, then matcher", s); out["matches"] = res
    if ocr:
        from run_tesseract import read_all, lines
        raw = read_all(P); line("Tesseract + matcher", pehchaan({k: read(lines(v)) for k, v in raw.items()}, T)[0])
    line("Perfect copies + matcher (upper limit)", pehchaan({k: read("\n".join(f"{a}: {b}" for a, b in p["rows"])) for k, p in P.items()}, T)[0])
    print(f"\n2. ASK A QUESTION ({len(Q)} questions in English, Hindi and Bengali)")
    if copies: out["questions"] = ask_all("PEHCHAAN: Patram copy, then ask", copies)
    if ocr: out["questions_tesseract"] = ask_all("Tesseract, then ask", {k: lines(v) for k, v in raw.items()})
    print("\n3. PUBLIC BENCHMARK: BaFCo, 60 real government form pages")
    try: B = bafco.pages(str(OUT/"bafco" if not REPLAY else pathlib.Path("out/bafco")))
    except OSError as e: print("   could not download the pages:", e); B = None
    if B:
        if not REPLAY: patram.read_many({k: (lambda k=k: bafco.picture(B[k])) for k in B}, OUT/"bafco_copies.json", COPY, 1800)
        b = saved("bafco_copies.json")
        if b: out["bafco_patram"] = bafco.score(B, b); bafco.show("Patram 1.5", out["bafco_patram"])
        if ocr: out["bafco_tesseract"] = bafco.score(B, bafco.tesseract(B)); bafco.show("Tesseract 5", out["bafco_tesseract"])
        if b and (not REPLAY or (OUT/"second_looks.json").exists()):
            from docs import benchmark, meaning
            print("\n4. ANY DOCUMENT: 60 of those questions, answered from the page by Patram"); out["documents"] = benchmark(B, b, None if REPLAY else patram, OUT/"second_looks.json", meaning())
    out["family"] = dict(table); pathlib.Path("out").mkdir(exist_ok=True); pathlib.Path("out/scores.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8"); print("\nSaved out/scores.json"); return out
if __name__ == "__main__": main()
