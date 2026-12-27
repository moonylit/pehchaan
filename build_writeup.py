"""Turns WRITEUP.md into pehchaan_writeup.pdf (A4), and stops if it is longer than two pages. Needs pandoc and WeasyPrint."""
import pathlib
import subprocess

from weasyprint import HTML

R = pathlib.Path(__file__).parent.resolve()
CSS = """@page{size:A4;margin:12mm 16mm}
body{font:9.2pt/1.34 'Noto Sans','DejaVu Sans',Arial,sans-serif;color:#1b1f1d;margin:0}
h1{font-size:18pt;line-height:1.15;margin:0 0 4pt}h2{font-size:11.5pt;margin:7pt 0 2pt;break-after:avoid}
p{margin:0 0 4pt}ul,ol{margin:0 0 4pt;padding-left:14pt}li{margin-bottom:1.5pt}li p{margin:0}
table{width:100%;border-collapse:collapse;margin:3pt 0 6pt;break-inside:avoid}
th,td{text-align:left;padding:2.2pt 6pt;border-bottom:.6pt solid #b9c2bd}th{border-bottom:1pt solid #1b1f1d}
td:not(:first-child),th:not(:first-child){white-space:nowrap}code{font-size:8.6pt}a{color:inherit}
img{display:block;width:78%;margin:4pt auto 2pt}em{color:#5b6a64}"""

if __name__ == "__main__":
    body = subprocess.run(["pandoc", "-f", "gfm", "-t", "html", str(R / "WRITEUP.md")], capture_output=True, text=True, check=True).stdout
    page = HTML(string=f"<!doctype html><html lang=en><meta charset=utf-8><title>Pehchaan write-up</title><style>{CSS}</style><body>{body}</body></html>", base_url=str(R)).render()
    assert len(page.pages) <= 2, f"{len(page.pages)} pages: the rules allow two"
    page.write_pdf(str(R / "pehchaan_writeup.pdf"))
    print("pehchaan_writeup.pdf,", len(page.pages), "pages")
