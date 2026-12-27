"""Opens the live app on Kaggle, then runs the document test while the app stays open. The copies of the 80 reports come from results/patram, so nothing is read twice.
In a notebook with GPU T4 x2, Internet on and the HF_TOKEN secret:  %run -i live.py"""
import json, os, pathlib, sys, zipfile
R = pathlib.Path(__file__).resolve().parent; KEEP = pathlib.Path(os.environ.get("KEEP", "/kaggle/working")); sys.path.insert(0, str(R)); os.chdir(R)
import gradio as gr
import app, tune_look
from patram import Patram
if "patram" not in globals(): patram = Patram()
copies = {k: v["text"] for k, v in json.loads((R/"results/patram/test2_copies.json").read_text(encoding="utf-8")).items() if k[0] == "M"}
gr.close_all(); app.ui(app.App(patram, copies, str(KEEP/"pehchaan.db"))).launch(share="PEHCHAAN_LOCAL" not in os.environ, prevent_thread_lock=True)
print("\nThe app is open: use the gradio.live link above. The document test runs now, about 30 minutes. You can use the app meanwhile, it is only slower.\n", flush=True)
result = tune_look.main(patram, bafco_folder=os.environ.get("BAFCO"))
with zipfile.ZipFile(KEEP/"documents_test.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted((R/"out").glob("*look*.json")): z.write(f, f.name)
print("\nALL DONE. Copy this line into the chat:\n" + json.dumps(result))
