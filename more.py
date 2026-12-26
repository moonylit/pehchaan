"""Runs the public benchmark in a Kaggle session where the test 2 notebook has already loaded Patram, then packs every result into one file.
  %run -i new/more.py"""
import os, pathlib, sys, zipfile
HERE = pathlib.Path(__file__).resolve().parent
if str(HERE) not in sys.path: sys.path.insert(0, str(HERE))
import bafco
from patram import Patram, COPY
def pack():
    with zipfile.ZipFile("pehchaan_results.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for f in ("copies.json", "one_step.json", "test2_results.json", "bafco_copies.json"):
            if os.path.exists(f): z.write(f)
    print("Saved pehchaan_results.zip")
pack(); P = bafco.pages("bafco"); print(len(P), "benchmark pages downloaded")
got = Patram(readers).read_many({k: (lambda k=k: bafco.picture(P[k])) for k in P}, "bafco_copies.json", COPY, 1800)          # 'readers' comes from the notebook
print("\nPUBLIC BENCHMARK: BaFCo, 60 real government form pages"); bafco.show("Patram 1.5", bafco.score(P, got))
import json; bafco.show("Tesseract 5", json.loads((HERE/"results/bafco_tesseract.json").read_text(encoding="utf-8"))["scores"])
pack(); print("DONE. Download pehchaan_results.zip from the Output section on the right.")
