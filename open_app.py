"""Opens the newest app inside a Kaggle session where Patram is already loaded, and shows a link to download the results.
  !cd /tmp/pehchaan && git fetch -q origin main && git checkout -q -f FETCH_HEAD
  %run -i /tmp/pehchaan/open_app.py"""
import json, os, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent; KEEP = pathlib.Path(os.environ.get("KEEP", "/kaggle/working"))
for m in ("app", "ask", "docs", "patram", "bafco", "build_demo", "matcher", "reader"): sys.modules.pop(m, None)          # forget the older code
sys.path.insert(0, str(HERE)); os.chdir(HERE); import gradio as gr; import app; from patram import Patram; patram = Patram(patram.readers)
copies = {k: v["text"] for k, v in json.loads((HERE/"out/test2_copies.json").read_text(encoding="utf-8")).items() if k[0] == "M"}
gr.close_all(); app.ui(app.App(patram, copies, str(KEEP/"pehchaan.db"))).launch(share="PEHCHAAN_LOCAL" not in os.environ, prevent_thread_lock=True)          # 'patram' comes from the notebook
os.chdir(KEEP)
if pathlib.Path("pehchaan_results.zip").exists():
    from IPython.display import FileLink, display
    print("\nClick to download the results, then send the file:"); display(FileLink("pehchaan_results.zip"))
