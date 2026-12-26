"""Pehchaan as an app: photograph a new page and use it. Needs a GPU for new pages.
  python3 app.py            on Kaggle or any GPU machine; prints a link you can open on a phone
Starts with the 80 invented missing reports already read. Nothing is sent to anyone, and new pages are forgotten when the app stops."""
import base64, html, io, json, pathlib, sys
from PIL import Image, ImageOps
from reader import read; from matcher import Matcher, GOOD; from ask import Library
from build_demo import point, tidy
R = pathlib.Path(__file__).parent; SAY = {"SHOW TO OFFICER": "This may be {}", "UNSURE, SHOW THE TOP FEW": "Could be {}, but check carefully", "NO GOOD MATCH": "Weak match: {}"}
CSS = """.pv h2{font-size:26px;margin:6px 0}.pv p{max-width:68ch}.pv .two{display:grid;grid-template-columns:1fr 1fr;gap:14px}.pv img{width:100%;border:1px solid #8886;border-radius:6px}.pv table{width:100%;border-collapse:collapse;margin-top:14px}.pv td,.pv th{text-align:left;padding:9px 10px;border-bottom:1px solid #8885;vertical-align:top}.pv .y{color:#0c6b52;font-weight:700}.pv .n{color:#b0421f;font-weight:700}@media(prefers-color-scheme:dark){.pv .y{color:#5fd0ad}.pv .n{color:#f0997c}}"""
e = lambda s: html.escape(str(s or ""))
def src(im): im = im.copy(); im.thumbnail((900, 900)); b = io.BytesIO(); im.save(b, "JPEG", quality=75); return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()
def upright(im): im = ImageOps.exif_transpose(im).convert("RGB"); im.thumbnail((1800, 1800)); return im
class App:
    def __init__(self, patram, copies): self.p = patram; self.copies = dict(copies); self.pics = {}; self.n = 0; self.refresh()
    def refresh(self): self.facts = {k: read(v) for k, v in self.copies.items()}; self.m = Matcher(self.facts); self.lib = Library(self.copies)
    def pic(self, k): return self.pics.get(k) or Image.open(R/f"test2/{k}.jpg").convert("RGB")
    def family(self, im):
        if im is None: return "<div class=pv><p>Add a photo of the hospital sheet first.</p></div>", ""
        im = upright(im); copy = self.p.read(im); f = read(copy)
        if not (f["marks"] or f["clothes"] or f["items"]): return "<div class=pv><h2>I could not find any marks, clothes or belongings on this page</h2><p>Check the photo is sharp and shows the whole sheet. What Patram read is below.</p></div>", copy
        r = self.m.search(f)
        weak = r["verdict"] == "NO GOOD MATCH"; out = f"<h2>No strong match in {len(self.facts)} missing reports</h2><p>The family may not have reported yet, or a page may have been misread. These are the closest reports, to check by eye. They are often the wrong person.</p>" if weak else ""
        for b in r["best"][:1 if r["verdict"] == "SHOW TO OFFICER" else 3]:
            if b["score"] < (0.01 if weak else GOOD): continue
            k = b["report"]; row = lambda x, c, s: f"<tr><td><span class={c}>{s}</span> {e(x['t'][:1].upper() + x['t'][1:])}</td><td>{e(x.get('p'))}</td><td>{e(x.get('r'))}</td></tr>"
            out += f"<h2>{e(SAY[r['verdict']].format(self.facts[k]['name'] or k))}</h2><p>Report {k}. A suggestion only: a police officer must confirm it before anyone calls the family.</p><div class=two><img alt='Hospital sheet' src='{src(im)}'><img alt='Missing report {k}' src='{src(self.pic(k))}'></div><table><tr><th>What was compared</th><th>On the hospital sheet</th><th>On the report</th></tr>" + "".join(row(tidy(point(x)), "y", "Fits:") for x in b["why"]) + "".join(row(tidy(point(x)), "n", "Check:") for x in b["against"]) + "</table>"
        return f"<div class=pv>{out}</div>", copy
    def add(self, im):
        if im is None: return "Add a photo of the missing-person report first.", ""
        im = upright(im); copy = self.p.read(im); self.n += 1; k = f"NEW{self.n}"; self.copies[k] = copy; self.pics[k] = im; self.refresh(); return f"Added as {k}. {len(self.copies)} reports are now searched.", copy
    def ask(self, q):
        if not (q or "").strip(): return "<div class=pv><p>Type a question first.</p></div>"
        a = self.lib.ask(q)
        if not a["found"]: return f"<div class=pv><h2>Not found</h2><p>None of the {len(self.copies)} pages says this.</p></div>"
        return f"<div class=pv><h2>{len(a['pages']) + a['more']} page{'s' if len(a['pages']) + a['more'] > 1 else ''}</h2>" + "".join(f"<table><tr><td style='width:180px'><img alt='Page {x['page']}' src='{src(self.pic(x['page']))}'></td><td><b>Page {x['page']}</b><br>{e(x['name'])}<br>“{e(x['quote'])}”</td></tr></table>" for x in a["pages"]) + (f"<p>And {a['more']} more.</p>" if a["more"] else "") + "</div>"
def ui(app):
    import gradio as gr
    with gr.Blocks(title="Pehchaan", css=CSS) as d:
        gr.Markdown("# Pehchaan\nFinds the family of a patient who can't say who they are. Use invented pages only, never a real medical or identity record.")
        with gr.Tab("Find the family"): i = gr.Image(type="pil", label="Photo of the hospital sheet", height=380); b = gr.Button("Find the family", variant="primary"); o = gr.HTML(); c = gr.Textbox(label="What Patram copied from the page", lines=6); b.click(app.family, i, [o, c])
        with gr.Tab("Ask a question"): q = gr.Textbox(label="Question, in English, Hindi or Bengali", placeholder="किसके बाएँ कान के पास तिल है?"); b2 = gr.Button("Ask", variant="primary"); o2 = gr.HTML(); b2.click(app.ask, q, o2); q.submit(app.ask, q, o2)
        with gr.Tab("Add a missing report"): i3 = gr.Image(type="pil", label="Photo of the missing-person report", height=380); b3 = gr.Button("Add report", variant="primary"); o3 = gr.Textbox(label="Result"); c3 = gr.Textbox(label="What Patram copied from the page", lines=6); b3.click(app.add, i3, [o3, c3])
    return d
if __name__ == "__main__":
    from patram import Patram, COPY
    p = Patram(); f = R/"results/patram/test2_copies.json"; reports = [k for k in json.loads((R/"test2/papers.json").read_text(encoding="utf-8"))["papers"] if k[0] == "M"]
    if f.exists(): d = json.loads(f.read_text(encoding="utf-8")); copies = {k: d[k]["text"] for k in reports}
    else: print("Reading the 80 reports first"); pathlib.Path("out").mkdir(exist_ok=True); copies = p.read_many({k: (lambda k=k: Image.open(R/f"test2/{k}.jpg").convert("RGB")) for k in reports}, "out/test2_copies.json", COPY, 700)
    ui(App(p, copies)).launch(share="--share" in sys.argv or pathlib.Path("/kaggle").exists())
