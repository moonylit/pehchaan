"""Turns WRITEUP.md into pehchaan_writeup.pdf (A4). Needs: pip install markdown, and Chromium through Playwright for Node."""
import markdown, pathlib, subprocess, tempfile
R = pathlib.Path(__file__).parent.resolve(); body = markdown.markdown((R/"WRITEUP.md").read_text(encoding="utf-8"), extensions=["tables"])
CSS = """@page{size:A4;margin:15mm 17mm}body{font:10pt/1.4 'Noto Sans','DejaVu Sans',Arial,sans-serif;color:#1b1f1d;margin:0}h1{font-size:19pt;line-height:1.15;margin:0 0 5pt}h2{font-size:12pt;margin:10pt 0 3pt;break-after:avoid}
p{margin:0 0 5pt}ul,ol{margin:0 0 5pt;padding-left:15pt}li{margin-bottom:2pt}table{width:100%;border-collapse:collapse;margin:4pt 0 7pt;break-inside:avoid}th,td{text-align:left;padding:3pt 6pt;border-bottom:.6pt solid #b9c2bd}th{border-bottom:1pt solid #1b1f1d}td:not(:first-child),th:not(:first-child){white-space:nowrap}code{font-size:9pt}a{color:inherit}"""
with tempfile.TemporaryDirectory() as t:
    h = pathlib.Path(t)/"w.html"; h.write_text(f"<!doctype html><html lang=en><meta charset=utf-8><title>Pehchaan write-up</title><style>{CSS}</style><body>{body}</body></html>", encoding="utf-8")
    subprocess.run(["node", "-e", "const{chromium}=require('playwright');(async()=>{const b=await chromium.launch(),p=await b.newPage();await p.goto('file://'+process.argv[1]);await p.pdf({path:process.argv[2],preferCSSPageSize:true});await b.close()})()", str(h), str(R/"pehchaan_writeup.pdf")], check=True)
print("pehchaan_writeup.pdf")
