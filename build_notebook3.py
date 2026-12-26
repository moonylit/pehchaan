"""The one notebook: every result, then the app."""
import json, pathlib
md = lambda s: dict(cell_type="markdown", metadata={}, source=s); code = lambda s: dict(cell_type="code", metadata={}, execution_count=None, outputs=[], source=s)
cells = [md("# Pehchaan: every result, then the app\n1. Accelerator **GPU T4 x2**, Internet **On**.\n2. Add-ons > Secrets: tick **HF_TOKEN** (a Hugging Face token from an account that has access to Patram 1.5).\n3. Run All. If it stops, press Run All again in the same session: finished pages are kept."),
code("!pip install -q transformers==4.57.6 huggingface-hub==0.36.2 accelerate einops bitsandbytes sentence-transformers gradio==5.49.1\n!apt-get install -y -qq tesseract-ocr tesseract-ocr-hin tesseract-ocr-ben > /dev/null 2>&1; tesseract --version | head -1"),
code('import os, subprocess, sys\nfrom kaggle_secrets import UserSecretsClient\nos.environ["HF_TOKEN"] = UserSecretsClient().get_secret("HF_TOKEN")\nif not os.path.exists("/kaggle/working/pehchaan"): subprocess.run(["git", "clone", "-q", "--depth", "1", "https://github.com/moonylit/pehchaan", "/kaggle/working/pehchaan"], check=True)\n%cd /kaggle/working/pehchaan\nsys.path.insert(0, os.getcwd())\n# pages already read by the test 2 notebook in this session are used again\nimport pathlib, shutil\npathlib.Path("out").mkdir(exist_ok=True)\nfor a, b in (("copies.json", "test2_copies.json"), ("one_step.json", "test2_one_step.json")):\n    if os.path.exists("/kaggle/working/" + a) and not os.path.exists("out/" + b): shutil.copy("/kaggle/working/" + a, "out/" + b)'),
code("from patram import Patram\nif 'patram' not in globals(): patram = Patram()"),
code("import run_all\nscores = run_all.main(patram)"),
md("## The app\nOpen the `gradio.live` link below on a phone or laptop, photograph an invented page and try it. The link works while this notebook runs."),
code('import json, app\ncopies = {k: v["text"] for k, v in json.load(open("out/test2_copies.json", encoding="utf-8")).items() if k[0] == "M"}\napp.ui(app.App(patram, copies)).launch(share=True)')]
nb = dict(cells=[dict(c, id=f"c{i}") for i, c in enumerate(cells)], metadata=dict(kernelspec=dict(name="python3", display_name="Python 3", language="python"), language_info=dict(name="python")), nbformat=4, nbformat_minor=5)
pathlib.Path("pehchaan.ipynb").write_text(json.dumps(nb, ensure_ascii=False), encoding="utf-8")
