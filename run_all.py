"""One command for every result in the README.

  python3 run_all.py             reads all pages with Patram 1.5 on your GPU, then scores (about two hours on Kaggle's free T4 x2)
  python3 run_all.py --replay    scores the text Patram and Tesseract wrote, saved in results/. Needs no GPU and no extra libraries

A replay downloads one thing: the field names marked by the authors of the public benchmark.
A full run reads with Tesseract again when it is installed (tesseract-ocr, -hin, -ben)."""
import json
import pathlib
import re
import shutil
import sys

import bafco
import bengali
import measure
from ask import Library
from evaluate import pehchaan, score, word_search
from reader import fold, from_json, read
from run_tesseract import lines, read_all

R = pathlib.Path(__file__).parent
REPLAY = "--replay" in sys.argv
OUT = R / "results/patram" if REPLAY else pathlib.Path("out")
LANGUAGES = ["English", "Hindi", "Bengali"]
PATRAM, ONE_STEP = "PEHCHAAN: Patram copy, then matcher", "Patram English fields in one step + matcher"
TESSERACT, WORDS = "Tesseract + matcher", "Patram copy + word search"


def load(path):
    path = pathlib.Path(path)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def saved(name):
    """What Patram wrote, page -> text, or None when this file is not there."""
    d = load(OUT / name)
    return d and {k: v["text"] if isinstance(v, dict) else v for k, v in d.items()}


def plain(copy):
    return re.sub(r"<[^>]+>", " ", copy)


def fields(text):
    """The JSON object in Patram's one-step answer."""
    m = re.search(r"\{.*\}", text, re.S)
    try:
        d = json.loads(m.group(0)) if m else {}
    except ValueError:
        d = {}
    return {str(k).lower(): v for k, v in d.items()} if isinstance(d, dict) else {}


def read_pages(patram, papers):
    """The GPU part: both ways of asking, on the same 120 pages."""
    from PIL import Image
    from patram import COPY, FIELDS
    pictures = {k: (lambda k=k: Image.open(R / f"test2/{k}.jpg").convert("RGB")) for k in papers}
    print("Copying the 120 papers")
    patram.read_many(pictures, OUT / "test2_copies.json", COPY, 700)
    print("Asking for English fields in one step")
    patram.read_many(pictures, OUT / "test2_one_step.json", FIELDS, 500)


def how_well_read(papers, copies, one):
    """Values copied letter for letter, and pages where one step returned no body marks."""
    page = {k: fold(plain(copies.get(k, ""))) for k in papers}
    out = {"copied": {}}
    for g, name in enumerate(LANGUAGES):
        v = [fold(value) in page[k] for k, p in papers.items() if p["lang"] == g for _, value in p["rows"]]
        out["copied"][name] = [sum(v), len(v)]
        print(f"  {name:9} values copied letter for letter {sum(v)}/{len(v)}")
    if one:
        empty = ("NOT GIVEN", "UNREADABLE", "", "[]")
        lost = [k for k in papers if str(fields(one.get(k, "")).get("marks", "NOT GIVEN")) in empty]
        out["one_step_no_marks"] = {name: [sum(papers[k]["lang"] == g for k in lost), sum(p["lang"] == g for p in papers.values())] for g, name in enumerate(LANGUAGES)}
        print("  English fields in one step, pages that came back with no body marks:", ", ".join(f"{n} {a}/{b}" for n, (a, b) in out["one_step_no_marks"].items()))
    return out


def show_family(name, s):
    quiet = f"no match said rightly {s['quiet']}/{s['alone']}   sure but wrong {s['sure_wrong']}/{s['sure']}" if "quiet" in s else "always shows someone"
    print(f"{name:44} first {s['first']}/{s['pairs']}   top 3 {s['top3']}/{s['pairs']}   {quiet}")


