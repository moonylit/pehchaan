"""Builds index.html, the website that replays real Patram results without a GPU.
  python3 build_demo.py [copies.json] [output.html]"""
import json, pathlib, re, sys
from reader import read; from matcher import Matcher
def bare(s):
    """Words without the formatting tags Patram sometimes copies with them. For showing only: scoring uses what it wrote."""
    return re.sub(r"</?[a-zA-Z][^>]*>", "", str(s or "")).strip()
def point(s):
    s = bare(s)
    m = re.match(r"(.*?)  \[patient: (.*) \| report: (.*)\]$", s, re.S); return dict(t=m[1], p=m[2], r=m[3]) if m else dict(t=s)
NICE = {"memory": "memory loss", "mental": "mental illness", "mute": "cannot speak", "deaf": "cannot hear"}
def tidy(x):
    if x["t"].startswith("CHECK THE PAGE of the "):
        w = x["t"].split(" ")[5].strip(","); q = x["t"].split("understood: ", 1)[1]; return dict(t="These words were not understood. Look at the page.", **({"r": q} if w == "report" else {"p": q}))
    if ": not mentioned for the " in x["t"]:
        q, w = x["t"].rsplit(": not mentioned for the ", 1); return dict(t="Mark found on one page only", **({"p": q} if w == "report" else {"r": q}))
    if x["t"].startswith("both: "): x["t"] = "both: " + NICE.get(x["t"][6:], x["t"][6:])
    return x
def build(copies, papers, truth, questions, summary):
    from ask import Library
    facts = {k: read(v) for k, v in copies.items()}; M = Matcher({k: f for k, f in facts.items() if k[0] == "M"}); lib = Library(copies)
    def card(k):
        f = facts[k]; t = re.sub(r"<br ?/?>", " ", re.sub(r"</t[dh]>\s*<t[dh][^>]*>", ": ", copies[k])).replace("</tr>", "\n"); return dict(name=bare(f["name"]), sex=f["sex"] or "sex not read", age=f["age"], lang=papers[k]["lang"], date=f["date"].strftime("%d %b %Y") if f["date"] else "", copy=re.sub(r"\n\s*\n+", "\n", re.sub(r"<[^>]+>", "", t)).strip())
    P = []
    for h in sorted(truth):
        r = M.search(facts[h]); best = [dict(id=b["report"], yes=[tidy(point(x)) for x in b["why"]], no=[tidy(point(x)) for x in b["against"]]) for b in r["best"] if b["score"] > 0]; P.append(dict(id=h, verdict=r["verdict"], truth=truth[h], best=best[:1] if r["verdict"] == "SHOW TO OFFICER" else best))
    other = lambda p: bool(p["best"]) and papers[p["id"]]["lang"] != papers[p["best"][0]["id"]]["lang"]; order = ["SHOW TO OFFICER", "UNSURE, SHOW THE TOP FEW", "NO GOOD MATCH"]
    P.sort(key=lambda p: (order.index(p["verdict"]), not other(p), p["id"]))          # pairs in two languages first
    Q = []
    for q in questions: a = lib.ask(q["q"], limit=999); Q.append(dict(q=q["q"], right=q["pages"], pages=[dict(id=x["page"], quote=bare(x["quote"])) for x in a["pages"]]))
    return dict(patients=P, questions=Q, cards={k: card(k) for k in copies}, n=len(M.r), summary=summary)
if __name__ == "__main__":
    R = pathlib.Path(__file__).parent.resolve(); src = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else R/"results/patram/test2_copies.json"; out = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else R/"index.html"; load = lambda f: json.loads(pathlib.Path(f).read_text(encoding="utf-8"))
    d = load(R/"test2/papers.json"); c = {k: v["text"] if isinstance(v, dict) else v for k, v in load(src).items()}; D = build({k: c.get(k, "") for k in d["papers"]}, d["papers"], d["truth"], load(R/"test2/questions.json"), load(R/"results/summary.json"))
    page = (R/"demo_template.html").read_text(encoding="utf-8").replace("/*DATA*/", json.dumps(D, ensure_ascii=False).replace("</", "<\\/")); out.write_text(page, encoding="utf-8"); print(out.name, round(len(page) / 1e6, 2), "MB,", len(D["patients"]), "patients,", len(D["questions"]), "questions")
