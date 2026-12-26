"""Draws the ten papers with a browser (so Hindi and Bengali join properly), then ages them like real photos."""
import json, pathlib, subprocess, html, io
import numpy as np
from PIL import Image, ImageFilter
from cases import CASES
R = pathlib.Path(__file__).parent.resolve(); O = R/"papers"; T = O/"clean"; T.mkdir(parents=True, exist_ok=True)
FF = {"Caveat":"Caveat.ttf","Kalam":"Kalam-Regular.ttf","Reenie":"ReenieBeanie.ttf","Deva":"NotoSansDevanagari.ttf","Beng":"NotoSansBengali.ttf"}
SIZE = {"Caveat":36,"Kalam":29,"Reenie":42,"Deva":26,"Beng":26,"Print":25}
face = "".join(f"@font-face{{font-family:{k};src:url('file://{R}/fonts/{v}')}}" for k,v in FF.items())
jobs = []
for c in CASES:
    head = "City General Hospital<small>Unidentified patient - admission sheet</small>" if c["kind"]=="hospital" else "Missing Person Report<small>गुमशुदा रिपोर्ट / নিখোঁজ রিপোর্ট</small>"
    hand = c["font"] in ("Caveat","Kalam","Reenie")
    ink = "#1b2f7a" if hand else "#161616"
    rows = "".join(f"<tr><th>{html.escape(a)}</th><td>{html.escape(b)}</td></tr>" for a,b in c["rows"])
    page = f"""<meta charset=utf-8><style>{face}body{{margin:0;width:1000px;height:1240px;background:#fbf9f3;font-family:'Liberation Sans','DejaVu Sans',Deva,Beng,sans-serif}}
 .p{{padding:55px 60px}}h1{{font-size:36px;margin:0 0 22px;border-bottom:3px solid #333;padding-bottom:14px}}small{{display:block;font-size:21px;font-weight:400;margin-top:6px;color:#444}}
 table{{width:100%;border-collapse:collapse}}th,td{{border:1px solid #888;text-align:left;padding:15px 14px;vertical-align:top}}th{{width:260px;font-size:21px;font-weight:600;color:#333}}
 td{{font-family:{c['font']},Deva,Beng,'Liberation Sans';font-size:{SIZE[c['font']]}px;line-height:1.3;color:{ink}}}.f{{margin-top:26px;font-size:17px;color:#777}}</style>
 <div class=p><h1>{head}</h1><table>{rows}</table><div class=f>SPECIMEN - invented person, for software testing only</div></div>"""
    f = T/f"{c['id']}.html"; f.write_text(page, encoding="utf-8"); jobs.append([str(f), str(T/f"{c['id']}.png")])
js = "const{chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1000,height:1240}});for(const[f,o]of "+json.dumps(jobs)+"){await p.goto('file://'+f);await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:o});}await b.close();})();"
subprocess.run(["node","-e",js],check=True)
for n,c in enumerate(CASES):
    rng = np.random.default_rng(100+n); im = Image.open(T/f"{c['id']}.png").convert("RGB"); w,h = im.size; look = c["look"]
    a = np.asarray(im).astype(float); yy,xx = np.mgrid[0:h,0:w]
    if look=="faded": a = 255-(255-a)*0.5
    if look=="stain":
        d = ((xx-690)/210)**2+((yy-690)/120)**2; m = np.clip(1.25-d,0,1)[...,None]*0.55; a = a*(1-m)+np.array([150,105,55])*m*(a/255)+a*m*0.25
    if look in("phone","shadow","stain"): a *= (1-(0.45 if look=="shadow" else 0.25)*np.clip((xx+yy*0.6)/(w+h*0.6),0,1))[...,None]
    im = Image.fromarray(np.clip(a+rng.normal(0,5,a.shape),0,255).astype("uint8"))
    ang = {"scan":0.6,"faded":-1.2}.get(look, float(rng.choice([-1,1])*rng.uniform(2,4)))
    im = im.rotate(ang, resample=Image.BICUBIC, expand=True, fillcolor=(96,88,80) if look!="scan" else (240,240,240)).filter(ImageFilter.GaussianBlur(0.7))
    im.save(O/f"{c['id']}.jpg", quality=80)
