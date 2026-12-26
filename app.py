"""Pehchaan as an app: photograph a new page and use it. Needs a GPU for new pages.
  python3 app.py            on Kaggle or any GPU machine; prints a link you can open on a phone
Starts with the 80 invented missing reports already read. Nothing is sent to anyone, and new pages are forgotten when the app stops."""
import base64, html, io, json, pathlib, sys
from datetime import datetime; from threading import Lock
from PIL import Image, ImageOps
from reader import read; from matcher import Matcher, GOOD; from ask import Library
from build_demo import point, tidy
R = pathlib.Path(__file__).parent; SAY = {"SHOW TO OFFICER": "This may be {}", "UNSURE, SHOW THE TOP FEW": "Could be {}, but check carefully", "NO GOOD MATCH": "Weak match: {}"}
CSS = """.pv h2{font-size:26px;margin:6px 0}.pv p{max-width:68ch}.pv .two{display:grid;grid-template-columns:1fr 1fr;gap:14px}.pv img{width:100%;border:1px solid #8886;border-radius:6px}.pv table{width:100%;border-collapse:collapse;margin-top:14px}.pv td,.pv th{text-align:left;padding:9px 10px;border-bottom:1px solid #8885;vertical-align:top}.pv .y{color:#0c6b52;font-weight:700}.pv .n{color:#b0421f;font-weight:700}@media(prefers-color-scheme:dark){.pv .y{color:#5fd0ad}.pv .n{color:#f0997c}}"""
e = lambda s: html.escape(str(s or ""))
def src(im): im = im.copy(); im.thumbnail((900, 900)); b = io.BytesIO(); im.save(b, "JPEG", quality=75); return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()
def upright(im): im = ImageOps.exif_transpose(im).convert("RGB"); im.thumbnail((1800, 1800)); return im
STATIONS = ["Rampur", "Devgaon", "Lakshmipur"]          # invented. The 80 sample reports are shared out between them, because the papers do not name a station
class App:
    def __init__(self, patram, copies): self.p = patram; self.copies = dict(copies); self.pics = {}; self.n = 0; self.cases = []; self.station = {k: STATIONS[i % 3] for i, k in enumerate(sorted(self.copies))}; self.lock = Lock(); self.refresh()
    def refresh(self): self.facts = {k: read(v) for k, v in self.copies.items()}; self.m = Matcher(self.facts); self.lib = Library(self.copies)
    def pic(self, k): return self.pics.get(k) or Image.open(R/f"test2/{k}.jpg").convert("RGB")
    def family(self, im):
        if im is None: return "<div class=pv><p>Add a photo of the hospital sheet first.</p></div>", "", None
        im = upright(im); copy = self.p.read(im); f = read(copy)
        if not (f["marks"] or f["clothes"] or f["items"]): return "<div class=pv><h2>I could not find any marks, clothes or belongings on this page</h2><p>Check the photo is sharp and shows the whole sheet. What Patram read is below.</p></div>", copy, None
        r = self.m.search(f)
        weak = r["verdict"] == "NO GOOD MATCH"; out = f"<h2>No strong match in {len(self.facts)} missing reports</h2><p>The family may not have reported yet, or a page may have been misread. These are the closest reports, to check by eye. They are often the wrong person.</p>" if weak else ""
        shown = []
        for b in r["best"][:1 if r["verdict"] == "SHOW TO OFFICER" else 3]:
            if b["score"] < (0.01 if weak else GOOD): continue
            k = b["report"]; shown.append((f"{self.facts[k]['name'] or 'No name read'} (report {k})", self.station[k])); row = lambda x, c, s: f"<tr><td><span class={c}>{s}</span> {e(x['t'][:1].upper() + x['t'][1:])}</td><td>{e(x.get('p'))}</td><td>{e(x.get('r'))}</td></tr>"
            out += f"<h2>{e(SAY[r['verdict']].format(self.facts[k]['name'] or k))}</h2><p>Report {k}, filed at {e(self.station[k])} police station. A suggestion only: a police officer must confirm it before anyone calls the family.</p><div class=two><img alt='Hospital sheet' src='{src(im)}'><img alt='Missing report {k}' src='{src(self.pic(k))}'></div><table><tr><th>What was compared</th><th>On the hospital sheet</th><th>On the report</th></tr>" + "".join(row(tidy(point(x)), "y", "Fits:") for x in b["why"]) + "".join(row(tidy(point(x)), "n", "Check:") for x in b["against"]) + "</table>"
        out = f"<div class=pv>{out}</div>"; who = f"{(f['sex'] or 'Patient').capitalize()}, {'about ' + str(f['age']) if f['age'] else 'age not read'}"; return out, copy, dict(html=out, who=who, shown=shown) if shown else None
    def send(self, case):
        """The nurse passes a possible match on. It goes to the police station that filed each report shown. Returns the case number and what to tell the nurse."""
        if not case: return None, "Find a possible family first."
        with self.lock: self.cases.append(dict(case, answers={}, at=datetime.now().strftime("%H:%M"))); n = len(self.cases)
        return n, self.status(n)
    def status(self, n):
        if not n: return ""
        c = self.cases[n - 1]; yes = next(((s, a) for s, a in c["answers"].items() if a), None); left = [s for s in dict.fromkeys(s for _, s in c["shown"]) if s not in c["answers"]]
        if yes: return f"Case {n}: {yes[0]} police confirmed {yes[1]}. The family can be called."
        return f"Case {n}: " + (f"sent to {' and '.join(left)} police. Waiting for an answer." if left else "the police say none of these reports is this patient.")
    def waiting(self, station): return [(f"Case {i}: {c['who']}, sent {c['at']}" + (" (answered)" if station in c["answers"] else ""), i) for i, c in enumerate(self.cases, 1) if any(s == station for _, s in c["shown"])][::-1]
    def open(self, n, station):
        if not n: return f"<div class=pv><p>No case has been sent to {e(station)} yet.</p></div>", [], ""
        c = self.cases[n - 1]; return c["html"], [x for x, s in c["shown"] if s == station] + ["Not our report"], self.status(n) if station in c["answers"] else "Waiting for your answer."
    def decide(self, n, station, answer):
        if not n: return "Choose a case first."
        if not answer: return "Choose a report, or Not our report."
        self.cases[n - 1]["answers"][station] = None if answer == "Not our report" else answer; return self.status(n)
    def add(self, im, station=STATIONS[0]):
        if im is None: return "Add a photo of the missing-person report first.", ""
        im = upright(im); copy = self.p.read(im); self.n += 1; k = f"NEW{self.n}"; self.copies[k] = copy; self.pics[k] = im; self.station[k] = station or STATIONS[0]; self.refresh(); return f"Added as {k} for {self.station[k]} police station. {len(self.copies)} reports are now searched.", copy
    def ask(self, q):
        if not (q or "").strip(): return "<div class=pv><p>Type a question first.</p></div>"
        a = self.lib.ask(q)
        if not a["found"]: return f"<div class=pv><h2>Not found</h2><p>None of the {len(self.copies)} pages says this.</p></div>"
        return f"<div class=pv><h2>{len(a['pages']) + a['more']} page{'s' if len(a['pages']) + a['more'] > 1 else ''}</h2>" + "".join(f"<table><tr><td style='width:180px'><img alt='Page {x['page']}' src='{src(self.pic(x['page']))}'></td><td><b>Page {x['page']}</b><br>{e(x['name'])}<br>“{e(x['quote'])}”</td></tr></table>" for x in a["pages"]) + (f"<p>And {a['more']} more.</p>" if a["more"] else "") + "</div>"
