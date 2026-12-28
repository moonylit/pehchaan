"""Checks that every "a / b" and "a of b" in the README, the write-up and the website's results is a number the evaluation printed."""
import json
import pathlib
import re

R = pathlib.Path(__file__).parent
PAIR = re.compile(r"\b(\d+)(?:\*\*)?\s*(?:/|of(?: the| its)?)\s*(?:\*\*)?(\d+)\b")
printed = {(int(a), int(b)) for f in ("final_output.txt", "bengali_practice.txt", "bafco_patram.txt", "test1_patram_output.txt") for a, b in PAIR.findall((R / "results" / f).read_text(encoding="utf-8"))}
# Counts that follow from printed ones: 30 patients minus 19 right, 14 Bengali pairs minus 4, reports in the pile, and the ten test 1 papers
follows = {(11, 30): "30 - 19", (12, 30): "NO GOOD MATCH for a patient with a report", (10, 11): "(14 - 4) of (30 - 19)", (30, 40): "patients with a report", (1, 1): ""}

wrong = []
for name in ("README.md", "WRITEUP.md"):
    text = (R / name).read_text(encoding="utf-8")
    wrong += [f"{name}: {a} of {b}" for a, b in PAIR.findall(text) if (int(a), int(b)) not in printed and (int(a), int(b)) not in follows]

s = json.loads((R / "results/summary.json").read_text(encoding="utf-8"))
site = [(a, s["of"]) for _, first, top in s["family"] for a in (first, top)] + [(a, b) for k in ("no_marks", "copied") for _, a, b in s[k]]
site += [(a, n) for _, p, t, n in s["bafco"] for a in (p, t)] + [(d, s["pairs"][1]) for _, _, d in s["two_languages"]] + [(x, s["pairs"][0]) for _, x, _ in s["two_languages"]]
site += [tuple(s["pages_cited"][:2]), tuple(s["pages_cited"][2:]), tuple(s["quiet"]), (s["sure"][1], s["sure"][0])] + [(x, s["bengali"][3]) for x in s["bengali"][:3]]
wrong += [f"website: {a} of {b}" for a, b in site if (a, b) not in printed]

output = (R / "results/final_output.txt").read_text(encoding="utf-8")
wrong += [f"website speed: {x}" for _, *v in s["speed"] for x in v if f"{x} s a page" not in output and f"{x} pages a minute" not in output and f"${x} of T4" not in output]
missed = sum(1 for h, r in json.loads((R / "results/patram/scores.json").read_text(encoding="utf-8"))["matches"].items() if r["verdict"] == "NO GOOD MATCH" and json.loads((R / "test2/papers.json").read_text(encoding="utf-8"))["truth"][h])
assert missed == s["missed"] == 12, missed
assert not wrong, "\n".join(wrong)
print(f"NUMBERS CHECKED: {len(printed)} printed pairs, nothing in the texts or the website disagrees")
