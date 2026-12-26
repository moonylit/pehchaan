"""Draws the 120 test papers (40 patients, 80 missing reports) and packs them for Kaggle."""
import json, pathlib, subprocess, html, random, zipfile, io, shutil, tempfile
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageFilter
from people import make
R = pathlib.Path(__file__).parent.resolve(); O = R/"test2"; SEED = 7741
FF = dict(Caveat="Caveat.ttf", Kalam="Kalam-Regular.ttf", Reenie="ReenieBeanie.ttf", Deva="NotoSansDevanagari.ttf", Beng="NotoSansBengali.ttf"); SIZE = dict(Caveat=36, Kalam=29, Reenie=42, Deva=26, Beng=26, Print=25)
face = "".join(f"@font-face{{font-family:{k};src:url('file://{R}/fonts/{v}')}}" for k, v in FF.items())
def page(p, r):
    L, hosp = p["lang"], p["kind"] == "hospital"; font = r.choice(["Caveat", "Reenie", "Caveat"] if hosp else ["Caveat", "Print"]) if L == 0 else r.choice(["Kalam"] if hosp else ["Kalam", "Deva"]) if L == 1 else "Beng"
    hand = font in ("Caveat", "Kalam", "Reenie"); p["font"] = font; p["look"] = r.choice(["phone", "shadow", "faded", "stain"] if hand else ["scan", "scan", "faded"]); p["layout"] = r.choice(["table", "table", "lines"])
    head = "City General Hospital<small>Unidentified patient - admission sheet</small>" if hosp else "Missing Person Report<small>Police station copy</small>"; e = html.escape
    body = "<table>" + "".join(f"<tr><th>{e(a)}</th><td>{e(b)}</td></tr>" for a, b in p["rows"]) + "</table>" if p["layout"] == "table" else "".join(f"<div class=l><b>{e(a)}:</b> <span>{e(b)}</span></div>" for a, b in p["rows"])
    return f"""<meta charset=utf-8><style>{face}body{{margin:0;width:1000px;height:1240px;background:#fbf9f3;font-family:'Liberation Sans','DejaVu Sans',Deva,Beng,sans-serif}}.p{{padding:55px 60px}}h1{{font-size:36px;margin:0 0 22px;border-bottom:3px solid #333;padding-bottom:14px}}small{{display:block;font-size:21px;font-weight:400;margin-top:6px;color:#444}}
 table{{width:100%;border-collapse:collapse}}th,td{{border:1px solid #888;text-align:left;padding:15px 14px;vertical-align:top}}th{{width:260px;font-size:21px;font-weight:600;color:#333}}.l{{padding:13px 0;border-bottom:1px dotted #999}}.l b{{font-size:21px;color:#333}}
 td,.l span{{font-family:{font},Deva,Beng,'Liberation Sans';font-size:{SIZE[font]}px;line-height:1.3;color:{'#1b2f7a' if hand else '#161616'}}}.f{{margin-top:26px;font-size:17px;color:#777}}</style><div class=p><h1>{head}</h1>{body}<div class=f>SPECIMEN - invented person, for software testing only</div></div>"""
def age(job):
    src, dst, look, n = job; rng = np.random.default_rng(5000 + n); im = Image.open(src).convert("RGB"); w, h = im.size; a = np.asarray(im).astype(np.float32); yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    if look == "faded": a = 255 - (255 - a) * 0.5
    if look == "stain":
        cx, cy = rng.uniform(350, 800), rng.uniform(300, 800); m = np.clip(1.25 - ((xx - cx) / 210) ** 2 - ((yy - cy) / 120) ** 2, 0, 1)[..., None] * 0.55; a = a * (1 - m) + np.array([150, 105, 55], np.float32) * m * (a / 255) + a * m * 0.25
    if look in ("phone", "shadow", "stain"): a = a * (1 - (0.45 if look == "shadow" else 0.25) * np.clip((xx + yy * 0.6) / (w + h * 0.6), 0, 1))[..., None]
    im = Image.fromarray(np.clip(a + rng.normal(0, 5, a.shape), 0, 255).astype("uint8")); ang = 0.6 if look == "scan" else -1.2 if look == "faded" else float(rng.choice([-1, 1]) * rng.uniform(2, 4))
    im.rotate(ang, resample=Image.BICUBIC, expand=True, fillcolor=(96, 88, 80) if look != "scan" else (240, 240, 240)).filter(ImageFilter.GaussianBlur(0.7)).save(dst, quality=80)
if __name__ == "__main__":
    P, T = make("test", SEED); r = random.Random(SEED); shutil.rmtree(O, ignore_errors=True); O.mkdir(); tmp = pathlib.Path(tempfile.mkdtemp()); jobs = []
    for k, p in P.items(): (tmp/f"{k}.html").write_text(page(p, r), encoding="utf-8"); jobs.append([str(tmp/f"{k}.html"), str(tmp/f"{k}.png")])
    js = "const{chromium}=require('playwright');(async()=>{const J=" + json.dumps(jobs) + ";const b=await chromium.launch();await Promise.all([0,1,2,3].map(async w=>{const p=await b.newPage({viewport:{width:1000,height:1240}});for(let i=w;i<J.length;i+=4){await p.goto('file://'+J[i][0]);await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:J[i][1]});}}));await b.close();})();"
    subprocess.run(["node", "-e", js], check=True)
    with ProcessPoolExecutor() as ex: list(ex.map(age, [(str(tmp/f"{k}.png"), str(O/f"{k}.jpg"), p["look"], n) for n, (k, p) in enumerate(P.items())]))
    (O/"papers.json").write_text(json.dumps(dict(papers=P, truth=T), ensure_ascii=False, indent=1), encoding="utf-8")
    with zipfile.ZipFile(R/"pehchaan_papers.zip", "w", zipfile.ZIP_STORED) as z:
        for f in sorted(O.iterdir()): z.write(f, f.name)
    shutil.rmtree(tmp); print(len(P), "papers", round((R/"pehchaan_papers.zip").stat().st_size / 1e6, 1), "MB")
