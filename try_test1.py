"""Runs steps 2 and 3 on what the real Patram returned in test 1."""
import json, re, sys, pathlib
from cases import CASES, TRUE_PAIRS
from reader import read; from matcher import Matcher
t = pathlib.Path("results/test1_patram_output.txt").read_text(encoding="utf-8")
copies = {m[1]: m[2] for m in re.finditer(r"^--- (\w\d) .*?\n.*?^\[copy\] (.*?)(?=^--- |\Z)", t, re.S | re.M)}
facts = {k: read(v) for k, v in copies.items()}
for k, f in facts.items(): print(k, f["sex"], f["age"], f["date"], "|", "; ".join(f"{m['kind']}/{m['part']}/{m['side']}/{m['word']}" for m in f["marks"]), "|", [f"{c['colour']} {c['garment']}" for c in f["clothes"]], [i["item"] for i in f["items"]], [c["what"] for c in f["condition"]])
M = Matcher({k: f for k, f in facts.items() if k[0] == "M"})
for h, true in TRUE_PAIRS.items():
    r = M.search(facts[h]); print(f"\n{h} -> {r['verdict']}  (truth: {true})")
    for b in r["best"][:2]: print("  ", b["report"], b["score"], "\n      for:", "\n           ".join(b["why"]), "\n      against:", b["against"])
