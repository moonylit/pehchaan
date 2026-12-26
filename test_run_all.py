"""Runs run_all.py from start to end with a pretend Patram that copies perfectly, one that fails on a page, and the saved-output mode."""
import json, os, pathlib, sys, tempfile
R = pathlib.Path(__file__).parent.resolve(); sys.path.insert(0, str(R)); os.chdir(tempfile.mkdtemp()); os.environ["PATH"] = "/nowhere"
import bafco; bafco.pages = lambda f: {}          # the benchmark download is checked by bafco.py itself
import run_all, patram
P = json.loads((R/"test2/papers.json").read_text(encoding="utf-8"))["papers"]; from PIL import Image; op = Image.open
def tagged(p): im = op(p); c = im.convert; k = pathlib.Path(p).stem; im.convert = lambda m: k; return im
Image.open = tagged; fail = {"M005"}
def ask(k, prompt, limit):
    if k in fail: raise RuntimeError("pretend crash")
    v = P[k]["rows"]; return "<table>" + "".join(f"<tr><td>{a}</td><td>{b}</td></tr>" for a, b in v) + "</table>" if prompt == patram.COPY else json.dumps(dict(sex=v[1][1], age=v[1][1], marks=v[4][1], date=v[3][1]))
p = patram.Patram([ask, ask]); run_all.main(p); fail.clear(); o = run_all.main(p); assert len(json.loads(pathlib.Path("out/test2_copies.json").read_text())) == 120; assert o["family"]["PEHCHAAN: Patram copy, then matcher"]["first"] == 27, o["family"]
print("\nALL CHECKS PASSED")
