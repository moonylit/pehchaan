"""Pehchaan as an app: photograph a new page and use it. Needs a GPU for new pages.
  python3 app.py            on Kaggle or any GPU machine; prints a link you can open on a phone
Starts with the 80 invented missing reports already read. Nothing is sent to anyone, and what you add is kept in pehchaan.db on this machine. Delete that file to start again."""
import base64, html, io, json, pathlib, sqlite3, sys
from datetime import datetime; from functools import lru_cache; from threading import Lock
from PIL import Image, ImageOps
from bengali import BengaliMatcher, read_again; from matcher import GOOD; from ask import Library; from docs import Documents, meaning, pages_of
from build_demo import bare, point, tidy
R = pathlib.Path(__file__).parent; SAY = {"SHOW TO OFFICER": "This may be {}", "UNSURE, SHOW THE TOP FEW": "Could be {}, but check carefully", "NO GOOD MATCH": "Weak match: {}"}
CSS = """.pv h2{font-size:26px;margin:6px 0}.pv p{max-width:68ch}.pv .two{display:grid;grid-template-columns:1fr 1fr;gap:14px}.pv img{width:100%;border:1px solid #8886;border-radius:6px}.pv .faces{margin-top:14px}.pv .faces img{max-height:320px;object-fit:contain;object-position:left}.pv table{width:100%;border-collapse:collapse;margin-top:14px}.pv td,.pv th{text-align:left;padding:9px 10px;border-bottom:1px solid #8885;vertical-align:top}.pv .y{color:#0c6b52;font-weight:700}.pv .n{color:#b0421f;font-weight:700}@media(prefers-color-scheme:dark){.pv .y{color:#5fd0ad}.pv .n{color:#f0997c}}"""
e = lambda s: html.escape(bare(s))
def src(im): im = im.copy(); im.thumbnail((900, 900)); b = io.BytesIO(); im.save(b, "JPEG", quality=75); return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()
def upright(im): im = ImageOps.exif_transpose(im).convert("RGB"); im.thumbnail((1800, 1800)); return im
STATIONS = ["Rampur", "Devgaon", "Lakshmipur"]          # invented. The 80 sample reports are shared out between them, because the papers do not name a station
known = lru_cache(4096)(read_again)          # a page that was understood once is not worked out again
class Store:
    """One SQLite file with every report, case and patient on file, so they are still there after a restart."""
    def __init__(self, file): self.db = sqlite3.connect(file, check_same_thread=False); self.lock = Lock(); self.db.execute("create table if not exists record(kind text, id text, data text, page blob, face blob, primary key(kind, id))")
    def put(self, kind, id, data, page=None, face=None):
        def jpg(im):
            if im is None: return None
            b = io.BytesIO(); im.save(b, "JPEG", quality=88); return b.getvalue()
        with self.lock, self.db: self.db.execute("insert or replace into record values(?,?,?,?,?)", (kind, str(id), json.dumps(data, ensure_ascii=False), jpg(page), jpg(face)))
    def all(self, kind):
        pic = lambda b: Image.open(io.BytesIO(b)).convert("RGB") if b else None
        with self.lock: rows = self.db.execute("select id, data, page, face from record where kind=? order by rowid", (kind,)).fetchall()
        return [(i, json.loads(d), pic(p), pic(f)) for i, d, p, f in rows]
