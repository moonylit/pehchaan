"""Runs every notebook cell except the GPU ones, with a pretend Patram, to check the code and the scoring."""
import json, ast, os, tempfile
nb = json.load(open("pehchaan_test1.ipynb", encoding="utf-8")); src = [c["source"] for c in nb["cells"] if c["cell_type"] == "code"]
for s in src[1:]: ast.parse(s)
def run(fake):
    g = {}; exec(src[1], g); exec(src[2], g); g["MODEL"] = "pretend"; ids = {id(v): k for k, v in g["papers"].items()}; cs = {c["id"]: c for c in g["CASES"]}
    g["ask"] = lambda im, p, limit=500: fake(cs[ids[id(im)]]); exec(src[4], g); exec(src[5], g); return g["totals"]
perfect = lambda c: "```json\n" + json.dumps({f: " ".join(w[0] for w in t) for f, t in c["truth"].items()}) + "\n```"
os.chdir(tempfile.mkdtemp())
t = run(perfect); assert all(a == b for a, b in t.values()), t
t = run(lambda c: "sorry"); assert all(a == 0 for a, b in t.values()), t
t = run(lambda c: json.dumps(dict(sex="female", age="160", marks=["none"])));  assert t["sex"][0] == 4 and t["age"][0] == 0, t
print("\nALL CHECKS PASSED")
