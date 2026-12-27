"""Draws images/match.png: one patient, the report Pehchaan put first, and the words that matched, all from the saved results. Needs WeasyPrint and pdftoppm."""
import html
import json
import pathlib
import subprocess
import tempfile

from weasyprint import HTML

from build_demo import point, tidy
from matcher import Matcher
from reader import read

R = pathlib.Path(__file__).parent.resolve()
PATIENT = "H002"
CSS = f"""@font-face{{font-family:Deva;src:url('file://{R}/fonts/NotoSansDevanagari.ttf')}}
@page{{size:1200px 792px;margin:0;background:#edf1ee}}body{{margin:0;padding:24px;font:17px/1.4 'DejaVu Sans',Deva,sans-serif;color:#17231f}}
.two{{display:flex;gap:20px}}.two div{{width:566px}}.two p{{margin:0 0 8px;font-weight:700}}.crop{{height:560px;overflow:hidden;border:1px solid #ccd5d0;border-radius:6px}}.crop img{{width:566px}}
table{{width:100%;border-collapse:collapse;margin-top:20px;background:#fff}}td,th{{text-align:left;padding:9px 14px;border-bottom:1px solid #ccd5d0}}th{{color:#5b6a64;font-size:15px}}td:first-child{{font-weight:700;color:#0c6b52}}"""

if __name__ == "__main__":
    copies = {k: v["text"] for k, v in json.loads((R / "results/patram/test2_copies.json").read_text(encoding="utf-8")).items()}
    best = Matcher({k: read(v) for k, v in copies.items() if k[0] == "M"}).search(read(copies[PATIENT]))["best"][0]
    e = html.escape
    rows = "".join(f"<tr><td>{e(x['t'][:1].upper() + x['t'][1:])}</td><td>{e(x['p'])}</td><td>{e(x['r'])}</td></tr>" for x in (tidy(point(w)) for w in best["why"]) if x.get("p"))
    side = lambda k, name: f"<div><p>{name} {k}</p><div class=crop><img src='file://{R}/test2/{k}.jpg'></div></div>"
    page = f"<!doctype html><meta charset=utf-8><style>{CSS}</style><div class=two>{side(PATIENT, 'Hospital sheet')}{side(best['report'], 'Missing report')}</div><table><tr><th>What fits</th><th>On the hospital sheet</th><th>On the missing report</th></tr>{rows}</table>"
    (R / "images").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        HTML(string=page).write_pdf(f"{t}/f.pdf")
        subprocess.run(["pdftoppm", "-r", "96", "-png", "-singlefile", f"{t}/f.pdf", str(R / "images/match")], check=True)
    print("images/match.png:", PATIENT, best["report"])
