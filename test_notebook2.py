"""Runs the real notebook cells with a pretend Patram, including one page that fails and a second run that resumes."""
import json, os, pathlib, sys, tempfile, types, glob as G
R = pathlib.Path(__file__).parent.resolve(); nb = json.load(open(R/"pehchaan_test2.ipynb", encoding="utf-8")); src = [c["source"] for c in nb["cells"] if c["cell_type"] == "code"]
d = tempfile.mkdtemp(); os.chdir(d); sys.path = [d] + [p for p in sys.path if p not in ("", str(R))]
for s in src[1:4]: h, b = s.split("\n", 1); open(h.split()[1], "w", encoding="utf-8").write(b)
real = G.glob; G.glob = lambda p, recursive=False: real(p.replace("/kaggle/input", str(R/"test2")), recursive=recursive)
g = {}; exec(src[4], g); compile(src[5], "load", "exec"); P = g["PAPERS"]; from PIL import Image; o = Image.open
def op(p): im = o(p); c = im.convert; im.convert = lambda m: types.SimpleNamespace(k=pathlib.Path(p).stem); return im
Image.open = op; fail = {"M005"}; calls = []
def ask(im, prompt, limit):
    calls.append(im.k)
    if im.k in fail: raise RuntimeError("pretend crash")
    v = P[im.k]["rows"]
    if "Copy all" in prompt: return "<table>" + "".join(f"<tr><td>{a}</td><td>{b}</td></tr>" for a, b in v) + "</table>" if P[im.k]["layout"] == "table" else "\n".join(f"{a}: {b}" for a, b in v)
    return json.dumps(dict(name=v[0][1], sex=v[1][1].split(",")[0], age=v[1][1], date=v[3][1], marks=v[4][1] if P[im.k]["lang"] == 0 else "NOT GIVEN", clothes=v[5][1], items=v[6][1], condition=v[7][1])) if im.k != "M007" else "sorry"
g.update(readers=[ask, ask], MODEL="pretend", VERSION=None); exec(src[6], g); assert "M005" not in g["copies"] and len(g["copies"]) == 119
fail.clear(); calls.clear(); exec(src[6], g); assert calls == ["M005"], calls; assert len(g["copies"]) == 120
exec(src[7], g); exec(src[8], g); assert os.path.exists("test2_results.json"); print("\nALL CHECKS PASSED")
