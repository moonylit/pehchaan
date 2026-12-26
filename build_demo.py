"""Makes one self-contained page that replays real Patram results: python3 build_demo.py [test1|test2]"""
import base64, html, io, json, pathlib, re, sys
from PIL import Image
from reader import read; from matcher import Matcher
def point(s):
    m = re.match(r"(.*?)  \[patient: (.*) \| report: (.*)\]$", s, re.S); return dict(t=m[1], p=m[2], r=m[3]) if m else dict(t=s)
NICE = {"memory": "memory loss", "mental": "mental illness", "mute": "cannot speak", "deaf": "cannot hear"}
def tidy(x):
    if x["t"].startswith("CHECK THE PAGE of the "):
        w = x["t"].split(" ")[5].strip(","); q = x["t"].split("understood: ", 1)[1]; return dict(t="These words were not understood. Look at the page.", **({"r": q} if w == "report" else {"p": q}))
    if ": not mentioned for the " in x["t"]:
        q, w = x["t"].rsplit(": not mentioned for the ", 1); return dict(t="Mark found on one page only", **({"p": q} if w == "report" else {"r": q}))
    if x["t"].startswith("both: "): x["t"] = "both: " + NICE.get(x["t"][6:], x["t"][6:])
    return x
if __name__ == "__main__":
    R = pathlib.Path(__file__).parent; which = sys.argv[1] if len(sys.argv) > 1 else "test1"
    if which == "test1":
        t = (R/"results/test1_patram_output.txt").read_text(encoding="utf-8"); copies = {m[1]: m[2].strip() for m in re.finditer(r"^--- (\w\d) .*?\n.*?^\[copy\] (.*?)(?=^--- |\Z)", t, re.S | re.M)}; folder = R/"papers"
    else: copies = json.loads((R/"results/test2_results.json").read_text(encoding="utf-8"))["copies"]; folder = R/"test2"
    facts = {k: read(v) for k, v in copies.items()}; M = Matcher({k: f for k, f in facts.items() if k[0] == "M"})
    def pic(k):
        im = Image.open(folder/f"{k}.jpg").convert("RGB"); w, h = im.size; im = im.crop((0, 0, w, int(h * .72))); im.thumbnail((820, 820)); b = io.BytesIO(); im.save(b, "JPEG", quality=68); return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()
    def card(k):
        f = facts[k]; return dict(id=k, name=f["name"], sex=f["sex"] or "sex not read", age=f["age"], place=f["place"], date=f["date"].strftime("%d %b %Y") if f["date"] else "", copy=re.sub(r"<br/?>", " ", re.sub(r"</t[dh]>\s*<t[dh][^>]*>", ": ", copies[k])).replace("</tr>", "\n"))
    D = dict(patients=[], cards={}, n=len(M.r))
    for h in sorted(k for k in facts if k[0] == "H"):
        r = M.search(facts[h]); D["patients"].append(dict(id=h, verdict=r["verdict"], best=[dict(id=b["report"], score=b["score"], yes=[tidy(point(x)) for x in b["why"]], no=[tidy(point(x)) for x in b["against"]]) for b in r["best"] if b["score"] > 0]))
    use = {p["id"] for p in D["patients"]} | {b["id"] for p in D["patients"] for b in p["best"]}
    for k in use: D["cards"][k] = dict(card(k), img=pic(k)); D["cards"][k]["copy"] = re.sub(r"<[^>]+>", "", D["cards"][k]["copy"]).strip()
    page = (R/"demo_template.html").read_text(encoding="utf-8").replace("/*DATA*/", json.dumps(D, ensure_ascii=False).replace("</", "<\\/"))
    (R/"pehchaan_demo.html").write_text(page, encoding="utf-8"); print("pehchaan_demo.html", round(len(page) / 1e6, 1), "MB,", len(D["patients"]), "patients")