def meaning_search(texts, truth, reports):
    """The usual way to search by meaning: a small multilingual embedding model."""
    from sentence_transformers import SentenceTransformer
    m = SentenceTransformer("intfloat/multilingual-e5-small", device="cpu")
    a = m.encode(["query: " + texts[h] for h in truth], normalize_embeddings=True)
    b = m.encode(["passage: " + texts[k] for k in reports], normalize_embeddings=True)
    return {h: [reports[j] for j in (-(b @ a[i])).argsort()] for i, h in enumerate(truth)}


def find_family(papers, truth, copies, one, ocr):
    """Every way of finding the family, on the same pages. Returns the scores, each way's first report, and our matches."""
    reports = [k for k in papers if k[0] == "M"]
    table, top, matches = {}, {}, None

    def add(name, scores, first=None):
        table[name] = scores
        show_family(name, scores)
        if first:
            top[name] = first

    def matcher(name, facts):
        scores, found = pehchaan(facts, truth)
        add(name, scores, {h: r["best"][0]["report"] for h, r in found.items()})
        return found

    if copies:
        texts = {k: plain(copies.get(k, "")) for k in papers}
        ranked = {h: word_search(texts, h, reports) for h in truth}
        add(WORDS, score(truth, ranked), {h: r[0] for h, r in ranked.items()})
        try:
            add("Patram copy + meaning search (e5-small)", score(truth, meaning_search(texts, truth, reports)))
        except ImportError:
            s = load(R / "results/patram/scores.json")["family"]["Patram copy + meaning search (e5-small)"]
            show_family("Patram copy + meaning search (e5-small)", s)
            print("   (that line is the saved Kaggle result: install sentence-transformers to run it again)")
        if one:
            matcher(ONE_STEP, {k: from_json(fields(one.get(k, ""))) for k in papers})
        matches = matcher(PATRAM, {k: read(copies.get(k, "")) for k in papers})
    matcher(TESSERACT, {k: read(lines(v)) for k, v in ocr.items()})
    matcher("Perfect copies + matcher (upper limit)", {k: read("\n".join(f"{a}: {b}" for a, b in p["rows"])) for k, p in papers.items()})
    return table, top, matches


def ask_all(name, texts, papers, questions, facts=None):
    library = Library({k: texts.get(k, "") for k in papers}, facts)
    r = dict(every=0, some=0, questions=sum(bool(q["pages"]) for q in questions), cited=0, wrong=0, right_pages=0, not_found=0)
    r["unanswerable"] = len(questions) - r["questions"]
    for q in questions:
        got, right = {x["page"] for x in library.ask(q["q"], limit=999)["pages"]}, set(q["pages"])
        r["cited"] += len(got)
        r["wrong"] += len(got - right)
        r["right_pages"] += len(right)
        if right:
            r["every"] += right <= got
            r["some"] += bool(right & got)
        else:
            r["not_found"] += not got
    print(f"{name:32} at least one right page {r['some']}/{r['questions']}   every right page {r['every']}/{r['questions']}   right pages cited {r['cited'] - r['wrong']} of {r['right_pages']}   wrong pages {r['wrong']} of {r['cited']} cited   'not found' said rightly {r['not_found']}/{r['unanswerable']}")
    return r


def read_bengali_again(papers, truth, copies, questions):
    """The change in bengali.py, beside the frozen result. Shown with and without the words we added, because three of them are also in the test papers."""
    out = {}
    pair = lambda h: papers[truth[h]]["lang"]
    for name, more in (("Frozen matcher, as above", None), ("Bengali read again", False), ("Bengali read again, with 13 added words", True)):
        bengali.USE_MORE = bool(more)
        reading, search = (read, pehchaan) if more is None else (bengali.read_again, bengali.find_all)
        facts = {k: reading(copies.get(k, "")) for k in papers}
        s, found = search(facts, truth)
        for g, language in enumerate(LANGUAGES):
            has = [h for h in truth if truth[h] and pair(h) == g]
            s[language] = [sum(found[h]["best"][0]["report"] == truth[h] for h in has), len(has)]
        s["missed"] = sum(found[h]["verdict"] == "NO GOOD MATCH" for h in truth if truth[h])
        show_family(name, s)
        print("     right report first, by the language of the report:", ", ".join(f"{x} {s[x][0]}/{s[x][1]}" for x in LANGUAGES) + f"   said 'no good match' though the report was there: {s['missed']}/{s['pairs']}")
        s["questions"] = ask_all("     questions", copies, papers, questions, facts)
        out[name] = s
    return out


