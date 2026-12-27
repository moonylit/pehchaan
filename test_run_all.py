"""Runs run_all.py from start to end with a pretend Patram that copies perfectly, one that fails on a page, and the saved-output mode."""
import json, os, pathlib, sys, tempfile
R = pathlib.Path(__file__).parent.resolve(); sys.path.insert(0, str(R)); os.chdir(tempfile.mkdtemp()); os.environ["PATH"] = "/nowhere"
import bafco, random; r = random.Random(1); word = lambda: "".join(r.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(9))          # a small pretend benchmark, so nothing is downloaded
FORMS = {f"{g}{i}": dict(lang=g, path="", file="", names=[f"{word()} {word()}" for _ in range(5)]) for g in ("bn", "en") for i in range(12)}; name_of = {id(p): k for k, p in FORMS.items()}; bafco.pages = lambda f, pictures=True: FORMS; bafco.picture = lambda p: name_of[id(p)]
import run_all, patram
P = json.loads((R/"test2/papers.json").read_text(encoding="utf-8"))["papers"]; from PIL import Image; op = Image.open
def tagged(p): im = op(p); c = im.convert; k = pathlib.Path(p).stem; im.convert = lambda m: k; return im
Image.open = tagged; fail = {"M005"}
def ask(k, prompt, limit):
    if k in fail: raise RuntimeError("pretend crash")
    if k in FORMS: n = next((n for n in FORMS[k]["names"] if n in prompt), None); return "\n".join(FORMS[k]["names"]) if prompt == patram.COPY else f"ANSWER: here\nQUOTE: {n}" if n else "NOT ON THIS PAGE"
    v = P[k]["rows"]; return "<table>" + "".join(f"<tr><td>{a}</td><td>{b}</td></tr>" for a, b in v) + "</table>" if prompt == patram.COPY else json.dumps(dict(sex=v[1][1], age=v[1][1], marks=v[4][1], date=v[3][1]))
p = patram.Patram([ask, ask]); run_all.main(p); fail.clear(); o = run_all.main(p); assert len(json.loads(pathlib.Path("out/test2_copies.json").read_text())) == 120; assert o["family"]["PEHCHAAN: Patram copy, then matcher"]["first"] == 27, o["family"]
assert o["bafco_patram"]["en"]["kept"] == 60 and o["documents"]["by_patram"] == o["documents"]["look"]["right"] == 60 and o["documents"]["look"]["not_found"] == 60, o["documents"]; assert o["bafco_tesseract"]["en"]["kept"] == 0
import measure; assert measure.paired([1, 1, 1, 0], [0, 0, 0, 1]) == (3, 1, 0.625) and measure.paired([1] * 9, [0] * 9)[2] == 2 / 2 ** 9; c = o["compare"]["PEHCHAAN: Patram copy, then matcher"]; assert c["same"] == [8, 8] and c["different"] == [19, 22] and c["with_bengali"][1] == 14
print("\nALL CHECKS PASSED")