class App:
    def __init__(self, patram, copies, file=":memory:"):
        self.p = patram; self.copies = dict(copies); self.pics = {}; self.faces = {}; self.cases = []; self.file = []; self.lock = Lock(); self.station = {k: STATIONS[i % 3] for i, k in enumerate(sorted(self.copies))}; self.db = Store(file)
        for k, d, page, face in self.db.all("report"): self.copies[k] = d["copy"]; self.station[k] = d["station"]; self.pics[k] = page; self.faces[k] = face
        load = lambda d, page, face: dict(d, shown=[tuple(x) for x in d["shown"]], f=known(d["copy"]), im=page, face=face)
        self.cases = [load(*x) for _, *x in sorted(self.db.all("case"), key=lambda x: int(x[0]))]; self.file = [load(*x) for _, *x in sorted(self.db.all("file"), key=lambda x: int(x[0]))]
        self.n = max([int(k[3:]) for k in self.copies if k.startswith("NEW")], default=0); self.refresh()
    def save(self, kind, n): c = (self.cases if kind == "case" else self.file)[n - 1]; self.db.put(kind, n, {k: v for k, v in c.items() if k not in ("f", "im", "face")}, c["im"], c["face"])
    def refresh(self): self.facts = {k: known(v) for k, v in self.copies.items()}; self.m = BengaliMatcher(self.facts); self.lib = Library(self.copies, self.facts)
    def pic(self, k): return self.pics.get(k) or Image.open(R/f"test2/{k}.jpg").convert("RGB")
    def family(self, im, face=None):
        if im is None: return "<div class=pv><p>Add a photo of the hospital sheet first.</p></div>", "", None
        im = upright(im); copy = self.p.read(im); f = known(copy)
        if not (f["marks"] or f["clothes"] or f["items"]): return "<div class=pv><h2>I could not find any marks, clothes or belongings on this page</h2><p>Check the photo is sharp and shows the whole sheet. What Patram read is below.</p></div>", copy, None
        out, case = self.look(f, im, face and upright(face), copy); return out, copy, case
    def look(self, f, im, face=None, copy=""):
        """Searches every report for one patient. Returns the page to show and the case that can be sent on."""
        r = self.m.search(f)
        weak = r["verdict"] == "NO GOOD MATCH"; out = f"<h2>No strong match in {len(self.facts)} missing reports</h2><p>The family may not have reported yet, or a page may have been misread. These are the closest reports, to check by eye. They are often the wrong person.</p>" if weak else ""
        shown = []
        for b in r["best"][:1 if r["verdict"] == "SHOW TO OFFICER" else 3]:
            if b["score"] < (0.01 if weak else GOOD): continue
            k = b["report"]; shown.append((f"{bare(self.facts[k]['name']) or 'No name read'} (report {k})", self.station[k])); row = lambda x, c, s: f"<tr><td><span class={c}>{s}</span> {e(x['t'][:1].upper() + x['t'][1:])}</td><td>{e(x.get('p'))}</td><td>{e(x.get('r'))}</td></tr>"
            out += f"<h2>{e(SAY[r['verdict']].format(self.facts[k]['name'] or k))}</h2><p>Report {k}, filed at {e(self.station[k])} police station. A suggestion only: a police officer must confirm it before anyone calls the family.</p><div class=two><img alt='Hospital sheet' src='{src(im)}'><img alt='Missing report {k}' src='{src(self.pic(k))}'></div>{self.people(face, self.faces.get(k))}<table><tr><th>What was compared</th><th>On the hospital sheet</th><th>On the report</th></tr>" + "".join(row(tidy(point(x)), "y", "Fits:") for x in b["why"]) + "".join(row(tidy(point(x)), "n", "Check:") for x in b["against"]) + "</table>"
        out = f"<div class=pv>{out}</div>"; who = f"{(f['sex'] or 'Patient').capitalize()}, {'about ' + str(f['age']) if f['age'] else 'age not read'}"; return out, dict(html=out, who=who, shown=shown, best=r["best"][0]["report"], weak=weak, f=f, im=im, face=face, copy=copy)
    def people(self, a, b):
        """Photos of the two people for the officer and the family to compare by eye. No face recognition is used."""
        if not (a or b): return ""
        one = lambda im, who: f"<div><p>{who}</p>" + (f"<img alt='{who}' src='{src(im)}'>" if im else "<p>No photo was added.</p>") + "</div>"; return f"<div class='two faces'>{one(a, 'Photo of the patient')}{one(b, 'Photo of the missing person')}</div><p>Compare the photos by eye. They do not change the match.</p>"
    def send(self, case):
        """The nurse passes a possible match on. It goes to the police station that filed each report shown. Returns the case number and what to tell the nurse."""
        if not case or not case["shown"]: return None, "Find a possible family first."
        with self.lock: self.cases.append(dict(case, answers={}, at=datetime.now().strftime("%H:%M"))); n = len(self.cases); self.save("case", n)
        return n, self.status(n)
    def keep(self, case):
        """No family yet: the patient stays on file and is checked again whenever a report is added."""
        if not case: return None, "Find a possible family first."
        with self.lock: self.file.append(dict(case, case=None)); n = f"file {len(self.file)}"; self.save("file", len(self.file))
        return n, self.status(n)
    def recheck(self, k):
        """Compares a new report with every patient on file. A good match goes to the station that filed it."""
        said = []
        for i, p in enumerate(self.file, 1):
            if p["case"]: continue
            _, c = self.look(p["f"], p["im"], p["face"], p["copy"])
            if c["best"] == k and not c["weak"]: p["case"], _ = self.send(c); self.save("file", i); said.append(f"This may be a patient on file: {c['who']}. Sent to {self.station[k]} police station as case {p['case']}.")
        return " ".join(said)
    def status(self, n):
        if not n: return ""
        if isinstance(n, str): p = self.file[int(n.split()[1]) - 1]; return "A new report may fit this patient. " + self.status(p["case"]) if p["case"] else "On file. This patient will be checked against every new missing report."
        c = self.cases[n - 1]; yes = next(((s, a) for s, a in c["answers"].items() if a), None); left = [s for s in dict.fromkeys(s for _, s in c["shown"]) if s not in c["answers"]]
        if yes: return f"Case {n}: {yes[0]} police confirmed {yes[1]}. The family can be called."
        return f"Case {n}: " + (f"sent to {' and '.join(left)} police. Waiting for an answer." if left else "the police say none of these reports is this patient.")
    def waiting(self, station): return [(f"Case {i}: {c['who']}, sent {c['at']}" + (" (answered)" if station in c["answers"] else ""), i) for i, c in enumerate(self.cases, 1) if any(s == station for _, s in c["shown"])][::-1]
    def board(self, station):
        """Everyone reported missing at this station, with what has happened so far. Found people and new matches come first."""
        state = {}
        for i, c in enumerate(self.cases, 1):
            for x, s in c["shown"]:
                if s != station: continue
                k = x.rsplit("report ", 1)[1].rstrip(")"); a = c["answers"].get(station, ""); new = (0, f"Possible match, case {i}: needs your answer") if a == "" else (1, f"Found, case {i}") if a == x else None
                if new and (k not in state or new[0] == 1 or state[k][0] != 1): state[k] = new
        mine = sorted((k for k, s in self.station.items() if s == station and k in self.facts), key=lambda k: (state.get(k, (2,))[0], k)); n = [sum(v[0] == j for v in state.values()) for j in (0, 1)]
        row = lambda k: (lambda f: f"<tr><td><b>{e(f['name'] or 'Name not read')}</b><br>{e((f['sex'] or 'sex not read').capitalize())}{', ' + str(f['age']) if f['age'] else ''}</td><td>{e(f['date'].strftime('%d %b %Y') if f['date'] else 'not read')}</td><td>{'<span class=y>' if k in state else ''}{e(state[k][1] if k in state else 'Still missing')}{'</span>' if k in state else ''}</td></tr>")(self.facts[k])
        return f"<div class=pv><h2>{len(mine)} people reported missing at {e(station)}</h2><p>{n[0]} with a possible match, {n[1]} found, {len(mine) - len(state)} still missing.</p><table><tr><th>Person</th><th>Missing since</th><th>Status</th></tr>{''.join(map(row, mine))}</table></div>"
    def open(self, n, station):
        if not n: return f"<div class=pv><p>No case has been sent to {e(station)} yet.</p></div>", [], ""
        c = self.cases[n - 1]; return c["html"], [x for x, s in c["shown"] if s == station] + ["Not our report"], self.status(n) if station in c["answers"] else "Waiting for your answer."
    def decide(self, n, station, answer):
        if not n: return "Choose a case first."
        if not answer: return "Choose a report, or Not our report."
        self.cases[n - 1]["answers"][station] = None if answer == "Not our report" else answer; self.save("case", n); return self.status(n)
    def add(self, im, station=STATIONS[0], face=None, pdf=None):
        if im is None and pdf:
            try: im = pages_of([pdf], 1)[0][1]
            except Exception: return "This PDF could not be opened. Check that it is not password protected.", ""
        if im is None: return "Add a photo or PDF of the missing-person report first.", ""
        im = upright(im); copy = self.p.read(im); self.n += 1; k = f"NEW{self.n}"; self.copies[k] = copy; self.pics[k] = im; self.station[k] = station or STATIONS[0]; self.faces[k] = face and upright(face); self.refresh(); self.db.put("report", k, dict(copy=copy, station=self.station[k]), im, self.faces[k]); return f"Added as {k} for {self.station[k]} police station. {len(self.copies)} reports are now searched. {self.recheck(k)}".strip(), copy
    def ask(self, q):
        if not (q or "").strip(): return "<div class=pv><p>Type a question first.</p></div>"
        a = self.lib.ask(q)
        if not a["found"]: return f"<div class=pv><h2>Not found</h2><p>None of the {len(self.copies)} pages says this.</p></div>"
        return f"<div class=pv><h2>{len(a['pages']) + a['more']} page{'s' if len(a['pages']) + a['more'] > 1 else ''}</h2>" + "".join(f"<table><tr><td style='width:180px'><img alt='Page {x['page']}' src='{src(self.pic(x['page']))}'></td><td><b>Page {x['page']}</b><br>{e(x['name'])}<br>“{e(x['quote'])}”</td></tr></table>" for x in a["pages"]) + (f"<p>And {a['more']} more.</p>" if a["more"] else "") + "</div>"