def public_benchmark(patram, ocr_again):
    """BaFCo: printed text kept, right page found, and questions answered from the page."""
    out = {}
    try:
        pages = bafco.pages("out/bafco", pictures=not REPLAY)
    except OSError as e:
        print("   the field names could not be downloaded:", e)
        old = load(R / "results/patram/scores.json")
        for key, name in (("bafco_patram", "Patram 1.5"), ("bafco_tesseract", "Tesseract 5")):
            bafco.show(name, old[key])
        print("   (these lines are the saved result of an earlier run)")
        return out
    if not REPLAY:
        from patram import COPY
        patram.read_many({k: (lambda k=k: bafco.picture(pages[k])) for k in pages}, OUT / "bafco_copies.json", COPY, 1800)
    copies = saved("bafco_copies.json")
    if copies:
        out["bafco_patram"] = bafco.score(pages, copies)
        bafco.show("Patram 1.5", out["bafco_patram"])
    out["bafco_tesseract"] = bafco.score(pages, bafco.tesseract(pages) if ocr_again else load(R / "results/bafco_tesseract.json")["text"])
    bafco.show("Tesseract 5", out["bafco_tesseract"])
    out["bafco_perfect"] = bafco.score(pages, {k: " ; ".join(p["names"]) for k, p in pages.items()})
    bafco.show("(perfect reading)", out["bafco_perfect"])
    if copies and (not REPLAY or (OUT / "second_looks.json").exists()):
        from docs import benchmark, meaning
        print("\n4. ANY DOCUMENT: 60 of those questions, answered from the page by Patram")
        out["documents"] = benchmark(pages, copies, None if REPLAY else patram, OUT / "second_looks.json", meaning())
    return out


def main(patram=None):
    d = load(R / "test2/papers.json")
    papers, truth, questions = d["papers"], d["truth"], load(R / "test2/questions.json")
    ocr_again = not REPLAY and bool(shutil.which("tesseract"))
    OUT.mkdir(parents=True, exist_ok=True)
    if not REPLAY:
        from patram import Patram
        patram = patram or Patram()
        read_pages(patram, papers)
    copies, one = saved("test2_copies.json"), saved("test2_one_step.json")
    ocr = read_all(papers) if ocr_again else load(R / "results/tesseract.json")["text"]
    out = {}

    if copies:
        print("\n0. HOW WELL PATRAM READ THE 120 PAGES")
        out.update(how_well_read(papers, copies, one))
    print("\n1. FIND THE FAMILY (40 patients, 80 reports, invented people)")
    out["family"], top, out["matches"] = find_family(papers, truth, copies, one, ocr)
    if copies:
        out["compare"] = measure.compare(papers, truth, top, PATRAM)
    print(f"\n2. ASK A QUESTION ({len(questions)} questions in English, Hindi and Bengali)")
    if copies:
        out["questions"] = ask_all("PEHCHAAN: Patram copy, then ask", copies, papers, questions)
    out["questions_tesseract"] = ask_all("Tesseract, then ask", {k: lines(v) for k, v in ocr.items()}, papers, questions)
    print("\n3. PUBLIC BENCHMARK: BaFCo, 60 real government form pages")
    out.update(public_benchmark(patram, ocr_again))
    print("\n5. SPEED AND COST OF READING, from the time saved with every page")
    out["speed"] = measure.speed(OUT)

    if copies:
        print("\n6. AFTER THE TEST: Bengali pages read again, allowing for misread letters. Made after the results above were seen, so not a blind result")
        out["read_again"] = read_bengali_again(papers, truth, copies, questions)

    pathlib.Path("out").mkdir(exist_ok=True)
    pathlib.Path("out/scores.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\nSaved out/scores.json")
    return out


if __name__ == "__main__":
    main()
