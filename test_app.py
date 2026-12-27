"""Checks the app's steps with a pretend Patram that copies perfectly: match, police station, and a family that files weeks later."""
import json, pathlib
from PIL import Image
from app import App
R = pathlib.Path(__file__).parent; d = json.loads((R/"test2/papers.json").read_text(encoding="utf-8")); P, T = d["papers"], d["truth"]; copy = lambda k: "".join(f"<tr><td>{a}</td><td>{b}</td></tr>" for a, b in P[k]["rows"])
class Pretend:
    def read(self, im, *a): return copy(self.page)
p = Pretend(); full = App(p, {k: copy(k) for k in P if k[0] == "M"}); pic = lambda k: Image.open(R/f"test2/{k}.jpg"); late = tried = wrong = 0
for h, m in T.items():
    if not m: continue
    p.page = h; _, _, c = full.family(pic(h))
    if c["weak"] or c["best"] != m: continue
    tried += 1; a = App(p, {k: copy(k) for k in P if k[0] == "M" and k != m}); _, _, c = a.family(pic(h)); n, t = a.keep(c); assert t.startswith("On file"), t
    other = next(k for k in P if k[0] == "M" and k not in (m, c["best"]) and P[k]["rows"][1][1] != P[m]["rows"][1][1]); p.page = other; a.add(pic(other), "Rampur"); wrong += bool(a.file[0]["case"])
    p.page = m; said, _ = a.add(pic(m), "Devgaon"); late += "Sent to Devgaon" in said
    if "Sent to Devgaon" in said: assert "Devgaon" in a.status(n); a.decide(a.file[0]["case"], "Devgaon", c and a.open(a.file[0]["case"], "Devgaon")[1][0]); assert "The family can be called" in a.status(n)
h, m = next((h, m) for h, m in T.items() if m and full.look(__import__("reader").read(copy(h)), pic(h))[1]["best"] == m); b = App(p, {k: copy(k) for k in P if k[0] == "M"}); p.page = h; n, _ = b.send(b.family(pic(h))[2]); st = b.station[m]; assert "needs your answer" in b.board(st) and all("needs your answer" not in b.board(s) for s in set(b.station.values()) - {s for _, s in b.cases[0]["shown"]}); b.decide(n, st, b.open(n, st)[1][0]); assert "Found, case 1" in b.board(st) and "1 found" in b.board(st)
h = next(h for h, m in T.items() if m and full.look(__import__("reader").read(copy(h)), pic(h))[1]["best"] == m); face = Image.new("RGB", (300, 400), "teal"); p.page = h; plain, _, _ = full.family(pic(h)); out, _, _ = full.family(pic(h), face); assert "Photo of the patient" in out and "No photo was added" in out and "Photo of the patient" not in plain
import tempfile; f = tempfile.mkdtemp() + "/t.db"; base = {k: copy(k) for k in P if k[0] == "M" and k != m}; p.page = h; a = App(p, base, f); n, _ = a.keep(a.family(pic(h), face)[2])          # stop the app, start it again, and only then does the family file
a = App(p, base, f); assert a.status(n).startswith("On file"); p.page = m; a.add(pic(m), "Devgaon", face); a = App(p, base, f); assert "NEW1" in a.copies and a.station["NEW1"] == "Devgaon" and a.faces["NEW1"] and "Devgaon" in a.status(n) and "needs your answer" in a.board("Devgaon"), a.status(n); a.decide(1, "Devgaon", a.open(1, "Devgaon")[1][0]); assert "Found" in App(p, base, f).board("Devgaon")
q = f[:-5] + "/r.pdf"; pic(m).convert("RGB").save(q); a = App(p, base); p.page = m; said, _ = a.add(None, "Rampur", None, q); assert said.startswith("Added as NEW1 for Rampur") and a.pics["NEW1"].height > 1000, said; pathlib.Path(q).write_text("not a pdf"); assert "could not be opened" in a.add(None, "Rampur", None, q)[0] and len(a.copies) == len(base) + 1
print(f"families who filed late and were found: {late} of {tried}   unrelated reports that raised a false alarm: {wrong}"); assert late >= tried - 2 and wrong <= 1; print("APP CHECKS PASSED")