def ui(app):
    import gradio as gr
    with gr.Blocks(title="Pehchaan", css=CSS) as d:
        gr.Markdown("# Pehchaan\nFinds the family of a patient who can't say who they are. Use invented pages only, never a real medical or identity record.")
        with gr.Tab("Find the family"):
            i = gr.Image(type="pil", label="Photo of the hospital sheet", height=380); b = gr.Button("Find the family", variant="primary"); o = gr.HTML(); found = gr.State(); mine = gr.State()
            s = gr.Button("Send to the police station", variant="primary", visible=False); told = gr.Textbox(label="Police officer's answer", visible=False); c = gr.Textbox(label="What Patram copied from the page", lines=6)
            def find(im): h, t, case = app.family(im); return h, t, case, None, gr.update(visible=bool(case)), gr.update(value="", visible=False)
            def send(case): n, t = app.send(case); return n, gr.update(value=t, visible=True), gr.update(visible=False)
            b.click(find, i, [o, c, found, mine, s, told]); s.click(send, found, [mine, told, s])
        with gr.Tab("Ask a question"): q = gr.Textbox(label="Question, in English, Hindi or Bengali", placeholder="किसके बाएँ कान के पास तिल है?"); b2 = gr.Button("Ask", variant="primary"); o2 = gr.HTML(); b2.click(app.ask, q, o2); q.submit(app.ask, q, o2)
        with gr.Tab("Add a missing report"): st = gr.Dropdown(STATIONS, value=STATIONS[0], label="Your police station"); i3 = gr.Image(type="pil", label="Photo of the missing-person report", height=380); b3 = gr.Button("Add report", variant="primary"); o3 = gr.Textbox(label="Result"); c3 = gr.Textbox(label="What Patram copied from the page", lines=6); b3.click(app.add, [i3, st], [o3, c3])
        with gr.Tab("Police officer") as police:
            gr.Markdown("A possible match goes to the station that filed the missing report. This is a demo: there is no sign-in, and no real police system is connected.")
            me = gr.Dropdown(STATIONS, value=STATIONS[0], label="Your police station"); which = gr.Dropdown([], label="Cases, newest first"); page = gr.HTML(); pick = gr.Radio([], label="Which report is this patient?"); ok = gr.Button("Save my answer", variant="primary"); said = gr.Textbox(label="Result")
            def show(n, m): h, names, t = app.open(n, m); return h, gr.update(choices=names, value=None), t
            which.change(show, [which, me], [page, pick, said]); ok.click(app.decide, [which, me, pick], said)
            def change(m): L = app.waiting(m); n = L[0][1] if L else None; return gr.update(choices=L, value=n), *show(n, m)
            me.change(change, me, [which, page, pick, said]); d.load(change, me, [which, page, pick, said])
        def tick(n, k, m): L = app.waiting(m); n = n if n in [x for _, x in L] else None; return app.status(k), gr.update(choices=L, value=n or (L[0][1] if L else None))
        gr.Timer(3).tick(tick, [which, mine, me], [told, which], show_progress="hidden")
    return d
if __name__ == "__main__":
    from patram import Patram, COPY
    p = Patram(); f = R/"results/patram/test2_copies.json"; reports = [k for k in json.loads((R/"test2/papers.json").read_text(encoding="utf-8"))["papers"] if k[0] == "M"]
    if f.exists(): d = json.loads(f.read_text(encoding="utf-8")); copies = {k: d[k]["text"] for k in reports}
    else: print("Reading the 80 reports first"); pathlib.Path("out").mkdir(exist_ok=True); copies = p.read_many({k: (lambda k=k: Image.open(R/f"test2/{k}.jpg").convert("RGB")) for k in reports}, "out/test2_copies.json", COPY, 700)
    ui(App(p, copies)).launch(share="--share" in sys.argv or pathlib.Path("/kaggle").exists())