def answer(d, q):
    """The page shown for a question about someone's own documents."""
    if d is None or not d.names: return "<div class=pv><p>Add your documents first.</p></div>"
    if not (q or "").strip(): return "<div class=pv><p>Type a question first.</p></div>"
    a = d.ask(q)
    if not a["found"]: return f"<div class=pv><h2>Not found</h2><p>Patram looked again at the most likely pages ({e(', '.join(a['looked']))}) and none of them answers this.</p></div>"
    if a["by"] == "search": return f"<div class=pv><h2>This passage matches</h2><p>Patram gave no short answer, but <b>{e(a['page'])}</b> has the words you asked about: “{e(a['quote'])}”</p><div class=two><img alt='{e(a['page'])}' src='{src(d.pics[a['page']])}'></div></div>"
    return f"<div class=pv><h2>{e(a['answer'])}</h2><p><b>{e(a['page'])}</b> says: “{e(a['quote'])}”</p><div class=two><img alt='{e(a['page'])}' src='{src(d.pics[a['page']])}'></div></div>"
def ui(app):
    import gradio as gr
    embed = meaning()
    with gr.Blocks(title="Pehchaan", css=CSS) as d:
        gr.Markdown("# Pehchaan\nFinds the family of a patient who can't say who they are. Use invented pages only, never a real medical or identity record, and only photos of people who agreed.")
        with gr.Tab("Find the family"):
            i = gr.Image(type="pil", label="Photo of the hospital sheet", height=380); face = gr.Image(type="pil", label="Photo of the patient (optional)", height=220); b = gr.Button("Find the family", variant="primary"); o = gr.HTML(); found = gr.State(); mine = gr.State()
            s = gr.Button("Send to the police station", variant="primary", visible=False); hold = gr.Button("No family yet: keep this patient on file", visible=False); told = gr.Textbox(label="What happens next", visible=False); c = gr.Textbox(label="What Patram copied from the page", lines=6)
            def find(im, who): h, t, case = app.family(im, who); return h, t, case, None, gr.update(visible=bool(case and case["shown"])), gr.update(value="", visible=False), gr.update(visible=bool(case))
            def done(n, t): return n, gr.update(value=t, visible=True), gr.update(visible=False), gr.update(visible=False)
            def send(case): return done(*app.send(case))
            def keep(case): return done(*app.keep(case))
            b.click(find, [i, face], [o, c, found, mine, s, told, hold]); s.click(send, found, [mine, told, s, hold]); hold.click(keep, found, [mine, told, s, hold])
        with gr.Tab("Ask a question"): q = gr.Textbox(label="Question, in English, Hindi or Bengali", placeholder="किसके बाएँ कान के पास तिल है?"); b2 = gr.Button("Ask", variant="primary"); o2 = gr.HTML(); b2.click(app.ask, q, o2); q.submit(app.ask, q, o2)
        with gr.Tab("Add a missing report"): st = gr.Dropdown(STATIONS, value=STATIONS[0], label="Your police station"); i3 = gr.Image(type="pil", label="Photo of the missing-person report", height=380); pdf3 = gr.File(file_types=[".pdf"], label="Or a PDF of the report (first page is read)"); face3 = gr.Image(type="pil", label="Photo of the missing person (optional)", height=220); b3 = gr.Button("Add report", variant="primary"); o3 = gr.Textbox(label="Result"); c3 = gr.Textbox(label="What Patram copied from the page", lines=6); b3.click(app.add, [i3, st, face3, pdf3], [o3, c3])
        with gr.Tab("Your own documents"):
            gr.Markdown("Upload any PDF or photos, up to 40 pages, then ask. Patram copies each page, then looks again at the likely pages before answering. On a free T4 GPU a short form takes about half a minute and a full page up to three and a half minutes; two pages are read at once.")
            up = gr.File(file_count="multiple", file_types=[".pdf", "image"], label="PDFs or photos"); b5 = gr.Button("Read the documents", variant="primary"); pages_read = gr.Textbox(label="Pages read"); mydocs = gr.State()
            q5 = gr.Textbox(label="Question, in English, Hindi or Bengali"); b6 = gr.Button("Ask", variant="primary"); o5 = gr.HTML()
            def take(files):
                if not files: return None, "Add a PDF or photo first."
                try: p = pages_of(files)
                except Exception: return None, "One of the files could not be opened. Use a PDF, JPG or PNG that is not password protected."
                d = Documents(app.p, embed); d.add(p); return d, f"{len(d.names)} page{'s' if len(d.names) != 1 else ''} read. You can ask now."
            b5.click(take, up, [mydocs, pages_read]); b6.click(answer, [mydocs, q5], o5); q5.submit(answer, [mydocs, q5], o5)
        with gr.Tab("Police officer") as police:
            gr.Markdown("A possible match goes to the station that filed the missing report. This is a demo: there is no sign-in, and no real police system is connected.")
            me = gr.Dropdown(STATIONS, value=STATIONS[0], label="Your police station"); which = gr.Dropdown([], label="Cases, newest first"); page = gr.HTML(); pick = gr.Radio([], label="Which report is this patient?"); ok = gr.Button("Save my answer", variant="primary"); said = gr.Textbox(label="Result")
            with gr.Accordion("Missing people reported at your station", open=True): board = gr.HTML()
            def show(n, m): h, names, t = app.open(n, m); return h, gr.update(choices=names, value=None), t
            which.change(show, [which, me], [page, pick, said]); ok.click(lambda n, m, a: (app.decide(n, m, a), app.board(m)), [which, me, pick], [said, board])
            def change(m): L = app.waiting(m); n = L[0][1] if L else None; return gr.update(choices=L, value=n), *show(n, m), app.board(m)
            me.change(change, me, [which, page, pick, said, board]); d.load(change, me, [which, page, pick, said, board])
        def tick(n, k, m): L = app.waiting(m); n = n if n in [x for _, x in L] else None; return app.status(k), gr.update(choices=L, value=n or (L[0][1] if L else None)), app.board(m)
        gr.Timer(3).tick(tick, [which, mine, me], [told, which, board], show_progress="hidden")
    return d
if __name__ == "__main__":
    from patram import Patram, COPY
    p = Patram(); f = R/"results/patram/test2_copies.json"; reports = [k for k in json.loads((R/"test2/papers.json").read_text(encoding="utf-8"))["papers"] if k[0] == "M"]
    if f.exists(): d = json.loads(f.read_text(encoding="utf-8")); copies = {k: d[k]["text"] for k in reports}
    else: print("Reading the 80 reports first"); pathlib.Path("out").mkdir(exist_ok=True); copies = p.read_many({k: (lambda k=k: Image.open(R/f"test2/{k}.jpg").convert("RGB")) for k in reports}, "out/test2_copies.json", COPY, 700)
    ui(App(p, copies, "pehchaan.db")).launch(share="--share" in sys.argv or pathlib.Path("/kaggle").exists())
