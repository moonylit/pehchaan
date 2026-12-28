"""Runs pehchaan.ipynb from top to bottom as a background run, with a pretend Patram. Give a folder of BaFCo pictures to skip the download."""
import json, os, pathlib, shutil, sys, tempfile, types, zipfile
R = pathlib.Path(__file__).parent.resolve(); T = tempfile.mkdtemp(); H = T + "/repo"; K = T + "/working"; os.mkdir(K)
shutil.copytree(R, H, ignore=shutil.ignore_patterns("out", ".git", "__pycache__")); os.environ["KAGGLE_KERNEL_RUN_TYPE"] = "Batch"; os.environ["PATH"] = "/nowhere"
if len(sys.argv) > 1: shutil.copytree(sys.argv[1], H + "/out/bafco")
sys.modules["kaggle_secrets"] = types.SimpleNamespace(UserSecretsClient=lambda: types.SimpleNamespace(get_secret=lambda n: "pretend")); sys.path.insert(0, H)
import patram; from threading import Lock
n = [0]; real = patram.Patram
def ask(image, prompt, limit):
    n[0] += 1; return "Name: Unknown" if prompt == patram.COPY else "{}"
patram.Patram = lambda: real([ask, ask]); g = {}
for c in json.load(open(R/"pehchaan.ipynb", encoding="utf-8"))["cells"]:
    if c["cell_type"] == "code": exec("\n".join(l for l in c["source"].replace('"/tmp/pehchaan", "/kaggle/working"', repr((H, K))).split("\n") if l[:1] != "!"), g)
z = zipfile.ZipFile(K + "/pehchaan_results.zip"); got = {f: len(json.loads(z.read(f))) for f in z.namelist()}; print(got)
assert got["test2_copies.json"] == got["test2_one_step.json"] == 120 and "scores.json" in got
if "bafco_copies.json" in got: assert got["bafco_copies.json"] == 60
else: print("SKIPPED THE BENCHMARK PART: its pictures come from huggingface.co, which this machine cannot reach")
assert os.listdir(K) == ["pehchaan_results.zip"]; print("NOTEBOOK CHECK PASSED")
